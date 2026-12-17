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
    {'F6', '장면 북마크 목록'}, {'Ctrl + B', '지금 위치 북마크 추가'}, {'F4', '단축키 설정'}, {'F8', '빠른 조절'} }},
}

local page=1
local function render_help()
  local w,h=mp.get_osd_size()
  if not w or w<=1 or h<=1 then return end
  local a=assdraw.ass_new()
  local k=math.min((w-14)/516,(h-14)/454,1.55)
  if k<=0 then return end
  local x,y=(w-516*k)/2,(h-454*k)/2
  local function rect(ax,ay,bx,by,c,r)
    a:new_event();a:pos(x,y)
    a:append('{\\an7\\bord0\\shad0\\blur0\\1c&H'..c..'&}')
    a:draw_start();a:round_rect_cw(ax*k,ay*k,bx*k,by*k,r*k);a:draw_stop()
  end
  local function label(ax,ay,t,size,c,align,bold)
    a:new_event();a:pos(x+ax*k,y+ay*k)
    a:append(string.format('{\\an%d\\bord0\\shad0\\blur0\\fnMalgun Gothic\\fs%.1f\\b%d\\1c&H%s&}%s',align or 4,size*k,bold and 1 or 0,c,t))
  end
  local light,dim,accent='E8F6FF','CAB9AB','77AAFF'
  rect(0,0,516,454,'1D1410',14)
  label(24,32,'단축키    /    '..HELP[page][1],23,light,4,true)
  label(486,32,page..'   /   '..#HELP,17,accent,6,true)
  for i,row in ipairs(HELP[page][2]) do
    local top=65+33*(i-1)
    if i%2==1 then rect(16,top,500,top+32,'362B21',5) end
    label(28,top+16,row[1],17,accent,4,true)
    label(242,top+16,row[2],17.5,light)
  end
  label(26,425,'←  →   분류 이동         1 ~ 5   바로 가기         Esc   닫기',16,dim)
  overlay.res_x,overlay.res_y,overlay.z=w,h,4500
  overlay.data=a.text;overlay:update()
end
local function show(n)
  page=(n-1)%#HELP+1
  render_help()
end
local function close_help()
  if not help_on then return end
  help_on=false
  overlay:remove()
  for _,key in ipairs({'ESC','LEFT','RIGHT','1','2','3','4','5','MBTN_LEFT'}) do
    mp.remove_key_binding('hr-help-'..key)
  end
end
local function toggle_help()
  if help_on then close_help();return end
  mp.commandv('script-message-to','hongrangi_quick','close-quick')
  help_on=true;show(1)
  local function bind(key,fn) mp.add_forced_key_binding(key,'hr-help-'..key,fn) end
  bind('ESC',close_help)
  bind('MBTN_LEFT',close_help)
  bind('LEFT',function() show(page-1) end)
  bind('RIGHT',function() show(page+1) end)
  for i=1,#HELP do bind(tostring(i),function() show(i) end) end
end
mp.register_script_message('close-help',close_help)
mp.register_event('start-file',close_help)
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
  if v ~= 'no' and v ~= nil then mp.osd_message('구간 반복: A ↔ B 반복 중  (역슬래시로 해제)', 1.8)
  elseif mp.get_property_native('ab-loop-a') == 'no' then end
end)
mp.observe_property('sub-delay', 'number', function(_, v)
  if v and math.abs(v) > 0.0001 then mp.osd_message(string.format('자막 싱크 %+.1f초', v), 1) end
end)
mp.observe_property('audio-delay', 'number', function(_, v)
  if v and math.abs(v) > 0.0001 then mp.osd_message(string.format('소리 싱크 %+.2f초', v), 1) end
end)
