-- 홍랑이 플레이어: SMI(SAMI) 자막을 직접 읽어 SRT로 바꿔 불러온다.
-- 이유: 엔진의 SAMI 디코더는 한국 SMI에 흔한 '자막 지우기' 줄(&nbsp;)마다 오류를 남기고,
--       여러 언어(KRCC/ENCC)가 든 SMI를 한 트랙으로 섞는다. 여기서는 언어별 트랙으로 나눈다.
-- CP949와 UTF-8은 원래의 바이트를 유지하고 BOM이 있는 UTF-16은 UTF-8로 바꾼다.
-- (CP949의 둘째 바이트는 0x41 이상이라 '<' '>' '&' 와 겹치지 않으므로 바이트 단위 처리로 안전하다.)
local mp = require 'mp'
local utils = require 'mp.utils'

local function lower(s) return (s:gsub('%u', string.lower)) end
-- the engine reports external files with normalized separators, so compare paths loosely
local function same_file(a, b) return a ~= nil and b ~= nil and lower((a:gsub('/', '\\'))) == lower((b:gsub('/', '\\'))) end

-- mpv handles CP949 and UTF-8 SRT. Convert BOM-marked UTF-16 before scanning
-- SAMI's ASCII markup. Limit the in-memory working set on malformed input.
local function codepoint(n)
  if n<128 then return string.char(n) end
  if n<2048 then return string.char(192+math.floor(n/64),128+n%64) end
  if n<65536 then return string.char(224+math.floor(n/4096),128+math.floor(n/64)%64,128+n%64) end
  return string.char(240+math.floor(n/262144),128+math.floor(n/4096)%64,128+math.floor(n/64)%64,128+n%64)
end

local function normalize_bytes(d)
  local bom=d:sub(1,2)
  if bom~='\255\254' and bom~='\254\255' then return d end
  if #d%2~=0 then return nil end
  local le=bom=='\255\254'
  local out,t,hi={},{}
  local function emit(n)
    t[#t+1]=codepoint(n)
    if #t==1024 then out[#out+1]=table.concat(t);t={} end
  end
  for i=3,#d,2 do
    local a,b=d:byte(i,i+1)
    local n=le and a+b*256 or a*256+b
    if hi then
      if n>=56320 and n<=57343 then
        n=65536+(hi-55296)*1024+n-56320
      else emit(65533) end
      hi=nil
    end
    if n>=55296 and n<=56319 then hi=n
    elseif n>=56320 and n<=57343 then emit(65533)
    elseif n~=0 then emit(n) end
  end
  if hi then emit(65533) end
  out[#out+1]=table.concat(t)
  return table.concat(out)
end
local function read_file(p)
  local f=io.open(p,'rb')
  if not f then return end
  local d=f:read(8388609)
  f:close()
  if not d or #d>8388608 then return end
  return normalize_bytes(d)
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
    if start and start<360000000 and #syncs<150000 then syncs[#syncs + 1] = { s = s, e = e, start = start } end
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
      if not classes[cls] and #order>=32 then error('too many languages') end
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

local function siblings(path)
  local dir,file=utils.split_path(path)
  local base=lower((file:gsub('%.[^%.]+$','')))
  local hits,extra,seen={},{},{}
  local dirs={dir}
  local exact=mp.get_property('sub-auto')=='exact'
  -- Keep the engine's exact and language matches, then add delimited names
  -- such as "Episode 1 [ko].srt". Never match "Episode 10" for "Episode 1".
  local function identify(s) return lower((s:gsub('/','\\'))) end
  for _,tr in ipairs(mp.get_property_native('track-list') or {}) do
    if tr['external-filename'] then seen[identify(tr['external-filename'])]=true end
  end
  local native={srt=true,ass=true,ssa=true,vtt=true}
  for sub in (mp.get_property('sub-file-paths') or ''):gmatch('[^,;]+') do
    dirs[#dirs+1]=utils.join_path(dir,sub)
  end
  for _,d in ipairs(dirs) do
    for _,f in ipairs(utils.readdir(d,'files') or {}) do
      local lf=lower(f)
      local stem,ext=lf:match('^(.*)%.([%a%d]+)$')
      local sami=ext=='smi' or ext=='sami'
      if (sami or (exact and native[ext])) and stem:sub(1,#base)==base then
        local suffix=stem:sub(#base+1)
        local filePath=utils.join_path(d,f)
        local id=identify(filePath)
        if not seen[id] and (suffix=='' or (suffix:match('^[%s%._%-%[%({]') and
            not suffix:match('^[%s%._%-%[%({]+%d'))) then
          seen[id]=true
          if sami then hits[#hits+1]=filePath
          elseif suffix~='' then
            local tag=suffix:match('([%a]+)') or ''
            local lang=({ko='ko',kor='ko',kr='ko',ja='ja',jpn='ja',jp='ja',en='en',eng='en',zh='zh',chi='zh',cn='zh'})[tag]
            extra[#extra+1]={path=filePath,lang=lang or '',title=f}
          end
        end
      end
    end
  end
  table.sort(hits)
  table.sort(extra,function(a,b) return a.path<b.path end)
  return hits,extra
end

local tmp = os.getenv('TEMP') or os.getenv('TMP') or '.'

-- convert one .smi and add its language tracks; flag 'auto' (startup) or 'select' (user loaded it)
local temporary,converted={},{}
local generation,serial=0,0
local function clearTemporary()
  -- Only release our own converted files. A viewer can still have one open
  -- on Windows, so retry at the next transition and again on shutdown.
  for p in pairs(temporary) do
    if os.remove(p) or not utils.file_info(p) then temporary[p]=nil end
  end
end
local function changeFile()
  generation=generation+1
  converted={}
  clearTemporary()
end
mp.register_event('start-file',changeFile)
mp.register_event('end-file',changeFile)
mp.register_event('shutdown',clearTemporary)
local function temporaryName()
  for i=1,64 do
    serial=serial+1
    local name=string.format('hongrangi-%s-%d-%d.srt',mp.get_property('pid'),os.time(),serial)
    local path=utils.join_path(tmp,name)
    if not utils.file_info(path) then return path end
  end
end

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
      local out=temporaryName()
      local f=out and io.open(out,'wb')
      if f then
        local ok=f:write(srt);local saved=f:close()
        if not ok or not saved then os.remove(out);return added end
        temporary[out]=true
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
  if not path or path:find('://') or mp.get_property('sub-auto')=='no' then return end
  local hits,extra=siblings(path)
  for _,smi in ipairs(hits) do add_smi(smi,'auto') end
  local manual=#extra==1 and #hits==0 and extra[1].lang=='' and mp.get_property('sid')~='no'
  if manual then
    for _,tr in ipairs(mp.get_property_native('track-list') or {}) do
      if tr.type=='sub' then manual=false;break end
    end
  end
  for _,track in ipairs(extra) do
    mp.commandv('sub-add',track.path,manual and 'select' or 'auto',track.title,track.lang)
  end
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
  local at=generation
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
      if at~=generation then return end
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
