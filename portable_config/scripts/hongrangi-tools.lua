-- 틀음 · time, subtitle, video and capture controls. GPL-2.0-or-later
local mp=require 'mp'
local u=require 'mp.utils'
local draw=require 'mp.assdraw'
local panelKey='user-data/teureum/panel'
local function bind(name,fn) mp.add_key_binding(nil,name,fn) end
local function notify(text) mp.osd_message(text,1.6) end
local function command(name) mp.commandv('script-binding',name) end
local function num(name,def) return (mp.get_property_number(name,def or 0)) end
local function limit(v,lo,hi) return math.min(hi,math.max(lo,v)) end
local function ready()
  if mp.get_property_native('idle-active') or not mp.get_property('path') then notify('먼저 파일을 열어 주세요');return false end
  return true
end
local function timed()
  if not ready() then return false end
  if not mp.get_property_native('seekable') or num('duration')<=0 then notify('이 영상에서는 위치를 이동할 수 없습니다');return false end
  return true
end
local function stamp(t)
  local m=math.floor(math.max(0,t)*1000+.5)
  return string.format('%02d:%02d:%02d.%03d',math.floor(m/3600000),math.floor(m/60000)%60,math.floor(m/1000)%60,m%1000)
end
local function parse(s,start,duration)
  if type(s)~='string' or #s>18 then return nil end
  local sign=s:match('^[+-]')
  s=s:gsub('^[+-]','')
  local raw,frac=s:match('^([%d:]+)%.(%d+)$')
  if not raw then raw=s;frac='0' end
  if #frac>3 or not raw:match('^%d[%d:]*$') then return nil end
  local h,m,sec=raw:match('^(%d+):(%d%d?):(%d%d?)$')
  if not h then
    m,sec=raw:match('^(%d+):(%d%d?)$')
    if not m then
      if not raw:match('^%d+$') then return nil end
      sec=raw;m=0
    end
  end
  if (h and tonumber(m)>59) or (raw:find(':',1,true) and tonumber(sec)>59) then return nil end
  local value=(tonumber(h) or 0)*3600+tonumber(m)*60+tonumber(sec)+tonumber('0.'..frac)
  if sign then value=start+value*(sign=='+' and 1 or -1) end
  if value<0 or value>duration then return nil end
  return value
end
local jump=mp.create_osd_overlay('ass-events')
local editing,entries,keys,wasPaused,start,duration,buffer,selected,hot=false,{},{},false,0,0,'',true,nil
local function jumpClose(resume)
  if not editing then return end
  editing=false;hot=nil;jump:remove()
  for _,id in ipairs(keys) do mp.remove_key_binding(id) end
  keys,entries={},{}
  if mp.get_property_native(panelKey)=='jump' then mp.set_property_native(panelKey,false) end
  if resume and not wasPaused then mp.set_property_native('pause',false) end
end
local function render()
  if not editing then return end
  local w,h=mp.get_osd_size()
  if not h or h<=12 then return end
  local k=math.min((w-12)/392,(h-12)/336,1.33)
  if k<=0 then return end
  local x,y=(w-392*k)/2,(h-336*k)/2
  local a=draw.ass_new()
  local light,gold,dim='EFF8FF','77AAFF','C8B9AB'
  local function rect(l,t,r,b,c,rad)
    a:new_event();a:pos(x,y);a:append('{\\an7\\bord0\\shad0\\blur0\\1c&H'..c..'&}')
    a:draw_start();a:round_rect_cw(l*k,t*k,r*k,b*k,rad*k);a:draw_stop()
  end
  local function label(ax,ay,str,sz,c,an,bold)
    a:new_event();a:pos(x+ax*k,y+ay*k)
    a:append(string.format('{\\an%d\\q2\\bord0\\shad0\\blur0\\fnMalgun Gothic\\fs%.1f\\b%d\\1c&H%s&}%s',an or 5,sz*k,bold and 1 or 0,c,str))
  end
  entries={}
  local function button(id,l,t,width,caption,major)
    rect(l,t,l+width,t+36,major and (hot==id and '96C8FF' or gold) or (hot==id and '654D37' or '382C22'),6)
    entries[#entries+1]={id=id,l=x+l*k,t=y+t*k,r=x+(l+width)*k,b=y+(t+36)*k}
    label(l+width/2,t+18,caption,17,major and '211710' or light,5,true)
  end
  rect(0,0,392,336,'1D1410',16)
  label(22,28,'시간으로 이동',22,light,4,true)
  label(321,28,'G',14,dim)
  button('cancel',340,10,34,'×')
  local value=parse(buffer,start,duration)
  rect(18,56,374,105,selected and '553A2A' or '2C2119',8)
  label(30,80,buffer=='' and '00:00' or buffer,23,buffer=='' and dim or gold,4,true)
  label(363,80,'/  '..stamp(duration):sub(1,-5),14,dim,6)
  local guide=not value and buffer~='' and '이동할 수 있는 시간을 입력하세요' or
    (buffer:match('^[+-]') and value and ('이동 위치   '..stamp(value)) or '초 또는 시:분:초   ·   + / − 로 상대 이동')
  label(22,124,guide,14,not value and buffer~='' and '8687FD' or dim,4)
  local rows={{'1','2','3','erase'},{'4','5','6','+'},{'7','8','9','-'},{':','0','.','go'}}
  for i,row in ipairs(rows) do
    for j,id in ipairs(row) do
      button(id,18+(j-1)*91,143+(i-1)*43,83,({erase='←',go='이동', ['-']='−'})[id] or id,id=='go')
    end
  end
  jump.res_x,jump.res_y,jump.z,jump.data=w,h,4600,a.text;jump:update()
end
local function typekey(t)
  if not editing then return end
  if t=='cancel' then jumpClose(true);return end
  if t=='go' then
    local value=parse(buffer,start,duration)
    if not value then render();return end
    jumpClose(false)
    mp.commandv('seek',math.min(value,math.max(0,duration-.001)),'absolute+exact')
    if not wasPaused then mp.set_property_native('pause',false) end
    notify('이동  '..stamp(value));return
  end
  if selected then buffer='';selected=false end
  if t=='erase' then buffer=buffer:sub(1,-2)
  elseif t=='clear' then buffer=''
  elseif t=='+' or t=='-' then buffer=t..buffer:gsub('^[+-]','')
  elseif #buffer<14 then buffer=buffer..t end
  render()
end
local function hit()
  local p=mp.get_property_native('mouse-pos')
  if not p or not p.hover then return end
  for _,e in ipairs(entries) do
    if p.x>=e.l and p.x<=e.r and p.y>=e.t and p.y<=e.b then return e.id end
  end
end
local function openJump()
  if editing then jumpClose(true);return end
  if not timed() then return end
  mp.commandv('script-message-to','uosc','close-menu')
  mp.commandv('script-message-to','hongrangi','close-help')
  mp.commandv('script-message-to','hongrangi_quick','close-quick')
  wasPaused=mp.get_property_native('pause')
  mp.set_property_native('pause',true)
  start,duration=num('time-pos'),num('duration')
  selected,buffer,editing=true,stamp(start),true
  mp.set_property(panelKey,'jump')
  local function add(k,fn)
    local name='time-'..(#keys+1)
    keys[#keys+1]=name;mp.add_forced_key_binding(k,name,fn)
  end
  local function keymap(k,t) add(k,function() typekey(t) end) end
  for i=0,9 do keymap(tostring(i),tostring(i));keymap('KP'..i,tostring(i)) end
  for k,t in pairs({[':']=':', ['.']='.', [',']='.', ['+']='+',['=']='+',['-']='-',
    BS='erase',DEL='clear',ESC='cancel',ENTER='go',KP_ENTER='go',KP_DEC='.',MBTN_RIGHT='cancel'}) do keymap(k,t) end
  add('MBTN_LEFT',function() local t=hit();if t then typekey(t) end end)
  for _,k in ipairs({'SPACE','MBTN_LEFT_DBL','LEFT','RIGHT','UP','DOWN'}) do add(k,function()end) end
  render()
end
bind('jump',openJump)
mp.observe_property('mouse-pos','native',function()
  if editing then local h=hit();if hot~=h then hot=h;render() end end
end)
mp.observe_property('osd-dimensions','native',render)
mp.register_event('end-file',function() jumpClose(true) end)
mp.register_script_message('close-jump',function()jumpClose(true)end)

-- small, searchable uosc menus retain track names and user's native input methods
local menuid='teureum-options'
local callbacks={}
local function menu(title,rows,note)
  jumpClose(true)
  mp.commandv('script-message-to','hongrangi','close-help')
  mp.commandv('script-message-to','hongrangi_quick','close-quick')
  callbacks={}
  local function build(list)
    local items={}
    for i,r in ipairs(list) do
      local item={title=r[1],hint=r[2],active=r[4] or false,separator=r[5] or false,icon=r[6]}
      if type(r[3])=='table' then item.items=build(r[3])
      else
        callbacks[#callbacks+1]=r[3]
        item.value=#callbacks
      end
      items[i]=item
    end
    return items
  end
  local items=build(rows)
  local data={type=menuid,title=title,items=items,footnote=note,search_style='disabled',
              callback={mp.get_script_name(),'tool-event'}}
  mp.commandv('script-message-to','uosc','open-menu',u.format_json(data))
end
mp.register_script_message('tool-event',function(s)
  local ev=u.parse_json(s)
  if not ev or ev.type~='activate' then return end
  local fn=callbacks[ev.value]
  if fn then
    mp.commandv('script-message-to','uosc','close-menu',menuid)
    mp.add_timeout(.06,fn)
  end
end)
local function run(name)
  return function() command(name) end
end
local function speed()
  local rows={}
  for _,s in ipairs({.25,.5,.75,1,1.1,1.25,1.5,1.75,2,2.5,3,4}) do
    rows[#rows+1]={tostring(s)..'×',s==1 and '기본 속도' or '',function()mp.set_property_number('speed',s)end,math.abs(num('speed',1)-s)<.001}
  end
  menu('재생 속도',rows,'C / X   0.1씩 조절     Z   기본 속도')
end
bind('speed',speed)
local function secondary()
  if not ready() then return end
  local primary=mp.get_property_native('sid')
  local current=mp.get_property_native('secondary-sid')
  local rows={{'보조 자막 끄기','',function()
    mp.set_property('secondary-sid','no')
    notify('보조 자막을 껐습니다')
  end,not current or current=='no',true}}
  for _,track in ipairs(mp.get_property_native('track-list') or {}) do
    if track.type=='sub' and track.id~=primary then
      local id=track.id
      rows[#rows+1]={track.title or track.lang or ('자막 '..id),track.lang or track.codec or '',function()
        if not ready() then return end
        if not mp.get_property_native('sid') then
          mp.set_property_number('sid',id)
          mp.set_property_native('sub-visibility',true)
        elseif mp.get_property_number('sid')~=id then
          mp.set_property_number('secondary-sid',id)
          mp.set_property_native('secondary-sub-visibility',true)
          mp.set_property_native('sub-visibility',true)
          notify('보조 자막을 위에 표시합니다')
        end
      end,id==current}
    end
  end
  rows[#rows+1]={'자막 파일 열기','Alt+O',run('hongrangi_smi/load-subtitles')}
  menu('두 번째 자막',rows,'기본 자막은 아래에, 보조 자막은 위에 표시됩니다.')
end
bind('secondary',secondary)
local function adjustSecondary(d)
  if num('secondary-sid')<=0 then secondary();return end
  local val=d==0 and 0 or num('secondary-sub-delay')+d
  if mp.set_property_number('secondary-sub-delay',val) then notify(string.format('보조 자막 싱크  %+.1f초',val)) end
end
bind('sub2-earlier',function()adjustSecondary(-.1)end)
bind('sub2-later',function()adjustSecondary(.1)end)
bind('sub2-reset',function()adjustSecondary(0)end)

-- Capture original frames or composites without touching the clipboard.
local burst
local function finishBurst(note)
  if burst and burst.timer then burst.timer:kill() end
  burst=nil
  if note then notify(note) end
end
local function take(mode)
  if not ready() or num('vid')<=0 then notify('화면이 있는 영상을 열어 주세요');return false end
  local ok,err=mp.commandv('no-osd','screenshot',mode)
  if not ok then notify('화면 저장 실패 · 저장 경로를 확인하세요');return false end
  return true
end
local function snap(mode)
  if take(mode) then notify(mode=='video' and '원본 화면을 저장했습니다' or '자막 포함 화면을 저장했습니다') end
end
bind('snap',function()snap('subtitles')end)
bind('raw',function()snap('video')end)
local function series(n,spacing)
  if burst then finishBurst('연속 저장을 중지했습니다');return end
  if not ready() then return end
  if mp.get_property_native('pause') or mp.get_property_native('eof-reached') then notify('재생 중에 연속 저장을 시작하세요');return end
  local count=0
  local function tick()
    if not burst then return end
    if mp.get_property_native('pause') or mp.get_property_native('eof-reached') then finishBurst('연속 저장이 멈췄습니다');return end
    if not take('subtitles') then finishBurst();return end
    count=count+1
    if count>=n then finishBurst('화면 '..count..'장 저장 완료')
    else notify(string.format('연속 저장  %d / %d',count,n)) end
  end
  burst={timer=mp.add_periodic_timer(spacing,tick)}
  tick()
end
bind('burst',function()series(5,1)end)
mp.register_event('end-file',function()finishBurst()end)
local function capture()
  local rows={
    {'자막 포함 화면 저장','Ctrl+E',function()snap('subtitles')end},
    {'원본 화면 저장','Ctrl+Shift+E',function()snap('video')end,false,true},
    {'3장 연속 저장','0.5초 간격',function()series(3,.5)end},
    {'5장 연속 저장','1초 간격',function()series(5,1)end},
    {'10장 연속 저장','2초 간격',function()series(10,2)end},
    {'저장 형식',mp.get_property('screenshot-format','png'):upper(),function()
      local r={}
      for _,v in ipairs({'png','jpg','webp'}) do
        r[#r+1]={v:upper(),'',function()
          local ok=mp.set_property('screenshot-format',v)
          notify(ok and '저장 형식  '..v:upper() or '지원하지 않는 형식입니다')
        end,mp.get_property('screenshot-format')==v}
      end
      menu('화면 저장 형식',r,'이번 실행에 적용됩니다.')
    end}
  }
  if burst then table.insert(rows,1,{'연속 저장 중지','',function()finishBurst('연속 저장을 중지했습니다')end}) end
  menu('화면 저장',rows,'위치   '..mp.get_property('screenshot-directory','사진 / 틀음'))
end
bind('capture',capture)
local small
local function mini()
  if not ready() then return end
  if not small then
    if not mp.get_property_number('width') then notify('영상 파일에서 사용할 수 있습니다');return end
    small={top=mp.get_property_native('ontop'),fs=mp.get_property_native('fullscreen'),scale=num('current-window-scale',num('window-scale',1))}
    mp.set_property_native('fullscreen',false)
    mp.set_property_native('ontop',true)
    local s=math.min(480/num('dwidth',1280),300/num('dheight',720))
    mp.set_property_number('current-window-scale',s)
    notify('미니 모드  ·  P로 복귀')
  else
    mp.set_property_native('ontop',small.top or false)
    mp.set_property_number('current-window-scale',small.scale)
    if small.fs then mp.set_property_native('fullscreen',true) end
    small=nil;notify('일반 창으로 돌아왔습니다')
  end
end
bind('mini',mini)
mp.register_event('end-file',function()
  if small then
    mp.set_property_native('ontop',small.top or false)
    mp.set_property_number('current-window-scale',small.scale)
    if small.fs then mp.set_property_native('fullscreen',true) end
    small=nil
  end
end)
-- A perspective view of a monoscopic equirectangular frame. Keep other GPU
-- shaders, subtitle layout and the user's ordinary pan/zoom independent.
local panorama,closePan,panZoom
do
  local prefix='teureum-panorama/trm_'
  local state='user-data/teureum/panorama'
  local shader=u.join_path(os.getenv('HONGRANGI_APPDIR') or mp.command_native({'expand-path','~~/..'}),'portable_config/teureum-panorama.glsl')
  local fields={'yaw','pitch','fov'}
  local function read(key) return mp.get_property_native(key) or {} end
  local function setView(y,p,f,quiet)
    local v=panorama
    v.yaw,v.pitch,v.fov=(y+180)%360-180,limit(p,-85,85),limit(f,40,120)
    local opts=read('glsl-shader-opts')
    for _,k in ipairs(fields) do opts[prefix..k]=string.format('%.2f',v[k]) end
    if not mp.set_property_native('glsl-shader-opts',opts) then
      closePan();notify('360° 시야를 설정할 수 없습니다');return
    end
    mp.set_property_native(state,{yaw=v.yaw,pitch=v.pitch,fov=v.fov})
    if not quiet then
      mp.osd_message(string.format('360°   좌우 %+.0f°   위아래 %+.0f°   화각 %.0f°',v.yaw,v.pitch,v.fov),1)
    end
  end
  local drag
  local function move(_,pt)
    if not drag or not panorama then return end
    if not pt or not pt.hover then drag=nil;return end
    local width=mp.get_osd_size()
    local scale=panorama.fov/math.max(width,1)
    setView(drag.yaw+(drag.x-pt.x)*scale,drag.pitch+(pt.y-drag.y)*scale,panorama.fov,true)
  end
  local function begin(e)
    drag=nil
    if e.event~='down' or not panorama or mp.get_property_native(panelKey) or mp.get_property_native('user-data/uosc/menu/type') then return end
    local pt=mp.get_property_native('mouse-pos')
    if pt and pt.hover then drag={x=pt.x,y=pt.y,yaw=panorama.yaw,pitch=panorama.pitch} end
  end
  closePan=function()
    if not panorama then return end
    drag=nil;mp.unobserve_property(move);mp.remove_key_binding('panorama-drag')
    local list=read('glsl-shaders')
    for i=#list,1,-1 do if list[i]==shader then table.remove(list,i);break end end
    mp.set_property_native('glsl-shaders',list)
    local opts=read('glsl-shader-opts')
    for _,k in ipairs(fields) do opts[prefix..k]=panorama.old[k] end
    mp.set_property_native('glsl-shader-opts',opts)
    for k,value in pairs(panorama.before) do mp.set_property_native(k,value) end
    panorama=nil;mp.set_property_native(state,false)
  end
  local function toggle()
    if panorama then closePan();notify('일반 화면으로 돌아왔습니다');return end
    if not ready() then return end
    if num('vid')<=0 or mp.get_property('current-vo')~='gpu-next' or not u.file_info(shader) then
      notify('GPU 렌더러에서 360° 영상을 열어 주세요');return
    end
    local list,opts=read('glsl-shaders'),read('glsl-shader-opts')
    for _,path in ipairs(list) do
      if path==shader then notify('같은 셰이더가 이미 설정되어 있습니다');return end
    end
    list[#list+1]=shader
    if not mp.set_property_native('glsl-shaders',list) then notify('360° 보기를 시작하지 못했습니다');return end
    panorama={old={},before={}}
    for _,k in ipairs(fields) do panorama.old[k]=opts[prefix..k] end
    for k,v in pairs({['video-aspect-override']=16/9,['video-zoom']=0,['video-pan-x']=0,['video-pan-y']=0,['panscan']=0,['video-rotate']=0}) do
      panorama.before[k]=mp.get_property_native(k)
      mp.set_property_native(k,v)
    end
    mp.add_forced_key_binding('Alt+MBTN_LEFT','panorama-drag',begin,{complex=true})
    mp.observe_property('mouse-pos','native',move)
    setView(0,0,90,true)
    if panorama then mp.osd_message('360° 보기    Alt + 드래그  ·  Alt + Shift + 방향키\n+ / −  화각      0  정면      Ctrl + Alt + V  닫기',3) end
  end
  bind('panorama',toggle)
  mp.register_event('end-file',closePan)
  panZoom=function(d)
    if d==0 then setView(0,0,90) else setView(panorama.yaw,panorama.pitch,panorama.fov+(d>0 and -5 or 5)) end
  end
  local function pan(name,x,y)
    mp.add_key_binding(nil,'pan-'..name,function()
      if panorama then setView(panorama.yaw+x*10,panorama.pitch-y*10,panorama.fov)
      else mp.commandv('add',x~=0 and 'video-pan-x' or 'video-pan-y',(x+y)*.04) end
    end,{repeatable=true})
  end
  pan('left',-1,0);pan('right',1,0);pan('up',0,-1);pan('down',0,1)
end
local function videoReset()
  closePan()
  for _,key in ipairs({'video-zoom','video-pan-x','video-pan-y','video-rotate','panscan','brightness','contrast','gamma','saturation','hue','sharpen'}) do mp.set_property_number(key,0) end
  mp.set_property('video-aspect-override','no')
  notify('화면 비율, 회전, 위치와 색상을 초기화했습니다')
end
bind('reset-video',videoReset)
local function zoom(d)
  if panorama then panZoom(d);return end
  local v=d==0 and 0 or limit(num('video-zoom')+d,-1,3)
  mp.set_property_number('video-zoom',v)
  if v==0 then mp.set_property_number('video-pan-x',0);mp.set_property_number('video-pan-y',0) end
  notify(string.format('화면 크기  %d%%',math.floor(100*2^v+.5)))
end
bind('zoom-in',function()zoom(.125)end)
bind('zoom-out',function()zoom(-.125)end)
bind('zoom-reset',function()zoom(0)end)

-- Subtitle navigation. A local, read-only decoder converts legacy Korean encodings
-- and formats into UTF-8 rows. Only integer callback IDs can trigger a seek.
local cueMenu='teureum-cues'
local request=0
local selectedTrack,cueItems
local function primary()
  local id=num('sid')
  for _,t in ipairs(mp.get_property_native('track-list') or {}) do
    if t.type=='sub' and t.id==id then return t end
  end
end
local function subTime(sec)
  local factor=num('sub-speed',1)
  local fps=num('sub-fps',0)
  local base=num('container-fps')
  if fps>0 and base>0 then factor=factor*fps/base end
  return math.max(0,sec*factor+num('sub-delay'))
end
local function targetCue(t)
  local dur=num('duration')
  if not timed() or t<0 or t>=dur then notify('영상의 재생 범위를 벗어난 자막입니다');return end
  mp.set_property_native('sub-visibility',true)
  mp.commandv('seek',math.min(t+.002,dur-.001),'absolute+exact')
end
local function stepCue(n)
  if not timed() then return end
  if not primary() then notify('자막을 먼저 선택하세요  ·  Alt+S');return end
  mp.set_property_native('sub-visibility',true)
  local ok=mp.commandv('sub-seek',n)
  if not ok then notify('이 자막에서는 대사 이동을 사용할 수 없습니다') end
end
local function loopCue()
  if not timed() then return end
  local a,b=num('sub-start',-1),num('sub-end',-1)
  if a<0 or b<=a or b-a<.15 then notify('재생 중인 대사가 있을 때 사용할 수 있습니다');return end
  a=subTime(a)
  b=math.min(num('duration'),subTime(b))
  if b<=a then return end
  if math.abs(num('ab-loop-a',-1)-a)<.05 and math.abs(num('ab-loop-b',-1)-b)<.05 then
    command('hongrangi_loop/clear');return
  end
  mp.set_property('ab-loop-b','no')
  mp.set_property_number('ab-loop-a',a)
  mp.set_property_number('ab-loop-b',b)
  targetCue(a)
  notify('현재 대사 반복  ·  Alt+R로 해제')
end
bind('cue-next',function()stepCue(1)end)
bind('cue-prev',function()stepCue(-1)end)
bind('cue-loop',loopCue)
local function cuesFallback()
  menu('자막 이동',{
    {'현재 대사 다시 보기','',function()stepCue(0)end},
    {'이전 대사','Ctrl+,',function()stepCue(-1)end},
    {'다음 대사','Ctrl+.',function()stepCue(1)end},
    {'현재 대사 반복','Alt+R',loopCue},
    {'자막 파일 열기','Alt+O',run('hongrangi_smi/load-subtitles')}
  },'목록은 외부 SMI, SRT, ASS, SSA, WebVTT를 지원합니다.')
end
local function explorer()
  if mp.get_property_native('user-data/uosc/menu/type')==cueMenu then
    mp.commandv('script-message-to','uosc','close-menu',cueMenu);return
  end
  if not timed() then return end
  local tr=primary()
  if not tr then notify('자막을 먼저 선택하세요  ·  Alt+S');return end
  local path=tr['external-filename']
  if not path or not path:match('^%a:[/\\]') then cuesFallback();return end
  local helper=u.join_path(os.getenv('HONGRANGI_APPDIR') or mp.command_native({'expand-path','~~/..'}),'HongrangiSubtitles.exe')
  if not u.file_info(helper) then cuesFallback();return end
  jumpClose(true)
  mp.commandv('script-message-to','hongrangi','close-help')
  mp.commandv('script-message-to','hongrangi_quick','close-quick')
  mp.commandv('script-message-to','hongrangi_sound','close-eq')
  request=request+1
  local ticket=request
  mp.command_native_async({name='subprocess',playback_only=true,capture_stdout=true,capture_stderr=true,
      capture_size=9437184,args={helper,path}},function(ok,r)
    if request~=ticket or num('sid')~=tr.id or not mp.get_property('path') then return end
    if not ok or not r or r.status~=0 or not r.stdout or #r.stdout==0 then cuesFallback();return end
    local now,items,target=num('time-pos'),{},1
    cueItems={}
    selectedTrack=tr.id
    for a,b,text in r.stdout:gmatch('(%d+)\t(%d+)\t([^\r\n]+)') do
      local n=#items+1
      local sec=tonumber(a)*.001
      local t=subTime(sec)
      local mark=t<=now and subTime(tonumber(b)*.001)>now
      if t<=now then target=n end
      items[n]={title=text,hint=stamp(t):sub(1,-3),active=mark,value=n}
      cueItems[n]=sec
    end
    if #items==0 then cuesFallback();return end
    mp.set_property_number('user-data/teureum/cue-count',#items)
    local data={type=cueMenu,title='자막 탐색기   ·   '..#items..'개',selected_index=target,
        search_style='on_demand',items=items,callback={mp.get_script_name(),'select-cue'},
        footnote='Ctrl+F  검색      Enter  이동      Esc  닫기'}
    mp.commandv('script-message-to','uosc','open-menu',u.format_json(data))
  end)
end
bind('cues',explorer)
mp.register_script_message('select-cue',function(json)
  local ev=u.parse_json(json)
  if not ev or ev.type~='activate' then return end
  local sec=cueItems and cueItems[ev.value]
  mp.commandv('script-message-to','uosc','close-menu',cueMenu)
  if sec and num('sid')==selectedTrack then targetCue(subTime(sec)) end
end)
mp.register_event('end-file',function()
  request=request+1;cueItems=nil;selectedTrack=nil
  mp.set_property_number('user-data/teureum/cue-count',0)
  mp.commandv('script-message-to','uosc','close-menu',cueMenu)
end)
local function toggleSubtitles()
  local v=not mp.get_property_native('sub-visibility')
  mp.set_property_native('sub-visibility',v)
  mp.set_property_native('secondary-sub-visibility',v)
  notify(v and '자막 표시' or '자막 숨김')
end
bind('toggle-subs',toggleSubtitles)
bind('toggle-secondary',function()
  if num('secondary-sid')<=0 then secondary();return end
  mp.commandv('cycle','secondary-sub-visibility')
end)

-- Opt in separately for each file. Cancel a pending reading before speaking
-- a new cue. No network service, SSML, shell, audio file or saved transcript.
local narrating=false
do
  local state='user-data/teureum/narration'
  local helper=u.join_path(os.getenv('HONGRANGI_APPDIR') or mp.command_native({'expand-path','~~/..'}),'HongrangiSubtitles.exe')
  local job,last,timer,serial=nil,nil,nil,0
  local watch={'sub-text','sub-start','sub-visibility','sid','mute','volume','pause','seeking','eof-reached','audio-device','current-ao'}
  local function voiceEnv(text)
    -- This Windows engine does not pipe stdin_data. Keep the text out of
    -- process arguments and do not forward the parent's full environment.
    local env={'TEUREUM_VOICE_CUE='..text}
    for _,name in ipairs({'SystemRoot','WINDIR','TEMP','TMP','USERPROFILE','LOCALAPPDATA','APPDATA','ProgramData','ProgramFiles','CommonProgramFiles'}) do
      local v=os.getenv(name)
      if v then env[#env+1]=name..'='..v end
    end
    return env
  end
  local function status(s,lang,bytes,peak)
    mp.set_property_native(state,{status=s,lang=lang or '',bytes=tonumber(bytes) or 0,peak=tonumber(peak) or 0})
  end
  local function cancel()
    serial=serial+1
    if timer then timer:kill();timer=nil end
    if job then mp.abort_async_command(job);job=nil end
    last=nil
  end
  local changed,disable
  local function update()
    timer=nil
    if not narrating then return end
    local text=mp.get_property('sub-text',''):gsub('%c',' '):gsub('%s+',' '):match('^%s*(.-)%s*$')
    local key=num('sid')..':'..num('sub-start')..':'..text
    if last==key then return end
    cancel()
    if num('sid')<1 or text=='' then status('waiting');return end
    if #text>512 then
      local n=512
      while n>0 and text:byte(n+1)>=128 and text:byte(n+1)<192 do n=n-1 end
      text=text:sub(1,n)
    end
    local ao=mp.get_property('current-ao','')
    local choice=mp.get_property('ao','')
    local probe=ao=='null' or ao=='pcm' or choice:find('null',1,true) or choice:find('pcm',1,true)
    if not probe and (mp.get_property('audio-device','auto')~='auto' or
       (ao~='wasapi' and not (ao=='' and num('aid')<1 and (choice=='' or choice=='wasapi')))) then
      disable();notify('자막 읽기는 Windows 기본 소리 장치에서 사용할 수 있습니다');return
    end
    if mp.get_property('current-vo')=='null' then probe=true end
    local vol=math.floor(limit(num('volume',100),1,100))
    local rate=math.floor(limit(math.log(math.max(num('speed',1),.25))/math.log(2)*5+.5,-5,10))
    local ticket=serial
    last=key;status(probe and 'synthesizing' or 'reading')
    job=mp.command_native_async({name='subprocess',playback_only=true,env=voiceEnv(text),
      capture_stdout=true,capture_stderr=true,capture_size=512,
      args={helper,probe and '--probe-voice' or '--speak-voice',tostring(vol),tostring(rate)}},function(ok,r)
        if ticket~=serial then return end
        job=nil
        if not ok or not r or r.status~=0 then
          if r and r.killed_by_us then return end
          if r and r.status==11 then
            status('no-voice');notify('이 언어의 Windows 데스크톱 음성이 없습니다');return
          end
          disable();notify('자막 읽기를 중지했습니다 · Windows 음성 설정을 확인하세요');return
        end
        if probe then
          local lang,bytes,peak=(r.stdout or ''):match('^(%a+) (%d+) (%d+)')
          status('tested',lang,bytes,peak)
        else status('finished') end
    end)
  end
  changed=function(prop)
    if not narrating then return end
    if mp.get_property_native('mute') or num('volume',100)<=0 or mp.get_property_native('pause')
        or not mp.get_property_native('sub-visibility') or mp.get_property_native('seeking')
        or mp.get_property_native('eof-reached') then
      cancel();status('suspended');return
    end
    if prop=='audio-device' or prop=='current-ao' or (prop=='volume' and job) then cancel() end
    if timer then timer:kill() end
    timer=mp.add_timeout(.055,update)
  end
  disable=function()
    if not narrating then return end
    narrating=false;cancel();mp.unobserve_property(changed);mp.set_property_native(state,false)
  end
  bind('narrate',function()
    if narrating then disable();notify('자막 읽기 끔');return end
    if not ready() then return end
    if num('sid')<=0 then notify('읽을 자막을 먼저 선택하세요 · Alt+S');return end
    if not u.file_info(helper) then notify('자막 도구를 찾을 수 없습니다');return end
    narrating=true
    for _,key in ipairs(watch) do mp.observe_property(key,'native',changed) end
    mp.osd_message('이 파일의 주 자막 읽기  ·  Windows 기본 장치\n재생 중 소리와 자막을 켜면 읽습니다  ·  Alt+T로 끄기',3)
    changed()
  end)
  mp.register_event('end-file',disable)
  mp.register_event('seek',function() if narrating then cancel();status('suspended') end end)
  mp.register_event('playback-restart',function() changed() end)
end

-- 말 없는 곳 빨리 넘기기: 소리가 0.4초 넘게 조용하면 빠르게 감고, 말이 나오면 원래 속도로 돌아온다
local skipping,base,quick,from,saved,remember=false,nil,nil,nil,0,false
local skipFilter='hr_skip'
local function skipEnd()
  if not base then return end
  local now=num('time-pos',from)
  if from and now>from then saved=saved+(now-from)*(1/base-1/quick) end
  if math.abs(num('speed',1)-quick)<.001 then mp.set_property_number('speed',base) end
  base=nil;from=nil
end
-- 필터는 재생보다 앞서 읽는다. 그래서 찾은 시각을 적어 두고 재생이 그 자리에 왔을 때 바꾼다
local quiet={}
local function skipSeen(_,m)
  if not skipping or type(m)~='table' then return end
  local a,b=tonumber(m['lavfi.silence_start']),tonumber(m['lavfi.silence_end'])
  local last=quiet[#quiet]
  if a and (not last or a>last.a+.01) then
    if last and not last.b then last.b=(b and b>last.a and b<=a) and b or last.a end
    last={a=a};quiet[#quiet+1]=last;if #quiet>40 then table.remove(quiet,1) end end
  if b and last and not last.b and b>last.a then last.b=b end
end
local function skipAt(_,t)
  if not skipping or not t then return end
  local on=false
  for _,q in ipairs(quiet) do if t>=q.a+.12 and (not q.b or t<q.b-.15) then on=true end end
  if on and not base and not mp.get_property_native('pause') then
    base=num('speed',1);quick=limit(base*5,base,8);from=t
    if quick>base then mp.set_property_number('speed',quick) else base=nil end
  elseif not on and base then skipEnd() end
end
local function skipLost() skipEnd();quiet={} end
bind('skip-silence',function()
  if skipping then
    skipping=false;skipEnd();mp.unobserve_property(skipSeen);mp.unobserve_property(skipAt);quiet={};mp.commandv('af','remove','@'..skipFilter)
    if remember then mp.commandv('change-list','watch-later-options','append','speed') end
    notify(saved>=1 and string.format('말 없는 곳 빨리 넘기기 끔 · %d초 아낌',math.floor(saved+.5)) or '말 없는 곳 빨리 넘기기 끔');return
  end
  if not ready() then return end
  if num('aid')<1 then notify('소리가 없는 영상입니다');return end
  if not mp.commandv('af','pre','@'..skipFilter..':lavfi=[silencedetect=noise=-38dB:duration=0.4]') then notify('이 소리에서는 쓸 수 없습니다');return end
  -- 빨리 감는 중에 끄면 그 속도가 이어보기에 남으므로, 켜 둔 동안은 속도를 적지 않는다
  remember=false;for _,o in ipairs(mp.get_property_native('watch-later-options') or {}) do if o=='speed' then remember=true end end
  if remember then mp.commandv('change-list','watch-later-options','remove','speed') end
  skipping=true;saved=0;mp.observe_property('af-metadata/'..skipFilter,'native',skipSeen);mp.observe_property('time-pos','number',skipAt)
  mp.osd_message('말 없는 곳 빨리 넘기기  ·  Alt+K로 끄기',2.4)
end)
mp.register_event('seek',skipLost)
mp.register_event('end-file',skipLost)

local function hub()
  local loopactive=num('ab-loop-a',-1)>=0
  local aspect={}
  for _,pair in ipairs({{'원본','no'},{'4:3','4:3'},{'16:9','16:9'},{'1.85:1','1.85:1'},{'2.35:1','2.35:1'}}) do
    local name,value=pair[1],pair[2]
    aspect[#aspect+1]={name,'Ctrl+F'..(#aspect+6),function()mp.set_property('video-aspect-override',value)end}
  end
  menu('재생 도구',{
    {'시간으로 이동','G',openJump,false,false,'schedule'},
    {'재생 속도',string.format('%.2f×',num('speed',1)),speed,false,false,'speed'},
    {'말 없는 곳 빨리 넘기기','Alt+K',run('hongrangi_tools/skip-silence'),skipping,false,'fast_forward'},
    {'미니 모드','P',mini,small~=nil,false,'picture_in_picture_alt'},
    {'화면 저장','Ctrl+G',capture,false,true,'photo_camera'},
    {'영상 자르기','Ctrl+X',run('hongrangi_cut/open'),false,false,'content_cut'},
    {'영상 합치기','',run('hongrangi_cut/join'),false,false,'merge'},
    {'영상 나누기','',run('hongrangi_cut/split'),false,true,'call_split'},
    {'자막 탐색기','Alt+E',explorer,false,false,'search'},
    {'자막과 반복','',{
      {'자막 목록','Alt+S',run('uosc/subtitles')},
      {'두 번째 자막','Alt+D',secondary,num('secondary-sid')>0},
      {'이 파일의 자막 읽기','Alt+T',run('hongrangi_tools/narrate'),narrating},
      {'자막 파일 열기','Alt+O',run('hongrangi_smi/load-subtitles')},
      {'자막 싱크 기억','Ctrl+Alt+S',run('hongrangi_tools/save-sync'),false,true},
      {'현재 대사 반복','Alt+R',loopCue},
      {'이전 대사','Ctrl+,',function()stepCue(-1)end},
      {'다음 대사','Ctrl+.',function()stepCue(1)end,false,true},
      {'구간 반복 시작','[',run('hongrangi_loop/set-a')},
      {'구간 반복 끝',']',run('hongrangi_loop/set-b')},
      {'구간 반복 해제','＼',run('hongrangi_loop/clear'),loopactive},
      {'반복 구간 바로 저장','Ctrl+Shift+X',run('hongrangi_cut/quick')}
    },false,false,'subtitles'},
    {'소리','',{
      {'소리 고르기','F7',run('hongrangi_sound/menu')},
      {'10밴드 이퀄라이저','F10',run('hongrangi_sound/equalizer')},
      {'소리 트랙','',run('uosc/audio')},
      {'출력 장치','',run('uosc/audio-device')}
    },false,false,'graphic_eq'},
    {'화면','',{
      {'빠른 조절','F8',run('hongrangi_quick/toggle')},
      {'화면 비율','',aspect},
      {'화면 확대','+',function()zoom(.125)end},
      {'화면 축소','−',function()zoom(-.125)end},
      {'화면 크기 복원','0',function()zoom(0)end},
      {'90도 회전','R',function()mp.commandv('cycle-values','video-rotate',90,180,270,0)end},
      {'4K 화질 설정 복원','Ctrl+Alt+H',run('hongrangi_quick/quality')},
      {'360° 보기','Ctrl+Alt+V',run('hongrangi_tools/panorama'),panorama~=nil},
      {'화면 설정 초기화','Ctrl+R',videoReset}
    },false,true,'crop'},
    {'재생목록과 기록','',{
      {'재생목록','F2',run('uosc/playlist')},
      {'목록 저장과 불러오기','F5',run('hongrangi_playlist/menu')},
      {'장면 북마크','F6',run('hongrangi_bookmarks/list')},
      {'챕터로 이동','',run('uosc/chapters')},
      {'최근 재생 관리','Ctrl+J',run('hongrangi_open/history')}
    },false,false,'history'},
    {'도움말과 설정','',{
      {'단축키 안내','F1',run('hongrangi/help')},
      {'단축키 설정','F4',run('hongrangi_keys/settings')},
      {'재생 정보','Tab',run('stats/display-stats-toggle')},
      {'설정 폴더 열기','',run('hongrangi/open-settings')}
    },false,false,'settings'}
  },'Enter  선택     ←  뒤로     Esc  닫기')
end
bind('menu',hub)

-- Local per-file subtitle timing, explicitly saved. No network addresses or paths on disk.
local store=mp.command_native({'expand-path','~~/subtitle-sync.json'})
local function syncKey()
  local path=mp.get_property('path','')
  if not path:match('^%a:[/\\]') and not path:match('^\\\\') then return end
  path=path:lower():gsub('/','\\')
  local a,b=13,531
  for i=1,#path do a=(a*131+path:byte(i))%2147483629;b=(b*397+path:byte(i))%2147483587 end
  return string.format('%08x%08x',a,b)
end
local function loadSync()
  local f=io.open(store,'rb')
  if not f then if u.file_info(store) then return nil end;return {} end
  local s=f:read(196609);f:close()
  if not s or #s>196608 then return nil end
  local data=u.parse_json(s)
  if type(data)~='table' then return nil end
  for k,v in pairs(data) do
    if type(k)~='string' or not k:match('^%x+$') or type(v)~='table' or type(v.delay)~='number' or math.abs(v.delay)>300 or type(v.at)~='number' then return nil end
  end
  return data
end
local function saveSync()
  local key=syncKey()
  if not key then notify('로컬 파일에서만 싱크를 기억할 수 있습니다');return end
  local data=loadSync()
  if not data then notify('싱크 기록을 읽을 수 없어 원본을 보존했습니다');return end
  local d=num('sub-delay')
  if math.abs(d)>300 then notify('싱크를 5분 이내로 조정해 주세요');return end
  if math.abs(d)<.0005 then data[key]=nil else data[key]={at=os.time(),delay=d} end
  local n,old=0,nil
  for k,v in pairs(data) do n=n+1;if k~=key and (not old or v.at<data[old].at) then old=k end end
  if n>512 and old then data[old]=nil end
  local json=u.format_json(data)
  if not json then notify('싱크를 저장하지 못했습니다');return end
  local tmp=store..'.'..mp.get_property('pid')..'.tmp'
  local f=io.open(tmp,'wb')
  if not f then notify('설정 폴더를 확인하세요');return end
  local ok=f:write(json);local done=f:close()
  if not ok or not done then os.remove(tmp);notify('설정 저장 공간을 확인하세요');return end
  local prev=store..'.'..mp.get_property('pid')..'.prev'
  local moved=false
  if u.file_info(store) then
    if u.file_info(prev) then os.remove(tmp);notify('이전 싱크 기록을 보존했습니다');return end
    moved=os.rename(store,prev)
    if not moved then os.remove(tmp);notify('다른 창에서 변경 중입니다');return end
  end
  if not os.rename(tmp,store) then
    if moved then os.rename(prev,store) end
    os.remove(tmp);notify('싱크 저장을 완료하지 못했습니다');return
  end
  if moved then os.remove(prev) end
  notify(data[key] and string.format('이 영상의 싱크 기억  %+.2f초',d) or '이 영상의 저장된 싱크를 지웠습니다')
end
bind('save-sync',saveSync)
mp.register_event('file-loaded',function()
  local key=syncKey()
  if not key then return end
  local values=loadSync()
  if values and values[key] then mp.set_property_number('file-local-options/sub-delay',values[key].delay) end
end)
