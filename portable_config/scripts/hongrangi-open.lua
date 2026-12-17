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

-- 글꼴: 큰 제목 = Song Myung, 단추·본문 = Malgun Gothic (portable_config\fonts). 못 읽으면 엔진이 시스템 글꼴로 대신 그린다.
local FT, FB = 'Song Myung', 'Malgun Gothic'

------------------------------------------------------------------ recent list
local recent={}
local pauseFlag=utils.join_path(cfgdir,'history-paused.flag')
local paused=utils.file_info(pauseFlag)~=nil
local broken=false
local skipped=false
local function pathkey(p)
  return (p:gsub('\\','/'):lower())
end
local function load_recent()
  recent={};broken=false
  if paused then return end
  local f=io.open(RECENT_FILE,'rb')
  if not f then broken=utils.file_info(RECENT_FILE)~=nil;return end
  local bytes=f:read(524289);f:close()
  if not bytes or #bytes>524288 then broken=true;return end
  local t=utils.parse_json(bytes)
  if type(t)~='table' then broken=true;return end
  if next(t) and not t[1] then broken=true;return end
  local seen={}
  for _,e in ipairs(t) do
    if type(e)=='table' and type(e.path)=='string' and e.path~='' and not e.path:find('://') then
      local key=pathkey(e.path)
      if not seen[key] then seen[key]=true;recent[#recent+1]=e end
      if #recent>=MAX_RECENT then break end
    else broken=true end
  end
end
local function save_recent()
  if paused or broken then return false end
  local tmp=RECENT_FILE..'.'..mp.get_property('pid')..'.tmp'
  local prev=RECENT_FILE..'.'..mp.get_property('pid')..'.prev'
  local js=utils.format_json(recent)
  if not js or #js>524288 then return false end
  local f=io.open(tmp,'wb')
  if not f then return false end
  local ok=f:write(js);local flushed=f:close()
  if not ok or not flushed then os.remove(tmp);return false end
  local had=utils.file_info(RECENT_FILE)
  if had and not os.rename(RECENT_FILE,prev) then os.remove(tmp);return false end
  if not os.rename(tmp,RECENT_FILE) then
    if had then os.rename(prev,RECENT_FILE) end
    os.remove(tmp);return false
  end
  if had then os.remove(prev) end
  return true
end
local function remember(path, fields)
  if paused or skipped or broken or not path or path == '' or path:find('://') then return end
  local entry
  for i = #recent, 1, -1 do if pathkey(recent[i].path)==pathkey(path) then entry = table.remove(recent, i) end end
  entry=entry or {};entry.path=path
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
mp.register_event('start-file', function() skipped=paused;cur = { path = mp.get_property('path') } end)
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
  if ev and ev.reason == 'error' then
    mp.osd_message('파일을 재생하지 못했습니다. 위치, 접근 권한과 파일 형식을 확인해 주세요.',3.4)
    cur={};return
  end
  if ev and ev.reason == 'eof' and cur.path then mp.commandv('delete-watch-later-config', cur.path); cur.pos = 0 end
  store_position()
end)
-- Decide before decoding. A file-loaded seek can briefly show the final frame
-- and can even emit the same audio twice with a fast, unpaced PCM output.
mp.add_hook('on_preloaded',56,function()
  if paused or skipped or not mp.get_property_native('resume-playback')
     or not mp.get_property_native('option-info/start/set-locally')
     or mp.get_property_native('option-info/start/set-from-commandline') then return end
  local path=mp.get_property('path')
  if not path or path:find('://') then return end
  local start=tonumber(mp.get_property('start',''))
  if not start or start<=0 then return end
  for _,e in ipairs(recent) do
    if pathkey(path)==pathkey(e.path) then
      local dur=mp.get_property_number('duration',0)
      if dur<=0 then dur=tonumber(e.dur) or 0 end
      if e.finished==true and dur>0 and start>dur-math.max(3,math.min(15,dur*.05)) then
        mp.set_property('file-local-options/start','0')
      end
      return
    end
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
  local e = recent[i]; if not e or paused then return end
  if not utils.file_info(e.path) then
    mp.osd_message('파일을 찾지 못했습니다. 위치나 연결된 드라이브를 확인하세요.',3);return
  end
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
local function title(e)
  local t=e.title
  if type(t)~='string' or t=='' then local _,f=utils.split_path(e.path);t=f end
  return (t:gsub('[%c]',' '))
end
local function display_name(e,fs,width)
  local name=title(e)
  for _,other in ipairs(recent) do
    if other~=e and title(other):lower()==name:lower() then
      -- Only disambiguate collisions. Never show the full path.
      local folder=e.path:gsub('\\','/'):match('([^/]+)/[^/]+$')
      if folder and folder~='' then
        return cut(folder,fs,width*.32)..'  ·  '..cut(name,fs,width*.68-3*fs)
      end
      break
    end
  end
  return cut(name,fs,width)
end

-- Dawn over a lake. ASS drawings stay sharp without bitmap assets.
local function render()
  if not idle then overlay:remove(); return end
  local w,h=mp.get_osd_size()
  if not w or w<2 or h<2 then return end
  local a=assdraw.ass_new()
  hits={}
  local function event(rgb,alpha,x,y,align)
    a:new_event(); a:pos(x or 0,y or 0)
    a:append(string.format('{\\an%d\\bord0\\shad0\\blur0\\1c&H%s&\\1a&H%02X&}',align or 7,rgb:sub(5,6)..rgb:sub(3,4)..rgb:sub(1,2),alpha or 0))
  end
  local function rect(x,y,b,d,c,r,alpha)
    event(c,alpha);a:draw_start()
    if r then a:round_rect_cw(x,y,b,d,r) else a:rect_cw(x,y,b,d) end
    a:draw_stop()
  end
  local function label(x,y,s,size,c,bold,align,font)
    event(c,nil,x,y,align or 4)
    a:append(string.format('{\\q2\\an%d\\fn%s\\fs%.1f\\b%d}%s',align or 4,font or FB,size,bold and 1 or 0,s))
  end
  local function poly(c,pts,alpha)
    event(c,alpha);a:draw_start()
    for j=1,#pts,2 do
      if j==1 then a:move_to(pts[j],pts[j+1]) else a:line_to(pts[j],pts[j+1]) end
    end
    a:draw_stop()
  end
  local k=math.min(1.65,w/740,h/435)
  local compact=w<655 or h<388
  if compact then k=math.min(1.1,w/470,h/285) end
  local pad=math.max((w-1080*k)/2,0.067*w)
  local width=w-pad*2
  local count=math.max(0,math.min(#recent,5,math.floor((h/k-298)/52)))
  if compact then count=math.max(0,math.min(#recent,2,math.floor((h/k-254)/43))) end
  local edge=h*.5+(compact and 67 or 90)*k-count*(compact and 20 or 25)*k
  local cy=math.max(75*k,edge-(compact and 106 or 139)*k)
  local mx,my=w*.78,cy+2*k
  local radius=math.min(w*.091,67*k,cy*.65)
  local ink,white,gray='10141D','FFF6E8','ACB7CA'
  rect(0,0,w,h,ink)
  -- Muted amber moon, distant ridges and reflections.
  for i=18,1,-1 do
    local r=radius*(1+0.105*i)
    rect(mx-r,my-r,mx+r,my+r,'CE795C',r*.999,250)
  end
  rect(mx-radius,my-radius,mx+radius,my+radius,'FFD6A1',radius*.999)
  for j=1,48 do
    local px=(j*0.618034%1)*w;local py=(j*0.75488%1)*my
    if px>w*.46 and (px-mx)^2+(py-my)^2>radius^2 then
      rect(px,py,px+1+(j%2),py+1+(j%2),white,nil,90+j%5*25)
    end
  end
  local shore=my+radius*.82
  rect(0,shore,w,h,ink)
  for i,c in ipairs({'835452','563F48','373343','222537'}) do
    local pts={w*.38,shore}
    for j=0,108 do
      local x=.38+.62*j/108
      local y=math.sin(x*15+i*2)+math.sin(x*31+i*4)*.38+math.sin(x*77+2*i)*.15+math.sin(x*221+i)*.08
      local ht=math.max(0,(1.09-.185*i+.4*y)*math.min(1,(x-.38)*5))
      pts[#pts+1]=x*w;pts[#pts+1]=shore-radius*ht
    end
    pts[#pts+1]=w;pts[#pts+1]=shore
    poly(c,pts)
  end
  for j=1,19 do
    local t=j/19
    local x=mx+math.sin(j*33)*radius*.19
    local y=shore+t*radius*.26
    local dx=radius*(.15+.55*(1-t))*(.56+.43*math.cos(j*72))
    rect(x-dx,y,x+dx,y+math.max(.55,k*.95),'FFC892',nil,math.floor(100+152*t))
  end
  for i=1,4 do
    local x=mx-radius*(1.86-i*.18);local y=my-radius*(.68+math.sin(i*.77)*.31)
    local r=radius*(.085+i*.012)
    poly('F3BD8B',{x-r,y,x-r*.42,y+.04*r,x,y+r*.26,x+r*.38,y-r*.16,x+r,y-r*.4,x+r*.37,y,x,y+r*.48})
  end
  for i=0,47 do
    local x=w*(.35+i*.006)
    rect(x,0,x+w*.006+.3,shore,ink,nil,math.floor(255*(i/47)^2))
  end
  local tx=pad
  label(tx,cy-9*k,'틀음',compact and 47*k or 61*k,white,false,4,FT)
  local sx=tx+(compact and 90 or 113)*k
  rect(sx,cy-28*k,sx+20*k,cy+8*k,'B33730',3*k)
  label(sx+10*k,cy-18*k,'紅',15*k,white,false,5,FT)
  label(sx+10*k,cy-2*k,'狼',15*k,white,false,5,FT)
  label(tx+1,cy+(compact and 23 or 33)*k,'영상을 이곳에 끌어 놓으세요',16.5*k,gray)
  local btnY=edge-(compact and 56 or 68)*k
  local bh=(compact and 43 or 49)*k
  local gap=10*k
  local bw=(width-2*gap)/3
  local btns={{'파일 열기','Ctrl+O',open_files},{'폴더 열기','Ctrl+Shift+O',open_folder},{'주소 열기','Ctrl+U',open_url}}
  for i,b in ipairs(btns) do
    local x=pad+(i-1)*(bw+gap)
    local hot=hover=='btn'..i
    local c=i==1 and ink or white
    rect(x,btnY,x+bw,btnY+bh,i==1 and (hot and 'FFCB94' or 'FFAA77') or (hot and '3A455B' or '242D3E'),9*k)
    local y=btnY+bh/2
    local l=x+16*k
    if i==1 then poly(c,{l,y-8*k,l+13*k,y,l,y+8*k})
    elseif i==2 then
      rect(l,y-7*k,l+8*k,y,c,1.6*k);rect(l,y-5*k,l+17*k,y+7*k,c,2*k)
    else
      rect(l,y-8*k,l+16*k,y+8*k,c,7.9*k)
      rect(l+2*k,y-6*k,l+14*k,y+6*k,hot and '3A455B' or '242D3E',5.95*k)
      rect(l,y-.8*k,l+16*k,y+.8*k,c);rect(l+7*k,y-7*k,l+9*k,y+7*k,c)
    end
    label(l+25*k,y,b[1],17*k,c,true)
    if bw/k>178 then label(x+bw-13*k,y,b[2],12.2*k,i==1 and '673421' or gray,false,6) end
    hits[#hits+1]={id='btn'..i,x0=x,x1=x+bw,y0=btnY,y1=btnY+bh,fn=b[3]}
  end
  if paused then
    label(pad,edge+14*k,'최근 목록 숨김   ·   Ctrl + Shift + J 로 다시 켜기',14*k,gray)
  end
  if count>0 then
    label(pad,edge+14*k,'최근 재생',16*k,gray,true)
    label(w-pad,edge+14*k,'목록 관리   Ctrl + J',14*k,hover=='history' and white or gray,false,6)
    hits[#hits+1]={id='history',x0=w-pad-143*k,x1=w-pad+4*k,y0=edge,y1=edge+29*k,fn=function()
      mp.commandv('script-binding','hongrangi_open/history')
    end}
    local rh=(compact and 43 or 52)*k
    local y=edge+31*k
    for i=1,count do
      local e=recent[i]
      local id='rec'..i
      local hot=hover==id
      local pos=tonumber(e.pos) or 0
      local dur=tonumber(e.dur) or 0
      if hot then rect(pad-8*k,y,w-pad+8*k,y+rh,'202B3E',6*k) end
      rect(pad,y,w-pad,y+1,'2C3545')
      label(pad+11*k,y+rh/2,string.format('%02d',i),14*k,hot and white or 'F2AC80',true,5)
      label(pad+38*k,y+rh/2,display_name(e,17*k,width-(compact and 180 or 350)*k),17*k,white)
      if not compact then
        local x=w-pad-258*k
        local v=dur>0 and math.min(1,pos/dur) or 0
        rect(x,y+rh/2-2*k,x+86*k,y+rh/2+2*k,'364057',2*k)
        if v>0 then rect(x,y+rh/2-2*k,x+math.max(4,86*v)*k,y+rh/2+2*k,'FFAA77',2*k) end
      end
      label(w-pad-36*k,y+rh/2,(pos>0 and not compact and fmt_time(pos)..' / ' or '')..fmt_time(dur),15*k,gray,false,6)
      local right=w-pad
      label(right-9*k,y+rh/2,'×',21*k,hover=='del'..i and white or '8493A9',false,5)
      hits[#hits+1]={id=id,x0=pad,x1=right-26*k,y0=y,y1=y+rh,fn=function() open_recent(i) end}
      hits[#hits+1]={id='del'..i,x0=right-26*k,x1=right+6*k,y0=y,y1=y+rh,fn=function()
        local old=table.remove(recent,i)
        if not save_recent() then table.insert(recent,i,old);mp.osd_message('목록을 저장하지 못했습니다. 원본을 보존했습니다.') end
        hover=nil;render()
      end}
      y=y+rh
    end
  end
  if h-edge-count*(compact and 43 or 52)*k>64*k then
    local foot={{'F1  도움말', 'hongrangi/help'}, {'F8  빠른 조절', 'hongrangi_quick/toggle'},
                {'F9  재생 도구','hongrangi_tools/menu'}}
    if count==0 and not paused then foot[#foot+1]={'Ctrl+J  최근 재생','hongrangi_open/history'} end
    local x=pad
    for i,btn in ipairs(foot) do
      local ww=(i==1 and 81 or (i==4 and 126 or 106))*k
      local id='foot'..i
      if x+ww<=w-pad then
        if hover==id then rect(x-6*k,h-39*k,x+ww-6*k,h-7*k,'242D3E',6*k) end
        label(x,h-23*k,btn[1],14*k,hover==id and white or gray)
        hits[#hits+1]={id=id,x0=x-6*k,x1=x+ww-6*k,y0=h-39*k,y1=h-7*k,fn=function()mp.commandv('script-binding',btn[2])end}
        x=x+ww+5*k
      end
    end
    if width/k>582 then label(w-pad,h-23*k,'오른쪽 클릭  전체 메뉴',14*k,gray,false,6) end
  end
  overlay.res_x,overlay.res_y=w,h
  overlay.data=a.text;overlay.z=-10;overlay:update()
end
local function toggleHistory()
  if paused then
    local f=io.open(pauseFlag,'rb')
    if not f then mp.osd_message('설정 폴더를 확인해 주세요');return end
    local mark=f:read(32);f:close()
    if mark~='teureum-recents-off' or not os.remove(pauseFlag) then
      mp.osd_message('목록 설정을 변경하지 못했습니다');return
    end
    paused=false;load_recent()
  else
    local f=io.open(pauseFlag,'wb')
    if not f then mp.osd_message('설정 폴더를 확인해 주세요');return end
    local ok=f:write('teureum-recents-off');local done=f:close()
    if not ok or not done then mp.osd_message('목록 설정을 저장하지 못했습니다');return end
    paused=true;recent={};skipped=true
  end
  mp.set_property_native('user-data/teureum/recents-paused',paused)
  mp.osd_message(paused and '최근 목록 숨김 · 기록 중단  (이어보기는 유지)' or '다음 파일부터 최근 목록 기록',2)
  render()
end
local mt='teureum-history'
local function history(title,items)
  mp.commandv('script-message-to','uosc','open-menu',utils.format_json({
    title=title,type=mt,items=items,callback={mp.get_script_name(),'history-event'},
    footnote='이 목록만 관리합니다. 파일과 이어보기 위치는 유지됩니다.',search_style='disabled'}))
end
local function showHistory()
  mp.commandv('script-message-to','hongrangi','close-help')
  mp.commandv('script-message-to','hongrangi_quick','close-quick')
  mp.commandv('script-message-to','hongrangi_tools','close-jump')
  local items={{title=paused and '최근 목록 다시 켜기' or '목록 숨기고 기록 중단',hint='Ctrl+Shift+J',value='toggle'}}
  if not paused and #recent>0 then
    items[#items+1]={title='목록 비우기…',hint=tostring(#recent)..'개',value='request',separator=true}
    for i,e in ipairs(recent) do
      items[#items+1]={title=display_name(e,15,560),hint=fmt_time(tonumber(e.pos) or 0),value=i}
    end
  end
  history(paused and '최근 재생  ·  기록 중단됨' or '최근 재생',items)
end
mp.register_script_message('history-event',function(s)
  local e=utils.parse_json(s)
  if not e or e.type~='activate' then return end
  local v=e.value
  mp.commandv('script-message-to','uosc','close-menu',mt)
  if v=='toggle' then toggleHistory()
  elseif v=='request' then
    mp.add_timeout(.08,function()
      history('최근 목록을 비울까요?',{{title='취소',value='cancel'},{title='목록만 비우기',value='clear'}})
    end)
  elseif v=='clear' and not paused then
    local prev=recent;recent={}
    if save_recent() then skipped=true;mp.osd_message('최근 목록을 비웠습니다')
    else recent=prev;mp.osd_message('기존 기록을 보존했습니다. 설정 폴더를 확인하세요.') end
    render()
  elseif type(v)=='number' and not paused then open_recent(v) end
end)
mp.add_key_binding(nil,'history',showHistory)
mp.add_key_binding(nil,'history-toggle',toggleHistory)
mp.set_property_native('user-data/teureum/recents-paused',paused)

local function hit_at(x, y)
  for _, r in ipairs(hits) do if x >= r.x0 and x <= r.x1 and y >= r.y0 and y <= r.y1 then return r end end
end

local function on_click()
  if mp.get_property_native('user-data/teureum/panel') or mp.get_property_native('user-data/uosc/menu/type') then return end
  local m = mp.get_property_native('mouse-pos'); if not m then return end
  local r = hit_at(m.x, m.y); if r then r.fn() end
end

local function set_idle(v)
  idle = v
  -- Keep playback controls from covering the home shortcuts and recent items.
  mp.commandv('script-message-to','uosc','disable-elements','hongrangi-home',idle and 'controls,timeline,volume' or '')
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
