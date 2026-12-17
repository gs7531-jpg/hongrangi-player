-- 홍랑이 플레이어 1.3.0: 장면 북마크 (시간 · 이름 · 메모, 파일별 저장)
--   F6           북마크 목록 (이동 · 이름 바꾸기 · 메모 · 삭제)
--   Ctrl+b       지금 위치에 북마크 추가
-- 저장: 내 설정 폴더(~~/)의 bookmarks.json  (설치판 %APPDATA%\HongrangiPlayer, 휴대용 portable_config)
--   · 파일 찾는 열쇠: 파일 크기 + 앞·가운데·뒤 64KB 의 내용 해시.  이름을 바꾸거나 다른 폴더·드라이브로 옮겨도
--     내용이 같으면 같은 북마크를 찾는다. 같은 영상을 복사해 둔 파일끼리는 북마크를 나눠 쓴다.
--   · 열쇠를 못 만드는 경우(주소(URL)·읽을 수 없는 파일)에는 전체 경로 문자열로 찾는다 (이 경우 이동·이름 변경에는 따라가지 못함).
--   · 영상을 다시 인코딩하거나 편집해 내용이 바뀌면 다른 파일로 본다.
local mp = require 'mp'
local utils = require 'mp.utils'
local msg = require 'mp.msg'

local STORE = mp.command_native({ 'expand-path', '~~/bookmarks.json' })
local BAK = STORE .. '.bak'
local BROKEN = STORE .. '.broken'
local MENU_TYPE = 'hongrangi_bookmarks'
local CHUNK = 65536
local DUMP = mp.get_opt('hb-dump')            -- 시험용: 마지막으로 만든 메뉴 JSON 을 이 경로에 적는다
math.randomseed(os.time() + math.floor(mp.get_time() * 1000))

local cur = { path = nil, key = nil, kind = nil, size = nil }

------------------------------------------------------------------ helpers
local function osd_safe(s) return ((tostring(s):gsub('%$', '$$'))) end   -- show-text 는 $ 로 속성을 펼치므로 $$ 로
local function say(text, secs) mp.osd_message(text, secs or 2.2) end

local function fmt_time(t)
  t = math.max(0, math.floor((t or 0) + 0.5))
  local h, m, s = math.floor(t / 3600), math.floor((t % 3600) / 60), t % 60
  if h > 0 then return string.format('%d:%02d:%02d', h, m, s) end
  return string.format('%d:%02d', m, s)
end

local function basename(p)
  if not p then return '' end
  local _, f = utils.split_path((p:gsub('\\', '/')))
  return f ~= '' and f or p
end

-- UTF-8 글자 중간에서 자르지 않고 최대 max 바이트까지만 남긴다
local function utf8_cut(s, max)
  if #s <= max then return s end
  local n = max
  while n > 0 do
    local b = s:byte(n + 1)
    if b and b >= 128 and b < 192 then n = n - 1 else break end   -- 다음 바이트가 글자의 뒷부분이면 그 글자 전체를 뺀다
  end
  return s:sub(1, n)
end

local function is_url(p) return p and p:find('^%a[%w+.-]*://') ~= nil end

local function read_all(path)
  local f = io.open(path, 'rb'); if not f then return nil end
  local s = f:read('*a'); f:close(); return s
end

------------------------------------------------------------------ 파일 열쇠 (크기 + 부분 해시)
local function new_hasher()
  local h1, h2 = 5381, 52711
  return {
    feed = function(str)
      for i = 1, #str, 4096 do
        local bytes = { str:byte(i, math.min(i + 4095, #str)) }
        for j = 1, #bytes do
          local b = bytes[j]
          h1 = (h1 * 33 + b) % 4294967291
          h2 = (h2 * 131 + b + 7) % 4294967279
        end
      end
    end,
    hex = function() return string.format('%08x%08x', h1, h2) end,
  }
end

-- 반환: 열쇠, 종류('c' 내용 / 'p' 경로), 파일 크기(없으면 nil)
local function make_key(path)
  if not path or path == '' then return nil end
  if not is_url(path) then
    local f = io.open(path, 'rb')
    if f then
      local size = f:seek('end')
      if size and size > 0 then
        local h = new_hasher()
        if size <= CHUNK * 3 then
          f:seek('set', 0); h.feed(f:read(size) or '')
        else
          for _, pos in ipairs({ 0, math.floor(size / 2 - CHUNK / 2), size - CHUNK }) do
            f:seek('set', pos); h.feed(f:read(CHUNK) or '')
          end
        end
        f:close()
        return string.format('c:%.0f-%s', size, h.hex()), 'c', size
      end
      f:close()
    end
  end
  local h = new_hasher(); h.feed(path)
  return 'p:' .. h.hex(), 'p', nil
end

------------------------------------------------------------------ 저장소 (bookmarks.json, 쓰기 전 .bak)
-- 손으로 고친 파일에서 형식이 틀린 항목(시간이 없거나 숫자가 아님 등)은 걸러 내고 나머지를 쓴다
local function sanitize(t)
  local files = {}
  for key, e in pairs(t.files) do
    if type(key) == 'string' and type(e) == 'table' then
      local marks = {}
      if type(e.marks) == 'table' then
        for _, m in ipairs(e.marks) do
          local tt = type(m) == 'table' and tonumber(m.t) or nil
          if tt and tt >= 0 and tt < 1e9 then
            marks[#marks + 1] = {
              id = type(m.id) == 'string' and m.id ~= '' and m.id or string.format('%x%04x', os.time(), math.random(0, 65535)),
              t = tt,
              name = type(m.name) == 'string' and (m.name:gsub('[%c]', ' ')) or ('장면 ' .. fmt_time(tt)),
              memo = type(m.memo) == 'string' and (m.memo:gsub('[%c]', ' ')) or '',
              created = tonumber(m.created) or 0,
            }
          end
        end
      end
      e.marks = marks
      files[key] = e
    end
  end
  t.files = files
  return t
end

local function parse_store(text)
  if not text or text == '' then return nil end
  local ok, t = pcall(utils.parse_json, text)
  if ok and type(t) == 'table' and type(t.files) == 'table' then return sanitize(t) end
  return nil
end

local PID = tostring(mp.get_property('pid') or '0')
local TMP = STORE .. '.' .. PID .. '.tmp'           -- 창이 여러 개여도 임시 파일 이름이 겹치지 않게 프로세스 번호를 넣는다
local function TMP_CANDIDATES() return { TMP, STORE .. '.tmp' } end

local function load_store()
  local main = read_all(STORE)
  local t = parse_store(main)
  if t then return t end
  if main and main ~= '' then
    -- 파일이 깨져 있으면 지우지 않고 .broken 으로 남긴 뒤 백업(.bak)에서 읽는다. 앞선 손상본은 덮지 않고 번호를 붙여 따로 둔다
    local path, n = BROKEN, 1
    while true do
      local have = read_all(path)
      if not have then local f = io.open(path, 'wb'); if f then f:write(main); f:close() end break end
      if have == main then break end
      n = n + 1; path = BROKEN .. '.' .. n
      if n > 20 then break end
    end
    msg.warn('bookmarks.json 을 읽지 못해 .broken 으로 보관했습니다')
  end
  if not main then          -- 저장 도중(지운 뒤 이름 바꾸기 전)에 끊겼다면 마지막으로 쓴 임시 파일이 가장 새 것이다
    for _, cand in ipairs(TMP_CANDIDATES()) do
      t = parse_store(read_all(cand)); if t then return t end
    end
  end
  t = parse_store(read_all(BAK))
  if t then return t end
  return { version = 1, files = {} }
end

local function save_store(t)
  -- 북마크가 없는 파일 항목은 정리
  for k, e in pairs(t.files) do if type(e.marks) ~= 'table' or #e.marks == 0 then t.files[k] = nil end end
  t.version = 1
  local text = utils.format_json(t)
  local tmp = TMP
  local f, err = io.open(tmp, 'wb')
  if not f then msg.error('북마크 저장 실패: ' .. tostring(err)); return false end
  f:write(text); f:close()
  if read_all(tmp) ~= text then msg.error('북마크 저장 확인 실패'); return false end
  local old = read_all(STORE)
  if old and parse_store(old) then          -- 읽을 수 있는 예전 파일만 백업으로 (깨진 파일이 좋은 백업을 덮지 않게)
    local b = io.open(BAK, 'wb'); if b then b:write(old); b:close() end
  end
  os.remove(STORE)
  if not os.rename(tmp, STORE) then
    -- 이름 바꾸기 실패: 백업으로 복구
    local b = read_all(BAK); if b then local r = io.open(STORE, 'wb'); if r then r:write(b); r:close() end end
    os.remove(tmp)
    msg.error('북마크 저장 실패(이름 바꾸기)'); return false
  end
  return true
end

------------------------------------------------------------------ 현재 파일
local function refresh_current()
  local path = mp.get_property('path')
  if not path then cur = {}; return false end
  if cur.path == path and cur.key then return true end
  local key, kind, size = make_key(path)
  cur = { path = path, key = key, kind = kind, size = size }
  return key ~= nil
end

-- 현재 파일의 항목. create=true 면 없을 때 만든다. 이동·이름 변경은 여기서 최신 경로로 갱신한다.
local function entry_of(store, create)
  if not cur.key then return nil end
  local e = store.files[cur.key]
  if not e and create then
    e = { marks = {} }; store.files[cur.key] = e
  end
  if e then
    e.name, e.path, e.size, e.kind = basename(cur.path), cur.path, cur.size, cur.kind
    e.seen = os.time()
  end
  return e
end

local function sorted_marks(e)
  local list = {}
  for _, m in ipairs(e and e.marks or {}) do list[#list + 1] = m end
  table.sort(list, function(a, b) if a.t == b.t then return (a.created or 0) < (b.created or 0) end return a.t < b.t end)
  return list
end

-- The transport needs a time and a short label only. Do not send paths or notes.
local function publish_marks(e)
  local marks={}
  for _,m in ipairs(sorted_marks(e)) do
    if type(m.t)=='number' and m.t>=0 then
      local label=tostring(m.name or ''):gsub('[%c{}\\]',' ')
      if #label>40 then label=utf8_cut(label,37)..'…' end
      marks[#marks+1]={time=m.t,name=label}
      if #marks>=512 then break end
    end
  end
  mp.set_property_native('user-data/teureum/bookmarks',marks)
end

local function find_mark(e, id)
  for i, m in ipairs(e and e.marks or {}) do if m.id == id then return m, i end end
end

------------------------------------------------------------------ 메뉴
local open_menu
local function menu_data()
  local store = load_store()
  local e = cur.key and store.files[cur.key]
  local items = {
    { title = '지금 위치에 북마크 추가', hint = 'Ctrl+B', icon = 'add', value = { op = 'add' }, keep_open = true },
  }
  local list = sorted_marks(e)
  local now = mp.get_property_number('time-pos', 0)
  local selected = 1
  for i, m in ipairs(list) do
    local title = m.name or ''
    if m.memo and m.memo ~= '' then
      local memo = m.memo:gsub('[\r\n]+', ' ')
      if #memo > 60 then memo = utf8_cut(memo, 60) .. '…' end
      title = title .. '  ·  ' .. memo
    end
    items[#items + 1] = { title = title, hint = fmt_time(m.t), value = { op = 'jump', id = m.id } }
    if m.t <= now + 0.5 then selected = i + 1 end
  end
  if #list == 0 then
    items[#items + 1] = { title = '아직 북마크가 없어요', selectable = false, italic = true, muted = true, align = 'center' }
  end
  local data = {
    type = MENU_TYPE,
    search_style = 'disabled',      -- 메뉴 창은 한글 입력기가 안 돼서 글자 검색 줄을 끈다
    title = '장면 북마크 · ' .. basename(cur.path),
    footnote = 'Enter 이동 · 오른쪽 아이콘: 이름 바꾸기 / 메모 / 삭제',
    callback = { mp.get_script_name(), 'menu-event' },
    item_actions = {
      { name = 'rename', icon = 'edit', label = '이름 바꾸기' },
      { name = 'memo', icon = 'notes', label = '메모' },
      { name = 'delete', icon = 'delete', label = '삭제' },
    },
    items = items,
    selected_index = selected,
  }
  if DUMP then local f = io.open(DUMP, 'wb'); if f then f:write(utils.format_json(data)); f:close() end end
  return data
end

local function show_menu()
  if not refresh_current() then say('열린 파일이 없어요'); return end
  open_menu = true
  mp.commandv('script-message-to', 'uosc', 'open-menu', utils.format_json(menu_data()))
end

local function update_menu()
  if open_menu then mp.commandv('script-message-to', 'uosc', 'update-menu', utils.format_json(menu_data())) end
end

------------------------------------------------------------------ 동작 (script-message 로도 부를 수 있음: 시험·고급 사용)
local function add_mark(t, name, memo)
  if not refresh_current() then say('열린 파일이 없어요'); return nil end
  t = tonumber(t) or mp.get_property_number('time-pos')
  if not t then say('재생 위치를 알 수 없어요'); return nil end
  t = math.max(0, math.floor(t * 100 + 0.5) / 100)
  local store = load_store()
  local e = entry_of(store, true)
  for _, m in ipairs(e.marks) do
    if math.abs(m.t - t) < 0.5 then say('이 위치에는 이미 북마크가 있어요 · ' .. fmt_time(m.t)); return m end
  end
  if not name or name == '' then name = '장면 ' .. fmt_time(t) end
  local m = { id = string.format('%x%04x', os.time(), math.random(0, 65535)), t = t, name = name, memo = memo or '', created = os.time() }
  e.marks[#e.marks + 1] = m
  if not save_store(store) then say('북마크를 저장하지 못했어요'); return nil end
  publish_marks(e)
  say('북마크 추가  ' .. fmt_time(t) .. '  ·  ' .. osd_safe(name) .. '   (F6 키로 목록)')
  update_menu()
  return m
end

local function change_mark(id, fn)
  if not refresh_current() then return false end
  local store = load_store()
  local e = entry_of(store, false)
  local m, i = find_mark(e, id)
  if not m then say('그 북마크를 찾지 못했어요'); return false end
  fn(m, e, i)
  local ok = save_store(store)
  if ok then publish_marks(e) else say('북마크를 저장하지 못했어요') end
  update_menu()
  return ok
end

local function rename_mark(id, name)
  name = (name or ''):gsub('^%s+', ''):gsub('%s+$', '')
  if name == '' then say('이름이 비어 있어요'); return false end
  return change_mark(id, function(m) m.name = name end)
end
local function memo_mark(id, text)
  return change_mark(id, function(m) m.memo = (text or ''):gsub('^%s+', ''):gsub('%s+$', '') end)
end
local function delete_mark(id)
  return change_mark(id, function(m, e, i) table.remove(e.marks, i) end)
end
local function jump_mark(id)
  if not refresh_current() then return end
  local e = entry_of(load_store(), false)
  local m = find_mark(e, id)
  if not m then say('그 북마크를 찾지 못했어요'); return end
  local dur = mp.get_property_number('duration')
  local t = dur and math.min(m.t, math.max(0, dur - 0.1)) or m.t
  mp.commandv('seek', tostring(t), 'absolute+exact')
  say(fmt_time(m.t) .. '  ·  ' .. osd_safe(m.name or ''), 1.6)
end

-- 글자 입력: Windows 표준 입력 창(HongrangiPicker.exe text) — 한글 입력기(IME)가 됩니다.
-- (엔진의 입력 줄은 한글 입력기가 안 되어 쓰지 않습니다.)
local function helper_path()
  local o = mp.get_opt('hh-helper')                                   -- 시험용: 입력 창 프로그램 지정
  if o and o ~= '' then return o end
  local appdir = os.getenv('HONGRANGI_APPDIR')
  if appdir and appdir ~= '' then return utils.join_path(appdir, 'HongrangiPicker.exe') end
  return utils.join_path(mp.command_native({ 'expand-path', '~~/' }), '../HongrangiPicker.exe')
end
-- 진단 기록: 입력 창을 띄울 때마다 hongrangi-text.log 에 한 줄 (시각·도우미 경로·결과). 입력한 글자는 남기지 않습니다.
-- 줄 수 정리(최근 200줄만 남김)는 북마크 스크립트가 플레이어를 켤 때 한 번만 합니다.
local TEXT_LOG = mp.command_native({ 'expand-path', '~~/hongrangi-text.log' })
-- 두 스크립트(북마크·재생목록)가 같은 파일을 쓰므로 덧붙이기만 합니다 (읽고 고쳐 다시 쓰지 않아 다른 쪽 줄이 사라지지 않음).
local function tlog(line)
  local o = io.open(TEXT_LOG, 'ab')
  if o then o:write(os.date('%Y-%m-%d %H:%M:%S') .. '  ' .. line .. '\n'); o:close() end
end
-- 켤 때 한 번: 오래된 줄을 덜어 최근 200줄만 남깁니다. 이 정리는 이 스크립트만 하고, 이때는 입력 창이 열려 있지 않아 다른 쪽과 겹치지 않습니다.
do
  local f = io.open(TEXT_LOG, 'rb')
  if f then
    local lines = {}
    for l in (f:read('*a') or ''):gmatch('[^\r\n]+') do lines[#lines + 1] = l end
    f:close()
    if #lines > 200 then
      local keep = {}
      for i = #lines - 199, #lines do keep[#keep + 1] = lines[i] end
      local o = io.open(TEXT_LOG, 'wb')
      if o then o:write(table.concat(keep, '\n') .. '\n'); o:close() end
    end
  end
end
local asking = false
-- 확인하면 done(글자), 취소하면 done(nil). 못 띄우면 한 번 더 시도하고, 그래도 안 되면 done(nil, 까닭) 으로 알립니다.
local function ask_text(title, label, initial, done)
  if asking then return end
  local h = helper_path()
  local info = utils.file_info(h)
  local function fail(why)
    asking = false
    mp.osd_message('이름 입력 창을 열지 못했어요 (' .. why .. ')', 5)
    done(nil, why)
  end
  if not info then tlog('도우미 없음 label=' .. label .. ' helper=' .. h); fail('HongrangiPicker.exe 를 찾지 못함'); return end
  asking = true
  local function attempt(n)
    mp.command_native_async({ name = 'subprocess', playback_only = false, capture_stdout = true, capture_stderr = true,
      args = { h, mp.get_opt('hh-textmode') or 'text', title, label, initial or '' } }, function(ok, res, err)
      res = type(res) == 'table' and res or {}
      tlog(string.format('시도%d label=%s helper=%s file_info=있음(%s바이트) ok=%s status=%s error=%s killed_by_us=%s stderr_bytes=%d',
        n, label, h, tostring(info.size), tostring(ok), tostring(res.status), tostring(res.error_string or err), tostring(res.killed_by_us), #(res.stderr or '')))
      if ok and res.status == 0 then asking = false; done(((res.stdout or ''):gsub('[\r\n]+', ' ')))
      elseif ok and res.status == 1 then asking = false; done(nil)
      elseif n < 2 then attempt(n + 1)
      else fail(tostring(res.error_string or err or ('종료 코드 ' .. tostring(res.status)))) end
    end)
  end
  attempt(1)
end

-- 이름·메모 입력 (취소하면 아무것도 바꾸지 않고 목록으로 돌아간다)
local function prompt(title, default, done)
  open_menu = false
  mp.commandv('script-message-to', 'uosc', 'close-menu', MENU_TYPE)
  ask_text('틀음', title, default or '', function(text)
    if text ~= nil then done(text) end
    show_menu()
  end)
end

mp.register_script_message('menu-event', function(json)
  local ev = utils.parse_json(json)
  if type(ev) ~= 'table' then return end
  if ev.type == 'close' then open_menu = false; return end
  if ev.type ~= 'activate' then return end
  local v = ev.value or {}
  if v.op == 'add' then add_mark(); return end
  if not v.id then return end
  if ev.action == 'delete' then delete_mark(v.id)
  elseif ev.action == 'rename' or ev.action == 'memo' then
    local e = entry_of(load_store(), false); local m = find_mark(e, v.id)
    if not m then return end
    if ev.action == 'rename' then prompt('북마크 이름', m.name, function(text) rename_mark(v.id, text) end)
    else prompt('북마크 메모 (비우면 지움)', m.memo, function(text) memo_mark(v.id, text) end) end
  else
    jump_mark(v.id)
    mp.commandv('script-message-to', 'uosc', 'close-menu', MENU_TYPE)
    open_menu = false
  end
end)

mp.add_key_binding(nil, 'list', function()
  if open_menu then mp.commandv('script-message-to', 'uosc', 'close-menu', MENU_TYPE); open_menu = false else show_menu() end
end)
-- Ctrl+b: 지금 위치를 정하고 바로 이름 입력 창을 띄운다 (처음 값 「장면 0:10」). 취소하거나 비우면 그 기본 이름으로 저장.
-- 입력 창을 못 띄우면 기본 이름으로 저장하고 까닭을 알린다.
mp.add_key_binding(nil, 'add', function()
  if not refresh_current() then say('열린 파일이 없어요'); return end
  local t = mp.get_property_number('time-pos')
  if not t then say('재생 위치를 알 수 없어요'); return end
  t = math.max(0, math.floor(t * 100 + 0.5) / 100)
  local e = entry_of(load_store(), false)
  for _, m in ipairs(e and e.marks or {}) do
    if math.abs(m.t - t) < 0.5 then say('이 위치에는 이미 북마크가 있어요 · ' .. fmt_time(m.t)); return end
  end
  ask_text('틀음', '북마크 이름', '장면 ' .. fmt_time(t), function(text, why)
    add_mark(t, text)
    if why then mp.add_timeout(1.3, function() mp.osd_message('이름 입력 창을 열지 못해 기본 이름으로 저장했어요 (' .. why .. ')', 5) end) end
  end)
end)

-- 명령줄·시험용: script-message-to hongrangi_bookmarks bm-add <초> [이름] [메모]
mp.register_script_message('bm-add', function(t, name, memo) add_mark(t, name, memo) end)
mp.register_script_message('bm-rename', rename_mark)
mp.register_script_message('bm-memo', memo_mark)
mp.register_script_message('bm-delete', delete_mark)
mp.register_script_message('bm-jump', jump_mark)
mp.register_script_message('bm-menu', show_menu)

mp.register_event('start-file', function() cur = {}; open_menu = false; publish_marks(nil) end)
mp.register_event('end-file',function() publish_marks(nil) end)
mp.register_event('file-loaded', function()
  if not refresh_current() then return end
  local store = load_store()
  local e = store.files[cur.key]
  publish_marks(e)
  if e and #e.marks > 0 then
    -- 이동·이름 변경으로 경로가 달라졌으면 기억해 둔 경로를 새로 고친다
    if e.path ~= cur.path then entry_of(store, false); save_store(store) end
    say('북마크 ' .. #e.marks .. '개  (F6 키로 목록)', 2.5)
  end
end)
