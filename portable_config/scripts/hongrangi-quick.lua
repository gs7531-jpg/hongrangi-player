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
local shade=mp.create_osd_overlay('ass-events')
local function backing(extra)
  local w,h=mp.get_osd_size()
  if extra<=0 or not w or h<=0 or mp.get_property_native('idle-active') then shade:remove();return end
  local a=draw.ass_new()
  local y=h*(1-extra)
  for i=1,13 do
    a:new_event();a:pos(0,0)
    a:append('{\\an7\\bord0\\shad0\\blur0\\1c&H1D1410&\\1a&HEC&}')
    a:draw_start();a:rect_cw(0,y-20+2*i,w,h);a:draw_stop()
  end
  shade.res_x,shade.res_y,shade.z,shade.data=w,h,-20,a.text
  shade:update()
end
local function margins()
  local h=mp.get_property_number('osd-height',0)
  if h<1 then return end
  local extra=(mp.get_property_native('user-data/osc/margins') or {}).b or 0
  backing(extra)
  local value=math.max(base,math.ceil(extra*720+13))
  if extra==0 then value=base end
  if last~=value then last=value;mp.set_property_number('sub-margin-y',value) end
end
mp.observe_property('user-data/osc/margins','native',margins)
mp.observe_property('osd-dimensions','native',margins)
mp.observe_property('idle-active','bool',margins)
mp.observe_property('sub-margin-y','number',function(_,v)
  if v and v~=last then base=v;last=nil;margins() end
end)
local function render()
  if not shown then return end
  local w,h=mp.get_osd_size()
  if not w or h<1 then return end
  local a=draw.ass_new()
  local compact=h<463
  local height=compact and 245 or 467
  local scale=math.min(1.4,(h-49)/(height+4),w/377)
  if scale<=0 then return end
  local ox,oy=w-363*scale,math.max((h-height*scale)/2,math.min(42,h-(height+2)*scale))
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
  hits={}
  local function button(id,x,y,r,b,caption,active)
    hits[#hits+1]={id=id,x=ox+x*scale,y=oy+y*scale,r=ox+r*scale,b=oy+b*scale}
    box(x,y,r,b,hot==id and '675340' or (active and '534232' or '392B21'),7)
    text((x+r)/2,(y+b)/2,caption,#caption<=3 and 22 or 16,cream,5,true)
  end
  box(0,0,345,height,'1D1410',18,3)
  text(22,32,'빠른 조절',24,cream,4,true)
  if compact then
    button(102,173,15,207,49,'‹')
    text(233,32,math.ceil(sel/3)..' / 3',15,muted,5)
    button(103,258,15,287,49,'›')
  else text(152,33,'F8',14,muted) end
  button(99,292,15,326,49,'×')
  local first=compact and (math.floor((sel-1)/3)*3+1) or 1
  for i=first,math.min(#rows,first+(compact and 2 or 6)) do
    local row=rows[i]
    local y=65+(i-first)*45
    if sel==i then box(10,y,335,y+42,'382D25',8);box(10,y+10,14,y+32,gold,2) end
    text(23,y+21,row[1],17,sel==i and gold or cream,4,true)
    local v=mp.get_property_number(row[2],row[6])
    text(198,y+21,string.format(row[7],math.abs(v)<.0001 and 0 or v),16,cream,6)
    button(i*10-1,207,y+4,242,y+38,'−',sel==i)
    button(i*10+1,249,y+4,284,y+38,'+',sel==i)
    button(i*10,291,y+4,326,y+38,'↺',sel==i)
  end
  if compact then
    button(100,18,202,165,236,'소리 설정')
    button(101,178,202,326,236,'모두 초기화')
  else
    button(100,18,390,165,427,'소리 설정')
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
  shown=false;hot=nil;osd:remove()
  mp.commandv('script-message-to','uosc','disable-elements','quick','')
  for _,id in ipairs(keys) do mp.remove_key_binding(id) end
  keys={}
end
local function hit()
  local m=mp.get_property_native('mouse-pos')
  if m then for _,v in ipairs(hits) do
    if m.x>=v.x and m.x<=v.r and m.y>=v.y and m.y<=v.b then return v.id end
  end end
end
local function click()
  local id=hit()
  if id==99 or not id then close()
  elseif id==102 or id==103 then
    sel=((math.floor((sel-1)/3)+(id==102 and -1 or 1))%3)*3+1;render()
  elseif id==100 then close();mp.commandv('script-binding','hongrangi_sound/menu')
  elseif id==101 then for i=1,#rows do change(i,0) end
  else sel=math.floor((id+5)/10);change(sel,id-sel*10) end
end
local function bind(key,fn,rep)
  local id='quick-'..key
  keys[#keys+1]=id
  mp.add_forced_key_binding(key,id,fn,{repeatable=rep or false})
end
local function toggle()
  if shown then close();return end
  mp.commandv('script-message-to','hongrangi','close-help')
  shown=true;sel=1
  mp.commandv('script-message-to','uosc','disable-elements','quick','controls,timeline,volume')
  bind('ESC',close)
  bind('UP',function() sel=(sel-2)%#rows+1;render() end,true)
  bind('DOWN',function() sel=sel%#rows+1;render() end,true)
  bind('LEFT',function() change(sel,-1) end,true)
  bind('RIGHT',function() change(sel,1) end,true)
  bind('0',function() change(sel,0) end)
  bind('MBTN_LEFT',click)
  bind('MBTN_RIGHT',close)
  bind('MBTN_LEFT_DBL',function() end)
  render()
end
mp.observe_property('mouse-pos','native',function()
  if shown then local id=hit();if id~=hot then hot=id;render() end end
end)
mp.observe_property('osd-dimensions','native',render)
for _,r in ipairs(rows) do mp.observe_property(r[2],'number',render) end
mp.add_key_binding('F8','toggle',toggle)
mp.register_event('start-file',close)
mp.register_event('end-file',close)
mp.register_script_message('close-quick',close)

-- Some Windows D3D11 decoders stall on 4K AVC. Use the CPU on capable
-- machines only for this file. Leave HEVC/VP9/AV1 and custom hwdec alone.
local cpu=tonumber(os.getenv('NUMBER_OF_PROCESSORS')) or 0
mp.add_hook('on_preloaded', 49, function()
  if cpu<16 or mp.get_property('hwdec')~='auto-safe' then return end
  for _,t in ipairs(mp.get_property_native('track-list') or {}) do
    if t.type=='video' and not t.albumart then
      if t.codec=='h264' and (t['demux-w'] or 0)>=3840 and
         (t['demux-w'] or 0)<=4096 and (t['demux-fps'] or 0)>0 and (t['demux-fps'] or 0)<=30 then
        mp.set_property('file-local-options/hwdec','no')
      end
      return
    end
  end
end)

