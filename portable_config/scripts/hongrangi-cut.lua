-- 틀음 자르기: 지금 보는 영상을 편집 창(HongrangiCut.exe)으로 넘긴다
--  · Ctrl+X       편집 창 열기. 지금 위치, [ ] 로 고른 반복 구간, 보고 있는 외부 자막을 함께 넘긴다
--  · 합치기, 나누기는 오른쪽 클릭 메뉴와 F9 메뉴에서 같은 창을 그 화면으로 연다
--  · Ctrl+Shift+X 반복 구간을 창 없이 원본 화질 그대로 바로 저장한다
local mp = require 'mp'
local utils = require 'mp.utils'
local appdir = os.getenv('HONGRANGI_APPDIR')
if not appdir or appdir == '' then appdir = mp.command_native({ 'expand-path', '~~/..' }) end
local program = utils.join_path(appdir, 'HongrangiCut.exe')
local saving

local function say(text, secs) mp.osd_message((tostring(text):gsub('%$', '$$')), secs or 3) end
local function native(p) return (p:gsub('/', '\\')) end
local function here()
  if not utils.file_info(program) then say('자르기 프로그램(HongrangiCut.exe)을 찾지 못했습니다'); return end
  local p = mp.get_property('path')
  if not p or p == '' then say('먼저 영상을 여세요'); return end
  if not p:match('^%a:[/\\]') and not p:match('^[/\\][/\\]') then p = utils.join_path(mp.get_property('working-directory', ''), p) end
  local f = utils.file_info(p)
  if not f or not f.is_file then say('PC에 있는 파일만 자를 수 있습니다'); return end
  return native(p)
end
local function range()
  local a, b = mp.get_property_number('ab-loop-a'), mp.get_property_number('ab-loop-b')
  if a and b then return math.min(a, b), math.max(a, b) end
end
local function subtitle()
  local t = mp.get_property_native('current-tracks/sub')
  local p = t and t.external and t['external-filename']
  if p and utils.file_info(p) then return native(p) end
end

local function open(mode)
  mode = type(mode) == 'number' and mode or 0
  local p; if mp.get_property('path', '') == '' then
    if not utils.file_info(program) then say('자르기 프로그램(HongrangiCut.exe)을 찾지 못했습니다'); return end
  else p = here(); if not p then return end end
  local args = { program, '--mode', tostring(mode) }
  if p then args[#args + 1] = p; if mode == 0 then args[#args + 1] = '--at'; args[#args + 1] = string.format('%.4f', mp.get_property_number('time-pos', 0)) end end
  local a, b = range(); if not p or mode > 0 then a = nil end
  if a and b > a then for _, v in ipairs({ '--a', string.format('%.4f', a), '--b', string.format('%.4f', b) }) do args[#args + 1] = v end end
  local s = subtitle(); if s then args[#args + 1] = '--sub'; args[#args + 1] = s end
  mp.set_property_bool('pause', true)
  mp.command_native_async({ name = 'subprocess', args = args, playback_only = false, detach = true }, function(ok, r)
    if not ok or (r and r.status and r.status < 0) then say('자르기 창을 열지 못했습니다') end
  end)
end

local function quick()
  if saving then say('앞의 구간을 저장하고 있습니다'); return end
  local p = here(); if not p then return end
  local a, b = range()
  if not a or b <= a then say('[ 와 ] 로 저장할 구간을 먼저 고르세요'); return end
  saving = true; say('고른 구간을 저장하는 중', 600)
  local args = { program, '--quick', p, string.format('%.4f', a), string.format('%.4f', b) }
  local s, t = subtitle(), mp.get_property_native('current-tracks/sub')
  if s then args[#args + 1] = s elseif t and not t.external and t['ff-index'] then args[#args + 1] = '#' .. t['ff-index'] end
  mp.command_native_async({ name = 'subprocess', args = args, playback_only = false, capture_stdout = true, capture_stderr = true }, function(_, r)
    saving = nil
    local j = r and utils.parse_json(r.stdout or '')
    if type(j) == 'table' and j.ok then
      local _, name = utils.split_path(j.path)
      say(string.format('%s\n저장했습니다  ·  %.1f초 걸림', name, j.seconds or 0), 5)
    else say(type(j) == 'table' and j.error or '구간을 저장하지 못했습니다', 5) end
  end)
end

mp.add_key_binding(nil, 'open', function() open(0) end)
mp.add_key_binding(nil, 'join', function() open(1) end)
mp.add_key_binding(nil, 'split', function() open(2) end)
mp.add_key_binding(nil, 'quick', quick)
