-- 홍랑이 플레이어: 시작 화면 · Windows 표준 열기 창으로 파일 열기 · 최근 본 영상
local mp = require 'mp'
local utils = require 'mp.utils'
local assdraw = require 'mp.assdraw'

local cfgdir = mp.command_native({ 'expand-path', '~~/' })
-- 설치판은 실행기가 프로그램 폴더를 HONGRANGI_APPDIR 로 알려 준다 (설정 폴더는 %APPDATA% 쪽이라 ../ 로는 못 찾음)
local appdir = os.getenv('HONGRANGI_APPDIR')
local PICKER = appdir and utils.join_path(appdir, 'HongrangiPicker.exe') or utils.join_path(cfgdir, '../HongrangiPicker.exe')
local RECENT_FILE = utils.join_path(cfgdir, 'recent.json')
local MAX_RECENT = 8

-- 홍랑 「한복」 색 (ASS 는 &HBBGGRR& 순서):
--   먹 #1c1512 · 먹 옅게 #5c4d43 · 상아 #f4eadb · 진홍 #9b1e1c (누름 #7c1513) · 금 #a47b2c (선만, 글씨에는 쓰지 않음)
--   mute·dim 은 상아를 먹 위에 72%·55% 섞은 값 (어두운 바탕에서 읽히는 보조 글씨), card·card_hi 는 먹에 상아를 7%·12% 섞은 값
local C = { accent = '1C1E9B', accent_hi = '3336A6', ink = '12151C', soft = '434D5C', gold = '2C7BA4',
        card = '20242C', card_hi = '2A2F36',
        text = 'DBEAF4', mute = 'A3AEB7', dim = '818A93' }
-- 글꼴: 큰 제목 = Song Myung, 단추·본문 = Malgun Gothic (portable_config\fonts). 못 읽으면 엔진이 시스템 글꼴로 대신 그린다.
local FT, FB = 'Song Myung', 'Malgun Gothic'

------------------------------------------------------------------ recent list
local recent = {}
local function load_recent()
  local f = io.open(RECENT_FILE, 'r'); if not f then return end
  local ok, t = pcall(utils.parse_json, f:read('*a')); f:close()
  if ok and type(t) == 'table' then
    local clean = {}                     -- 손으로 고친 파일에 표가 아닌 항목이 있어도 시작 화면이 멈추지 않게 걸러 낸다
    for _, e in ipairs(t) do if type(e) == 'table' and type(e.path) == 'string' and e.path ~= '' then clean[#clean + 1] = e end end
    recent = clean
  end
end
local function save_recent()
  local f = io.open(RECENT_FILE, 'w'); if not f then return end
  f:write(utils.format_json(recent)); f:close()
end
local function remember(path, fields)
  if not path or path == '' then return end
  local entry
  for i = #recent, 1, -1 do if recent[i].path == path then entry = table.remove(recent, i) end end
  entry = entry or { path = path }
  for k, v in pairs(fields or {}) do entry[k] = v end
  entry.at = os.time()
  table.insert(recent, 1, entry)
  while #recent > MAX_RECENT do table.remove(recent) end
  save_recent()
end
load_recent()

mp.register_event('file-loaded', function()
  remember(mp.get_property('path'), { title = mp.get_property('media-title'), dur = mp.get_property_number('duration') })
end)
local cur = {}
mp.observe_property('time-pos', 'number', function(_, v) if v then cur.pos = v end end)
mp.observe_property('duration', 'number', function(_, v) if v then cur.dur = v end end)
mp.register_event('start-file', function() cur = { path = mp.get_property('path') } end)
local function store_position()
  if not cur.path or not cur.pos then return end
  -- "watched to the end": the last 5 % of the video, at least 3 s and at most 15 s
  local tail = cur.dur and math.max(3, math.min(15, cur.dur * 0.05)) or 15
  local finished = cur.dur and cur.dur > 0 and cur.pos > cur.dur - tail
  remember(cur.path, { pos = finished and 0 or cur.pos, dur = cur.dur, finished = finished and true or false })
  cur.pos = nil
end
mp.register_event('end-file', function(ev)
  -- played to the end: forget the engine's resume point too, so the next open starts from 0:00
  if ev and ev.reason == 'eof' and cur.path then mp.commandv('delete-watch-later-config', cur.path); cur.pos = 0 end
  store_position()
end)
-- quit near the end (the engine still saves that spot): start such a file over the next time
mp.register_event('file-loaded', function()
  local path = mp.get_property('path'); if not path then return end
  local prev; for _, e in ipairs(recent) do if e.path == path then prev = e; break end end
  local pos, dur = mp.get_property_number('time-pos', 0), mp.get_property_number('duration', 0)
  if prev and prev.finished and dur > 0 and pos > 0 then
    mp.commandv('seek', '0', 'absolute'); mp.commandv('delete-watch-later-config', path)
  end
end)
mp.register_event('shutdown', store_position)

------------------------------------------------------------------ opening
local function current_dir()
  local p = mp.get_property('path') or (recent[1] and recent[1].path) or ''
  if p == '' or p:find('^%a[%w+.-]*://') then return '' end
  local dir = utils.split_path(p); return dir
end

local picking = false
local function pick(mode, done)
  if picking then return end
  picking = true
  mp.command_native_async({ name = 'subprocess', playback_only = false, capture_stdout = true,
      args = { PICKER, mode, current_dir() } },
    function(ok, res)
      picking = false
      local out = ok and res and res.stdout or ''
      local list = {}
      for line in out:gmatch('[^\r\n]+') do list[#list + 1] = line end
      if #list > 0 then done(list) end
    end)
end

-- several files go in as ONE playlist file, so the playlist already has them all when the first starts
-- (otherwise the folder auto-add would see a one-item playlist and slip unselected neighbours in)
local function open_list(list)
  if #list == 1 then mp.commandv('loadfile', list[1], 'replace'); return end
  -- 창이 여러 개여도 서로 덮어쓰지 않게 프로세스 번호가 든 이름을 쓰고, 끝날 때 지운다
  local m3u = utils.join_path(os.getenv('TEMP') or cfgdir, 'hongrangi-open-' .. tostring(mp.get_property('pid') or '0') .. '.m3u8')
  local f = io.open(m3u, 'wb')
  if not f then
    for i, p in ipairs(list) do mp.commandv('loadfile', p, i == 1 and 'replace' or 'append') end
  else
    f:write('#EXTM3U\n'); for _, p in ipairs(list) do f:write(p:sub(1, 1) == '#' and './' or '', p, '\n') end; f:close()
    mp.register_event('shutdown', function() os.remove(m3u) end)
    mp.commandv('loadfile', m3u, 'replace')
  end
  mp.osd_message(string.format('%d개 파일을 재생목록에 넣었어요', #list), 2)
end

local MEDIA_EXT = {}
for e in ('mp4 mkv avi mov wmv flv webm m4v mpg mpeg ts m2ts mts 3gp 3g2 ogv vob rm rmvb asf divx f4v mxf dav tp ' ..
          'mp3 flac m4a wav aac ogg opus wma ape alac mka'):gmatch('%S+') do MEDIA_EXT[e] = true end

-- "에피소드 2" before "에피소드 10": compare digit runs as numbers
local function natural_less(a, b)
  local function parts(s) local t = {}; for txt, num in s:lower():gmatch('(%D*)(%d*)') do
      if txt ~= '' then t[#t + 1] = txt end; if num ~= '' then t[#t + 1] = tonumber(num) end end; return t end
  local pa, pb = parts(a), parts(b)
  for i = 1, math.max(#pa, #pb) do
    local x, y = pa[i], pb[i]
    if x == nil then return true elseif y == nil then return false end
    if type(x) ~= type(y) then x, y = tostring(x), tostring(y) end
    if x ~= y then return x < y end
  end
  return false
end

local function open_files() pick('media', function(l) table.sort(l, natural_less); open_list(l) end) end
local function open_folder()
  pick('folder', function(l)
    local dir = l[1]; local files = {}
    for _, f in ipairs(utils.readdir(dir, 'files') or {}) do
      local ext = f:match('%.([^%.]+)$'); if ext and MEDIA_EXT[ext:lower()] then files[#files + 1] = f end
    end
    if #files == 0 then mp.osd_message('이 폴더에는 재생할 파일이 없어요', 2); return end
    table.sort(files, natural_less)
    local list = {}; for i, f in ipairs(files) do list[i] = utils.join_path(dir, f) end
    open_list(list)
  end)
end
local function open_url() mp.commandv('script-binding', 'uosc/paste-to-open') end
local function open_recent(i)
  local e = recent[i]; if not e then return end
  mp.commandv('loadfile', e.path, 'replace')
end

mp.add_key_binding(nil, 'open-file', open_files)
mp.add_key_binding(nil, 'open-folder', open_folder)

------------------------------------------------------------------ start screen
local overlay = mp.create_osd_overlay('ass-events')
local idle, hover, hits = false, nil, {}

local function fmt_time(s)
  s = math.floor(s or 0)
  local h, m, sec = math.floor(s / 3600), math.floor((s % 3600) / 60), s % 60
  if h > 0 then return string.format('%d:%02d:%02d', h, m, sec) end
  return string.format('%d:%02d', m, sec)
end
local function ago(t)
  local d = os.time() - (t or os.time())
  if d < 60 then return '방금' elseif d < 3600 then return math.floor(d / 60) .. '분 전'
  elseif d < 86400 then return math.floor(d / 3600) .. '시간 전' elseif d < 86400 * 7 then return math.floor(d / 86400) .. '일 전' end
  return os.date('%m월 %d일', t)
end
-- rough text width so long names are cut cleanly (Hangul ≈ 1 em, Latin ≈ 0.55 em)
local function cut(s, fs, maxw)
  local out, w, i = {}, 0, 1
  while i <= #s do
    local c = s:byte(i); local len = c >= 0xF0 and 4 or c >= 0xE0 and 3 or c >= 0xC0 and 2 or 1
    local cw = (len >= 3) and fs * 1.0 or fs * 0.56
    if w + cw > maxw then out[#out + 1] = '…'; break end
    out[#out + 1] = s:sub(i, i + len - 1); w = w + cw; i = i + len
  end
  return (table.concat(out):gsub('[{}\\]', ''))
end
local function display_name(e)
  local t = e.title
  if not t or t == '' then local _, f = utils.split_path(e.path); t = f end
  return t
end

local function render()
  if not idle then overlay:remove(); return end
  local w, h = mp.get_osd_size(); if not w or w == 0 then return end
  local k = math.max(0.55, math.min(w / 1280, h / 760, 1.6))
  local a = assdraw.ass_new()
  hits = {}
  local cx = w / 2

  -- 위쪽 먹빛 띠(비단): 제품 이름은 가운데 큰 제목에만 두고, 창 단추 왼쪽에 「깃」(상아 사선 띠 + 진홍 가장자리), 아래에 진홍 가는 선 + 금 1px 선
  local bh, cl = 52 * k, 3 * k
  a:new_event(); a:append(string.format('{\\an7\\pos(0,0)\\bord0\\shad0\\4a&HFF&\\blur0\\1c&H%s&}', C.ink))
  a:draw_start(); a:rect_cw(0, 0, w, bh); a:draw_stop()
  a:new_event(); a:append(string.format('{\\an7\\pos(0,0)\\bord0\\shad0\\4a&HFF&\\blur0\\1c&H%s&}', C.accent))
  a:draw_start(); a:rect_cw(0, bh, w, bh + cl); a:draw_stop()
  a:new_event(); a:append(string.format('{\\an7\\pos(0,0)\\bord0\\shad0\\4a&HFF&\\blur0\\1c&H%s&}', C.gold))
  a:draw_start(); a:rect_cw(0, bh + cl, w, bh + cl + 1); a:draw_stop()
  local slant, wv, wc = math.min(22 * k, bh * 0.5), 24 * k, 7 * k
  -- 창 단추(최소화·최대화·닫기, uosc 상단 38px 정사각 3개)는 오른쪽 끝에 놓인다: 깃은 그 왼쪽에 틈을 두고 놓는다
  local us = (mp.get_property_number('display-hidpi-scale', 1) or 1)
  if mp.get_property_native('fullscreen') or mp.get_property_native('window-maximized') then us = us * 1.3 end
  local fr = w - 3 * 38 * us - 14 * k
  local fx = fr - slant - wv - wc
  a:new_event(); a:append(string.format('{\\an7\\pos(0,0)\\bord0\\shad0\\4a&HFF&\\blur0\\1c&H%s&}', C.text))
  a:draw_start(); a:move_to(fx + slant, 0); a:line_to(fx + slant + wv, 0); a:line_to(fx + wv, bh); a:line_to(fx, bh); a:draw_stop()
  a:new_event(); a:append(string.format('{\\an7\\pos(0,0)\\bord0\\shad0\\4a&HFF&\\blur0\\1c&H%s&}', C.accent))
  a:draw_start(); a:move_to(fx + slant + wv, 0); a:line_to(fr, 0); a:line_to(fx + wv + wc, bh); a:line_to(fx + wv, bh); a:draw_stop()
  -- title: 제품 이름(Song Myung) + 옆에 작은 진홍 도장 「紅狼」(세로)
  local ty = h * 0.27
  local tfs = 38 * k
  local seal, sgap = 44 * k, 14 * k
  local tw = 1.7 * tfs                              -- 송명 「틀음」 폭 어림 (이전 「홍랑 틀음」 3.5 에서 글자 수에 맞춰 줄임)
  local tcx = cx - (seal + sgap) / 2
  a:new_event(); a:pos(tcx, ty)
  a:append(string.format('{\\an8\\fn%s\\b0\\fs%.1f\\bord0\\shad0\\4a&HFF&\\blur0\\1c&H%s&}틀음', FT, tfs, C.text))
  local sx0, sy0 = tcx + tw / 2 + sgap, ty + 4 * k
  a:new_event(); a:append(string.format('{\\an7\\pos(0,0)\\bord0\\shad0\\4a&HFF&\\blur0\\1c&H%s&}', C.accent))
  a:draw_start(); a:rect_cw(sx0, sy0, sx0 + seal, sy0 + seal); a:draw_stop()
  a:new_event(); a:append(string.format('{\\an7\\pos(0,0)\\bord%.1f\\shad0\\4a&HFF&\\blur0\\3c&H%s&\\1a&HFF&}', math.max(1, 1 * k), C.gold))
  a:draw_start(); a:rect_cw(sx0 + 3 * k, sy0 + 3 * k, sx0 + seal - 3 * k, sy0 + seal - 3 * k); a:draw_stop()
  for i, ch in ipairs({ '紅', '狼' }) do
    a:new_event(); a:pos(sx0 + seal / 2, sy0 + seal * (i == 1 and 0.27 or 0.73))
    a:append(string.format('{\\an5\\fn%s\\b0\\fs%.1f\\bord0\\shad0\\4a&HFF&\\blur0\\1c&H%s&}%s', FT, 17 * k, C.text, ch))
  end
  a:new_event(); a:pos(cx, ty + 52 * k)
  a:append(string.format('{\\an8\\fn%s\\b0\\fs%.1f\\bord0\\shad0\\4a&HFF&\\blur0\\1c&H%s&}광고 없는 고화질 동영상 플레이어', FB, 17 * k, C.mute))

  -- buttons
  local btns = { { '파일 열기', 'Ctrl+O', open_files, true }, { '폴더 열기', 'Ctrl+Shift+O', open_folder }, { '주소 열기', 'Ctrl+U', open_url } }
  local bw, bh, gap = 190 * k, 54 * k, 16 * k
  local total = #btns * bw + (#btns - 1) * gap
  local bx, by = cx - total / 2, ty + 102 * k
  for i, b in ipairs(btns) do
    local x0 = bx + (i - 1) * (bw + gap)
    local id = 'btn' .. i; local hot = hover == id
    -- 주 단추: 진홍 바탕 · 상아 글씨 · 금 가는 테 / 보조 단추: 먹 바탕 · 금 테 · 상아 글씨
    local fill = b[4] and (hot and C.accent_hi or C.accent) or (hot and C.card_hi or C.ink)
    a:new_event(); a:append(string.format('{\\an7\\pos(0,0)\\bord%.1f\\shad0\\4a&HFF&\\blur0\\3c&H%s&\\1c&H%s&}', math.max(1, 1.2 * k), C.gold, fill))
    a:draw_start(); a:round_rect_cw(x0, by, x0 + bw, by + bh, bh * 0.5); a:draw_stop()
    a:new_event(); a:pos(x0 + bw / 2, by + bh * 0.33)
    a:append(string.format('{\\an5\\fn%s\\b1\\fs%.1f\\bord0\\shad0\\4a&HFF&\\blur0\\1c&H%s&}%s', FB, 18 * k, C.text, b[1]))
    a:new_event(); a:pos(x0 + bw / 2, by + bh * 0.72)
    a:append(string.format('{\\an5\\fn%s\\b0\\fs%.1f\\bord0\\shad0\\4a&HFF&\\blur0\\1c&H%s&}%s', FB, 12 * k, b[4] and C.text or C.mute, b[2]))
    hits[#hits + 1] = { id = id, x0 = x0, y0 = by, x1 = x0 + bw, y1 = by + bh, fn = b[3] }
  end

  -- recent videos
  local list_w = math.min(720 * k, w - 80 * k)
  local rx, ry = cx - list_w / 2, by + bh + 46 * k
  local rows = math.min(#recent, 5)
  local space_rows = math.floor((h - ry - 70 * k) / (58 * k))
  rows = math.max(0, math.min(rows, space_rows))
  if rows > 0 then
    a:new_event(); a:pos(rx, ry)
    a:append(string.format('{\\an7\\fn%s\\b1\\fs%.1f\\bord0\\shad0\\4a&HFF&\\blur0\\1c&H%s&}최근 본 영상', FB, 15 * k, C.mute))
    local rh = 52 * k; local y = ry + 30 * k
    for i = 1, rows do
      local e = recent[i]; local id = 'rec' .. i; local hot = hover == id
      -- 줄: 상자 없이 금 가는 선으로 나누고, 올려 놓으면 옅게 바탕만 깐다
      if hot then
        a:new_event(); a:append(string.format('{\\an7\\pos(0,0)\\bord0\\shad0\\4a&HFF&\\blur0\\1c&H%s&}', C.card_hi))
        a:draw_start(); a:rect_cw(rx, y, rx + list_w, y + rh); a:draw_stop()
      end
      a:new_event(); a:append(string.format('{\\an7\\pos(0,0)\\bord0\\shad0\\4a&HFF&\\blur0\\1c&H%s&\\1a&H80&}', C.gold))
      a:draw_start(); a:rect_cw(rx, y + rh, rx + list_w, y + rh + math.max(1, 1 * k)); a:draw_stop()
      -- number badge
      a:new_event(); a:pos(rx + 26 * k, y + rh / 2)
      a:append(string.format('{\\an5\\fn%s\\b1\\fs%.1f\\bord0\\shad0\\4a&HFF&\\blur0\\1c&H%s&}%d', FB, 16 * k, hot and C.text or C.dim, i))
      local name = cut(display_name(e), 17 * k, list_w - 250 * k)
      a:new_event(); a:pos(rx + 52 * k, y + rh * 0.36)
      a:append(string.format('{\\an4\\fn%s\\b0\\fs%.1f\\bord0\\shad0\\4a&HFF&\\blur0\\1c&H%s&}%s', FB, 17 * k, C.text, name))
      local sub = ago(e.at)
      if e.pos and e.pos > 5 and e.dur and e.dur > 0 then sub = sub .. '  ·  이어보기 ' .. fmt_time(e.pos) .. ' / ' .. fmt_time(e.dur)
      elseif e.dur and e.dur > 0 then sub = sub .. '  ·  ' .. fmt_time(e.dur) end
      a:new_event(); a:pos(rx + 52 * k, y + rh * 0.72)
      a:append(string.format('{\\an4\\fn%s\\b0\\fs%.1f\\bord0\\shad0\\4a&HFF&\\blur0\\1c&H%s&}%s', FB, 12.5 * k, C.mute, sub))
      -- progress bar
      if e.pos and e.pos > 5 and e.dur and e.dur > 0 then
        local pw = 120 * k; local px = rx + list_w - pw - 22 * k; local py = y + rh / 2 - 2 * k
        a:new_event(); a:append(string.format('{\\an7\\pos(0,0)\\bord0\\shad0\\4a&HFF&\\blur0\\1c&H%s&}', C.soft))
        a:draw_start(); a:rect_cw(px, py, px + pw, py + 4 * k); a:draw_stop()
        a:new_event(); a:append(string.format('{\\an7\\pos(0,0)\\bord0\\shad0\\4a&HFF&\\blur0\\1c&H%s&}', C.accent))
        a:draw_start(); a:rect_cw(px, py, px + math.max(4 * k, pw * math.min(1, e.pos / e.dur)), py + 4 * k); a:draw_stop()
      end
      hits[#hits + 1] = { id = id, x0 = rx, y0 = y, x1 = rx + list_w, y1 = y + rh, fn = function() open_recent(i) end }
      y = y + rh + 6 * k
    end
  end

  -- footer
  a:new_event(); a:pos(cx, h - 22 * k)
  a:append(string.format('{\\an2\\fn' .. FB .. '\\b0\\fs%.1f\\bord0\\shad0\\4a&HFF&\\blur0\\1c&H%s&}파일을 창에 끌어다 놓아도 돼요   ·   F1 단축키   ·   오른쪽 클릭 메뉴', 13 * k, C.dim))

  overlay.res_x, overlay.res_y = w, h
  overlay.data = a.text
  overlay.z = -10
  overlay:update()
end

local function hit_at(x, y)
  for _, r in ipairs(hits) do if x >= r.x0 and x <= r.x1 and y >= r.y0 and y <= r.y1 then return r end end
end

local function on_click()
  local m = mp.get_property_native('mouse-pos'); if not m then return end
  local r = hit_at(m.x, m.y); if r then r.fn() end
end

local function set_idle(v)
  idle = v
  if idle then
    load_recent()
    mp.add_key_binding('MBTN_LEFT', 'hongrangi-start-click', on_click)
    for i = 1, 5 do mp.add_forced_key_binding(tostring(i), 'hongrangi-start-' .. i, function() open_recent(i) end) end
    mp.add_forced_key_binding('ENTER', 'hongrangi-start-enter', open_files)
  else
    mp.remove_key_binding('hongrangi-start-click')
    for i = 1, 5 do mp.remove_key_binding('hongrangi-start-' .. i) end
    mp.remove_key_binding('hongrangi-start-enter')
    hover = nil
  end
  render()
end

mp.observe_property('idle-active', 'bool', function(_, v) set_idle(v == true) end)
mp.observe_property('osd-dimensions', 'native', function() if idle then render() end end)
mp.observe_property('mouse-pos', 'native', function(_, m)
  if not idle or not m then return end
  local r = hit_at(m.x, m.y); local id = r and r.id or nil
  if id ~= hover then hover = id; render() end
end)
