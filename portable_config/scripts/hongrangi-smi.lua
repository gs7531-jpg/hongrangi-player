-- 홍랑이 플레이어: SMI(SAMI) 자막을 직접 읽어 SRT로 바꿔 불러온다.
-- 이유: 엔진의 SAMI 디코더는 한국 SMI에 흔한 '자막 지우기' 줄(&nbsp;)마다 오류를 남기고,
--       여러 언어(KRCC/ENCC)가 든 SMI를 한 트랙으로 섞는다. 여기서는 언어별 트랙으로 나눈다.
-- 인코딩은 바꾸지 않는다: CP949면 CP949 그대로, UTF-8이면 UTF-8 그대로 쓰고, 엔진이 sub-codepage로 읽는다.
-- (CP949의 둘째 바이트는 0x41 이상이라 '<' '>' '&' 와 겹치지 않으므로 바이트 단위 처리로 안전하다.)
local mp = require 'mp'
local utils = require 'mp.utils'

local function lower(s) return (s:gsub('%u', string.lower)) end
-- the engine reports external files with normalized separators, so compare paths loosely
local function same_file(a, b) return a ~= nil and b ~= nil and lower((a:gsub('/', '\\'))) == lower((b:gsub('/', '\\'))) end

local function read_file(p)
  local f = io.open(p, 'rb'); if not f then return nil end
  local d = f:read('*a'); f:close(); return d
end

local function hash(s)
  local h = 5381
  for i = 1, #s do h = (h * 33 + s:byte(i)) % 4294967296 end
  return string.format('%08x', h)
end

local function ms_to_srt(ms)
  ms = math.max(0, math.floor(ms + 0.5))
  local h = math.floor(ms / 3600000); ms = ms - h * 3600000
  local m = math.floor(ms / 60000); ms = ms - m * 60000
  local s = math.floor(ms / 1000); ms = ms - s * 1000
  return string.format('%02d:%02d:%02d,%03d', h, m, s, ms)
end

local function clean(text)
  text = text:gsub('[\r\n]+', ' ')
  text = text:gsub('<[Bb][Rr]%s*/?>', '\n')
  text = text:gsub('<[^>]*>', '')
  text = text:gsub('&[Nn][Bb][Ss][Pp];', ' '):gsub('&#0*160;', ' '):gsub('&#[Xx]0*[Aa]0;', ' '):gsub('&[Ll][Tt];', '<'):gsub('&[Gg][Tt];', '>')
             :gsub('&[Qq][Uu][Oo][Tt];', '"'):gsub('&#39;', "'"):gsub('&[Aa][Mm][Pp];', '&')
  local lines = {}
  for line in (text .. '\n'):gmatch('([^\n]*)\n') do
    line = line:gsub('^%s+', ''):gsub('%s+$', ''):gsub('%s%s+', ' ')
    if line ~= '' then lines[#lines + 1] = line end
  end
  return table.concat(lines, '\n')
end

-- returns { [class] = { {start=ms, text=...}, ... } }, class order
local function parse_smi(data)
  if data:sub(1, 3) == '\239\187\191' then data = data:sub(4) end
  local low = lower(data)
  local syncs = {}
  local pos = 1
  while true do
    local s, e = low:find('<sync[^>]*>', pos)
    if not s then break end
    local tag = low:sub(s, e)
    local start = tonumber(tag:match('start%s*=%s*["\']?(%-?%d+)'))
    if start then syncs[#syncs + 1] = { s = s, e = e, start = start } end
    pos = e + 1
  end
  local classes, order = {}, {}
  for i, sy in ipairs(syncs) do
    local body_end = (syncs[i + 1] and syncs[i + 1].s - 1) or (low:find('</body>', sy.e, true) or #data + 1) - 1
    local body = data:sub(sy.e + 1, body_end)
    local lbody = low:sub(sy.e + 1, body_end)
    local found = false
    local p = 1
    while true do
      local ps = lbody:find('<p[%s>]', p)
      local pe = ps and lbody:find('>', ps, true)
      if ps and not pe then ps = nil end   -- unterminated tag: treat the rest as plain text
      if not ps then
        if not found then  -- no <P>: whole body belongs to the default class
          local cls = '_'
          if not classes[cls] then classes[cls] = {}; order[#order + 1] = cls end
          table.insert(classes[cls], { start = sy.start, text = clean(body) })
        end
        break
      end
      found = true
      local cls = lbody:sub(ps, pe):match('class%s*=%s*["\']?([%w_%-]+)') or '_'
      local ns = lbody:find('<p[%s>]', pe + 1)
      local seg = body:sub(pe + 1, (ns or #body + 1) - 1)
      if not classes[cls] then classes[cls] = {}; order[#order + 1] = cls end
      table.insert(classes[cls], { start = sy.start, text = clean(seg) })
      p = pe + 1
    end
  end
  return classes, order
end

local function lang_of(cls)
  if cls:find('kr') or cls:find('ko') then return 'ko', '한국어' end
  if cls:find('en') then return 'en', 'English' end
  if cls:find('jp') or cls:find('ja') then return 'ja', '日本語' end
  if cls:find('cn') or cls:find('zh') then return 'zh', '中文' end
  return nil, nil
end

local function to_srt(cues)
  local out, n = {}, 0
  for i, c in ipairs(cues) do
    if c.text ~= '' then
      local nxt = cues[i + 1]
      -- Preserve explicit boundaries. Limit only an unterminated final cue.
      local stop = nxt and nxt.start or (c.start + 6000)
      if stop > c.start then
        n = n + 1
        out[#out + 1] = string.format('%d\r\n%s --> %s\r\n%s\r\n', n, ms_to_srt(c.start), ms_to_srt(stop), c.text:gsub('\n', '\r\n'))
      end
    end
  end
  return table.concat(out, '\r\n'), n
end

local function sibling_smis(path)
  local dir, file = utils.split_path(path)
  local base = lower(file:gsub('%.[^%.]+$', ''))
  local hits = {}
  local dirs = { dir }
  for sub in (mp.get_property('sub-file-paths') or ''):gmatch('[^,;]+') do dirs[#dirs + 1] = utils.join_path(dir, sub) end
  for _, d in ipairs(dirs) do
    for _, f in ipairs(utils.readdir(d, 'files') or {}) do
      local lf = lower(f)
      local stem = lf:gsub('%.sami$', ''):gsub('%.smi$', '')
      local suffix = stem:sub(#base + 1)
      -- Do not load episode 10 with episode 1. Allow delimited language suffixes.
      if stem ~= lf and stem:sub(1,#base) == base and
        (suffix == '' or suffix:match('^[%s%._%-%[%({]')) then
        hits[#hits + 1] = utils.join_path(d, f)
      end
    end
  end
  table.sort(hits)
  return hits
end

local tmp = os.getenv('TEMP') or os.getenv('TMP') or '.'

-- convert one .smi and add its language tracks; flag 'auto' (startup) or 'select' (user loaded it)
local temporary = {}
mp.register_event('shutdown', function()
  for p in pairs(temporary) do os.remove(p) end
end)
local converted = {}   -- smi path -> converted .srt of its first track, reset per file
mp.register_event('start-file', function() converted = {} end)

local function add_smi(smi, flag)
  if converted[smi] then
    if flag == 'select' then
      for _, t in ipairs(mp.get_property_native('track-list') or {}) do
        if t.type == 'sub' and same_file(t['external-filename'], converted[smi]) then mp.set_property_number('sid', t.id); break end
      end
    end
    return true
  end
  local data = read_file(smi)
  if not data then return false end
  local ok, classes, order = pcall(parse_smi, data)
  if not ok then mp.msg.warn('SMI를 읽지 못했어요: ' .. smi); return false end
  local _, smi_name = utils.split_path(smi)
  -- Korean first, so a manual load selects Korean even when ENCC comes first in the file
  table.sort(order, function(a, b) local ka, kb = (lang_of(a) == 'ko') and 0 or 1, (lang_of(b) == 'ko') and 0 or 1; if ka ~= kb then return ka < kb end; return a < b end)
  local added = false
  for _, cls in ipairs(order) do
    local srt, n = to_srt(classes[cls])
    if n > 0 then
      local out = utils.join_path(tmp, string.format('hongrangi-%s-%s-%s.srt', mp.get_property('pid'), hash(smi), hash(cls)))
      local f = io.open(out, 'wb')
      if f then
        f:write(srt); f:close(); temporary[out] = true
        local lang, lname = lang_of(cls)
        if not lang then
          -- no language class: Hangul in CP949 (lead 0xB0-0xC8) or UTF-8 (0xEA-0xED) means Korean
          if srt:find('[\176-\200][\161-\254]') or srt:find('[\234-\237][\128-\191][\128-\191]') then lang = 'ko' end
        end
        if not lang and not added then flag = 'select' end   -- unknown language: show it rather than hide it
        -- uosc strips the file name and extension from external track titles, so name the track
        -- by language without any dot; add the .smi name only when it differs from the video's
        local base = smi_name:gsub('%.[^%.]*$', '')
        local title = lname or '자막'
        if base ~= (mp.get_property('filename/no-ext') or '') then title = title .. ' · ' .. base:gsub('%.', ' ') end
        mp.commandv('sub-add', out, (added and 'auto') or flag, title, lang or '')
        if not added then converted[smi] = out end
        added = true
      end
    end
  end
  return added
end

mp.add_hook('on_preloaded', 50, function()
  local path = mp.get_property('path')
  if not path or path:find('://') then return end
  for _, smi in ipairs(sibling_smis(path)) do add_smi(smi, 'auto') end
end)

-- an .smi the user drops in or picks from 「자막 불러오기」 still reaches the engine's SAMI decoder:
-- swap that track for the converted one right away
mp.observe_property('track-list', 'native', function(_, tracks)
  for _, t in ipairs(tracks or {}) do
    if t.type == 'sub' and t.codec == 'sami' and t.external and t['external-filename'] then
      local fn = t['external-filename']
      if add_smi(fn, 'select') then mp.commandv('sub-remove', tostring(t.id)) end
    end
  end
end)

-- 「자막 파일 불러오기」: pick the file ourselves so an .smi goes to the converter before the engine ever decodes it
local picking = false
mp.add_key_binding(nil, 'load-subtitles', function()
  if picking then return end
  picking = true
  local path = mp.get_property('path') or ''
  local dir = (not path:find('://')) and (utils.split_path(path)) or ''
  -- small native picker next to the engine (starts instantly, unlike PowerShell)
  local appdir = os.getenv('HONGRANGI_APPDIR')
  local picker = appdir and utils.join_path(appdir, 'HongrangiPicker.exe')
    or utils.join_path(mp.command_native({ 'expand-path', '~~/' }), '../HongrangiPicker.exe')
  mp.command_native_async({ name = 'subprocess', playback_only = false, capture_stdout = true,
      args = { picker, 'sub', dir } },
    function(ok, res)
      picking = false
      local file = ok and res and res.stdout and res.stdout:gsub('[\r\n]+$', '') or ''
      if file == '' then return end
      local lf = lower(file)
      if lf:match('%.smi$') or lf:match('%.sami$') then
        if add_smi(file, 'select') then mp.osd_message('자막을 불러왔어요', 1.5) else mp.osd_message('SMI 자막을 읽지 못했어요', 2) end
      else
        mp.commandv('sub-add', file, 'select')
        mp.osd_message('자막을 불러왔어요', 1.5)
      end
    end)
end)
