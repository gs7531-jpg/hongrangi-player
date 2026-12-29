-- 홍랑이 플레이어: 단축키 도움말(F1), 이어보기 안내, 상태 메시지 한국어화
local mp = require 'mp'
local assdraw = require 'mp.assdraw'

local help_on = false
local overlay = mp.create_osd_overlay('ass-events')

local HELP = {
  {'재생과 이동', {
    {'Space', '재생 / 일시정지'}, {'Enter · 더블클릭', '전체 화면'}, {'← / →', '10초 이동'},
    {'Ctrl / Shift + ← →', '1분 / 5분 이동'}, {'G', '시간 입력 · ±초 이동'}, {', / .', '한 프레임 이동'}, {'PgUp / PgDn', '이전 / 다음 파일'},
    {'[  ]  ＼', '구간 반복 시작 / 끝 / 해제'}, {'Alt + [ ] { }', '구간 양끝을 한 프레임씩 조정'}, {'Q · Ctrl+W', '종료 (위치 기억)'} }},
  {'배속과 소리', {
    {'C / X / Z', '빠르게 / 느리게 / 원래대로'}, {'↑ / ↓ · 휠', '볼륨'}, {'M', '음소거'}, {'F7', '소리 고르기 · 대사 · 밤에 보기'},
    {'F10','10밴드 이퀄라이저'}, {'Ctrl + ↑ / ↓ · ?', '소리 싱크 · 초기화'}, {'F8', '배속 · 소리 · 화면 조절'},
    {'F9 → 소리', '오디오 트랙 · 출력 장치'}, {'F10에서 ← → / ↑ ↓', '주파수 선택 / 세기 조절'}, {'F10에서 0 · Ctrl + S','한 밴드 초기화 · 설정 저장'} }},
  {'자막 맞추기', {
    {'Alt + S / Alt + O', '자막 선택 / 자막 파일 열기'}, {'V', '자막 보이기 / 숨기기'}, {'Alt + ← / →', '0.1초 빠르게 / 느리게'},
    {'> / < · /', '0.5초 빠르게 / 느리게 · 초기화'}, {'Alt + ↑ / ↓', '자막 위치'}, {'Alt + = / -', '자막 크기'},
    {'Ctrl + Alt + S', '이 영상의 싱크 기억'}, {'Alt + D / Alt + V', '보조 자막 선택 / 표시 전환'},
    {'Ctrl + Alt + ← / →', '보조 자막 싱크'}, {'Ctrl + Alt + /', '보조 자막 싱크 초기화'} }},
  {'파일과 목록', {
    {'Ctrl + O', '파일 열기 (여러 개 가능)'}, {'Ctrl + Shift + O', '폴더 열기'}, {'Ctrl + U', '주소 붙여넣기'}, {'F2 / F3', '재생목록 / 폴더 탐색'},
    {'F5', '재생목록 저장 · 열기'}, {'Ctrl + J', '최근 재생 관리'}, {'Ctrl + Shift + J','목록 숨기기 · 기록 중단'},
    {'F6 / Ctrl + B', '북마크 목록 / 추가'}, {'재생 막대 위 파란 표식', '저장한 장면으로 이동'}, {'오른쪽 클릭', '전체 메뉴'} }},
  {'화면과 도구', {
    {'F4 / F9', '단축키 설정 / 재생 도구'}, {'P / Ctrl + T','미니 모드 / 항상 위'}, {'A / R', '화면 비율 / 90도 회전'}, {'Ctrl + F6~F10', '비율 선택'},
    {'+ / − / 0','화면 확대 · 축소 · 원래대로'},{'Alt + Shift + 방향키','확대한 화면 · 360° 시야 이동'}, {'Ctrl + Enter / Ctrl + R','화면 채우기 / 화면 설정 초기화'},
    {'Tab · Ctrl + H', '재생 정보 · 하드웨어 가속'}, {'Ctrl + Alt + H', '4K 화질 설정 복원'}, {'Shift+B / Shift+N','절전 / 고화질 모드'} }},
  {'자막과 화면 도구', {
    {'Alt + E', '자막 탐색기'}, {'Ctrl + F', '탐색기에서 대사 찾기'}, {'↑ / ↓ · Enter', '대사 선택 · 해당 시점으로'},
    {'Ctrl + , / .', '이전 / 다음 대사'}, {'Alt + R', '현재 대사 반복 · 해제'}, {'Ctrl (+ Shift) + E', '화면 저장 (자막 없이 저장)'},
    {'Ctrl (+ Shift) + X', '영상 자르기 (반복 구간 바로 저장)'}, {'Ctrl + G','연속 저장 · 이미지 형식 선택'},
    {'Alt + T / Alt + K','주 자막 읽기 / 말 없는 곳 빨리'}, {'Ctrl + Alt + V','360° 보기 · Alt로 드래그'} }},
}
local helpHits,hot={},nil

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
  helpHits={}
  local function chip(id,ax,ay,width,t,on)
    helpHits[#helpHits+1]={id=id,x=x+ax*k,y=y+ay*k,r=x+(ax+width)*k,b=y+(ay+34)*k}
    rect(ax,ay,ax+width,ay+34,on and accent or (hot==id and '624D3B' or '3A2E23'),7)
    label(ax+width/2,ay+17,t,id=='edit' and 15 or 19,on and '1D1410' or light,5,true)
  end
  label(24,32,'단축키    /    '..HELP[page][1],22,light,4,true)
  label(448,32,'Esc',15,dim,6)
  chip('exit',463,15,37,'×')
  for i,row in ipairs(HELP[page][2]) do
    local top=65+33*(i-1)
    if i%2==1 then rect(16,top,500,top+32,'362B21',5) end
    label(28,top+16,row[1],17,accent,4,true)
    label(242,top+16,row[2],17.5,light)
  end
  chip('prev',16,407,37,'‹')
  for i=1,#HELP do chip(i,16+43*i,407,37,tostring(i),i==page) end
  chip('next',317,407,37,'›')
  chip('edit',369,407,131,'단축키 설정  F4')
  overlay.res_x,overlay.res_y,overlay.z=w,h,4500
  overlay.data=a.text;overlay:update()
end
local function show(n)
  page=(n-1)%#HELP+1
  mp.set_property_number("user-data/teureum/help-page",page)
  render_help()
end
local function close_help()
  if not help_on then return end
  help_on=false;hot=nil;helpHits={}
  mp.set_property_number("user-data/teureum/help-page",0)
  if mp.get_property_native("user-data/teureum/panel")=="help" then mp.set_property_native("user-data/teureum/panel",false) end
  overlay:remove()
  for _,key in ipairs({'ESC','LEFT','RIGHT','1','2','3','4','5','6','MBTN_LEFT','WHEEL_UP','WHEEL_DOWN','MBTN_RIGHT','MBTN_LEFT_DBL'}) do
    mp.remove_key_binding('hr-help-'..key)
  end
end
local function helpAt()
  local m=mp.get_property_native('mouse-pos')
  if not m or not m.hover then return end
  for _,b in ipairs(helpHits) do
    if m.x>=b.x and m.x<=b.r and m.y>=b.y and m.y<=b.b then return b.id end
  end
end
mp.observe_property('mouse-pos','native',function()
  if not help_on then return end
  local id=helpAt()
  if id~=hot then hot=id;render_help() end
end)
local function clickHelp()
  local id=helpAt()
  if id=='next' then show(page+1)
  elseif id=='prev' then show(page-1)
  elseif type(id)=='number' then show(id)
  elseif id=='edit' then close_help();mp.commandv('script-binding','hongrangi_keys/settings')
  else close_help() end
end
local function toggle_help()
  if help_on then close_help();return end
  mp.commandv('script-message-to','hongrangi_quick','close-quick')
  mp.commandv('script-message-to','uosc','close-menu')
  mp.commandv('script-message-to','hongrangi_tools','close-jump')
  mp.set_property('user-data/teureum/panel','help')
  help_on=true;show(1)
  local function bind(key,fn) mp.add_forced_key_binding(key,'hr-help-'..key,fn) end
  bind('ESC',close_help)
  bind('MBTN_LEFT',clickHelp)
  bind('MBTN_RIGHT',close_help)
  bind('MBTN_LEFT_DBL',function()end)
  bind('WHEEL_UP',function()show(page-1)end)
  bind('WHEEL_DOWN',function()show(page+1)end)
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
