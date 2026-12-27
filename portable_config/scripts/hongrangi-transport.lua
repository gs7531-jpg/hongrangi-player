-- 틀음 · playback strip. The standard uosc menus, title bar and playlist stay available.
-- GPL-2.0-or-later
local mp = require 'mp'
local draw = require 'mp.assdraw'
local utils = require 'mp.utils'
local bar = mp.create_osd_overlay('ass-events')
local active, shown, bound, drag, hover = false, false, false, nil, nil
local zones, view = {}, {}
local thumb, thumbVisible = {}, false
local redraw, update, refreshZone, unbind
local cream, accent, muted, ink = 'F3F8FF', '77AAFF', 'C7BDB7', '1E1510'
local function clamp(v,lo,hi) return math.max(lo,math.min(hi,v)) end
local function prop(name,def) return (mp.get_property_number(name,def or 0)) end
local function clock(v,fine)
  if not v or v<0 then return '--:--' end
  local h,m,s=math.floor(v/3600),math.floor(v/60)%60,math.floor(v)%60
  local a=h>0 and string.format('%d:%02d:%02d',h,m,s) or string.format('%02d:%02d',m,s)
  return fine and a..string.format('.%03d',math.floor(v*1000)%1000) or a
end
local function bindAction(name) return function() mp.commandv('script-binding',name) end end
local function hideThumb()
  if thumbVisible then
    mp.commandv('script-message-to','thumbfast','clear')
    thumbVisible=false
  end
end
mp.register_script_message('thumbfast-info',function(s)
  local t=utils.parse_json(s)
  if type(t)=='table' then thumb=t end
end)
local function panel()
  return mp.get_property_native('user-data/teureum/panel') or mp.get_property_native('user-data/uosc/menu/type')
end
local function locate()
  local p=mp.get_property_native('mouse-pos') or {}
  if not p.hover then return nil,p end
  for _,z in ipairs(zones) do
    if p.x>=z.x and p.x<=z.r and p.y>=z.y and p.y<=z.b then return z,p end
  end
  return nil,p
end
-- Register one input section, clipped to the controls by mpv itself.
-- Regular Lua key bindings allow the VO to steal drags after a few pixels.
local section='teureum-transport'
local pressed, flash
local function targetTime(f,dur)
  return math.min(math.max(0,dur-.05),clamp(f,0,1)*dur)
end
local function scrub(z,p,complete)
  if not z or not p.x then return end
  local f=clamp((p.x-z.left)/(z.right-z.left),0,1)
  if z.id=='volume' then
    mp.set_property_number('volume',math.floor(100*f+.5))
    mp.set_property_native('mute',false)
  elseif z.id=='timeline' and prop('duration')>0 then
    z.fraction=f
    local now=mp.get_time()
    local dur=prop('duration')
    local value=targetTime(f,dur)
    -- A click needs just the final exact seek. Preview only during motion.
    if complete then
      mp.commandv('seek',value,'absolute+exact')
    elseif math.abs(p.x-z.origin)>=2 and (not z.last or now-z.last>=.055) then
      mp.commandv('seek',value,'absolute+keyframes')
      z.last=now
    end
  end
end
local function click(e)
  if not bound or not active or panel() then return end
  if not shown then flash() end
  local z,p=locate()
  if e.event=='down' then
    pressed=z and z.id
    drag=z and z.left and z or nil
    if drag then
      drag.origin,drag.last=p.x,nil
      scrub(drag,p,false)
      update()
    end
  elseif e.event=='up' or e.event=='press' then
    local held,first=drag,pressed
    drag,pressed=nil,nil
    if not e.canceled then
      if held or (e.event=='press' and z and z.left) then scrub(held or z,p,true)
      elseif z and z.action and (first==z.id or e.event=='press') then z.action() end
    end
    flash()
  end
end
unbind=function()
  if bound then mp.disable_key_bindings(section);bound=false end
  drag,pressed=nil,nil
end
local function wheel(d)
  local z=locate()
  if z and z.id=='timeline' then mp.commandv('seek',d*5,'relative+exact')
  elseif z and z.id=='speed' then mp.set_property_number('speed',clamp(prop('speed')+d*.1,.25,4))
  else mp.commandv('add','volume',d*5) end
end
mp.add_key_binding(nil,'strip-click',click,{complex=true})
mp.set_key_bindings({
  {'MBTN_LEFT','script-binding '..mp.script_name..'/strip-click'},
  {'MBTN_LEFT_DBL','ignore'},
  {'WHEEL_UP',function()wheel(1)end},
  {'WHEEL_DOWN',function()wheel(-1)end},
},section,'force')
refreshZone=function()
  local z=locate()
  hover=drag and drag.id or (z and z.id)
end
local function bindArea(w,h,top)
  local y=math.max(0,math.floor(top))
  if not bound or view.w~=w or view.h~=h or view.top~=y then
    mp.set_mouse_area(0,y,w,h,section)
    view.w,view.h,view.top=w,h,y
  end
  if not bound then
    mp.enable_key_bindings(section,'')
    bound=true
  end
end
local function paint()
  if not shown then return end
  local w,h=mp.get_osd_size()
  if not w or w<100 or h<96 then bar:remove();unbind();return end
  local dpi=math.min(1.6,math.max(1,prop('display-hidpi-scale',1)))
  local k=math.min(dpi*(mp.get_property_native('fullscreen') and 1.16 or 1),math.max(0.82,h/450),w/405)
  local W,H=w/k,h/k
  local wide=W>=843
  local compact=W<685
  local y=H-(compact and 27 or 35)
  local guide=y-(compact and 31 or 38)
  local pad=wide and 22 or (compact and 11 or 16)
  local a=draw.ass_new()
  local function shape(col,alpha,fn)
    a:new_event();a:pos(0,0)
    a:append(string.format('{\\an7\\bord0\\blur0\\shad0\\1c&H%s&\\1a&H%02X&}',col,alpha or 0))
    a:draw_start();fn();a:draw_stop()
  end
  local function rect(x,t,r,b,c,radius,alpha)
    if r<=x or b<=t then return end
    shape(c,alpha,function()
      if radius and radius>0 then a:round_rect_cw(x*k,t*k,r*k,b*k,math.min(radius,(r-x)/2,(b-t)/2)*k)
      else a:rect_cw(x*k,t*k,r*k,b*k) end
    end)
  end
  local function poly(x,t,pts,c)
    shape(c,0,function()
      for i=1,#pts,2 do
        if i==1 then a:move_to((x+pts[i])*k,(t+pts[i+1])*k)
        else a:line_to((x+pts[i])*k,(t+pts[i+1])*k) end
      end
    end)
  end
  local function label(x,t,s,sz,c,an,bold)
    a:new_event();a:pos(x*k,t*k)
    a:append(string.format('{\\an%d\\q2\\bord0\\shad0\\blur0\\fnMalgun Gothic\\fs%.2f\\b%d\\1c&H%s&}%s',an or 5,sz*k,bold and 1 or 0,c,s))
  end
  local function dot(x,t,r,c) rect(x-r,t-r,x+r,t+r,c,r) end
  local function ring(x,t,r,b,c)
    shape(c,0,function()
      a:round_rect_cw((x-r)*k,(t-r)*k,(x+r)*k,(t+r)*k,r*k)
      a:round_rect_ccw((x-r+b)*k,(t-r+b)*k,(x+r-b)*k,(t+r-b)*k,(r-b)*k)
    end)
  end
  zones={}
  local hint,xc
  local function register(id,x,t,r,b,title,action,left,right)
    local item={id=id,x=x*k,y=t*k,r=r*k,b=b*k,action=action,left=left and left*k,right=right and right*k}
    zones[#zones+1]=item
    if id==hover then hint,xc=title,(x+r)/2 end
    return item
  end
  local function button(id,x,title,action,wideHit)
    local rad=wideHit or (compact and 16 or 18)
    register(id,x-rad,y-19,x+rad,y+19,title,action)
    if id==hover and id~='play' then rect(x-rad,y-17,x+rad,y+17,'554235',7,22) end
    return id==hover and accent or cream
  end
  local pos=prop('time-pos')
  local dur=prop('duration')
  local paused=mp.get_property_native('pause')
  local vo=prop('volume')
  local mute=mp.get_property_native('mute')
  local speed=prop('speed',1)
  local x2=W-pad
  local pointer=mp.get_property_native('mouse-pos') or {}
  local zone=guide-13
  local hitTop=guide-19
  view.zone=hitTop*k
  bindArea(w,h,view.zone)
  local held=drag and drag.id=='timeline' and drag.fraction
  if held then pos=targetTime(held,dur) end
  local now=pad+(x2-pad)*(held or (dur>0 and clamp(pos/dur,0,1) or 0))
  -- A gradual falloff above the strip keeps subtitles readable over light frames.
  for i=0,27 do
    local y0=zone-28+i
    rect(0,y0,W,y0+1.02,'130F0B',0,math.floor(253-215*(i/27)^1.8))
  end
  rect(0,zone,W,guide+9,'130F0B',0,34)
  rect(0,guide+9,W,H+1,'17110E',0,11)
  if dur>0 then
    -- Reserve the area just above the seek rail for clickable scene flags.
    -- The rail itself stays continuous for exact scrubbing.
    local last=-100
    for index,m in ipairs(mp.get_property_native('user-data/teureum/bookmarks') or {}) do
      if m.time and m.time>=0 and m.time<dur then
        local cx=pad+(x2-pad)*m.time/dur
        if cx-last>=12 then
          local id='mark'..index
          local at=m.time
          local title=clock(at,true)..'   '..(m.name or '')
          register(id,cx-6,guide-13,cx+6,guide-3,title,function()mp.commandv('seek',at,'absolute+exact')end)
          poly(cx,guide,{-4,-12,4,-12,4,-4,0,-7,-4,-4},hover==id and cream or 'FFD08A')
          last=cx
        end
      end
    end
    register('timeline',pad-7,hitTop,x2+7,guide+(compact and 11.5 or 17),nil,nil,pad,x2)
    local thick=(hover=='timeline' or (drag and drag.id=='timeline')) and 3.5 or 2
    rect(pad,guide-thick,x2,guide+thick,'685C53',thick)
    local ranges=(mp.get_property_native('demuxer-cache-state') or {})['seekable-ranges'] or {}
    if mp.get_property_native('demuxer-via-network') then
      for _,range in ipairs(ranges) do
        if range.start and range['end'] then
          rect(pad+(x2-pad)*clamp(range.start/dur,0,1),guide-thick,pad+(x2-pad)*clamp(range['end']/dur,0,1),guide+thick,'948579',thick)
        end
      end
    end
    rect(pad,guide-thick,now,guide+thick,accent,thick)
    local chapters=mp.get_property_native('chapter-list') or {}
    if #chapters<math.floor(W/8) then
      for _,ch in ipairs(chapters) do
        if ch.time and ch.time>0 and ch.time<dur then
          local cx=pad+(x2-pad)*ch.time/dur
          rect(cx-1,guide-thick-1,cx+1,guide+thick+1,ink)
        end
      end
    end
    local loopA,loopB=prop('ab-loop-a',-1),prop('ab-loop-b',-1)
    if loopA>=0 and loopB>loopA and loopB<=dur then
      local ax,bx=pad+(x2-pad)*loopA/dur,pad+(x2-pad)*loopB/dur
      rect(ax,guide+5,bx,guide+7,'BAE36D',.7)
    end
    for _,propname in ipairs({'ab-loop-a','ab-loop-b'}) do
      local p=prop(propname,-1)
      if p>=0 and p<=dur then local cx=pad+(x2-pad)*p/dur
        rect(cx-1.7,guide-6,cx+1.7,guide+6,'BAE36D',1)
      end
    end
    dot(now,guide,hover=='timeline' and 6 or 4.5,accent)
  else
    rect(pad,guide-1,x2,guide+1,'65584C',1)
  end
  local mid=W/2
  -- primary transport
  local gap=compact and 38 or 49
  button('play',mid,paused and '재생  Space' or '일시정지  Space',function()
    if mp.get_property_native('eof-reached') then mp.commandv('seek','0','absolute+exact');mp.set_property_native('pause',false)
    else mp.commandv('cycle','pause') end
  end,compact and 18 or 22)
  dot(mid,y,compact and 17 or 21,hover=='play' and '9BCEFF' or accent)
  if paused then poly(mid,y,{-5,-9,9,0,-5,9},ink)
  else
    rect(mid-6,y-8,mid-1.6,y+8,ink,1)
    rect(mid+1.6,y-8,mid+6,y+8,ink,1)
  end
  for _,d in ipairs({-1,1}) do
    local x=mid+d*gap
    local c=button(d<0 and 'back' or 'forward',x,d<0 and '10초 전  ←' or '10초 후  →',function()
      mp.commandv('seek',d*10,'relative+exact')
    end)
    ring(x,y+1,10.8,1.6,c)
    poly(x,y,{d*6,-9,d*-1,-14,d*-1,-4},c)
    label(x,y+1,'10',10.8,c,5,true)
    if W>=550 then
      x=mid+d*(gap+(compact and 36 or 43))
      c=button(d<0 and 'prev' or 'next',x,d<0 and '이전 파일' or '다음 파일',function()
        mp.commandv(d<0 and 'playlist-prev' or 'playlist-next','weak')
      end)
      poly(x,y,{-7*d,-8,5*d,0,-7*d,8},c)
      rect(x+6*d-1.3,y-8,x+6*d+1.3,y+8,c,1)
    end
  end
  local x=pad+11
  local c=button('menu',x,'전체 메뉴',bindAction('uosc/menu'))
  for i=-1,1 do rect(x-9,y+6*i-1,x+9,y+6*i+1,c,1) end
  x=x+(compact and 33 or 41)
  c=button('mute',x,mute and '음소거 해제  M' or '음소거  M',function()mp.commandv('cycle','mute') end)
  poly(x,y,{-10,-4,-6,-4,0,-9,0,9,-6,4,-10,4},c)
  if mute or vo==0 then label(x+7,y,'×',18,c,5,true)
  else
    for i=1,vo>=60 and 3 or (vo>=28 and 2 or 1) do
      local h1=1.4+i*1.8
      rect(x+i*3.35-1,y-h1,x+i*3.35+.75,y+h1,c,.9)
    end
  end
  x=x+21
  local volumeWidth=W>=985 and 76 or (W>=865 and 52 or 0)
  if volumeWidth>0 then
    register('volume',x-5,y-14,x+volumeWidth+5,y+14,string.format('%d%%',math.floor(vo+.5)),nil,x,x+volumeWidth)
    local endx=x+volumeWidth*clamp(vo/100,0,1)
    rect(x,y-1.6,x+volumeWidth,y+1.6,'74675E',1.6)
    rect(x,y-1.6,endx,y+1.6,mute and muted or cream,1.6)
    dot(endx,y,hover=='volume' and 5 or 3.5,hover=='volume' and accent or cream)
    x=x+volumeWidth+19
  end
  local showTotal=W>=650
  local readout=clock(pos)..(showTotal and ('   /   '..clock(dur>0 and dur or nil)) or '')
  local room=mid-(W>=550 and gap+64 or gap+20)-x
  local ptsize=math.min(17.5,room/(#readout*.57))
  if ptsize<13 and showTotal then
    readout=clock(pos);ptsize=math.min(17.5,room/(#readout*.57))
  end
  if ptsize>10 then
    register('time',x-4,y-17,x+#readout*.55*ptsize+4,y+17,'시간으로 이동  G',bindAction('hongrangi_tools/jump'))
    label(x,y,readout,ptsize,hover=='time' and accent or cream,4,true)
  end
  x=W-pad-11
  local function nextX() x=x-(compact and 34 or 42) end
  c=button('fullscreen',x,'전체 화면  Enter',function()mp.commandv('cycle','fullscreen') end)
  local full=mp.get_property_native('fullscreen')
  for _,dx in ipairs({-1,1}) do for _,dy in ipairs({-1,1}) do
    local px,py=x+dx*(full and 3.5 or 9),y+dy*(full and 2.5 or 8)
    local fx,fy=px+dx*(full and 6 or -6),py+dy*(full and 6 or -6)
    rect(math.min(fx,px)-1,py-1,math.max(fx,px)+1,py+1,c,.6)
    rect(px-1,math.min(fy,py)-1,px+1,math.max(fy,py)+1,c,.6)
  end end
  nextX()
  c=button('settings',x,'빠른 조절  F8',bindAction('hongrangi_quick/toggle'))
  for i=-1,1 do
    local yy=y+i*6
    rect(x-9,yy-.9,x+9,yy+.9,c,1)
    dot(x+(i==0 and 4 or -3),yy,2.6,c)
  end
  if W>=460 then
    nextX()
    c=button('list',x,'재생목록  F2',bindAction('uosc/playlist'))
    for i=-1,1 do dot(x-8,y+6*i,1.4,c);rect(x-4,y+6*i-1,x+10,y+6*i+1,c,1) end
  end
  if W>=690 then
    nextX()
    c=button('subtitles',x,'자막 선택  Alt+S',bindAction('uosc/subtitles'))
    if hover~='subtitles' and mp.get_property_native('sub-visibility') and prop('sid',0)>0 then c=accent end
    rect(x-11,y-8,x+11,y+8,c,3)
    rect(x-9,y-6,x+9,y+6,ink,1)
    for i=-1,1,2 do
      local q=y+i*2.3
      rect(x-7,q-1,x+i*2-1,q+1,c,1);rect(x+i*2+1,q-1,x+7,q+1,c,1)
    end
  end
  if W>=950 then
    nextX()
    c=button('cut',x,'영상 자르기 · 합치기 · 나누기  Ctrl+X',bindAction('hongrangi_cut/open'))
    for _,d in ipairs({-1,1}) do
      poly(x,y,{-8*d,-9.5,-5.2*d,-10,5.2*d,4.5,3*d,6},c)
    end
    for _,d in ipairs({-1,1}) do dot(x+d*5.5,y+6.5,4.1,c);dot(x+d*5.5,y+6.5,2,ink) end
  end
  if W>=1000 then
    nextX()
    c=button('camera',x,'화면 저장  Ctrl+E',bindAction('hongrangi_tools/snap'))
    rect(x-11,y-6,x+11,y+8,c,3);rect(x-5,y-9,x+5,y-4,c,1)
    dot(x,y+1,5.2,ink);dot(x,y+1,3,c)
  end
  if W>=1100 then
    nextX()
    c=button('bookmark',x,'장면 북마크  F6',bindAction('hongrangi_bookmarks/list'))
    poly(x,y,{-7,-10,7,-10,7,10,0,5,-7,10},c)
    poly(x,y,{-5,-8,5,-8,5,6,0,2.7,-5,6},ink)
  end
  if W>=807 then
    x=x-55
    local sp=string.format('%.2f',speed):gsub('0$',''):gsub('%.0$','')..'×'
    c=button('speed',x,'배속 변경  C · X · Z',bindAction('hongrangi_tools/speed'),29)
    rect(x-25,y-13,x+25,y+13,'3B2E26',7)
    label(x,y,sp,15,(hover=='speed' or math.abs(speed-1)>.001) and accent or cream,5,true)
  end
  if hover=='timeline' and dur>0 and pointer.x then
    local f=clamp((pointer.x/k-pad)/(x2-pad),0,1)
    local sec=targetTime(held or f,dur)
    hint,xc=clock(sec,true),pointer.x/k
    if thumb.width and thumb.height and not thumb.disabled and thumb.width>0 and
        thumb.height>0 and w>thumb.width+30 and h>thumb.height+(H-guide+60)*k then
      local tx=clamp(math.floor(pointer.x-thumb.width/2),10,w-thumb.width-10)
      local ty=math.floor((guide-51)*k-thumb.height)
      mp.commandv('script-message-to','thumbfast','thumb',sec,tx,ty)
      thumbVisible=true
    else hideThumb() end
  else hideThumb() end
  if hint and (not drag or drag.id=='timeline') then
    local n=0
    for ch in hint:gmatch('[%z\1-\127\194-\244][\128-\191]*') do n=n+(#ch>1 and 14 or 8.5) end
    n=math.min(W-16,n+27)
    xc=clamp(xc,n/2+6,W-n/2-6)
    rect(xc-n/2,guide-45,xc+n/2,guide-16,'241A13',6)
    label(xc,guide-30,hint,14,cream,5,true)
  end
  bar.res_x,bar.res_y,bar.z,bar.data=w,h,-16,a.text
  bar:update()
  local margin=math.ceil((H-zone+29)/H*720)
  if view.margin~=margin then view.margin=margin;mp.set_property_number('user-data/teureum/margin',margin) end
  refreshZone()
end
local visibleUntil=0
local pending=false
local function invalidate()
  if not pending and shown then
    pending=true
    mp.add_timeout(.014,function() pending=false;if shown then paint() end end)
  end
end
local function hide()
  if shown then
    shown=false
    -- Leave the area armed on auto-hide so a fast first drag is captured.
    hover=nil;zones={};hideThumb()
    bar:remove()
    view.margin=0
    mp.set_property_number('user-data/teureum/margin',0)
  end
end
update=function()
  if not active or panel() or mp.get_property_native('idle-active') then hide();unbind();return end
  local mouse=mp.get_property_native('mouse-pos') or {}
  local over=mouse.hover and view.zone and mouse.y>=view.zone
  if mp.get_property_native('pause') or not mp.get_property_native('vid') or
    mp.get_time()<visibleUntil or over or drag or mp.get_property_native('eof-reached') then
    if not shown then shown=true;paint() else invalidate() end
  else hide() end
end
flash=function()
  visibleUntil=mp.get_time()+1.9
  update()
end
mp.observe_property('mouse-pos','native',function()
  if not active or panel() then return end
  local p=mp.get_property_native('mouse-pos') or {}
  if drag then scrub(drag,p,false) end
  if shown then refreshZone() end
  if p.hover then flash() else update() end
end)
for _,key in ipairs({'pause','duration','volume','mute','speed',
 'sid','sub-visibility','ab-loop-a','ab-loop-b','user-data/teureum/bookmarks','chapter-list','user-data/uosc/menu/type','user-data/teureum/panel','idle-active','eof-reached'}) do
  mp.observe_property(key,'native',update)
end
-- Keep the hitbox current when the window is resized while the bar is hidden.
for _,key in ipairs({'fullscreen','osd-dimensions','display-hidpi-scale'}) do
  mp.observe_property(key,'native',function()
    if active then flash() end
  end)
end
mp.register_event('file-loaded',function() active=true;flash() end)
mp.register_event('end-file',function()active=false;hide();unbind()end)
mp.register_event('seek',flash)
mp.add_key_binding(nil,'flash',flash)
mp.add_periodic_timer(.1,function()
  if shown then
    if mp.get_property_native('pause') and not panel() then return end
    update()
  end
end)
mp.observe_property('user-data/teureum/panel','native',function(_,v)
  mp.commandv('script-message-to','uosc','disable-elements','teureum-panel',v and 'top_bar' or '')
end)
local panelOwners={
  jump={'hongrangi_tools','close-jump'}, quick={'hongrangi_quick','close-quick'},
  help={'hongrangi','close-help'}, eq={'hongrangi_sound','close-eq'}
}
mp.observe_property('user-data/uosc/menu/type','native',function(_,menu)
  if not menu or not mp.get_property_native('user-data/uosc/menu/type') then return end
  local owner=panelOwners[mp.get_property_native('user-data/teureum/panel')]
  if owner then mp.commandv('script-message-to',owner[1],owner[2]) end
end)
local function disableOld()
  mp.commandv('script-message-to','uosc','disable-elements','teureum-strip','controls,timeline,volume')
end
disableOld()
mp.add_timeout(.15,disableOld)
mp.register_event('shutdown',function() hide();unbind() end)
