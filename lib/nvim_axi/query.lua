-- Runs inside a nvim that someone is using: read only. The one trace it leaves
-- is that vim.lsp and vim.diagnostic get loaded, if nothing did that before.
local function client_names(buffer)
  return vim.tbl_map(function(client)
    return client.name
  end, vim.lsp.get_clients({ bufnr = buffer }))
end

-- Identifies the text that nvim read, to compare it with the file on disk.
-- Empty when the bytes on disk would differ for another reason.
local function digest(buffer, options)
  local encoding = options.fileencoding
  if not vim.api.nvim_buf_is_loaded(buffer) or options.bomb then
    return ""
  end
  if encoding ~= "" and encoding ~= "utf-8" then
    return ""
  end
  -- An empty file and a single empty line have the same lines here.
  local lines = vim.api.nvim_buf_get_lines(buffer, 0, -1, true)
  if #lines == 1 and lines[1] == "" then
    return "blank"
  end
  local ending = ({ unix = "\n", dos = "\r\n", mac = "\r" })[options.fileformat]
  local text = table.concat(lines, ending)
  return vim.fn.sha256(text .. (options.endofline and ending or ""))
end

local ui_pids = {}
for _, ui in ipairs(vim.api.nvim_list_uis()) do
  local client = vim.api.nvim_get_chan_info(ui.chan).client or {}
  table.insert(ui_pids, tonumber((client.attributes or {}).pid))
end

local buffers = {}
for _, buffer in ipairs(vim.api.nvim_list_bufs()) do
  local options = vim.bo[buffer]
  local path = vim.api.nvim_buf_get_name(buffer)
  if options.buflisted and options.buftype == "" and path ~= "" then
    table.insert(buffers, {
      number = buffer,
      path = path,
      filetype = options.filetype,
      loaded = vim.api.nvim_buf_is_loaded(buffer),
      modified = options.modified,
      digest = digest(buffer, options),
      current = buffer == vim.api.nvim_get_current_buf(),
      clients = client_names(buffer),
    })
  end
end

local clients = {}
for _, client in ipairs(vim.lsp.get_clients()) do
  table.insert(clients, { name = client.name, root = client.root_dir or "" })
end

local diagnostics = {}
for _, item in ipairs(vim.diagnostic.get()) do
  local code = type(item.code) == "table" and "" or item.code
  table.insert(diagnostics, {
    path = vim.api.nvim_buf_get_name(item.bufnr),
    line = item.lnum + 1,
    column = item.col + 1,
    severity = item.severity,
    message = item.message or "",
    source = item.source or "",
    code = tostring(code or ""),
  })
end

return vim.json.encode({
  cwd = vim.fn.getcwd(),
  tmux = vim.env.TMUX or "",
  tmux_pane = vim.env.TMUX_PANE or "",
  ui_pids = ui_pids,
  buffers = buffers,
  clients = clients,
  diagnostics = diagnostics,
})
