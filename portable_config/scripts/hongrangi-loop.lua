-- 홍랑이 플레이어 1.4: 구간 반복 정밀
--  · 측정(test/lua/loop_measure.lua, 25fps 시험 영상): 엔진의 되감기는 시작이 정확히 A(오차 0), 끝은 B 직전 프레임에서 되감겨 B 를 넘지 않는다(최대 1프레임 이르다).
--    그래서 되감기 자체는 손대지 않고, 사람 손이 못 맞추는 부분(키를 누르는 순간의 위치)을 1프레임 단위로 고칠 수 있게 한다.
--  · [  ]  \  : 시작점 / 끝점 / 해제  (끝점이 시작점보다 앞이면 받지 않고 알려 준다)
--  · Alt+[ Alt+] : 시작점을 1프레임 앞으로 / 끝점을 1프레임 뒤로 (구간 넓히기)
--    Alt+{ Alt+} : 시작점을 1프레임 뒤로 / 끝점을 1프레임 앞으로 (구간 좁히기)
local mp = require 'mp'

local function fmt(t)
  if not t then return '--' end
  local m = math.floor(t / 60); local s = t - m * 60
  if m >= 60 then local h = math.floor(m / 60); return string.format('%d:%02d:%06.3f', h, m % 60, s) end
  return string.format('%d:%06.3f', m, s)
end
local function num(name) local v = mp.get_property_number(name); return v end
local function step()
  local fps = num('container-fps') or num('estimated-vf-fps')
  if fps and fps > 1 and fps < 1000 then return 1 / fps end
  return 0.04
end
local function summary()
  local a, b = num('ab-loop-a'), num('ab-loop-b')
  if a and b then return string.format('구간 반복  %s ~ %s  (길이 %.3f초)', fmt(a), fmt(b), b - a) end
  if a then return '구간 반복 시작점 ' .. fmt(a) .. '  (끝점을 정하세요)' end
  if b then return '구간 반복 끝점 ' .. fmt(b) .. '  (시작점을 정하세요)' end
  return '구간 반복 해제'
end
local function say(msg) mp.osd_message(msg, 2.5) end

local function here() return num('time-pos') end

local function set_a()
  local t = here(); if not t then return end
  local b = num('ab-loop-b')
  if b and t >= b then say('시작점은 끝점(' .. fmt(b) .. ')보다 앞이어야 해요'); return end
  mp.set_property_number('ab-loop-a', t); say(summary())
end
local function set_b()
  local t = here(); if not t then return end
  local a = num('ab-loop-a')
  if a and t <= a then say('끝점은 시작점(' .. fmt(a) .. ')보다 뒤여야 해요'); return end
  mp.set_property_number('ab-loop-b', t); say(summary())
end
local function clear()
  mp.set_property('ab-loop-a', 'no'); mp.set_property('ab-loop-b', 'no'); say('구간 반복 해제')
end

-- which: 'a' | 'b', dir: -1(앞으로) | +1(뒤로), frames: 몇 프레임(기본 1)
local function nudge(which, dir, frames)
  local k = step() * (frames or 1)
  local a, b = num('ab-loop-a'), num('ab-loop-b')
  local dur = num('duration')
  if which == 'a' then
    if not a then say('먼저 시작점을 정하세요 ([ 키)'); return end
    local n = a + dir * k
    if n < 0 then n = 0 end
    if b and n > b - k + 1e-9 then say('시작점이 끝점에 너무 가까워요'); return end
    mp.set_property_number('ab-loop-a', n)
    mp.commandv('seek', tostring(n), 'absolute+exact')
  else
    if not b then say('먼저 끝점을 정하세요 (] 키)'); return end
    local n = b + dir * k
    if dur and n > dur then n = dur end
    if a and n < a + k - 1e-9 then say('끝점이 시작점에 너무 가까워요'); return end
    mp.set_property_number('ab-loop-b', n)
    mp.commandv('seek', tostring(math.max(n - step(), 0)), 'absolute+exact')   -- 구간의 마지막 프레임을 보여 줌
  end
  say(summary())
end

mp.add_key_binding(nil, 'set-a', set_a)
mp.add_key_binding(nil, 'set-b', set_b)
mp.add_key_binding(nil, 'clear', clear)
mp.add_key_binding(nil, 'a-earlier', function() nudge('a', -1) end)
mp.add_key_binding(nil, 'a-later', function() nudge('a', 1) end)
mp.add_key_binding(nil, 'b-later', function() nudge('b', 1) end)
mp.add_key_binding(nil, 'b-earlier', function() nudge('b', -1) end)

-- 시험: script-message-to hongrangi_loop loop-do <set-a|set-b|clear|nudge> [a|b] [-1|1] [프레임 수]
mp.register_script_message('loop-do', function(op, which, dir, frames)
  if op == 'set-a' then set_a() elseif op == 'set-b' then set_b() elseif op == 'clear' then clear()
  elseif op == 'nudge' then nudge(which, tonumber(dir) or 1, tonumber(frames) or 1) end
end)
