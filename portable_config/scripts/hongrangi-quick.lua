-- Quick controls for the Windows player. GPL-2.0-or-later.
local mp=require 'mp'
local draw=require 'mp.assdraw'
local osd=mp.create_osd_overlay('ass-events')
local shown,sel,hits,hot=false,1,{},nil
local rows={
  {'재생 속도','speed',.1,.25,4,1,'%.2f×'},
  {'자막 싱크','sub-delay',.1,-300,300,0,'%+.1f 초'},
  {'자막 크기','sub-scale',.1,.4,3,1,'%.1f×'},
  {'소리 싱크','audio-delay',.05,-10,10,0,'%+.2f 초'},
  {'밝기','brightness',2,-100,100,0,'%+d'},
  {'대비','contrast',2,-100,100,0,'%+d'},
  {'채도','saturation',2,-100,100,0,'%+d'}
}
-- Only raise the margin while the transport is visible; respect a larger user margin.
local base=mp.get_property_number('sub-margin-y',36)
local last=nil
local function margins()
  local margin=mp.get_property_number('user-data/teureum/margin',0)
  local value=math.max(base,margin)
  if last~=value then last=value;mp.set_property_number('sub-margin-y',value) end
end
mp.observe_property('user-data/teureum/margin','number',margins)
mp.observe_property('sub-margin-y','number',function(_,v)
  if v and v~=last then base=v;last=nil;margins() end
end)
-- The middle tick always means the default. The shorter sync ranges allow
-- fine dragging around zero. The +/- buttons still reach the full range.
local sliders,drag={},nil
local function ends(i,v)
  local row=rows[i]
  local bound=i==2 and 5 or (i==4 and 2 or nil)
  if bound then
    local span=math.min(row[5],math.max(bound,math.ceil(math.abs(v)/bound)*bound))
    return -span,span
  end
  return row[4],row[5]
end
-- Keep text out of the drawer while tuning sync. Restore only values we
-- actually changed. A manual zoom, pan or custom margin always wins.
local dock
local function undock()
  if not dock then return end
  local state=dock;dock=nil
  if math.abs(mp.get_property_number('video-margin-ratio-right',0)-state.ratio)<.00001 then
    mp.set_property_number('video-margin-ratio-right',0)
  end
  if state.margins and not mp.get_property_native('sub-use-margins') then
    mp.set_property_native('sub-use-margins',true)
  end
end
local function placeVideo(ratio)
  if not ratio or not mp.get_property_native('video-params') or not mp.get_property_native('keepaspect') then undock();return end
  for _,name in ipairs({'video-zoom','panscan','video-pan-x','video-pan-y','video-margin-ratio-left'}) do
    if mp.get_property_number(name,0)~=0 then undock();return end
  end
  local mr=mp.get_property_number('video-margin-ratio-right',0)
  if dock and math.abs(dock.ratio-mr)>.00001 then undock();return end
  if not dock then
    if mr~=0 then return end
    dock={ratio=0,margins=mp.get_property_native('sub-use-margins')}
    if dock.margins then mp.set_property_native('sub-use-margins',false) end
  end
  if math.abs(mr-ratio)>.00001 then
    dock.ratio=ratio
    mp.set_property_number('video-margin-ratio-right',ratio)
  end
end
local function render()
  if not shown then return end
  local w,h=mp.get_osd_size()
  if not w or h<1 then return end
  local a=draw.ass_new()
  local small=w<685
  local compact=h<463 or small
  local height=compact and 221 or 467
  local scale=math.min(1.4,(h-49)/(height+4),w/377,small and h*.58/height or w/786)
  if scale<=0 then return end
  local ox,oy=w-363*scale,math.max((h-height*scale)/2,math.min(42,h-(height+2)*scale))
  if small then ox=(w-345*scale)/2;oy=(h-height*scale)/2 end
  placeVideo(not small and 370*scale/w or nil)
  local function box(x,y,r,b,col,rad,alpha)
    a:new_event();a:pos(ox,oy)
    a:append(string.format('{\\an7\\bord0\\blur0\\shad0\\1c&H%s&\\1a&H%02X&}',col,alpha or 0))
    a:draw_start()
    a:round_rect_cw(x*scale,y*scale,r*scale,b*scale,(rad or 7)*scale)
    a:draw_stop()
  end
  local function text(x,y,str,size,col,align,bold)
    a:new_event();a:pos(ox+x*scale,oy+y*scale)
    a:append(string.format('{\\an%d\\q2\\bord0\\blur0\\shad0\\fnMalgun Gothic\\b%d\\fs%.2f\\1c&H%s&}%s',align or 4,bold and 1 or 0,size*scale,col,str))
  end
  local cream,muted,gold='E8F6FF','C9B9AC','77AAFF'
  hits={};sliders={}
  local function button(id,x,y,r,b,caption,active)
    hits[#hits+1]={id=id,x=ox+x*scale,y=oy+y*scale,r=ox+r*scale,b=oy+b*scale}
    box(x,y,r,b,hot==id and '675340' or (active and '534232' or '392B21'),7)
    text((x+r)/2,(y+b)/2,caption,#caption<=3 and 22 or 16,cream,5,true)
  end
  box(0,0,345,height,'1D1410',18,3)
  text(22,compact and 24 or 32,'빠른 조절',24,cream,4,true)
  if compact then
    button(102,173,7,207,41,'‹')
    text(233,24,math.ceil(sel/3)..' / 3',15,muted,5)
    button(103,258,7,287,41,'›')
  else text(143,33,'F8',14,muted);button(104,176,15,282,49,'음향  F10') end
  button(99,292,compact and 7 or 15,326,compact and 41 or 49,'×')
  local first=compact and (math.floor((sel-1)/3)*3+1) or 1
  for i=first,math.min(#rows,first+(compact and 2 or 6)) do
    local row=rows[i]
    local y=(compact and 47 or 65)+(i-first)*(compact and 43 or 45)
    if sel==i then box(10,y,335,y+42,'382D25',8);box(10,y+10,14,y+32,gold,2) end
    text(23,y+13,row[1],17,sel==i and gold or cream,4,true)
    local v=mp.get_property_number(row[2],row[6])
    text(198,y+13,string.format(row[7],math.abs(v)<.0001 and 0 or v),16,cream,6)
    local lo,hi=ends(i,v)
    local mid=row[6]
    local f=v<mid and ((v-lo)/(mid-lo)*.5) or (.5+.5*(v-mid)/(hi-mid))
    local px=25+168*math.max(0,math.min(1,f))
    local hclr=(i==sel or hot==200+i) and gold or 'D9AF84'
    box(25,y+30,193,y+33,'655443',1.5)
    if math.abs(px-109)>1 then box(math.min(px,109),y+30,math.max(px,109),y+33,hclr,1.5) end
    box(108,y+27,110,y+36,'CEBBAA',1)
    box(px-4.5,y+27,px+4.5,y+36,hclr,4.5)
    local range={id=200+i,i=i,x=ox+19*scale,y=oy+(y+21)*scale,r=ox+199*scale,b=oy+(y+42)*scale,
      left=ox+25*scale,width=168*scale,lo=lo,hi=hi}
    sliders[i]=range;hits[#hits+1]=range
    hits[#hits+1]={id=300+i,x=ox+19*scale,y=oy+y*scale,r=ox+199*scale,b=oy+(y+21)*scale}
    button(i*10-1,207,y+4,242,y+38,'−',sel==i)
    button(i*10+1,249,y+4,284,y+38,'+',sel==i)
    button(i*10,291,y+4,326,y+38,'↺',sel==i)
  end
  if compact then
    button(100,18,179,165,213,'재생 도구  F9')
    button(101,178,179,326,213,'모두 초기화')
  else
    button(100,18,390,165,427,'재생 도구  F9')
    button(101,178,390,326,427,'모두 초기화')
    text(172,445,'↑ ↓  항목     ← →  조절     0  초기화     Esc  닫기',13.8,muted,5)
  end
  osd.res_x,osd.res_y,osd.z,osd.data=w,h,4000,a.text
  osd:update()
end
local function change(i,d)
  local row=rows[i]
  local val=mp.get_property_number(row[2],row[6])
  val=d==0 and row[6] or math.max(row[4],math.min(row[5],val+row[3]*d))
  mp.set_property_number(row[2],math.floor(val*100+.5)/100)
  render()
end
local keys={}
local function close()
  if not shown then return end
  shown=false;hot=nil;drag=nil;osd:remove();undock()
  if mp.get_property_native('user-data/teureum/panel')=='quick' then mp.set_property_native('user-data/teureum/panel',false) end
  mp.commandv('script-message-to','uosc','disable-elements','quick','')
  for _,id in ipairs(keys) do mp.remove_key_binding(id) end
  keys={}
end
local function hit()
  local m=mp.get_property_native('mouse-pos')
  if m and m.hover then for _,v in ipairs(hits) do
    if m.x>=v.x and m.x<=v.r and m.y>=v.y and m.y<=v.b then return v.id end
  end end
end
local function scrub(s)
  local p=mp.get_property_native('mouse-pos')
  if not p or not p.x or not s then return end
  local f=math.max(-1,math.min(1,2*(p.x-s.left)/s.width-1))
  local row=rows[s.i]
  local v=row[6]+f*(f<0 and (row[6]-s.lo) or (s.hi-row[6]))
  local step=({.05,.1,.05,.05,1,1,1})[s.i]
  v=math.max(s.lo,math.min(s.hi,math.floor(v/step+.5)*step))
  sel=s.i
  mp.set_property_number(row[2],math.floor(v*100+.5)/100)
  render()
end
local function indexOf(id)
  if not id then return end
  if id>=300 then return id-300 end
  if id>=200 then return id-200 end
  if id>=9 and id<=71 then return math.floor((id+5)/10) end
end
local function wheel(d)
  local i=indexOf(hit())
  if i then sel=i;change(i,d) end
end
local function click(ev)
  local id=hit()
  if ev.event=='down' then
    if id and id>200 and id<300 then drag=sliders[id-200];scrub(drag) end
    return
  end
  if ev.event~='up' and ev.event~='press' then return end
  if ev.canceled then drag=nil;return end
  if drag then scrub(drag);drag=nil;return end
  if id and id>300 then sel=id-300;render();return end
  if id and id>200 then scrub(sliders[id-200]);return end
  if id==104 then close();mp.commandv('script-binding','hongrangi_sound/equalizer');return end
  if id==99 or not id then close()
  elseif id==102 or id==103 then
    sel=((math.floor((sel-1)/3)+(id==102 and -1 or 1))%3)*3+1;render()
  elseif id==100 then close();mp.commandv('script-binding','hongrangi_tools/menu')
  elseif id==101 then for i=1,#rows do change(i,0) end
  else sel=math.floor((id+5)/10);change(sel,id-sel*10) end
end
local function bind(key,fn,rep)
  local id='quick-'..key
  keys[#keys+1]=id
  mp.add_forced_key_binding(key,id,fn,{repeatable=rep or false,complex=key=='MBTN_LEFT'})
end
local function toggle()
  if shown then close();return end
  mp.commandv('script-message-to','hongrangi','close-help')
  mp.commandv('script-message-to','uosc','close-menu')
  mp.commandv('script-message-to','hongrangi_tools','close-jump')
  shown=true;sel=1
  mp.set_property('user-data/teureum/panel','quick')
  mp.commandv('script-message-to','uosc','disable-elements','quick','controls,timeline,volume')
  bind('ESC',close)
  bind('UP',function() sel=(sel-2)%#rows+1;render() end,true)
  bind('DOWN',function() sel=sel%#rows+1;render() end,true)
  bind('LEFT',function() change(sel,-1) end,true)
  bind('RIGHT',function() change(sel,1) end,true)
  bind('0',function() change(sel,0) end)
  bind('MBTN_LEFT',click)
  bind('WHEEL_UP',function()wheel(1)end)
  bind('WHEEL_DOWN',function()wheel(-1)end)
  bind('MBTN_RIGHT',close)
  bind('MBTN_LEFT_DBL',function() end)
  render()
end
mp.observe_property('mouse-pos','native',function()
  if shown and drag then scrub(drag);return end
  if shown then local id=hit();if id~=hot then hot=id;render() end end
end)
mp.observe_property('osd-dimensions','native',render)
for _,k in ipairs({'panscan','video-zoom','video-pan-x','video-pan-y','keepaspect'}) do mp.observe_property(k,'native',render) end
for _,r in ipairs(rows) do mp.observe_property(r[2],'number',render) end
mp.add_key_binding(nil,'toggle',toggle)
mp.register_event('start-file',close)
mp.register_event('end-file',close)
mp.register_script_message('close-quick',close)

-- Keep the same window and renderer between files. Recreating the D3D11
-- presentation chain twice per transition can stall a mixed playlist.
local processors=tonumber(os.getenv('NUMBER_OF_PROCESSORS')) or 0
local performance='user-data/teureum/performance'
local originalScale
local function setLocal(k,v) return mp.set_property('file-local-options/'..k,v) end
local function quality()
  if (mp.get_property_number('width') or 0)<3840 or mp.get_property(performance)=='quality' then return false end
  if originalScale then setLocal('scale',originalScale);originalScale=nil end
  mp.set_property(performance,'quality')
  return true
end
mp.add_hook('on_preloaded',49,function()
  mp.set_property(performance,'default')
  originalScale=nil
  if processors<16 or mp.get_opt('teureum-4k')=='off' or mp.get_property('hwdec')~='auto-safe' then return end
  for _,t in ipairs(mp.get_property_native('track-list') or {}) do
    if t.type=='video' and not t.albumart then
      local fps=t['demux-fps'] or 0
      local width=t['demux-w'] or 0
      if t.codec=='h264' and width>=3840 and width<=4096 and fps>0 and fps<=61 then
        if fps<=30 then
          setLocal('hwdec','no')
          mp.set_property(performance,'software')
        elseif mp.get_property('vo')=='gpu-next' and mp.get_property('gpu-dumb-mode')=='auto' and
          mp.get_property('d3d11-flip')=='yes' and mp.get_property('vd-lavc-dr')=='auto' and
          mp.get_property_number('vd-lavc-threads')==0 then
          setLocal('hwdec','no')
          setLocal('vd-lavc-dr','no')
          setLocal('vd-lavc-threads','8')
          if mp.get_property('scale')=='ewa_lanczossharp' then
            originalScale=mp.get_property('scale')
            setLocal('scale','bilinear')
          end
          mp.set_property(performance,'smooth')
        end
      end
      return
    end
  end
end)
local function checkTransfer()
  local v=mp.get_property('video-params/gamma')
  if v=='pq' or v=='hlg' or v=='st2084' then quality() end
end
mp.register_event('playback-restart',checkTransfer)
mp.add_key_binding(nil,'quality',function()
  if quality() then mp.osd_message('이 영상에서 원래 화질 설정을 사용합니다',1.7)
  else mp.osd_message('원래 화질 설정을 사용 중입니다',1.5) end
end)
mp.register_event('end-file',function()originalScale=nil end)
