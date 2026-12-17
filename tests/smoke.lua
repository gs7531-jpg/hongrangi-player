-- Headless smoke checks. Only run inside the freshly extracted test directory.
local mp=require 'mp'
local root=os.getenv('TEUREUM_QA')
if not root or mp.get_property('vo')~='null' or mp.get_property('ao')~='null' then return end
local function record(s)
  local f=assert(io.open(root..'/checks.txt','a')); f:write(s..'\n');f:close()
end
local function check(label,ok) record((ok and 'PASS ' or 'FAIL ')..label) end
local function sleep(n) coroutine.yield(n) end
local restarts=0
mp.register_event('playback-restart',function()restarts=restarts+1 end)
local function waitPlayback(fn)
  local n=restarts
  fn()
  local limit=mp.get_time()+5
  while restarts==n and mp.get_time()<limit do sleep(.04) end
  assert(restarts>n,'no playback restart')
  sleep(.15)
end
local function seek(t)
  waitPlayback(function()mp.commandv('seek',t,'absolute+exact')end)
end
local function load(name)
  waitPlayback(function()mp.commandv('loadfile',root..'/fixtures/'..name..'.y4m','replace')end)
  mp.set_property_native('pause',true)
  seek(1)
end
local function count()
  local n=0
  for _,t in ipairs(mp.get_property_native('track-list') or {}) do if t.type=='sub' then n=n+1 end end
  return n
end
local function text()return mp.get_property('sub-text','')end
local function key(k)mp.commandv('keypress',k);sleep(.18)end
local function run()
  sleep(.4)
  load('episode 1')
  check('two SAMI tracks without episode 10',count()==2)
  check('Korean CP949',text()=='안녕, 틀음')
  seek(3.5);check('explicit blank',text()=='')
  seek(5.5);check('next line',text()=='두 번째 줄')
  key('Alt+r')
  check('loop start',mp.get_property_number('ab-loop-a')==5)
  check('loop end',mp.get_property_number('ab-loop-b')==8)
  key('\\')
  key('Alt+RIGHT')
  check('subtitle timing',math.abs(mp.get_property_number('sub-delay')-.1)<.001)
  key('Ctrl+Alt+s')
  load('chapter 1')
  check('do not match chapter 10.srt',count()==0)
  check('delay isolated',mp.get_property_number('sub-delay')==0)
  load('episode 1')
  check('delay restored',math.abs(mp.get_property_number('sub-delay')-.1)<.001)
  load('utf16')
  check('UTF16 SAMI',text()=='안녕, 틀음' and count()==2)
  load('caption')
  check('language suffix',text()=='첫 대사')
  load('srt')
  check('CP949 SubRip',text()=='첫 대사')
  key('g');key('5');key('ENTER');sleep(.3)
  check('jump to seconds',math.abs(mp.get_property_number('time-pos')-5)<.12)
  check('paused after jump',mp.get_property_native('pause'))
  key('F8');key('RIGHT')
  check('speed increase',math.abs(mp.get_property_number('speed')-1.1)<.001)
  key('0');key('ESC')
  check('reset speed',mp.get_property_number('speed')==1)
  -- Finishing a file must not undo a new caller-supplied start position.
  seek(9.5)
  mp.commandv('stop')
  local deadline=mp.get_time()+4
  while not mp.get_property_native('idle-active') and mp.get_time()<deadline do sleep(.04) end
  sleep(.15)
  local old=restarts
  waitPlayback(function()
    mp.commandv('loadfile',root..'/fixtures/srt.y4m','replace',-1,'start=3.2,pause=yes')
  end)
  check('explicit start after completion',math.abs(mp.get_property_number('time-pos')-3.2)<.12)
  check('single start after completion',restarts==old+1)
  -- A folder name is always passed as one literal argument, without a shell.
  local utils=require 'mp.utils'
  local function testDirectory(path,id)
    local marker=root..'/dir-'..id..'.txt'
    mp.commandv('script-message-to','hongrangi_playlist','pl-test-mkdir',marker,path)
    local limit=mp.get_time()+5
    repeat
      sleep(.04)
      local f=io.open(marker,'rb')
      if f then
        local result=f:read('*a')
        f:close()
        if result and #result>0 then return result end
      end
    until mp.get_time()>limit
    return 'timeout'
  end
  local folder=root.."/한글 %TEMP% [A] & 'docs'/재생목록"
  local created=testDirectory(folder,1)
  local info=utils.file_info(folder)
  check('literal playlist directory',created=='ok' and info and info.is_dir)
  local existing=root..'/fixtures/srt.srt'
  local original=utils.file_info(existing)
  check('regular file not a directory',testDirectory(existing,2)=='fail' and
    original and original.size==utils.file_info(existing).size)
end
local co=coroutine.create(run)
local function resume()
  local ok,t=coroutine.resume(co)
  if not ok then record('FATAL '..tostring(t));mp.commandv('quit','1')
  elseif coroutine.status(co)=='dead' then record('DONE');mp.commandv('quit','0')
  else mp.add_timeout(t,resume) end
end
resume()
