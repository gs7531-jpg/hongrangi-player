-- Explicit seek while paused. Consume only local synthetic audio and never
-- activate a sound device. The parent process compares PCM to the full decode.
local mp=require 'mp'
local base=os.getenv('TEUREUM_AUDIO_TEST')
if not base or mp.get_property('ao')~='pcm' or mp.get_property('vo')~='null' then return end
local step=0
local function fail()
  mp.commandv('quit','3')
end
mp.register_event('playback-restart',function()
  if mp.get_property('current-ao')~='pcm' then return fail() end
  if step==0 then
    if not mp.get_property_native('pause') then return fail() end
    step=1
    mp.commandv('playlist-clear')
    mp.commandv('seek',1.25,'absolute+exact')
  elseif step==1 then
    step=2
    mp.set_property_native('pause',false)
  end
end)
mp.register_event('end-file',function(e)
  mp.commandv('quit',step==2 and e.reason=='eof' and '0' or '2')
end)
mp.add_timeout(.5,function() mp.commandv('loadfile',base..'/signal.mp3','replace') end)
mp.add_timeout(20,fail)
