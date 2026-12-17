-- 틀음 1.6: 소리 고르기 (10밴드 EQ · 프리셋 · 대사 또렷하게 · 밤에 보기)
--  · 엔진 안의 ffmpeg 소리 필터(equalizer, highpass, dynaudnorm, loudnorm, alimiter)만 쓴다. 따로 받는 것 없음.
--  · 세 가지는 서로 따로 켜고 끈다 (EQ 는 하나만 고름). 켜 둔 상태는 플레이어를 끌 때까지 다음 파일에도 이어진다.
--  · 필터에는 이름표(hr_eq, hr_voice, hr_night)를 붙여서, 사용자가 따로 넣은 소리 필터는 건드리지 않는다.
local mp = require 'mp'
local utils = require 'mp.utils'

local MENU_TYPE = 'hongrangi_sound'
local DUMP = mp.get_opt('hs-dump')                                    -- 시험용: 마지막 메뉴 JSON 을 이 경로에 적는다


-- Ten band graphic equalizer. Sliders persist only when the user chooses Save.
local draw=require 'mp.assdraw'
local freq={31,62,125,250,500,1000,2000,4000,8000,16000}
local labels={'31','62','125','250','500','1k','2k','4k','8k','16k'}
local levels={0,0,0,0,0,0,0,0,0,0}
local config=mp.command_native({'expand-path','~~/equalizer.json'})
local function readLevels(path)
  local f=io.open(path,'rb')
  if not f then return nil end
  local json=f:read(1025)
  f:close()
  if not json or #json>1024 then return nil end
  local t=utils.parse_json(json)
  if type(t)~='table' or #t~=10 then return nil end
  for i=1,10 do
    if type(t[i])~='number' or math.abs(t[i])>12 or t[i]~=math.floor(t[i]) then return nil end
  end
  return t
end
local function writeLevels()
  local tmp=config..'.'..mp.get_property('pid')..'.tmp'
  local prev=config..'.'..mp.get_property('pid')..'.prev'
  local had=utils.file_info(config)
  if had and not readLevels(config) then return false end
  local f=io.open(tmp,'wb')
  if not f then return false end
  local ok=f:write(utils.format_json(levels))
  local flushed=f:close()
  if not ok or not flushed or not readLevels(tmp) then os.remove(tmp);return false end
  if had then
    if utils.file_info(prev) then os.remove(tmp);return false end
    if not os.rename(config,prev) then os.remove(tmp);return false end
  end
  if not os.rename(tmp,config) then
    if had then os.rename(prev,config) end
    os.remove(tmp);return false
  end
  if had then os.remove(prev) end
  return true
end
levels=readLevels(config) or levels
local function custom()
  local parts={}
  for i,f in ipairs(freq) do
    if levels[i]~=0 then
      parts[#parts+1]=string.format('equalizer=f=%d:t=q:w=1.4:g=%d',f,levels[i])
    end
  end
  return {id='custom',title='직접 조절',graph=table.concat(parts,',')}
end
local openEq,closeEq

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
local VOICE_GRAPH = 'aformat=sample_fmts=fltp,highpass=f=90,equalizer=f=250:t=q:w=1:g=-3,equalizer=f=2800:t=q:w=1.2:g=5,dynaudnorm=f=200:g=7:p=0.9:m=5,alimiter=limit=0.95:level=0:latency=1'
-- EQ 로 올린 소리가 큰 영상에서 0 dBFS 를 넘어 깨지지 않게, 모든 EQ 뒤에 붙이는 한도 장치. level=0 : 자동 음량 되돌림 끔
local EQ_LIMIT = ',alimiter=limit=0.75:level=0:latency=1'
local NIGHT_GRAPH = 'loudnorm=I=-23:LRA=5:TP=-4,aresample=48000,alimiter=limit=0.6:level=0:latency=1'

local state = { eq = nil, voice = false, night = false }
local menu_open = false

local function eq_by_id(id) if id=='custom' then return custom() end;for _, p in ipairs(EQ_PRESETS) do if p.id == id then return p end end end

local function lavfi(label, graph)
  return { name = 'lavfi', label = label, enabled = true, params = { graph = graph } }
end

-- 지금 필터 목록에서 우리 것(등록한 세 이름표)만 빼고, 켜진 것을 정해진 순서로 뒤에 붙인다
local function apply()
  local cur = mp.get_property_native('af') or {}
  local out = {}
  for _, f in ipairs(cur) do
    if f.label~='hr_eq' and f.label~='hr_night' and f.label~='hr_voice' then out[#out + 1] = f end
  end
  local p = eq_by_id(state.eq)
  if p and p.graph~='' then out[#out + 1] = lavfi('hr_eq', 'aformat=sample_fmts=fltp,' .. p.graph .. EQ_LIMIT) end
  if state.voice then out[#out + 1] = lavfi('hr_voice', VOICE_GRAPH) end
  if state.night then out[#out + 1] = lavfi('hr_night', NIGHT_GRAPH) end
  local ok = mp.set_property_native('af', out)
  return ok
end


local eq=mp.create_osd_overlay('ass-events')
local panelKey='user-data/teureum/panel'
local active,selected,hot,drag,bindings,hits=false,6,nil,nil,{},{}
local tx,ty,scale=0,0,1
local message,expiry
local function render()
  if not active then return end
  local w,h=mp.get_osd_size()
  if not h or w<80 or h<80 then return end
  scale=math.min(1.55,(w-18)/584,(h-20)/346)
  tx,ty=(w-584*scale)/2,(h-346*scale)/2
  local a=draw.ass_new()
  local gold,white,dim='77AAFF','F3F8FF','D0C1B6'
  local function rect(x,y,r,b,c,radius)
    a:new_event();a:pos(tx,ty);a:append('{\\an7\\bord0\\blur0\\shad0\\1c&H'..c..'&}')
    a:draw_start()
    a:round_rect_cw(x*scale,y*scale,r*scale,b*scale,(radius or 2)*scale)
    a:draw_stop()
  end
  local function text(x,y,t,fs,c,an,bold)
    a:new_event();a:pos(tx+x*scale,ty+y*scale)
    a:append(string.format('{\\an%d\\q2\\bord0\\shad0\\blur0\\fnMalgun Gothic\\fs%.2f\\b%d\\1c&H%s&}%s',an or 5,fs*scale,bold and 1 or 0,c,t))
  end
  hits={}
  local function hit(id,x,y,r,b)
    hits[#hits+1]={id=id,l=x,t=y,r=r,b=b}
  end
  local function button(id,x,y,r,b,label,accent)
    hit(id,x,y,r,b)
    rect(x,y,r,b,accent and (hot==id and '98CEFF' or gold) or (hot==id and '604932' or '392E24'),7)
    text((x+r)/2,(y+b)/2,label,17,accent and '231D17' or white,5,true)
  end
  rect(0,0,584,346,'1D1510',16)
  text(22,30,'이퀄라이저',23,white,4,true)
  text(155,31,'10밴드  ·  Hz',15,dim,4)
  local on=state.eq=='custom'
  text(519,31,on and '직접 조절 중' or '직접 조절 꺼짐',16,on and gold or dim,6,true)
  button('close',530,12,566,48,'×')
  for _,tick in ipairs({-12,-6,0,6,12}) do
    local y=157-tick*6
    text(40,y,tick>0 and '+'..tick or tostring(tick),14,dim,6,tick==0)
    rect(51,y-.6,563,y+.6,tick==0 and '605146' or '362C25',.3)
  end
  text(40,65,'dB',14,dim,6)
  for i=1,10 do
    local x,v=78+(i-1)*51,levels[i]
    local y=157-v*6
    local sel=i==selected or i==hot
    local c=sel and gold or (on and 'E3B384' or dim)
    hit(i,x-23,73,x+23,240)
    rect(x-2,84,x+2,230,'605146',2)
    if v~=0 then rect(x-2.5,math.min(y,157),x+2.5,math.max(y,157),c,2) end
    if sel then rect(x-12,y-9,x+12,y+9,'493328',9) end
    rect(x-9,y-5,x+9,y+5,c,5)
    text(x,64,(v==0 and '0' or string.format('%+d',v)),16,c,5,true)
    text(x,252,labels[i],16,sel and gold or white,5,true)
  end
  button('bypass',20,275,144,311,on and 'EQ 끄기' or 'EQ 켜기')
  button('clear',151,275,275,311,'평탄하게')
  button('recall',282,275,418,311,'불러오기')
  button('save',425,275,564,311,'내 설정 저장',true)
  text(292,328,message or '← →  주파수     ↑ ↓  조절     0  한 밴드 초기화     Esc  닫기',14,message and gold or dim)
  eq.res_x,eq.res_y,eq.z,eq.data=w,h,4550,a.text;eq:update()
end
local function status(s)
  message=s
  if expiry then expiry:kill() end
  expiry=mp.add_timeout(2.2,function()message=nil;render()end)
  render()
end
local function locate()
  local p=mp.get_property_native('mouse-pos')
  if not p or not p.hover then return end
  local x,y=(p.x-tx)/scale,(p.y-ty)/scale
  for _,e in ipairs(hits) do
    if x>=e.l and x<=e.r and y>=e.t and y<=e.b then return e.id,y end
  end
  return nil,y
end
local deferred
local function commit()
  if deferred then deferred:kill();deferred=nil end
  if not apply() then status('현재 소리에 필터를 적용할 수 없습니다') end
  render()
end
local function setBand(i,v,throttle)
  local x=math.max(-12,math.min(12,math.floor(v+.5)))
  selected=i
  if levels[i]==x and state.eq=='custom' then render();return end
  levels[i]=x;state.eq='custom';message=nil
  if throttle then
    if not deferred then deferred=mp.add_timeout(.09,commit) end
    render()
  else commit() end
end
local function action(id)
  if id=='bypass' then
    if state.eq=='custom' then state.eq=nil else state.eq='custom' end
    commit()
  elseif id=='clear' then
    for i=1,10 do levels[i]=0 end
    state.eq='custom';commit();status('모든 밴드를 0 dB로 돌렸습니다')
  elseif id=='save' then
    status(writeLevels() and '이 컴퓨터에 10밴드 설정을 저장했습니다' or '저장하지 못했습니다. 기존 설정과 폴더를 확인하세요.')
  elseif id=='recall' then
    local v=readLevels(config)
    if v then levels=v;state.eq='custom';commit();status('저장한 설정을 적용했습니다')
    else status('불러올 설정이 없습니다') end
  elseif id=='close' or not id then closeEq() end
end
local function click(e)
  local id,y=locate()
  if e.event=='down' and type(id)=='number' then
    drag=id;setBand(id,(157-y)/6,true)
  elseif e.event=='up' or e.event=='press' then
    if not e.canceled then
      local band=drag or id
      if type(band)=='number' and y then setBand(band,(157-y)/6,false)
      elseif not drag then action(id) end
    end
    drag=nil
  end
end
closeEq=function()
  if not active then return end
  if deferred then commit() end
  if expiry then expiry:kill();expiry=nil end
  active=false;hot=nil;drag=nil;message=nil;eq:remove()
  if mp.get_property_native(panelKey)=='eq' then mp.set_property_native(panelKey,false) end
  for _,name in ipairs(bindings) do mp.remove_key_binding(name) end
  bindings={}
end
openEq=function()
  if active then closeEq();return end
  mp.commandv('script-message-to','uosc','close-menu')
  mp.commandv('script-message-to','hongrangi','close-help')
  mp.commandv('script-message-to','hongrangi_tools','close-jump')
  mp.commandv('script-message-to','hongrangi_quick','close-quick')
  active=true;mp.set_property(panelKey,'eq')
  local function bind(k,fn,opt)
    local name='eq-'..k
    bindings[#bindings+1]=name;mp.add_forced_key_binding(k,name,fn,opt)
  end
  local repeatable={repeatable=true}
  bind('LEFT',function()selected=(selected-2)%10+1;render()end,repeatable)
  bind('RIGHT',function()selected=selected%10+1;render()end,repeatable)
  bind('UP',function()setBand(selected,levels[selected]+1)end,repeatable)
  bind('DOWN',function()setBand(selected,levels[selected]-1)end,repeatable)
  bind('0',function()setBand(selected,0)end)
  bind('DEL',function()action('clear')end)
  bind('ENTER',function()action('bypass')end)
  bind('Ctrl+s',function()action('save')end)
  bind('Ctrl+o',function()action('recall')end)
  bind('ESC',closeEq);bind('MBTN_RIGHT',closeEq)
  bind('MBTN_LEFT',click,{complex=true})
  bind('MBTN_LEFT_DBL',function()end)
  for _,d in ipairs({-1,1}) do
    bind(d==1 and 'WHEEL_UP' or 'WHEEL_DOWN',function()
      local i=type(hot)=='number' and hot or selected
      setBand(i,levels[i]+d)
    end)
  end
  render()
end
mp.observe_property('mouse-pos','native',function()
  if not active then return end
  local id,y=locate()
  if drag and y then setBand(drag,(157-y)/6,true)
  elseif hot~=id then hot=id;render() end
end)
mp.observe_property('osd-dimensions','native',render)
mp.observe_property(panelKey,'native',function()
  if active and mp.get_property_native(panelKey)~='eq' then closeEq() end
end)
mp.observe_property('user-data/uosc/menu/type','native',function(_,v)
  if active and v and mp.get_property_native('user-data/uosc/menu/type') then closeEq() end
end)
mp.register_script_message('close-eq',closeEq)
mp.register_event('end-file',closeEq)
mp.add_key_binding(nil,'equalizer',openEq)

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
  items[#items+1]={title='10밴드 직접 조절',hint='F10',icon='tune',value={op='editor'},active=state.eq=='custom'}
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
  if v.op=='editor' then
    menu_open=false
    mp.commandv('script-message-to','uosc','close-menu',MENU_TYPE)
    mp.add_timeout(.08,openEq);return
  end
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
  closeEq()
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
  f:write(utils.format_json({ levels=levels, eq = state.eq or '', voice = state.voice, night = state.night, desc = describe() })); f:close()
end)

-- Local MP3 frames may depend on data from earlier frames (bit reservoir).
-- Decode a short lead-in for exact seeks, without changing the requested time.
mp.add_hook('on_preloaded',48,function()
  local path=mp.get_property('path','')
  if path:match('^%a:[/\\]') and mp.get_property('file-format')=='mp3'
      and mp.get_property_number('hr-seek-demuxer-offset')==0 then
    mp.set_property_number('file-local-options/hr-seek-demuxer-offset',.25)
  end
end)
