-- A language server inside nvim. It reports one error per line with "ERR", and
-- keeps the notifications it got in `_G.received`. Options:
--   delay       milliseconds before it publishes (default 20)
--   unversioned publish without saying for which text
--   late_empty  after an open, publish an empty list for the version before it
--   stale_first publish the list of the text before with the new version first
--   stale_last  200 ms after the list, publish an empty one for an old version
--   silent      never publish
--   starting    never finish starting
--   pull        answer requests for diagnostics instead of publishing. Like
--               pyright it says "unchanged" when it can, and answers a cancelled
--               request with an empty list.
--   registers   with pull: offer it after the start, for this language only
local options = ...
_G.received = _G.received or {}
_G.pulls = 0
local previous_version, older_text, newer_text = nil, "", ""

local function problems(text)
  local found = {}
  for number, line in ipairs(vim.split(text, "\n")) do
    if line:find("ERR") then
      table.insert(found, {
        range = {
          start = { line = number - 1, character = 0 },
          ["end"] = { line = number - 1, character = 3 },
        },
        severity = 1,
        message = line,
      })
    end
  end
  return found
end

vim.lsp.start({
  name = options.name or "fake",
  root_dir = vim.fn.getcwd(),
  cmd = function(dispatchers)
    local text = {}
    local function publish(uri, version, diagnostics)
      dispatchers.notification("textDocument/publishDiagnostics", {
        uri = uri,
        version = version,
        diagnostics = diagnostics,
      })
    end
    local server = {}
    local last_id, pending = 0, {}
    function server.request(method, params, reply, replied)
      last_id = last_id + 1
      local id = last_id
      local function answer(result)
        if pending[id] then
          pending[id] = nil
          if replied then
            replied(id)
          end
          reply(nil, result, id)
        end
      end
      pending[id] = answer
      if method == "initialize" and not options.starting then
        local capabilities = { textDocumentSync = { openClose = true, change = 1 } }
        if options.pull and not options.registers then
          capabilities.diagnosticProvider = {
            identifier = "fake",
            interFileDependencies = false,
            workspaceDiagnostics = false,
          }
        end
        answer({ capabilities = capabilities })
        if options.registers then
          vim.defer_fn(function()
            dispatchers.server_request("client/registerCapability", {
              registrations = {
                {
                  id = "fake",
                  method = "textDocument/diagnostic",
                  registerOptions = {
                    documentSelector = { { language = options.registers } },
                    identifier = "fake",
                    interFileDependencies = false,
                    workspaceDiagnostics = false,
                  },
                },
              },
            })
          end, 20)
        end
      elseif method == "textDocument/diagnostic" then
        _G.pulls = _G.pulls + 1
        local content = text[params.textDocument.uri]
        vim.defer_fn(function()
          if params.previousResultId == content then
            answer({ kind = "unchanged", resultId = content })
          else
            answer({ kind = "full", resultId = content, items = problems(content) })
          end
        end, options.delay or 20)
      end
      return true, id
    end
    function server.notify(method, params)
      if method == "$/cancelRequest" and pending[params.id] then
        -- Not at once: nvim has sent its next request by then.
        vim.defer_fn(function()
          pending[params.id]({ kind = "full", resultId = "cancelled", items = {} })
        end, 10)
      end
      local document = params and params.textDocument
      if not document then
        return true
      end
      table.insert(_G.received, { method = method, version = document.version })
      if options.pull or options.silent then
        text[document.uri] = document.text or text[document.uri]
        return true
      end
      if method == "textDocument/didClose" then
        publish(document.uri, nil, {})
      elseif method == "textDocument/didOpen" then
        if options.late_empty and previous_version then
          publish(document.uri, previous_version, {})
        end
        -- nvim opens a reloaded file by itself, before the check does.
        if document.text ~= newer_text then
          older_text, newer_text = newer_text, document.text
        end
        if options.stale_first then
          publish(document.uri, document.version, problems(older_text))
        end
        previous_version = document.version
        local version = not options.unversioned and document.version or nil
        vim.defer_fn(function()
          publish(document.uri, version, problems(document.text))
        end, options.delay or 20)
        if options.stale_last then
          vim.defer_fn(function()
            publish(document.uri, document.version - 1, {})
          end, (options.delay or 20) + 400)
        end
      end
      return true
    end
    local closed = false
    function server.is_closing()
      return closed
    end
    function server.terminate()
      if not closed then
        closed = true
        dispatchers.on_exit(0, 0)
      end
    end
    return server
  end,
})
return ""
