-- 홍랑이 플레이어: 단축키 도움말(F1), 이어보기 안내, 상태 메시지 한국어화
local mp = require 'mp'
local assdraw = require 'mp.assdraw'

local help_on = false
local overlay = mp.create_osd_overlay('ass-events')

local HELP = {
  {'재생', {
    {'Space', '재생 / 일시정지'}, {'Enter · 더블클릭', '전체 화면'}, {'← / →', '10초 이동'},
    {'Ctrl / Shift + ← →', '1분 / 5분 이동'}, {', / .', '한 프레임'}, {'PgUp / PgDn', '이전 / 다음 파일'},
    {'[  ]  ＼', '구간 반복 시작 / 끝 / 해제'}, {'Alt + [ ] { }', '구간 반복 1프레임씩 조정'}, {'Q · Ctrl+W', '종료 (위치 기억)'}, {'Shift+Q', '그냥 종료'} }},
  {'배속 · 소리', {
    {'C / X / Z', '빠르게 / 느리게 / 원래대로'}, {'↑ / ↓ · 휠', '볼륨'}, {'M', '음소거'}, {'F7', '소리 고르기 (EQ · 대사 · 밤)'},
    {'Ctrl + ↑ / ↓ · ?', '소리 싱크 · 초기화'} }},
  {'자막 · 화면', {
    {'> / < · /', '자막 빠르게 / 느리게 · 초기화'}, {'Alt + ↑ / ↓', '자막 위치'}, {'Alt + = / -', '자막 크기'},
    {'V', '자막 보이기 / 숨기기'}, {'Ctrl + E', '스크린샷'}, {'A', '화면 비율'}, {'Tab', '재생 정보'},
    {'Ctrl + Enter', '화면 채우기'}, {'Shift + B / N', '절전 / 고화질 모드'} }},
  {'열기', {
    {'Ctrl + O', '파일 열기 (여러 개 가능)'}, {'Ctrl + Shift + O', '폴더 열기'}, {'Ctrl + U', '주소 붙여넣기'}, {'F2 / F3', '재생목록 / 폴더 탐색'},
    {'오른쪽 클릭', '전체 메뉴'}, {'F5', '재생목록 저장·열기'} }},
  {'북마크 · 설정', {
    {'F6', '장면 북마크 목록'}, {'Ctrl + B', '지금 위치 북마크 추가'}, {'F4', '단축키 설정'} }},
}

local function render_help()
  local w, h = mp.get_osd_size()
  if not w or w == 0 then return end
  local a = assdraw.ass_new()
  -- layout is designed at 980x700 and scaled down to fit any window (no clipping in small windows)
  local ROW, HEAD, GAP, TOP, PAD = 27, 36, 22, 82, 34
  local function col_height(secs)
    local hh = 0
    for _, i in ipairs(secs) do hh = hh + HEAD + #HELP[i][2] * ROW + GAP end
    return hh
  end
  local left, right = { 1, 3 }, { 2, 4, 5 }
  local design_w = 980
  local design_h = TOP + math.max(col_height(left), col_height(right)) + 10
  -- keep clear of the control bar and timeline at the bottom (shown while paused)
  local reserve = math.min(h * 0.30, 120)
  local avail_h = h - reserve - h * 0.04
  local k = math.min(1.0, (w * 0.94) / design_w, avail_h / design_h)
  local bw, bh = design_w * k, design_h * k
  local x0, y0 = (w - bw) / 2, h * 0.02 + (avail_h - bh) / 2
  local function fs(n) return string.format('\\fs%.1f', n * k) end
  -- 홍랑 「한복」 색(BGR): 먹 12151C · 상아 DBEAF4 · 진홍 1C1E9B · 금 2C7BA4 · 상아 72% A3AEB7
  a:new_event(); a:append('{\\an7\\pos(0,0)\\bord0\\4a&HFF&\\blur0\\shad0\\1c&H12151C&\\1a&H10&}')
  a:draw_start(); a:rect_cw(x0, y0, x0 + bw, y0 + bh); a:draw_stop()
  -- 위쪽 먹빛 띠: 상아 제품 이름(송명) + 오른쪽 끝 「깃」(상아 사선 띠 + 진홍 가장자리) + 아래에 진홍 가는 선, 금 1px 선
  local bandh, cl = 66 * k, 3 * k
  a:new_event(); a:append('{\\an7\\pos(0,0)\\bord0\\4a&HFF&\\blur0\\shad0\\1c&H1C1E9B&}')
  a:draw_start(); a:rect_cw(x0, y0 + bandh, x0 + bw, y0 + bandh + cl); a:draw_stop()
  a:new_event(); a:append('{\\an7\\pos(0,0)\\bord0\\4a&HFF&\\blur0\\shad0\\1c&H2C7BA4&}')
  a:draw_start(); a:rect_cw(x0, y0 + bandh + cl, x0 + bw, y0 + bandh + cl + 1); a:draw_stop()
  local slant, wv, wc = 22 * k, 24 * k, 7 * k
  local fx = x0 + bw - slant - wv - wc
  a:new_event(); a:append('{\\an7\\pos(0,0)\\bord0\\4a&HFF&\\blur0\\shad0\\1c&HDBEAF4&}')
  a:draw_start(); a:move_to(fx + slant, y0); a:line_to(fx + slant + wv, y0); a:line_to(fx + wv, y0 + bandh); a:line_to(fx, y0 + bandh); a:draw_stop()
  a:new_event(); a:append('{\\an7\\pos(0,0)\\bord0\\4a&HFF&\\blur0\\shad0\\1c&H1C1E9B&}')
  a:draw_start(); a:move_to(fx + slant + wv, y0); a:line_to(x0 + bw, y0); a:line_to(fx + wv + wc, y0 + bandh); a:line_to(fx + wv, y0 + bandh); a:draw_stop()
  a:new_event(); a:pos(x0 + PAD * k, y0 + 14 * k)
  a:append('{\\an7\\fnSong Myung' .. fs(30) .. '\\b0\\1c&HDBEAF4&\\bord0\\4a&HFF&\\blur0}틀음 {\\fnMalgun Gothic\\1c&HA3AEB7&' .. fs(18) .. '}단축키  ·  F1 또는 Esc로 닫기')
  local col_w = (design_w - 2 * PAD) / 2
  for c, secs in ipairs({ left, right }) do
    local sx = x0 + (PAD + (c - 1) * col_w) * k
    local y = TOP
    for _, i in ipairs(secs) do
      local sec = HELP[i]
      a:new_event(); a:pos(sx, y0 + y * k)
      a:append('{\\an7\\fnMalgun Gothic' .. fs(19) .. '\\b1\\1c&HDBEAF4&\\bord0\\4a&HFF&\\blur0}' .. sec[1])
      -- 절 제목 아래 금 가는 선
      a:new_event(); a:append('{\\an7\\pos(0,0)\\bord0\\4a&HFF&\\blur0\\shad0\\1c&H2C7BA4&\\1a&H60&}')
      a:draw_start(); a:rect_cw(sx, y0 + (y + HEAD - 6) * k, sx + (col_w - 24) * k, y0 + (y + HEAD - 6) * k + math.max(1, k)); a:draw_stop()
      y = y + HEAD
      for _, row in ipairs(sec[2]) do
        a:new_event(); a:pos(sx, y0 + y * k)
        a:append('{\\an7\\fnMalgun Gothic' .. fs(17) .. '\\b1\\1c&HDBEAF4&\\bord0\\4a&HFF&\\blur0}' .. row[1] .. '{\\b0\\1c&HA3AEB7&}   ' .. row[2])
        y = y + ROW
      end
      y = y + GAP
    end
  end
  overlay.res_x, overlay.res_y = w, h
  overlay.data = a.text
  overlay:update()
end

local function toggle_help()
  help_on = not help_on
  if help_on then
    render_help()
    mp.add_forced_key_binding('ESC', 'hongrangi-help-close', function() if help_on then toggle_help() end end)
  else
    overlay:remove()
    mp.remove_key_binding('hongrangi-help-close')
  end
end
mp.add_key_binding(nil, 'help', toggle_help)
mp.observe_property('osd-dimensions', 'native', function() if help_on then render_help() end end)

-- 도구 > 설정 폴더 열기: 내 설정 파일(user.conf)을 탐색기에서 선택해 보여준다
-- (설치판은 %APPDATA%\HongrangiPlayer, 휴대용은 portable_config. 둘 다 ~~/ 가 그 폴더)
mp.add_key_binding(nil, 'open-settings', function()
  local utils = require 'mp.utils'
  local user = mp.command_native({ 'expand-path', '~~/user.conf' }):gsub('/', '\\')
  local target = utils.file_info(user) and { 'explorer', '/select,', user } or { 'explorer', mp.command_native({ 'expand-path', '~~/' }):gsub('/', '\\') }
  mp.command_native_async({ name = 'subprocess', args = target, playback_only = false, detach = true }, function() end)
end)

-- 도구 > 기본 플레이어로 설정: Windows 설정의 틀음 기본 앱 화면을 연다
-- (Windows 는 기본 앱을 사용자가 직접 고르게 한다. 설치판이 아니면 기본 앱 첫 화면)
mp.add_key_binding(nil, 'set-default', function()
  local installed = os.getenv('HONGRANGI_APPDIR') and require('mp.utils').file_info(os.getenv('HONGRANGI_APPDIR') .. '\\installed.ini')
  local uri = installed and 'ms-settings:defaultapps?registeredAppMachine=HongrangiPlayer' or 'ms-settings:defaultapps'
  mp.command_native_async({ name = 'subprocess', args = { 'explorer', uri }, playback_only = false, detach = true }, function() end)
  mp.osd_message('Windows 설정에서 .mp4 같은 파일 형식을 눌러 틀음을 고르세요', 5)
end)

-- 스크린샷 폴더: 기본값은 「사진\틀음」. 이전 판의 「사진\홍랑이 플레이어」 폴더가 이미 있으면 그 폴더를 계속 쓴다(옮기지 않음).
-- 사용자가 user.conf 등에서 직접 정한 값(기본값과 다른 값)은 건드리지 않는다
local SHOT_NEW, SHOT_OLD = '~/Pictures/틀음', '~/Pictures/홍랑이 플레이어'
local function shot_pick(cur, old_abs)
  if cur ~= SHOT_NEW then return nil end
  local info = require('mp.utils').file_info(old_abs)
  if info and info.is_dir then return old_abs end
  return nil
end
do
  local to = shot_pick(mp.get_property('screenshot-directory', ''), mp.command_native({ 'expand-path', SHOT_OLD }))
  if to then mp.set_property('screenshot-directory', to) end
end
-- 시험용: script-message-to hongrangi shot-pick <현재 값> <이전 폴더 절대 경로> <결과 파일>  (결과: 바꿀 값, 안 바꾸면 빈 줄)
mp.register_script_message('shot-pick', function(cur, old_abs, out)
  local f = io.open(out, 'wb'); if f then f:write(shot_pick(cur, old_abs) or ''); f:close() end
end)

-- 이어보기 안내: watch-later 위치에서 시작했으면 알려준다
mp.register_event('file-loaded', function()
  local start = mp.get_property_number('time-pos', 0)
  if start and start > 5 then
    local s = math.floor(start)
    mp.osd_message(string.format('이어보기  %d:%02d:%02d 부터 재생', math.floor(s / 3600), math.floor((s % 3600) / 60), s % 60), 2.5)
  end
end)

-- 상태 메시지 한국어화
local speed_seen = false
mp.observe_property('speed', 'number', function(_, v)
  if not speed_seen then speed_seen = true; return end
  if v then mp.osd_message(math.abs(v - 1) < 0.001 and '원래 속도' or string.format('배속 %.2fx', v), 1) end
end)
mp.observe_property('ab-loop-a', 'native', function(_, v)
  local b = mp.get_property_native('ab-loop-b')
  if v ~= 'no' and v ~= nil and (b == 'no' or b == nil) then mp.osd_message('구간 반복: 시작점 A 지정', 1.2) end
end)
mp.observe_property('ab-loop-b', 'native', function(_, v)
  if v ~= 'no' and v ~= nil then mp.osd_message('구간 반복: A ↔ B 반복 중  (L 한 번 더 누르면 해제)', 1.8)
  elseif mp.get_property_native('ab-loop-a') == 'no' then end
end)
mp.observe_property('sub-delay', 'number', function(_, v)
  if v and math.abs(v) > 0.0001 then mp.osd_message(string.format('자막 싱크 %+.1f초', v), 1) end
end)
mp.observe_property('audio-delay', 'number', function(_, v)
  if v and math.abs(v) > 0.0001 then mp.osd_message(string.format('소리 싱크 %+.2f초', v), 1) end
end)

