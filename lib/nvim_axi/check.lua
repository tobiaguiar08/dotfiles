-- Runs inside a nvim that someone is using. Lets it read changed files again,
-- and asks the language servers for results that surely belong to that text.
--
-- `arg` is { buffers, timeout } to start a run, or { run } to ask how it went.
-- `read_state` returns what query.lua returns. A run ends by itself, also when
-- the program that started it is gone.
--
-- A publish counts only with the version of the text. Servers also publish an
-- empty list when a document closes, and late results for older text. Some send
-- their old list with the new version first, so the last one counts, after a
-- pause. A confirmed list is open to doubt again when anything replaces it.
local PUBLISH = "textDocument/publishDiagnostics"
local PULL = "textDocument/diagnostic"

-- One run is active at a time. `runs` also keeps the finished ones until the
-- program that started them has read the result.
-- `highest` keeps the highest version sent per buffer: a number used twice
-- could match a late result of an earlier run.
local KEEP_MS = 10000
local RETRY_MS = 200
local SETTLE_MS = 300
local store = package.loaded["nvim_axi_check"] or { id = 0, runs = {}, highest = {} }
package.loaded["nvim_axi_check"] = store

if arg.run then
  local run = store.runs[arg.run]
  if not run then
    return vim.json.encode({ lost = true })
  end
  if not run.done then
    -- No event tells that a file was changed or a server stopped.
    pcall(run.advance)
  end
  if run.done then
    store.runs[arg.run] = nil
  end
  return vim.json.encode({ done = run.done, results = run.results, state = run.state })
end

if store.active then
  return vim.json.encode({ busy = true })
end

store.id = store.id + 1
local run = { done = false, results = {}, state = "", pairs = {}, undo = {}, clients = {} }
store.active = run
store.runs[store.id] = run
local id = store.id

local function skip_reason(buffer)
  if not vim.api.nvim_buf_is_valid(buffer) or not vim.api.nvim_buf_is_loaded(buffer) then
    return "not loaded in nvim"
  end
  if vim.bo[buffer].modified then
    return "unsaved changes in nvim"
  end
  if not vim.uv.fs_access(vim.api.nvim_buf_get_name(buffer), "R") then
    return "not on disk, or not readable"
  end
  local mode = vim.api.nvim_get_mode().mode
  if buffer == vim.api.nvim_get_current_buf() and mode:sub(1, 1) ~= "n" then
    return "in use, nvim is not in normal mode"
  end
  -- Without it nvim asks the user what to do with a changed file.
  local autoread = vim.bo[buffer].autoread
  if autoread == nil then
    autoread = vim.go.autoread
  end
  return not autoread and "the option autoread is off" or nil
end

local advance

-- Why a pair can no longer be confirmed, if so.
local function lost(pair)
  if not vim.api.nvim_buf_is_loaded(pair.buffer) then
    return "changed or closed in nvim meanwhile"
  end
  if vim.api.nvim_buf_get_changedtick(pair.buffer) ~= pair.tick then
    return "changed or closed in nvim meanwhile"
  end
  -- nvim clears the problems of a server that stops.
  return not pair.client.attached_buffers[pair.buffer] and "the server stopped meanwhile" or nil
end

-- Asks for the full list, without the id of the last result: nvim can hold a
-- list that a cancelled request emptied, and "unchanged" would confirm it.
local function pull(pair)
  if run.done or pair.request or lost(pair) then
    return
  end
  local params = {
    textDocument = { uri = vim.uri_from_bufnr(pair.buffer) },
    identifier = pair.provider.identifier,
  }
  local _, request = pair.client:request(PULL, params, function(err, result, context)
    if context.request_id ~= pair.request then
      return
    end
    pair.request = nil
    if err or not result or result.kind ~= "full" then
      vim.defer_fn(function()
        pull(pair)
      end, RETRY_MS)
      return
    end
    pair.confirmed = pcall(pair.client:_resolve_handler(PULL), err, result, context)
    pair.reason = not pair.confirmed and "nvim does not accept results from this server" or nil
    advance()
  end, pair.buffer)
  pair.request = request
end

-- nvim cancels the requests for a buffer whenever it refreshes the list. A
-- server may answer a cancelled request with an empty list, so ask again.
local function on_request(event)
  local request = event.data.request
  if request.type ~= "cancel" or request.method ~= PULL then
    return
  end
  for _, pair in ipairs(run.pairs) do
    local same_client = pair.client.id == event.data.client_id
    if pair.provider and same_client and pair.buffer == request.bufnr then
      pair.request = nil
      pair.confirmed = false
      -- One refresh can cancel several requests. Answer with one, or they
      -- multiply with each refresh.
      if not pair.scheduled then
        pair.scheduled = true
        vim.schedule(function()
          pair.scheduled = false
          pull(pair)
        end)
      end
    end
  end
end

-- The same steps as nvim takes after it reloaded a buffer.
local function open_again(buffer, version)
  vim.lsp.util.buf_versions[buffer] = version
  store.highest[buffer] = math.max(store.highest[buffer] or 0, version)
  local clients = vim.lsp.get_clients({ bufnr = buffer })
  for _, client in ipairs(clients) do
    require("vim.lsp._changetracking").reset_buf(client, buffer)
    client:_text_document_did_close_handler(buffer)
  end
  for _, client in ipairs(clients) do
    client:_text_document_did_open_handler(buffer)
  end
  for _, pair in ipairs(run.pairs) do
    if pair.buffer == buffer and pair.provider then
      pair.request = nil
      pull(pair)
    end
  end
end

local function all_settled()
  return vim.iter(run.pairs):all(function(pair)
    return pair.confirmed or lost(pair) ~= nil
  end)
end

local function finish()
  run.done = true
  store.active = nil
  vim.defer_fn(function()
    store.runs[id] = nil
  end, KEEP_MS)
  for index = #run.undo, 1, -1 do
    run.undo[index]()
  end
end

-- The next edit of the user sends the change counter of the buffer as version.
-- It must not be lower than the last one sent, so open once more with it.
local function restore_versions()
  local restored = {}
  for _, pair in ipairs(run.pairs) do
    local tick = vim.api.nvim_buf_is_loaded(pair.buffer)
      and vim.api.nvim_buf_get_changedtick(pair.buffer)
    if tick and pair.version > tick then
      pair.version = tick
      pair.confirmed = false
      restored[pair.buffer] = tick
    end
  end
  for buffer, tick in pairs(restored) do
    open_again(buffer, tick)
  end
end

local function add_result(buffer, client, reason)
  table.insert(run.results, { buffer = buffer, client = client, reason = reason })
end

-- One result for each file and client, which fails if one of its lists does.
local function report()
  local results = {}
  for _, pair in ipairs(run.pairs) do
    local key = pair.buffer .. " " .. pair.client.id
    if not results[key] then
      results[key] = { buffer = pair.buffer, client = pair.client.name, reason = "" }
      table.insert(run.results, results[key])
    end
    local reason = lost(pair)
    if reason or not pair.confirmed then
      results[key].reason = reason or pair.reason or "no result in time"
    end
  end
  for buffer, known in pairs(run.clients) do
    for _, client in ipairs(vim.lsp.get_clients({ bufnr = buffer })) do
      if not known[client.id] then
        add_result(buffer, client.name, "the server started meanwhile")
      end
    end
  end
end

function advance()
  if run.done or not run.started or not (run.expired or all_settled()) then
    return
  end
  if not run.restoring then
    run.restoring = true
    report()
    -- Before the versions are restored: that empties the lists for a moment.
    run.state = read_state()
    restore_versions()
  end
  -- Until the lists are filled again, or they would look clean to a reader.
  if run.expired or all_settled() then
    finish()
  end
end

local function on_publish(client_id, params)
  for _, pair in ipairs(run.pairs) do
    local same_file = vim.uri_to_fname(params.uri) == pair.path
    if pair.client.id == client_id and same_file and not pair.provider then
      pair.confirmed = false
      pair.latest = params
      if params.version == pair.version then
        vim.defer_fn(function()
          if pair.latest == params then
            pair.confirmed = true
            advance()
          end
        end, SETTLE_MS)
      elseif type(params.version) ~= "number" then
        pair.reason = "the server does not say which text its results are for"
      end
    end
  end
end

local function observe(client)
  local handlers = client.handlers
  -- Clients that share a configuration can share this table.
  if run.undo[handlers] then
    return
  end
  local previous = handlers[PUBLISH]
  local function observer(err, params, context, ...)
    (previous or vim.lsp.handlers[PUBLISH])(err, params, context, ...)
    if params then
      on_publish(context.client_id, params)
    end
  end
  handlers[PUBLISH] = observer
  run.undo[handlers] = true
  table.insert(run.undo, function()
    if handlers[PUBLISH] == observer then
      handlers[PUBLISH] = previous
    end
  end)
end

local function start(buffer)
  local reason = skip_reason(buffer)
  if reason then
    add_result(buffer, "", reason)
    return
  end
  vim.cmd("silent checktime " .. buffer)
  run.clients[buffer] = {}
  for _, client in ipairs(vim.lsp.get_clients({ bufnr = buffer, _uninitialized = true })) do
    run.clients[buffer][client.id] = true
    if not client.initialized then
      add_result(buffer, client.name, "still starting")
    end
  end
  local clients = vim.lsp.get_clients({ bufnr = buffer })
  if #clients == 0 then
    return
  end
  local tick = vim.api.nvim_buf_get_changedtick(buffer)
  local last = math.max(store.highest[buffer] or 0, vim.lsp.util.buf_versions[buffer] or 0)
  local version = math.max(tick, last + 1)
  for _, client in ipairs(clients) do
    observe(client)
    local function expect(provider)
      table.insert(run.pairs, {
        client = client,
        buffer = buffer,
        path = vim.api.nvim_buf_get_name(buffer),
        tick = tick,
        version = version,
        provider = provider,
      })
    end
    local expected = #run.pairs
    if client:supports_method(PULL, buffer) then
      -- nvim keeps one list for each provider, and matches them to the current
      -- buffer.
      vim.api.nvim_buf_call(buffer, function()
        client:_provider_foreach(PULL, expect)
      end)
    else
      expect(nil)
    end
    if #run.pairs == expected then
      add_result(buffer, client.name, "the server offers no results for this file")
    end
  end
  open_again(buffer, version)
end

-- First, so that the run also ends after an error below.
vim.defer_fn(function()
  run.expired, run.started = true, true
  local ok = pcall(advance)
  if not ok or not run.done then
    finish()
  end
end, arg.timeout)
local listener = vim.api.nvim_create_autocmd("LspRequest", { callback = on_request })
table.insert(run.undo, function()
  vim.api.nvim_del_autocmd(listener)
end)
for _, buffer in ipairs(arg.buffers) do
  -- An autocommand of the user can fail while nvim reads the file.
  if not pcall(start, buffer) then
    run.pairs = vim.tbl_filter(function(pair)
      return pair.buffer ~= buffer
    end, run.pairs)
    add_result(buffer, "", "an error in nvim stopped the check of this file")
  end
end
run.started = true
run.advance = advance
advance()
return vim.json.encode({ run = id })
