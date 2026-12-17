-- 홍랑이 플레이어 1.4: 소리 고르기 (EQ 프리셋 · 대사 또렷하게 · 밤에 보기)
--  · 엔진 안의 ffmpeg 소리 필터(equalizer, highpass, dynaudnorm, loudnorm, alimiter)만 쓴다. 따로 받는 것 없음.
--  · 세 가지는 서로 따로 켜고 끈다 (EQ 는 하나만 고름). 켜 둔 상태는 플레이어를 끌 때까지 다음 파일에도 이어진다.
--  · 필터에는 이름표(hr_eq, hr_voice, hr_night)를 붙여서, 사용자가 따로 넣은 소리 필터는 건드리지 않는다.
local mp = require 'mp'
local utils = require 'mp.utils'

local MENU_TYPE = 'hongrangi_sound'
local DUMP = mp.get_opt('hs-dump')                                    -- 시험용: 마지막 메뉴 JSON 을 이 경로에 적는다

local EQ_PRESETS = {
  { id = 'bass',   title = '저음 강조',   hint = '쿵쿵 울리는 느낌',
    graph = 'equalizer=f=70:t=q:w=1:g=6,equalizer=f=180:t=q:w=1:g=3' },
  { id = 'voice',  title = '목소리 중심', hint = '말소리가 앞으로',
    graph = 'equalizer=f=160:t=q:w=1:g=-3,equalizer=f=2500:t=q:w=1:g=4' },
  { id = 'treble', title = '고음 선명',   hint = '맑고 또렷하게',
    graph = 'equalizer=f=6000:t=q:w=1:g=4,equalizer=f=12000:t=q:w=1:g=3' },
  { id = 'movie',  title = '영화관',      hint = '저음·고음을 함께 살림',
    graph = 'equalizer=f=60:t=q:w=1:g=5,equalizer=f=1000:t=q:w=1:g=-2,equalizer=f=8000:t=q:w=1:g=4' },
}
local VOICE_GRAPH = 'highpass=f=90,equalizer=f=250:t=q:w=1:g=-3,equalizer=f=2800:t=q:w=1.2:g=5,dynaudnorm=f=200:g=7:p=0.9:m=5,alimiter=limit=0.95'
-- EQ 로 올린 소리가 큰 영상에서 0 dBFS 를 넘어 깨지지 않게, 모든 EQ 뒤에 붙이는 한도 장치 (최고점 -1 dBTP 이하). level=0 : 자동 음량 되돌림 끔
local EQ_LIMIT = ',alimiter=limit=0.75:level=0'
local NIGHT_GRAPH = 'loudnorm=I=-23:LRA=5:TP=-4,alimiter=limit=0.6'

local state = { eq = nil, voice = false, night = false }
local menu_open = false

local function eq_by_id(id) for _, p in ipairs(EQ_PRESETS) do if p.id == id then return p end end end

local function lavfi(label, graph)
  return { name = 'lavfi', label = label, enabled = true, params = { graph = graph } }
end

-- 지금 필터 목록에서 우리 것(hr_ 로 시작하는 이름표)만 빼고, 켜진 것을 정해진 순서로 뒤에 붙인다
local function apply()
  local cur = mp.get_property_native('af') or {}
  local out = {}
  for _, f in ipairs(cur) do
    if not (type(f.label) == 'string' and f.label:find('^hr_')) then out[#out + 1] = f end
  end
  local p = eq_by_id(state.eq)
  if p then out[#out + 1] = lavfi('hr_eq', p.graph .. EQ_LIMIT) end
  if state.voice then out[#out + 1] = lavfi('hr_voice', VOICE_GRAPH) end
  if state.night then out[#out + 1] = lavfi('hr_night', NIGHT_GRAPH) end
  local ok = mp.set_property_native('af', out)
  return ok
end

local function describe()
  local parts = {}
  local p = eq_by_id(state.eq)
  if p then parts[#parts + 1] = 'EQ ' .. p.title end
  if state.voice then parts[#parts + 1] = '대사 또렷하게' end
  if state.night then parts[#parts + 1] = '밤에 보기' end
  if #parts == 0 then return '소리: 원래대로' end
  return '소리: ' .. table.concat(parts, ' + ')
end

local function build_menu()
  local items = {}
  items[#items + 1] = { title = '원래 소리로 (모두 끄기)', icon = 'volume_up', value = { op = 'off' },
    active = (not state.eq and not state.voice and not state.night) }
  items[#items + 1] = { title = '대사 또렷하게', hint = state.voice and '켜짐' or '꺼짐', icon = 'record_voice_over',
    value = { op = 'voice' }, active = state.voice }
  items[#items + 1] = { title = '밤에 보기', hint = state.night and '켜짐 · 큰 소리를 줄여 줘요' or '꺼짐 · 큰 소리를 줄여 줘요', icon = 'bedtime',
    value = { op = 'night' }, active = state.night }
  for i, p in ipairs(EQ_PRESETS) do
    items[#items + 1] = { title = 'EQ  ' .. p.title, hint = p.hint, icon = 'graphic_eq',
      value = { op = 'eq', id = p.id }, active = (state.eq == p.id), separator = (i == #EQ_PRESETS) or nil }
  end
  items[#items + 1] = { title = 'EQ 끄기', icon = 'close', value = { op = 'eq', id = '' }, active = (state.eq == nil) }
  local data = {
    type = MENU_TYPE, title = '소리 고르기', search_style = 'disabled',
    footnote = describe(), callback = { mp.get_script_name(), 'menu-event' }, items = items,
  }
  if DUMP then local f = io.open(DUMP, 'wb'); if f then f:write(utils.format_json(data)); f:close() end end
  return data
end

local function refresh()
  if menu_open then mp.commandv('script-message-to', 'uosc', 'update-menu', utils.format_json(build_menu())) end
end

local function act(v)
  if v.op == 'off' then state.eq, state.voice, state.night = nil, false, false
  elseif v.op == 'voice' then state.voice = not state.voice
  elseif v.op == 'night' then state.night = not state.night
  elseif v.op == 'eq' then
    if v.id == '' or state.eq == v.id then state.eq = nil else state.eq = v.id end
  end
  if not apply() then mp.osd_message('소리 필터를 적용하지 못했어요', 3); return end
  mp.osd_message(describe(), 2)
  refresh()
end

local function show_menu()
  menu_open = true
  mp.commandv('script-message-to', 'uosc', 'open-menu', utils.format_json(build_menu()))
end

mp.register_script_message('menu-event', function(json)
  local ev = utils.parse_json(json)
  if type(ev) ~= 'table' then return end
  if ev.type == 'close' then menu_open = false; return end
  if ev.type == 'activate' and type(ev.value) == 'table' then act(ev.value) end
end)

mp.add_key_binding(nil, 'menu', function()
  if menu_open then mp.commandv('script-message-to', 'uosc', 'close-menu', MENU_TYPE); menu_open = false else show_menu() end
end)
-- 한 키로 바로 켜고 끄기
mp.add_key_binding(nil, 'toggle-voice', function() act({ op = 'voice' }) end)
mp.add_key_binding(nil, 'toggle-night', function() act({ op = 'night' }) end)

-- 시험·고급: script-message-to hongrangi_sound snd-set <off|voice|night|eq> [프리셋]  /  snd-state <출력 경로>  /  snd-menu
mp.register_script_message('snd-set', function(op, id) act({ op = op, id = id }) end)
mp.register_script_message('snd-menu', show_menu)
mp.register_script_message('snd-state', function(out)
  local f = io.open(out, 'wb'); if not f then return end
  f:write(utils.format_json({ eq = state.eq or '', voice = state.voice, night = state.night, desc = describe() })); f:close()
end)
