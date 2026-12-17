-- 홍랑이 플레이어 1.3.0: 단축키 설정 화면 (F4)
--   항목을 고르고 새 키를 누르면 바뀝니다. 이미 쓰는 키면 경고하고, 「기본값으로」로 모두 되돌릴 수 있어요.
-- 저장하는 파일 (실행기가 엔진을 시작할 때 이 파일을 우선 사용합니다)
--   설치판   %APPDATA%\HongrangiPlayer\input.conf       (프로그램 폴더의 기본 input.conf 는 그대로)
--   휴대용   portable_config\input.user.conf
--   · 기본 단축키 파일을 통째로 복사해 필요한 줄의 키만 바꾼 파일입니다. 직접 열어 고쳐도 돼요.
--   · 쓰기 전에 지금 파일을 같은 폴더의 .bak(설치판 input.conf.bak, 휴대용 input.user.conf.bak) 으로 남깁니다. 손으로 만든 파일을 이 화면이 처음 건드릴 때는
--     input.conf.pre-1.3.0 으로 한 번 더 따로 보관합니다.
--   · 바꾼 키는 바로 적용되고(이번 실행 동안), 파일에도 저장되어 다음 실행부터 그대로 쓰입니다.
local mp = require 'mp'
local utils = require 'mp.utils'
local msg = require 'mp.msg'

local MENU_TYPE, CONFIRM_TYPE = 'hongrangi_keys', 'hongrangi_keys_confirm'
local DUMP = mp.get_opt('hk-dump')            -- 시험용: 마지막으로 만든 메뉴 JSON 을 이 경로에 적는다
local MARK = 'hongrangi-keys'

local function expand(p) return mp.command_native({ 'expand-path', p }) end
local appdir = os.getenv('HONGRANGI_APPDIR')
local installed = appdir and appdir ~= '' and utils.file_info(appdir .. '\\installed.ini') ~= nil
local DEFAULT_PATH = installed and (appdir .. '\\portable_config\\input.conf') or expand('~~/input.conf')
local USER_PATH = installed and expand('~~/input.conf') or expand('~~/input.user.conf')
local BAK = USER_PATH .. '.bak'
local PRE = USER_PATH .. '.pre-1.3.0'
local USER_NAME = installed and 'input.conf' or 'input.user.conf'      -- 화면 안내에 쓰는 실제 파일 이름
local BAK_NAME, PRE_NAME = USER_NAME .. '.bak', USER_NAME .. '.pre-1.3.0'

-- UTF-8 글자 중간에서 자르지 않고 최대 max 바이트까지만 남긴다
local function utf8_cut(s, max)
  if #s <= max then return s end
  local n = max
  while n > 0 do
    local b = s:byte(n + 1)
    if b and b >= 128 and b < 192 then n = n - 1 else break end
  end
  return s:sub(1, n)
end

-- 화면 안내(OSD)에 사용자 글자를 그대로 쓰면 {\...} 가 서식으로 읽힐 수 있어 바꿔 쓴다
local function osd_safe(s) return ((tostring(s):gsub('%$', '$$'))) end   -- show-text 는 $ 로 속성을 펼치므로 $$ 로
local function say(text, secs) mp.osd_message(text, secs or 2.5) end
local function read_all(path) local f = io.open(path, 'rb'); if not f then return nil end local s = f:read('*a'); f:close(); return s end
local function write_all(path, s) local f = io.open(path, 'wb'); if not f then return false end f:write(s); f:close(); return true end

------------------------------------------------------------------ 키 이름
local MODS = { ctrl = 'Ctrl', alt = 'Alt', shift = 'Shift', meta = 'Meta' }
-- 같은 키를 다르게 적은 것(Shift+Ctrl+a / ctrl+shift+a)을 같게 보기 위한 비교용 이름
local function norm(key)
  if not key then return nil end
  local mods, base = {}, key
  while true do
    local m, rest = base:match('^(%a+)%+(.+)$')
    if m and MODS[m:lower()] then mods[m:lower()] = true; base = rest else break end
  end
  if base == '#' then base = 'SHARP' end
  if #base > 1 then base = base:upper() end
  local out = {}
  for _, m in ipairs({ 'ctrl', 'alt', 'shift', 'meta' }) do if mods[m] then out[#out + 1] = MODS[m] end end
  out[#out + 1] = base
  return table.concat(out, '+')
end

------------------------------------------------------------------ 파일 읽기·쓰기
local function split_lines(text)
  local lines = {}
  for line in (text .. '\n'):gmatch('(.-)\r?\n') do lines[#lines + 1] = line end
  if lines[#lines] == '' then lines[#lines] = nil end
  return lines
end

-- 한 줄 해석. 바인딩이 아니면 nil.  '#~ ' 로 시작하는 줄은 「키를 비운 항목」 (이 화면이 만든 표시)
local function parse_line(line, no)
  local l, marker = line, false
  if l:sub(1, 3) == '#~ ' then marker = true; l = l:sub(4) end
  if not marker and l:match('^%s*#') then return nil end
  if l:match('^%s*$') then return nil end
  -- #! 는 줄의 맨 끝 주석으로만 인정한다(마지막 것). 명령의 따옴표 안에 든 #! 는 메뉴 표시가 아니다
  local body, menu = l:match('^(.*)%s+#!%s*(.*)$')
  if body then
    local _, quotes = body:gsub('"', '')
    if quotes % 2 == 1 or menu:find('#!', 1, true) then body, menu = nil, nil end
  end
  if not body then body = l end
  body = body:gsub('%s+$', '')
  local key, cmd = body:match('^%s*(%S+)%s+(.+)$')
  if not key or cmd == 'ignore' then return nil end
  if menu == '---' then return nil end
  local e = { line = no, cmd = cmd, menu = menu, marker = marker }
  if marker or key == '_' or key == '#' then e.key = nil else e.key = key end
  e.mouse = key:find('^MBTN') ~= nil or key:find('^WHEEL') ~= nil
  return e
end

-- A user file from an older release replaces the entire default input file.
-- Merge new controls in memory. Only an explicit F4 edit writes the merged file.
local function extend(doc)
  local default=read_all(DEFAULT_PATH)
  if not default then return end
  local have,used,legacy={},{},nil
  for _,e in ipairs(doc.entries) do
    have[e.cmd]=true
    if e.key then
      local key=norm(e.key)
      if key=='g' and not used[key] and e.cmd=='script-binding uosc/flash-timeline' then legacy=e
      elseif key=='g' then legacy=false end
      used[key]=true
    end
  end
  for _,line in ipairs(doc.lines) do
    local k=line:match('^%s*(%S+)%s+ignore%s*$') or line:match('^%s*(%S+)%s+ignore%s+#')
    if k then used[norm(k)]=true;if k=='g' then legacy=false end end
  end
  local jump='script-binding hongrangi_tools/jump'
  if legacy and not have[jump] then
    -- The former timeline has been retired. Do not replace custom G actions.
    legacy.cmd=jump;legacy.menu='이동 > 시간 입력';legacy.inherited=true
    doc.lines[legacy.line]='g               '..jump..'             #! '..legacy.menu
    have[jump]=true
  end
  for _,raw in ipairs(split_lines(default)) do
    local e=parse_line(raw,#doc.lines+1)
    if e and e.key and e.cmd:find('^script%-binding hongrangi_[%w_]+/') and not have[e.cmd] then
      local k=norm(e.key)
      if used[k] then
        -- Leave a conflicting action unbound so F4 can still edit it.
        raw=raw:gsub('^%s*%S+','_',1)
        if not e.menu then raw='#~ '..raw end
        e=parse_line(raw,#doc.lines+1)
      end
      e.inherited=true
      doc.lines[#doc.lines+1]=raw
      doc.entries[#doc.entries+1]=e
      have[e.cmd]=true
      if e.key then used[k]=true end
    end
  end
end

local function load_active()
  local text, from_user = read_all(USER_PATH), true
  if not text then text, from_user = read_all(DEFAULT_PATH), false end
  if not text then return nil end
  local doc = { lines = split_lines(text), entries = {}, from_user = from_user }
  for i, line in ipairs(doc.lines) do
    local e = parse_line(line, i)
    if e then doc.entries[#doc.entries + 1] = e end
  end
  if from_user then extend(doc) end
  return doc
end

local function load_default_entries()
  local text = read_all(DEFAULT_PATH); if not text then return nil end
  local list = {}
  for i, line in ipairs(split_lines(text)) do
    local e = parse_line(line, i); if e then list[#list + 1] = e end
  end
  return list
end

local function find_entry(doc, line)
  for _, e in ipairs(doc.entries) do if e.line == line then return e end end
end

-- 키를 바꾼 줄을 만든다. 키가 없으면(newkey=nil) 메뉴 줄은 '_', 메뉴 없는 줄은 '#~ ' 로 주석 처리
local function rewrite(doc, e, newkey)
  local raw = doc.lines[e.line]
  local l = e.marker and raw:sub(4) or raw
  local function swap(token)
    return (l:gsub('^(%s*)(%S+)(%s*)', function(ws, old, gap)
      local width = #old + #gap
      local pad = math.max(1, width - #token)
      return ws .. token .. string.rep(' ', pad)
    end, 1))
  end
  if newkey then
    doc.lines[e.line] = swap(newkey); e.marker = false; e.key = newkey
  elseif e.menu then
    doc.lines[e.line] = swap('_'); e.marker = false; e.key = nil
  else
    doc.lines[e.line] = '#~ ' .. swap('_'); e.marker = true; e.key = nil
  end
end

-- 백업을 남기고 새 내용으로 바꾼다. 실패하면 원래 파일을 그대로 둔다.
-- 손으로 만든 파일(이 화면의 표시가 없는 파일)은 처음 한 번 .pre-1.3.0 으로 따로 보관한다 (저장할 때도, 기본값으로 되돌릴 때도)
local function keep_original(old)
  if not old or old:find(MARK, 1, true) then return true end
  local path, n = PRE, 1
  while true do                                    -- 이미 같은 내용이 있으면 그대로 두고, 다른 내용이면 번호를 붙여 따로 남긴다
    local have = read_all(path)
    if not have then return write_all(path, old) end
    if have == old then return true end
    n = n + 1; path = PRE .. '.' .. n
  end
end

-- 반환: 성공 여부, 머리말로 밀린 줄 수
local function save_user(doc)
  local shift = 0
  local text = table.concat(doc.lines, '\n') .. '\n'
  if not text:find(MARK, 1, true) then
    text = '# 틀음 · 내 단축키 (' .. MARK .. ': 단축키 설정 화면 F4 가 만든 파일)\n'
      .. '# 직접 고쳐도 돼요. 기본값으로 돌아가려면 F4 > 모두 기본값으로 (이 파일은 ' .. BAK_NAME .. ' 으로 남습니다)\n' .. text
    shift = 2
  end
  local old = read_all(USER_PATH)
  if old then
    if not keep_original(old) then msg.error('원본을 따로 보관하지 못해 저장을 멈춥니다'); return false end
    if not write_all(BAK, old) then msg.error('백업을 만들지 못해 저장을 멈춥니다'); return false end
  end
  local tmp = USER_PATH .. '.' .. tostring(mp.get_property('pid') or '0') .. '.tmp'
  if not write_all(tmp, text) or read_all(tmp) ~= text then msg.error('임시 파일 쓰기 실패'); return false end
  os.remove(USER_PATH)
  if not os.rename(tmp, USER_PATH) then
    if old then write_all(USER_PATH, old) end
    msg.error('저장 실패(이름 바꾸기)'); return false
  end
  return true, shift
end

------------------------------------------------------------------ 화면(메뉴)
local last_line = nil

local function default_key_of(doc, e)
  local defs = load_default_entries(); if not defs then return nil, false end
  -- 같은 명령이 여러 줄이면 파일 안에서의 순서대로 짝을 맞춘다
  local nth = 0
  for _, x in ipairs(doc.entries) do if x.cmd == e.cmd then nth = nth + 1; if x == e then break end end end
  local seen = 0
  for _, d in ipairs(defs) do if d.cmd == e.cmd then seen = seen + 1; if seen == nth then return d.key, true end end end
  return nil, false
end

local function build_menu()
  local doc = load_active()
  if not doc then return nil end
  local titles = {}
  for _, e in ipairs(doc.entries) do if e.menu and not titles[e.cmd] then titles[e.cmd] = e.menu end end
  local items, selected = {}, 1
  for _, e in ipairs(doc.entries) do
    if not e.mouse then
      local title = e.menu
      if not title then
        title = titles[e.cmd] and (titles[e.cmd] .. '  (보조 키)') or e.cmd
        if #title > 70 then title = utf8_cut(title, 70) .. '…' end
      end
      items[#items + 1] = { title = title, hint = e.key or '(키 없음)', muted = e.key == nil, value = { line = e.line } }
      if e.line == last_line then selected = #items end
    end
  end
  local data = {
    type = MENU_TYPE,
    title = '단축키 설정',
    footnote = (doc.from_user and '내 단축키 파일 사용 중' or '기본 단축키') .. ' · Enter 로 고른 뒤 새 키를 누르세요',
    callback = { mp.get_script_name(), 'menu-event' },
    search_style = 'disabled',      -- 메뉴 창은 한글 입력기가 안 돼서 글자 검색 줄을 끈다 (항목은 위·아래 키로 고름)
    item_actions = {
      { name = 'reset', icon = 'refresh', label = '이 항목만 기본값으로' },
      { name = 'clear', icon = 'close', label = '키 지우기' },
    },
    items = items,
    selected_index = selected,
  }
  -- 맨 위: 전체 기본값
  table.insert(data.items, 1, { title = '모두 기본값으로', hint = doc.from_user and '내 설정은 .bak 으로 남아요' or '지금 기본값이에요', icon = 'undo', value = { op = 'reset_all' } })
  data.selected_index = data.selected_index + 1
  if DUMP then write_all(DUMP, utils.format_json(data)) end
  return data
end

local menu_open = false
local function show_menu()
  local data = build_menu()
  if not data then say('기본 단축키 파일을 읽지 못했어요'); return end
  menu_open = true
  mp.commandv('script-message-to', 'uosc', 'open-menu', utils.format_json(data))
end
local function close_menus()
  mp.commandv('script-message-to', 'uosc', 'close-menu', MENU_TYPE)
  mp.commandv('script-message-to', 'uosc', 'close-menu', CONFIRM_TYPE)
  menu_open = false
end

------------------------------------------------------------------ 바로 적용 (이번 실행 동안)
local function live(key, cmd)
  if key and cmd then mp.commandv('keybind', key, cmd) end
end

------------------------------------------------------------------ 바꾸기
local pending = nil     -- 충돌 확인을 기다리는 변경

local function apply_set(line, newkey, conflict_lines)
  local doc = load_active(); if not doc then say('단축키 파일을 읽지 못했어요'); return false end
  local e = find_entry(doc, line); if not e then say('그 항목을 찾지 못했어요'); return false end
  local oldkey = e.key
  local freed = {}                                    -- 키를 빼앗긴 항목들
  for _, cl in ipairs(conflict_lines or {}) do
    local c = find_entry(doc, cl)
    if c then freed[#freed + 1] = { cmd = c.cmd, key = c.key }; rewrite(doc, c, nil) end
  end
  rewrite(doc, e, newkey)
  local saved, shift = save_user(doc)
  if not saved then say('저장하지 못했어요. 기존 파일은 그대로예요'); return false end
  -- 바로 적용: 비워진 키는 막아 두고, 새 키를 건다
  if oldkey and norm(oldkey) ~= norm(newkey) then
    local used = false
    for _, x in ipairs(doc.entries) do if x.key and norm(x.key) == norm(oldkey) then used = true end end
    if not used and not (oldkey:find('^MBTN') or oldkey:find('^WHEEL')) then mp.commandv('keybind', oldkey, 'ignore') end
  end
  if newkey then live(newkey, e.cmd) end
  last_line = line + (shift or 0)
  say('단축키 저장:  ' .. osd_safe(e.menu or e.cmd) .. '  =  ' .. (newkey or '(키 없음)'), 3)
  return true
end

-- 새 키가 이미 다른 항목에 쓰이는지 확인한 뒤 적용(충돌이면 경고 메뉴)
local function request_set(line, newkey)
  local doc = load_active(); if not doc then say('단축키 파일을 읽지 못했어요'); return end
  local e = find_entry(doc, line); if not e then return end
  if newkey == '#' then newkey = 'SHARP' end            -- 줄 맨 앞 # 은 주석이 되므로 엔진 이름으로
  if newkey == '_' then say('「_」 는 「키 없음」 표시라 쓸 수 없어요'); show_menu(); return end
  if newkey and e.key and norm(e.key) == norm(newkey) then say('이미 그 키예요'); show_menu(); return end
  local conflicts, names = {}, {}
  if newkey then
    for _, x in ipairs(doc.entries) do
      if x ~= e and x.key and norm(x.key) == norm(newkey) then conflicts[#conflicts + 1] = x.line; names[#names + 1] = x.menu or x.cmd end
    end
  end
  if #conflicts == 0 then apply_set(line, newkey, nil); show_menu(); return end
  pending = { line = line, key = newkey, conflicts = conflicts }
  local data = {
    type = CONFIRM_TYPE,
    title = '「' .. newkey .. '」 은(는) 이미 쓰고 있어요',
    footnote = '지금 ' .. table.concat(names, ', '),
    callback = { mp.get_script_name(), 'confirm-event' },
    items = {
      { title = '그래도 바꾸기', hint = '「' .. table.concat(names, ', ') .. '」 의 키는 비워져요', value = { op = 'yes' } },
      { title = '취소', hint = '바꾸지 않아요', value = { op = 'no' } },
    },
    selected_index = 2,
  }
  if DUMP then write_all(DUMP .. '.confirm', utils.format_json(data)) end
  mp.commandv('script-message-to', 'uosc', 'open-menu', utils.format_json(data))
end

local function confirm(yes)
  local p = pending; pending = nil
  mp.commandv('script-message-to', 'uosc', 'close-menu', CONFIRM_TYPE)
  if p and yes then apply_set(p.line, p.key, p.conflicts) end
  show_menu()
end

local function reset_all()
  local existing = read_all(USER_PATH)
  if not existing then say('이미 기본 단축키예요'); show_menu(); return end
  local user_doc = load_active()
  if not keep_original(existing) or not write_all(BAK, existing) then say('백업을 만들지 못해 되돌리지 않았어요'); return end
  local defs = load_default_entries()
  if not defs then say('기본 단축키 파일을 읽지 못해 되돌리지 않았어요'); return end   -- 파일을 지우기 전에 확인
  os.remove(USER_PATH)
  local defkeys = {}
  for _, d in ipairs(defs) do if d.key then defkeys[norm(d.key)] = true end end
  for _, e in ipairs(user_doc and user_doc.entries or {}) do      -- 내가 바꾼 키는 막고, 기본 키를 다시 건다
    if e.key and not e.mouse and not defkeys[norm(e.key)] then mp.commandv('keybind', e.key, 'ignore') end
  end
  for _, d in ipairs(defs) do if d.key and not d.mouse then live(d.key, d.cmd) end end
  last_line = nil
  say('기본 단축키로 되돌렸어요. 내 설정은 ' .. BAK_NAME .. ' 으로 남았어요', 3.5)
  show_menu()
end

local function reset_one(line)
  local doc = load_active(); if not doc then return end
  local e = find_entry(doc, line); if not e then return end
  local dk, found = default_key_of(doc, e)
  if not found then say('이 항목의 기본값을 찾지 못했어요'); return end
  if (dk and norm(dk)) == (e.key and norm(e.key)) then say('이미 기본값이에요'); show_menu(); return end
  request_set(line, dk)
end

------------------------------------------------------------------ 새 키 받기
local capture_names, capture_timer = {}, nil

local function stop_capture()
  for _, n in ipairs(capture_names) do mp.remove_key_binding(n) end
  capture_names = {}
  if capture_timer then capture_timer:kill(); capture_timer = nil end
end

local function key_candidates()
  local list = {}
  local function add(k) list[#list + 1] = k end
  local plain_mods = { '', 'Ctrl+', 'Alt+' }
  local chars = {}
  for c = string.byte('a'), string.byte('z') do chars[#chars + 1] = string.char(c); chars[#chars + 1] = string.char(c):upper() end
  for c = string.byte('0'), string.byte('9') do chars[#chars + 1] = string.char(c) end
  for ch in ('`~!@#$%^&*()-_=+[]{}\\|;:\'",<.>/?'):gmatch('.') do chars[#chars + 1] = ch end
  -- '#' 은 파일에서 주석 표시라, 엔진의 키 이름 SHARP 로 받고 적는다
  for _, m in ipairs(plain_mods) do for _, ch in ipairs(chars) do add(m .. (ch == '#' and 'SHARP' or ch)) end end
  local named = { 'SPACE', 'ENTER', 'TAB', 'BS', 'DEL', 'INS', 'HOME', 'END', 'PGUP', 'PGDWN', 'UP', 'DOWN', 'LEFT', 'RIGHT',
    'KP_ENTER', 'KP_DEC', 'KP_ADD', 'KP_SUBTRACT', 'KP_MULTIPLY', 'KP_DIVIDE' }
  for i = 0, 9 do named[#named + 1] = 'KP' .. i end
  for i = 1, 12 do named[#named + 1] = 'F' .. i end
  local all_mods = { '', 'Ctrl+', 'Alt+', 'Shift+', 'Ctrl+Alt+', 'Ctrl+Shift+', 'Alt+Shift+', 'Ctrl+Alt+Shift+' }
  for _, m in ipairs(all_mods) do for _, k in ipairs(named) do add(m .. k) end end
  add('ESC')
  return list
end

local function start_capture(line)
  local doc = load_active(); if not doc then return end
  local e = find_entry(doc, line); if not e then return end
  last_line = line
  close_menus()
  stop_capture()
  local label = e.menu or e.cmd
  say('「' .. osd_safe(label) .. '」 에 쓸 새 키를 누르세요   (Esc: 취소)', 20)
  local done = false
  for _, k in ipairs(key_candidates()) do
    local name = 'hk-capture-' .. k
    capture_names[#capture_names + 1] = name
    mp.add_forced_key_binding(k, name, function()
      if done then return end
      done = true
      stop_capture()
      mp.osd_message('', 0.01)
      if k == 'ESC' then say('취소했어요', 1.2); show_menu(); return end
      if k == '_' then say('「_」 는 단축키 파일에서 「키 없음」 표시라 쓸 수 없어요. 다른 키를 골라 주세요', 4); show_menu(); return end
      request_set(line, k)
    end)
  end
  capture_timer = mp.add_timeout(20, function() if not done then done = true; stop_capture(); say('시간이 지나 취소했어요', 1.5); show_menu() end end)
end

------------------------------------------------------------------ 연결
mp.register_script_message('menu-event', function(json)
  local ev = utils.parse_json(json)
  if type(ev) ~= 'table' then return end
  if ev.type == 'close' then menu_open = false; return end
  if ev.type ~= 'activate' then return end
  local v = ev.value or {}
  if v.op == 'reset_all' then close_menus(); reset_all(); return end
  if not v.line then return end
  last_line = v.line
  if ev.action == 'reset' then close_menus(); reset_one(v.line)
  elseif ev.action == 'clear' then close_menus(); request_set(v.line, nil)
  else start_capture(v.line) end
end)
mp.register_script_message('confirm-event', function(json)
  local ev = utils.parse_json(json)
  if type(ev) ~= 'table' or ev.type ~= 'activate' then return end
  confirm(ev.value and ev.value.op == 'yes')
end)

mp.add_key_binding(nil, 'settings', function()
  if menu_open then close_menus() else show_menu() end
end)

-- 시험·고급: 명령으로 직접
local function by_cmd(cmd)
  local doc = load_active(); if not doc then return nil end
  for _, e in ipairs(doc.entries) do if e.cmd == cmd and not e.mouse then return e end end
end
mp.register_script_message('keys-menu', show_menu)
mp.register_script_message('keys-capture', function(cmd) local e = by_cmd(cmd); if e then start_capture(e.line) else msg.error('항목 없음: ' .. tostring(cmd)) end end)
mp.register_script_message('keys-set', function(cmd, key) local e = by_cmd(cmd); if e then request_set(e.line, key ~= '' and key or nil) end end)
mp.register_script_message('keys-confirm', function(answer) confirm(answer == 'yes') end)
mp.register_script_message('keys-reset-all', reset_all)
mp.register_script_message('keys-reset-one', function(cmd) local e = by_cmd(cmd); if e then reset_one(e.line) end end)

-- New bindings are applied after the active input file has loaded.
mp.add_timeout(.2,function()
  local doc=load_active()
  if not doc or not doc.from_user then return end
  for _,e in ipairs(doc.entries) do
    if e.inherited and e.key then live(e.key,e.cmd) end
  end
end)
