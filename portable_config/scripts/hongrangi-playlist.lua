-- 홍랑이 플레이어 1.3.0: 재생목록 저장 · 불러오기 (.m3u8)
--   F5        저장·불러오기 메뉴 (저장 이름 입력 포함)
-- 저장 방식
--   · UTF-8(BOM 없음) .m3u8, 목록 순서 그대로, 한 줄에 파일 하나
--   · 저장하는 폴더 아래에 있는 파일은 상대 경로(/ 구분)로 적습니다 → 영상 폴더째 옮기거나 다른 PC 로 복사해도 열려요.
--     저장 폴더 밖에 있는 파일·다른 드라이브는 전체 경로, 인터넷 주소는 그대로 적습니다.
--   · 저장 위치 둘: 「영상 폴더」(목록의 모든 파일을 품은 가장 가까운 폴더, 상대 경로) /
--                    「문서\틀음\재생목록」(이전 판의 「문서\홍랑이 플레이어\재생목록」이 있으면 그 폴더. 어느 영상에서든 불러오기 쉬움, 폴더 밖 파일은 전체 경로)
--   · 같은 이름이 있으면 덮어쓰지 않고 「이름 (2)」로 저장합니다.
local mp = require 'mp'
local utils = require 'mp.utils'
local msg = require 'mp.msg'

local MENU_TYPE = 'hongrangi_playlist'
local DUMP = mp.get_opt('hp-dump')                              -- 시험용: 마지막 메뉴 JSON
local OPT_DOCS = mp.get_opt('hp-docs')                           -- 시험용: 저장 폴더 지정

local function say(text, secs) mp.osd_message(text, secs or 3) end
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
local function write_all(path, s) local f = io.open(path, 'wb'); if not f then return false end f:write(s); f:close(); return true end
local function read_all(path) local f = io.open(path, 'rb'); if not f then return nil end local s = f:read('*a'); f:close(); return s end

------------------------------------------------------------------ 경로
local function slash(p) return (p:gsub('\\', '/')) end
local function key_of(p) return slash(p):lower() end             -- 비교용 (Windows 는 대소문자 구분 없음)
local function dir_of(p) local d = utils.split_path(slash(p)); return (d:gsub('/$', '')) end
local function native(p) return (p:gsub('/', '\\')) end

-- p 가 dir 아래에 있으면 dir 기준 상대 경로, 아니면 nil
local function relative_to(dir, p)
  local d, f = key_of(dir):gsub('/$', ''), key_of(p)
  if f:sub(1, #d + 1) == d .. '/' then return slash(p):sub(#d + 2) end
  return nil
end

-- 모든 로컬 파일을 품는 가장 가까운 폴더(없으면 nil: 주소가 섞였거나 드라이브가 다름)
local function common_dir(paths)
  local common
  for _, p in ipairs(paths) do
    if is_url(p) then return nil end
    local parts = {}
    for seg in dir_of(p):gmatch('[^/]+') do parts[#parts + 1] = seg end
    if not common then common = parts
    else
      local n = 0
      for i = 1, math.min(#common, #parts) do if common[i]:lower() == parts[i]:lower() then n = i else break end end
      for i = #common, n + 1, -1 do common[i] = nil end
    end
  end
  if not common or #common == 0 then return nil end
  if #common == 1 and common[1]:find(':$') then return nil end    -- 드라이브 맨 위까지만 겹치면 의미 없음
  local lead = slash(paths[1]):sub(1, 2) == '//' and '//' or ''     -- 네트워크 경로(UNC)
  if lead == '//' and #common < 2 then return nil end               -- 서버/공유 까지는 있어야 폴더로 인정
  return lead .. table.concat(common, '/')
end

local function sanitize(name)
  name = (name or ''):gsub('[\\/:*?"<>|%c]', ' '):gsub('%s+', ' '):gsub('^%s+', ''):gsub('%s+$', ''):gsub('[%. ]+$', '')
  if #name > 120 then name = (utf8_cut(name, 120):gsub('[%. ]+$', '')) end
  return name
end

-- 「문서」 폴더: Windows 가 알려 주는 실제 위치(OneDrive 로 옮겨 둔 PC 포함). 못 알아내면 사용자 폴더의 Documents
-- 저장 폴더 이름: 이전 이름의 폴더가 이미 있으면 그 폴더를 그대로 쓴다(옮기지 않음). 없을 때만 새 이름
local function pick_docs(home)
  local old = slash(home) .. '/홍랑이 플레이어/재생목록'
  local info = utils.file_info(old)
  if info and info.is_dir then return old end
  return slash(home) .. '/틀음/재생목록'
end

local docs_cache
local function resolve_docs()
  local home = mp.command_native({ 'expand-path', '~/Documents' })
  local r = mp.command_native({ name = 'subprocess', playback_only = false, capture_stdout = true, args = {
    'powershell.exe', '-NoProfile', '-NonInteractive', '-Command',
    '[Console]::OutputEncoding=[Text.Encoding]::UTF8; [Environment]::GetFolderPath("MyDocuments")' } })
  local p = (r and r.status == 0 and r.stdout) and r.stdout or ''
  p = (p:gsub('^\239\187\191', ''):gsub('%s+$', ''))
  if p ~= '' and utils.file_info(p) then home = p end
  return pick_docs(home)
end
local function docs_dir()
  if OPT_DOCS and OPT_DOCS ~= '' then return OPT_DOCS end
  if not docs_cache then docs_cache = resolve_docs() end
  return docs_cache
end

local function ensure_dir(dir)
  if utils.file_info(dir) then return true end
  -- cmd.exe 는 따옴표 안에서도 %VAR% 를 펼치므로 쓰지 않는다. PowerShell 의 -LiteralPath 는 특수문자를 그대로 둔다
  local q = (native(dir):gsub("'", "''"))
  mp.command_native({ name = 'subprocess', args = { 'powershell.exe', '-NoProfile', '-NonInteractive', '-Command',
    "[Console]::OutputEncoding=[Text.Encoding]::UTF8; [IO.Directory]::CreateDirectory('" .. q .. "') | Out-Null" },
    playback_only = false, capture_stdout = true, capture_stderr = true })
  return utils.file_info(dir) ~= nil
end

local function current_entries()
  local list = {}
  for _, e in ipairs(mp.get_property_native('playlist') or {}) do list[#list + 1] = e.filename end
  return list
end

------------------------------------------------------------------ 저장
local function default_name()
  local list = current_entries()
  local d = list[1] and not is_url(list[1]) and dir_of(list[1]) or ''
  local _, folder = utils.split_path(d)
  folder = sanitize(folder)
  return (folder ~= '' and folder or '내') .. ' 재생목록'
end

local function save_list(dest, name, dir_override)
  local entries = current_entries()
  if #entries == 0 then say('저장할 재생목록이 비어 있어요'); return nil end
  name = sanitize(name)
  if name == '' then say('이름이 비어 있어요'); return nil end
  name = name:gsub('%.m3u8?$', '')
  local dir
  if dest == 'near' then
    dir = common_dir(entries)
    if not dir then say('영상들이 한 폴더 안에 모여 있지 않아요. 문서 폴더에 저장해 주세요'); return nil end
  else
    dir = slash(dir_override or docs_dir())
    if not ensure_dir(dir) then say('저장 폴더를 만들지 못했어요: ' .. native(dir)); return nil end
  end
  local out, n = dir .. '/' .. name .. '.m3u8', 1
  while utils.file_info(out) do n = n + 1; out = dir .. '/' .. name .. ' (' .. n .. ').m3u8' end
  local lines = { '#EXTM3U' }
  local rel_count = 0
  for _, p in ipairs(entries) do
    local rel = not is_url(p) and relative_to(dir, p) or nil
    if rel then rel_count = rel_count + 1; lines[#lines + 1] = (rel:sub(1, 1) == '#' and './' or '') .. rel   -- '#' 로 시작하면 주석으로 읽히니 ./ 를 붙인다
    else lines[#lines + 1] = is_url(p) and p or native(p) end
  end
  local text = table.concat(lines, '\n') .. '\n'
  if not write_all(out, text) or read_all(out) ~= text then say('재생목록을 저장하지 못했어요'); return nil end
  say(string.format('재생목록 저장  %d개  ·  %s', #entries, native(out)), 5)
  msg.info(string.format('saved %s (%d entries, %d relative)', out, #entries, rel_count))
  return out
end

------------------------------------------------------------------ 불러오기
local loading = nil
-- .m3u8 읽기: 주석(#) 줄은 건너뛰고, 상대 경로는 목록 파일이 있는 폴더 기준으로 풀어 준다
local function parse_m3u(path)
  local text = read_all(path)
  if not text then return nil end
  text = text:gsub('^\239\187\191', '')
  local base = dir_of(path)
  local list = {}
  for line in (text .. '\n'):gmatch('(.-)\r?\n') do
    line = (line:gsub('%s+$', ''))                  -- 앞 공백은 파일 이름의 일부일 수 있어 지우지 않는다
    if line ~= '' and line:sub(1, 1) ~= '#' then
      if line:sub(1, 2) == './' then line = line:sub(3) end
      if is_url(line) or line:find('^%a:[/\\]') or line:find('^[/\\][/\\]') then list[#list + 1] = line
      else list[#list + 1] = native(base .. '/' .. slash(line)) end
    end
  end
  return list
end

-- 보안: 목록 파일은 믿을 수 없는 곳에서 올 수 있다. 로컬 경로, file://, http://, https:// 만 받고
-- av://(lavfi)·edl://·memory://·ytdl:// 등 다른 프로토콜은 엔진이 재생목록 속에서 막는 것처럼 우리도 건너뛴다.
local function allowed_entry(p)
  local scheme = p:match('^(%a[%w+.-]*):')
  if not scheme or #scheme == 1 then return true end          -- 경로 (C:\ 같은 드라이브 글자 포함)
  scheme = scheme:lower()
  if scheme == 'http' or scheme == 'https' or scheme == 'file' then return p:find('^%a[%w+.-]*://') ~= nil end
  return false
end

-- 목록을 불러와 지금 재생목록을 바꾼다. 없는 파일은 건너뛰고 몇 개인지 알려 준다.
-- (엔진이 .m3u8 을 직접 열면 같은 폴더 자동 추가(autoload)가 끼어들 수 있어, 우리가 순서대로 직접 채운다)
local function load_list(path)
  local list = parse_m3u(path)
  if not list then say('재생목록 파일을 찾지 못했어요'); return false end
  local found, missing = {}, 0
  for _, p in ipairs(list) do
    if allowed_entry(p) and (is_url(p) or utils.file_info(p)) then found[#found + 1] = p else missing = missing + 1 end
  end
  if #found == 0 then say('목록의 파일을 하나도 찾지 못했어요 (' .. #list .. '개)', 4); return false end
  loading = { name = (select(2, utils.split_path(slash(path))):gsub('%.m3u8?$', '')), missing = missing }
  mp.commandv('script-message-to', 'autoload', 'hongrangi-reset')
  if #found == 1 then mp.commandv('script-message-to', 'autoload', 'hongrangi-skip-once') end   -- 한 개짜리 목록에 같은 폴더 영상이 붙지 않게 (Hermes 2-4)
  mp.commandv('stop')
  for _, p in ipairs(found) do mp.commandv('loadfile', p, 'append') end
  mp.commandv('playlist-play-index', '0')
  return true
end
mp.register_event('file-loaded', function()
  if not loading then return end
  local l = loading; loading = nil
  local text = string.format('재생목록 불러옴  %s  ·  %d개', l.name, mp.get_property_number('playlist-count', 0))
  if l.missing > 0 then text = text .. string.format('  (파일을 찾지 못해 %d개 건너뜀)', l.missing) end
  say(text, l.missing > 0 and 5 or 3.5)
end)

local function list_files(dir)
  local out = {}
  if not dir or dir == '' then return out end
  local files = utils.readdir(dir, 'files') or {}
  table.sort(files, function(a, b) return a:lower() < b:lower() end)
  for _, f in ipairs(files) do
    if f:lower():find('%.m3u8?$') and not f:find('^hongrangi%-') then out[#out + 1] = utils.join_path(dir, f) end
  end
  return out
end

------------------------------------------------------------------ 메뉴
local menu_open = false
local function build_menu()
  local entries = current_entries()
  local near = #entries > 0 and common_dir(entries) or nil
  local items = {}
  items[#items + 1] = {
    title = '지금 재생목록 저장  (영상 폴더에, 상대 경로)', hint = near and (#entries .. '개') or '영상이 한 폴더에 없어요',
    icon = 'save', value = { op = 'save', dest = 'near' }, selectable = near ~= nil, muted = near == nil,
  }
  items[#items + 1] = {
    title = '지금 재생목록 저장  (문서 폴더에)', hint = #entries > 0 and (#entries .. '개') or '재생목록이 비어 있어요',
    icon = 'save', value = { op = 'save', dest = 'docs' }, selectable = #entries > 0, muted = #entries == 0,
  }
  local seen = {}
  local function add_dir(dir, label)
    for _, p in ipairs(list_files(dir)) do
      if not seen[key_of(p)] then
        seen[key_of(p)] = true
        local _, f = utils.split_path(slash(p))
        items[#items + 1] = { title = (f:gsub('%.m3u8?$', '')), hint = label, icon = 'playlist_play', value = { op = 'load', path = p } }
      end
    end
  end
  local cur = mp.get_property('path')
  if cur and not is_url(cur) then add_dir(dir_of(cur), '영상 폴더') end
  add_dir(slash(docs_dir()), '문서 폴더')
  if #items == 2 then items[#items + 1] = { title = '저장된 재생목록이 아직 없어요', selectable = false, italic = true, muted = true, align = 'center' } end
  items[#items + 1] = { title = '다른 위치의 재생목록 열기…', hint = 'Ctrl+O 와 같은 창', icon = 'folder_open', value = { op = 'pick' } }
  local data = {
    type = MENU_TYPE, search_style = 'disabled', title = '재생목록 저장 · 불러오기',
    footnote = '불러오면 지금 재생목록이 이 목록으로 바뀌어요',
    callback = { mp.get_script_name(), 'menu-event' }, items = items,
  }
  if DUMP then write_all(DUMP, utils.format_json(data)) end
  return data
end

local function show_menu()
  menu_open = true
  mp.commandv('script-message-to', 'uosc', 'open-menu', utils.format_json(build_menu()))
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

local function prompt_save(dest)
  mp.commandv('script-message-to', 'uosc', 'close-menu', MENU_TYPE); menu_open = false
  ask_text('재생목록 저장', '재생목록 이름', default_name(), function(text)
    if text ~= nil then save_list(dest, text) end
  end)
end

mp.register_script_message('menu-event', function(json)
  local ev = utils.parse_json(json)
  if type(ev) ~= 'table' then return end
  if ev.type == 'close' then menu_open = false; return end
  if ev.type ~= 'activate' or type(ev.value) ~= 'table' then return end
  local v = ev.value
  if v.op == 'save' then prompt_save(v.dest)
  elseif v.op == 'load' then
    mp.commandv('script-message-to', 'uosc', 'close-menu', MENU_TYPE); menu_open = false
    load_list(v.path)
  elseif v.op == 'pick' then
    mp.commandv('script-message-to', 'uosc', 'close-menu', MENU_TYPE); menu_open = false
    mp.commandv('script-binding', 'hongrangi_open/open-file')
  end
end)

mp.add_key_binding(nil, 'menu', function()
  if menu_open then mp.commandv('script-message-to', 'uosc', 'close-menu', MENU_TYPE); menu_open = false else show_menu() end
end)
mp.add_key_binding(nil, 'save', function()
  local entries = current_entries()
  prompt_save(#entries > 0 and common_dir(entries) and 'near' or 'docs')
end)

-- 시험·고급: script-message-to hongrangi_playlist pl-save <near|docs> <이름> [폴더]   /  pl-load <경로>  /  pl-menu
mp.register_script_message('pl-save', function(dest, name, dir) save_list(dest, name, dir) end)
mp.register_script_message('pl-load', load_list)
mp.register_script_message('pl-menu', show_menu)
-- 시험: 실제 「문서」 폴더 경로 계산 결과를 파일로 적는다
mp.register_script_message('pl-docs-real', function(out) write_all(out, resolve_docs()) end)
mp.register_script_message('pl-docs-pick', function(home, out) write_all(out, pick_docs(home)) end)
-- 시험: 공통 폴더 계산(common_dir)과 폴더 만들기(ensure_dir) 결과를 파일로 적는다. 경로는 | 로 구분
mp.register_script_message('pl-test-common', function(out, joined)
  local paths = {}
  for p in (joined .. '|'):gmatch('(.-)|') do if p ~= '' then paths[#paths + 1] = p end end
  write_all(out, common_dir(paths) or '(없음)')
end)
mp.register_script_message('pl-test-mkdir', function(out, dir) write_all(out, ensure_dir(slash(dir)) and 'ok' or 'fail') end)
