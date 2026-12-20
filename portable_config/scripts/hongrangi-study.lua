-- Teureum Study preview. Local files only, no automatic installs or telemetry.
local mp=require 'mp'
local u=require 'mp.utils'
local dir=u.join_path(os.getenv('LOCALAPPDATA') or '.', 'Teureum')
local app=os.getenv('HONGRANGI_APPDIR') or mp.command_native({'expand-path','~~/..'})
local run,serial,shadow,repeatAt,lastEnd=nil,0,false,nil,nil
local function note(s) mp.osd_message(s,3) end
local function read(path)
    local f=io.open(path,'rb')
    if not f then return nil end
    local data=f:read('*a');f:close()
    return u.parse_json((data:gsub('^\239\187\191','')))
end
local function path(r,ext) return u.join_path(dir,r.key..ext) end
local function tracks() return mp.get_property_native('track-list') or {} end
local function lookup(r,ext)
    local function norm(p) return (p or ''):gsub('\\','/'):lower() end
    for _,t in ipairs(tracks()) do
        if t.type=='sub' and norm(t['external-filename'])==norm(path(r,ext)) then return t.id end
    end
end
local function unload(r)
    for _,ext in ipairs({'.src.srt','.ko.srt'}) do
        local id=lookup(r,ext)
        if id and mp.get_property('path') then mp.commandv('sub-remove',id) end
        os.remove(path(r,ext))
    end
    os.remove(path(r,'.json'))
end
local function stop(silent)
    local r=run
    run=nil
    if r then
        if r.request then mp.abort_async_command(r.request) end
        unload(r)
        if r.prev and mp.get_property('path') and not silent then
            mp.set_property('secondary-sid','no')
            mp.set_property('sid',r.prev)
            mp.set_property('secondary-sid',r.prev2)
            mp.set_property_native('sub-visibility',r.vis)
            mp.set_property_native('secondary-sub-visibility',r.vis2)
        end
    end
    if not silent then note('자동 자막 종료 · 이전 자막으로 복귀') end
end
local errors={exists='같은 이름의 자막이 있어 저장하지 않았습니다',silent='인식한 대사가 없습니다',
    changed='원본이 바뀌어 저장을 중단했습니다',audio='오디오가 없습니다',track='오디오 트랙을 확인하세요',
    path='로컬 드라이브의 파일만 지원합니다',time='재생 시간을 확인하세요',
    error='자막을 만들 수 없습니다 · 모델 및 파일 형식 확인'}
local function attach(r)
    local saved=mp.get_property('sid','no')
    local second=mp.get_property('secondary-sid','no')
    local id1,id2=lookup(r,'.src.srt'),lookup(r,'.ko.srt')
    if not r.loaded then
        mp.set_property('secondary-sid','no')
        mp.commandv('sub-add',path(r,'.src.srt'),'select','원문 · AI',r.lang)
        mp.commandv('sub-add',path(r,'.ko.srt'),'auto','한국어 · 자동 번역','ko')
        r.loaded=true
        mp.add_timeout(.13,function()
            if run~=r then return end
            local ko=lookup(r,'.ko.srt')
            if not ko or not lookup(r,'.src.srt') then note('자막 트랙을 확인하세요 · Alt+S');return end
            mp.set_property_number('secondary-sid',ko)
            mp.set_property_native('sub-visibility',true)
            mp.set_property_native('secondary-sub-visibility',true)
        end)
    else
        local original=tostring(id1)==saved
        local translated=tostring(id2)==second
        if id1 then mp.commandv('sub-reload',id1) end
        id2=lookup(r,'.ko.srt')
        if id2 then mp.commandv('sub-reload',id2) end
        if original then mp.set_property('sid',tostring(lookup(r,'.src.srt') or 'no')) end
        if translated then mp.set_property('secondary-sid',tostring(lookup(r,'.ko.srt') or 'no')) end
    end
    return true
end
local function update(r,finished)
    if r~=run then return end
    local s=read(path(r,'.json'))
    if not s then
        if finished then note('자막 도우미 실행 실패 · study 폴더의 설치 안내를 확인하세요') end
        return
    end
    r.status=s
    if errors[s.state] then
        if finished then note(errors[s.state]) end
        return
    end
    if s.count>r.count then
        r.count=s.count
        attach(r)
    end
    if not r.ready then
        r.ready=true
        if r.resume and mp.get_property_native('pause') and math.abs(mp.get_property_number('time-pos',0)-r.at)<.4 then
            mp.set_property_native('pause',false)
        end
        note('원문 + 한국어 자동 자막 · Alt+V 번역 가리기')
    end
    if not r.save and r.ready then
        local now=mp.get_property_number('time-pos',0)
        if r.hold and (math.abs(now-r.hold)>.4 or not mp.get_property_native('pause')) then r.hold=nil end
        if r.hold and (s['end']>now+.6 or s.state=='done') then
            mp.set_property_native('pause',false)
            r.hold=nil
        elseif s.state=='progress' and s['end']<r.duration and now>=s['end']-.35 and not mp.get_property_native('pause') then
            r.hold=now
            mp.set_property_native('pause',true)
            note('다음 구간을 듣고 있어요 · F11 진행률 / 종료')
        end
    end
    if finished then
        local text=({saved='영상 옆에 한국어·원어 SRT 저장',done='현재 구간 분석 완료'})[s.state] or '분석 중단'
        note(('%s · %d문장 · 확인 필요 %d'):format(text,s.count,s.low))
        mp.msg.info('Study '..s.state..' '..s.count)
    end
end
local function start(lang,save)
    local file=mp.get_property('path','')
    local duration=mp.get_property_number('duration',0)
    if not file:match('^%a:[/\\]') or duration<=0 or duration>86400 then
        note('길이를 알 수 있는 로컬 영상 파일을 열어 주세요');return
    end
    local cfg=read(u.join_path(dir,'study.json'))
    if not cfg or not cfg.python or not u.file_info(cfg.python) then
        note('자동 자막 준비 필요 · study 폴더의 설치 안내를 확인하세요');return
    end
    if save and not cfg.full then note('전체 저장에는 정밀 모드 설치가 필요합니다 · setup.py --full');return end
    local index=nil
    for _,tr in ipairs(tracks()) do
        if tr.type=='audio' and tr.selected and not tr.external then index=tr['ff-index'] end
    end
    if not index then note('영상의 내장 오디오를 선택하세요');return end
    if run and run.request and run.save then
        note('저장 중입니다 · 바꾸려면 먼저 자동 자막을 종료하세요');return
    end
    if run then stop(false) end
    serial=serial+1
    local at=mp.get_property_number('time-pos',0)
    local from=save and 0 or math.max(0,at-1.5)
    local key=('study-%d-%d-%d'):format(mp.get_property_number('pid',0),os.time(),serial)
    local r={key=key,at=at,lang=lang,save=save,count=0,from=from,duration=duration,
        prev=mp.get_property('sid','no'),prev2=mp.get_property('secondary-sid','no'),
        vis=mp.get_property_native('sub-visibility'),vis2=mp.get_property_native('secondary-sub-visibility'),
        resume=not save and not mp.get_property_native('pause')}
    run=r
    local args={cfg.python,'-I','-B','-X','utf8',u.join_path(app,'study/captions.py'),file,key,lang,
        tostring(duration),tostring(index),tostring(from)}
    if save then args[#args+1]='--save' end
    mp.set_property_native('pause',true)
    note(save and '전체 분석 시작 · 저장 완료까지 파일을 열어 두세요' or '현재 위치부터 듣는 중 · 첫 구간 준비 후 재생')
    r.request=mp.command_native_async({name='subprocess',playback_only=true,capture_stdout=true,
        capture_stderr=true,capture_size=65536,args=args},function(ok,res)
        r.request=nil
        if r==run then update(r,true) else unload(r) end
    end)
end
local function pauseToggle()
    shadow=not shadow;lastEnd=nil
    note(shadow and '따라 말하기 켬 · 대사 끝에 멈춤 · Space 계속' or '따라 말하기 끔')
end
local function replay()
    local a=mp.get_property_number('sub-start') or repeatAt
    if not a then note('대사가 표시될 때 눌러 주세요');return end
    lastEnd=nil
    mp.commandv('seek',math.max(0,a+mp.get_property_number('sub-delay',0)-.08),'absolute+exact')
    mp.set_property_native('pause',false)
end
local function status()
    if not run then return '자동 자막은 이 PC에서 처리합니다' end
    local s=run.status
    if not s then return '첫 구간 분석 중' end
    if errors[s.state] then return errors[s.state] end
    return ('%d%% · %d문장 · 확인 필요 %d'):format(math.min(100,math.floor(100*(s['end']-run.from)/(run.duration-run.from)+.5)),s.count,s.low)
end
local function menu()
    local items={}
    local function row(title,hint,id,active)
        items[#items+1]={title=title,hint=hint,value=id,active=active or false}
    end
    row('대사 끝에서 멈추기',shadow and '켜짐 · Space 계속' or '따라 말하기','shadow',shadow)
    row('같은 문장 다시 듣기','Alt+J','replay')
    row('번역 보이기 / 가리기','Alt+V','hide')
    row('현재 대사 반복 / 해제','Alt+R','loop')
    row('듣기 속도 전환','0.75 → 0.9 → 1배','rate')
    row('영어 → 한국어','여기부터 자동 자막','en')
    row('일본어 → 한국어','여기부터 자동 자막','ja')
    row('영어 전체 저장','한·영 SRT','save-en')
    row('일본어 전체 저장','한·일 SRT','save-ja')
    if run then row('자동 자막 종료','임시 자막 지우기','stop') end
    mp.commandv('script-message-to','uosc','open-menu',u.format_json({
        type='study',title='어학 연습  ·  F11',items=items,footnote=status(),search_style='disabled',
        callback={mp.get_script_name(),'study-event'}}))
end
local function action(v)
    if v=='en' or v=='ja' then start(v,false)
    elseif v=='save-en' or v=='save-ja' then start(v:sub(-2),true)
    elseif v=='stop' then stop(false)
    elseif v=='shadow' then pauseToggle()
    elseif v=='replay' then replay()
    elseif v=='rate' then
        local speed=mp.get_property_number('speed',1)
        speed=math.abs(speed-.75)<.01 and .9 or math.abs(speed-.9)<.01 and 1 or .75
        mp.set_property_number('speed',speed);note('듣기 속도 '..speed..'×')
    elseif v=='hide' then mp.commandv('script-binding','hongrangi_tools/toggle-secondary')
    elseif v=='loop' then mp.commandv('script-binding','hongrangi_tools/cue-loop') end
end
mp.register_script_message('study-event',function(s)
    local ev=u.parse_json(s)
    if ev and ev.type=='activate' then
        mp.commandv('script-message-to','uosc','close-menu','study')
        mp.add_timeout(.08,function()action(ev.value)end)
    end
end)
mp.add_key_binding('F11','study',menu)
mp.add_key_binding('Alt+j','replay',replay)
mp.add_key_binding('Alt+p','pause-after-line',pauseToggle)
mp.add_key_binding('Alt+i','progress',function()note(status())end)
mp.add_periodic_timer(.3,function()
    if run and run.request then update(run,false) end
end)
mp.add_periodic_timer(.04,function()
    if not shadow or mp.get_property_native('pause') or mp.get_property_native('seeking') then return end
    local a=mp.get_property_number('sub-start')
    local b=mp.get_property_number('sub-end')
    if not a or not b or b<=a then return end
    repeatAt=a
    local remain=b+mp.get_property_number('sub-delay',0)-mp.get_property_number('time-pos',0)
    if remain>=0 and remain<.09 and lastEnd~=b then
        lastEnd=b
        mp.set_property_native('pause',true);note('따라 말해 보세요 · Alt+J 다시 듣기 · Space 계속')
    end
end)
mp.register_event('seek',function() lastEnd=nil;repeatAt=nil end)
mp.register_event('end-file',function() stop(true);repeatAt=nil;lastEnd=nil;shadow=false end)
mp.register_event('shutdown',function() stop(true) end)
