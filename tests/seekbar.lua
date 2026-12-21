local mp=require 'mp'
-- Run only in a disposable test process. See docs/Seekbar.md.
local qa=os.getenv('TEUREUM_SEEKBAR_TEST')
if not qa or qa=='' then return end
local task
local failures=0
local function log(...)
 local f=assert(io.open(qa..'/trace.txt','a'))
 for _,s in ipairs({...}) do f:write(tostring(s),' ') end
 f:write('\n');f:close()
end
local count=0
mp.register_event('playback-restart',function()count=count+1 end)
local function test()
 local function wait(t)mp.add_timeout(t,function()local ok,why=coroutine.resume(task);if not ok then log('ERROR',why);mp.commandv('quit',3) end end);coroutine.yield()end
 wait(.92)
 local w,h=mp.get_osd_size()
 local full=mp.get_property_native('fullscreen')
 local dpi=math.min(1.6,math.max(1,mp.get_property_number('display-hidpi-scale',1)))
 local k=math.min(dpi*(full and 1.16 or 1),math.max(.82,h/450),w/405)
 local y=math.floor(h-(w/k<685 and 58 or 73)*k+.5)
 local pad=(w/k>=843 and 22 or (w/k<685 and 11 or 16))*k
 local function x(f)return math.floor(pad+f*(w-pad*2)+.5)end
 local dur=mp.get_property_number('duration')
 log('window',w,h,'full',full,'k',k,'y',y,'dur',dur,mp.get_property('input-builtin-dragging'))
 local function move(f,dy)mp.commandv('mouse',x(f),y+(dy or 0))end
 local function down()mp.commandv('keydown','MBTN_LEFT')end
 local function up()mp.commandv('keyup','MBTN_LEFT')end
 local function check(target,name,n)
   wait(.36)
   local a=(x(target)-pad)/(w-pad*2)*dur
   local b=mp.get_property_number('time-pos',-1)
   local ok=math.abs(a-b)<.13 and count>n and mp.get_property_native('fullscreen')==full
   if not ok then failures=failures+1 end
   log(name,ok and 'PASS' or 'FAIL','expected',a,'actual',b,'restart',count-n)
 end
 move(.15);wait(.18)
 local pos=mp.get_property_native('mouse-pos')
 log('pos',pos.x,pos.y,pos.hover)
 local n=count
 down();wait(.06);move(.35);wait(.08);move(.65,-25);wait(.05);move(.82,-12);wait(.06);up()
 check(.82,'drag',n)
 n=count;move(.28);wait(.18);down();wait(.04);up();check(.28,'click',n)
 n=count;move(.45);down();wait(.04);move(.71);wait(.03);up();check(.71,'fast',n)
 n=count;move(.65);wait(.12);down();wait(.055);move(.23,32);wait(.08);up();check(.23,'reverse',n)
 log('done',mp.get_property('fullscreen'));mp.commandv('quit',failures==0 and 0 or 1)
end
mp.register_event('file-loaded',function()
 if task then return end
 task=coroutine.create(test)
 local ok,why=coroutine.resume(task)
 if not ok then log('ERROR',why);mp.commandv('quit',3) end
end)
mp.add_timeout(14,function()log('timeout');mp.commandv('quit',2)end)