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
    os.remove(path(r,'.clock'))
end
local function stop(silent)
    local r=run
    run=nil
    if r then
        if r.debounce then r.debounce:kill() end
        if r.edit then mp.abort_async_command(r.edit) end
        if r.request then mp.abort_async_command(r.request) end
        unload(r)
        if r.prev and mp.get_property('path') and not silent then
            mp.set_property('secondary-sid','no')
            mp.set_property('sid',r.prev)
            mp.set_property('secondary-sid',r.prev2)
            mp.set_property_native('sub-visibility',r.vis)
            mp.set_property_native('secondary-sub-visibility',r.vis2)
            if (r.hold or (r.resume and not r.ready)) then mp.set_property_native('pause',false) end
        end
    end
    if not silent then note('자동 자막 종료 · 이전 자막으로 복귀') end
end
local errors={review='교정본을 확인하세요 · 원본 자막은 유지됩니다',no_review='저장한 교정본이 없습니다',pair='저장한 한·일 자막의 문장 수와 시각이 일치하는지 확인하세요',choose_sub='내장 일본어 자막이 여러 개예요 · 자막 트랙을 선택하고 다시 실행하세요',no_text='읽을 수 있는 일본어 텍스트 자막이 없습니다 · 음성 자동 자막을 선택하세요',overlap='서로 겹치는 자막이 있어 중단했습니다 · 다른 트랙이나 음성 자동 자막을 선택하세요',srt_time='원문 자막 시간이 영상 길이를 넘습니다 · 원문 확인 후 다시 시도하세요',srt='일본어 원문 파일 한 개를 확인하세요 · .ja/.jpn + SRT, VTT, ASS, SSA 또는 내장 자막',exists='같은 이름의 자막이 있어 저장하지 않았습니다',silent='인식한 대사가 없습니다',
    changed='원본이 바뀌어 저장을 중단했습니다',audio='오디오가 없습니다',track='오디오 트랙을 확인하세요',
    path='로컬 드라이브의 파일만 지원합니다',time='재생 시간을 확인하세요',
    error='자막을 만들 수 없습니다 · 모델 및 파일 형식 확인'}
-- A reload removes the previous track before the decoder accepts the next
-- one. Prime both replacement tracks first, then change the two selectors
-- together and retire the old ids. The user can hide one of the tracks.
local function replacePair(r,a,b)
    if not a or not b or r.pair or r.save or r.lang~='ja' then return false end
    local aj=mp.get_property_number('sid',-1)
    local ak=mp.get_property_number('secondary-sid',-1)
    if aj~=a or ak~=b then return false end
    local function load(ext,label,lang)
        local before={}
        for _,t in ipairs(tracks()) do if t.type=='sub' then before[t.id]=true end end
        local file=path(r,ext)
        local ok=mp.commandv('sub-add',file,'auto',label,lang)
        if not ok then return end
        for _,t in ipairs(tracks()) do
            local f=(t['external-filename'] or ''):gsub('\\','/'):lower()
            if t.type=='sub' and not before[t.id] and f==file:gsub('\\','/'):lower() then return t.id end
        end
    end
    local j=load('.src.srt','원문 · AI',r.lang)
    if not j then return false end
    local k=load('.ko.srt','한국어 · 자동 번역','ko')
    local function selectPair(primary,secondary)
        mp.command(('set sid %d; set secondary-sid %d'):format(primary,secondary))
    end
    if k and mp.get_property_number('sid')==a and mp.get_property_number('secondary-sid')==b then
        selectPair(j,k)
        if mp.get_property_number('sid')==j and mp.get_property_number('secondary-sid')==k then
            mp.commandv('sub-remove',a)
            mp.commandv('sub-remove',b)
            return true
        end
        selectPair(a,b)
    end
    mp.commandv('sub-remove',j)
    if k then mp.commandv('sub-remove',k) end
    return false
end
local function attach(r)
    local saved=mp.get_property('sid','no')
    local second=mp.get_property('secondary-sid','no')
    local id1,id2=lookup(r,'.src.srt'),lookup(r,'.ko.srt')
    if not r.loaded then
        mp.set_property('secondary-sid','no')
        mp.commandv('sub-add',path(r,'.src.srt'),'select',r.reviewed and '일본어 · 교정' or '원문 · AI',r.lang)
        mp.commandv('sub-add',path(r,'.ko.srt'),'auto',r.reviewed and '한국어 · 교정' or '한국어 · 자동 번역','ko')
        r.loaded=true
        mp.add_timeout(.025,function()
            if run~=r then return end
            local ko=lookup(r,'.ko.srt')
            if not ko or not lookup(r,'.src.srt') then note('자막 트랙을 확인하세요 · Alt+S');return end
            mp.set_property_number('secondary-sid',ko)
            mp.set_property_native('sub-visibility',true)
            mp.set_property_native('secondary-sub-visibility',true)
        end)
    else
        if replacePair(r,id1,id2) then return true end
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
local function resume(r)
    if not r.save and (r.hold or (r.resume and not r.ready)) then
        mp.set_property_native('pause',false)
        r.hold=nil
    end
end
local function caution(d)
    if not d or not d.skipped or d.skipped==0 then return '' end
    local labels={{'memory','메모리'},{'sync','시각·소리'},{'speech','판독 불가'},{'model','모델 파일'},{'engine','인식기'}}
    local reasons={}
    for _,p in ipairs(labels) do
        local n=d.skip_causes and d.skip_causes[p[1]]
        if n and n>0 then reasons[#reasons+1]=p[2]..' '..n end
    end
    local tail=#reasons>0 and ' ('..table.concat(reasons,', ')..')' or ''
    return (' · 추가 대조 미확인 %d'):format(d.skipped)..tail
end
-- mpv replaces track ids while a subtitle file is reloaded. Keep the
-- current pair stable while the worker is only appending future cues.
-- Check the new deadline on the short tick, also after worker exit.
local function flushTracks(r,force)
    if not r or run~=r or not r.queued then return end
    local s=r.status
    if not s or errors[s.state] then r.queued=nil;return end
    if not force and r.loaded and r.lang=='ja' and not r.save and not r.pair
            and not mp.get_property_native('pause') and not mp.get_property_native('seeking') then
        local pos=mp.get_property_number('time-pos',r.at)-mp.get_property_number('sub-delay',0)
        local bound=r.fetched or r.at
        local rate=mp.get_property_number('speed',1)
        local guard=math.max(.105,math.min(1.2,.123*rate))
        if rate>0 and rate<=3 and pos>=r.from-.13 and bound-pos>guard then
            local a=mp.get_property_number('sub-start')
            local b=mp.get_property_number('sub-end')
            -- A revision to a held line can change text and timing. Always
            -- refresh it immediately. A future append cannot change it.
            local live=a and b and a-.05<=pos and pos<=b+.02
            if live and not r.revisedCue and (b-pos>guard or bound-b>.35) then return end
        end
    end
    r.queued=nil
    r.revisedCue=nil
    if attach(r) then
        r.fetched=s['end']
        r.count=s.count
    end
end
local function update(r,finished)
    if r~=run then return end
    if not finished and r.request and not r.save and not r.compare and not r.pair and r.lang=='ja'
        and (not r.lasttick or mp.get_time()-r.lasttick>=.64) then
        r.lasttick=mp.get_time()
        local f=io.open(path(r,'.clock'),'wb')
        if f then
            f:write(('%.4f %.4f %d'):format(mp.get_property_number('time-pos',r.at),
                mp.get_property_number('speed',1),mp.get_property_native('pause') and 1 or 0))
            f:close()
        end
    end
    local s=read(path(r,'.json'))
    if not s then
        if finished then resume(r);note('자막 도우미 실행 실패 · study 폴더의 설치 안내를 확인하세요') end
        return
    end
    local revised=r.status and s.low and r.status.low and s.low<r.status.low
    if r.status and r.status.device and s.device and s.device.revised then
        revised=revised or (s.device.revised~=(r.status.device.revised or 0))
    end
    r.status=s
    if errors[s.state] then
        if finished then
            resume(r)
            if r.sidecar and r.loaded then stop(false) end
            note(errors[s.state])
        end
        return
    end
    if (s.count>r.count or (revised and s.count>0)) and (not r.save or s.state=='saved') then
        r.queued=true
        if revised then r.revisedCue=true end
        flushTracks(r,false)
    end
    if not r.save and not r.ready and (s.count>0 or s['end']>r.at+1.5) then
        r.ready=true
        if r.resume and mp.get_property_native('pause') and math.abs(mp.get_property_number('time-pos',0)-r.at)<.4 then
            mp.set_property_native('pause',false)
        end
        note('원문 + 한국어 자동 자막 · Alt+V 번역 가리기')
    end
    if not r.save and r.ready then
        local now=mp.get_property_number('time-pos',0)
        -- An initial silent interval already ends before the VAD boundary.
        -- Refuse to pause a second time solely for that padding.
        local spoken=r.lang=='ja' and not r.sidecar and not r.pair
        local speed=mp.get_property_number('speed',1)
        r.early=spoken and speed<=1.6 and s.count<=2 and s['end']<=r.at+4 and s['end']>=r.at
        local guard=(s.count==0 and spoken) and .045 or .35
        -- Poll at each tick for short opening phrases. A minimum margin
        -- stays ahead of the last verified audio sample at study speeds.
        if r.early and s.count>0 then
            guard=math.min(.35,math.max(.13,.17*speed))
        end
        if r.hold and (math.abs(now-r.hold)>.4 or not mp.get_property_native('pause')) then r.hold=nil end
        if r.hold and (s['end']>now+.6 or s.state=='done') then
            mp.set_property_native('pause',false)
            r.hold=nil
        elseif s.state=='progress' and s['end']<r.duration and now>=s['end']-guard and not mp.get_property_native('pause') then
            r.hold=now
            mp.set_property_native('pause',true)
            note('다음 구간을 듣고 있어요 · F11 진행률 / 종료')
        end
    end
    if finished then
        if s.state=='progress' then resume(r) end
        local text=({saved=r.sidecar and '원문은 그대로 · 한국어 SRT 저장 완료' or '영상 옆에 한국어·원어 SRT 저장',done='현재 구간 분석 완료'})[s.state] or '분석 중단'
        if r.reviewed and s.device and s.device.revision then text=('교정본 %d · Alt+U 대사 교정'):format(s.device.revision) end
        local extra=caution(s.device):gsub('^ · ','\n'):gsub(' %(','\n(')
        mp.osd_message(('%s\n%d문장 · 확인 필요 %d · Alt+I 상세'):format(text,s.count,s.low)..extra,extra~='' and 6 or 4)
        mp.msg.info('Study '..s.state..' '..s.count..' '..u.format_json(s.device or {}))
    end
end
local function start(lang,save,sidecar,autoplay,compare,selected,pair,reviewed)
    if run and run.edit then note('열려 있는 교정 창을 먼저 닫아 주세요');return end
    local file=mp.get_property('path','')
    local duration=mp.get_property_number('duration',0)
    if not file:match('^%a:[/\\]') or duration<=0 or duration>86400 then
        note('길이를 알 수 있는 로컬 영상 파일을 열어 주세요');return
    end
    local cfg=read(u.join_path(dir,'study.json'))
    if not cfg or not cfg.python or not u.file_info(cfg.python) then
        note('자동 자막 준비 필요 · study 폴더의 설치 안내를 확인하세요');return
    end
    if (compare or (save and not sidecar)) and not cfg.full then note('정밀 모드 설치가 필요합니다 · setup.py --full');return end
    local index=nil
    local source=selected or -1
    for _,tr in ipairs(tracks()) do
        if sidecar and not selected and tr.type=='sub' and tr.selected and not tr.external and tr['ff-index'] then
            source=tr['ff-index']
        end
        if tr.type=='audio' and tr.selected and not tr.external then index=tr['ff-index'] end
    end
    if not index and not sidecar and not pair then note('영상의 내장 오디오를 선택하세요');return end
    if run and run.request and run.save then
        note('저장 중입니다 · 바꾸려면 먼저 자동 자막을 종료하세요');return
    end
    if run then stop(false) end
    index=index or -1
    serial=serial+1
    local at=mp.get_property_number('time-pos',0)
    local from=(save or pair) and 0 or math.max(0,at-1.5)
    local key=('study-%d-%d-%d'):format(mp.get_property_number('pid',0),os.time(),serial)
    local r={pair=pair,reviewed=reviewed,sidecar=sidecar,source=source,compare=compare,key=key,at=at,lang=lang,save=save,count=0,from=from,duration=duration,
        prev=mp.get_property('sid','no'),prev2=mp.get_property('secondary-sid','no'),
        vis=mp.get_property_native('sub-visibility'),vis2=mp.get_property_native('secondary-sub-visibility'),
        resume=not save and (autoplay or not mp.get_property_native('pause'))}
    run=r
    local args={cfg.python,'-I','-B','-X','utf8',u.join_path(app,'study/captions.py'),file,key,lang,
        tostring(duration),tostring(index),tostring(from)}
    if pair then args[#args+1]='--pair' end
    if reviewed then args[#args+1]='--reviewed' end
    if save then args[#args+1]='--save' end
    if sidecar then args[#args+1]='--sidecar';args[#args+1]='--internal';args[#args+1]=tostring(source) end
    if compare then args[#args+1]='--compare' end
    mp.set_property_native('pause',true)
    note(pair and '저장된 한·일 자막 시각 확인 중' or sidecar and save and '일본어 원문 번역 · 영상 옆에 한국어 자막만 저장' or sidecar and '일본어 자막 원문 번역 중 · 음성 인식 생략' or compare and '일본어 정밀 대조 중 · 첫 문장 준비에 시간이 걸려요' or save and '전체 분석 시작 · 저장 완료까지 파일을 열어 두세요' or '현재 위치부터 듣는 중 · 첫 구간 준비 후 재생')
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
local function status(detail)
    if not run then return '자동 자막은 이 PC에서 처리합니다' end
    local s=run.status
    if not s then return '첫 구간 분석 중' end
    if errors[s.state] then return errors[s.state] end
    local extra=''
    local d=s.device
    local function label(v)
        local first=d[v..'_first']
        if first and first~=d[v] then return first..' → '..d[v] end
        if first then return d[v]..' ('..tostring(d[v..'_changes'] or 1)..'회 전환)' end
        return d[v]
    end
    if d and d.revision then extra=extra..(' · 교정본 %d'):format(d.revision) end
    if d and d.asr and d.asr~='' then extra=extra..' · 음성 '..label('asr') end
    if d and d.mt and d.mt~='' then extra=extra..' · 대조 '..label('mt') end
    if d and d.conversation then extra=extra..(' · 대화 대조 %d'):format(d.conversation) end
    if d and d.deferred_ok then extra=extra..(' · 대기 후 대조 %d'):format(d.deferred_ok) end
    if d and d.conversation_used then extra=extra..(' · 반영 %d'):format(d.conversation_used) end
    if d and d.extra then extra=extra..(' · %s 추가 대조 %d'):format(d.reader or '',d.extra) end
    if d and d.confirmed then extra=extra..(' · 보완 %d'):format(d.confirmed) end
    if d and d.acoustic_checks then extra=extra..(' · 발음 시각 대조 %d'):format(d.acoustic_checks) end
    if d and d.acoustic_unavailable then extra=extra..' · 추가 발음 대조 중단' end
    if d and d.aligned then extra=extra..(' · 앞뒤 대조 반영 %d'):format(d.aligned) end
    if d and d.pressure then extra=extra..' · 메모리 확보 대기 중' end
    if d and d.retried then extra=extra..' · 재시도 성공' end
    extra=extra..caution(d)
    if d and d.backfilled then extra=extra..(' · 재대조 %d'):format(d.backfilled) end
    if d and d.revised then extra=extra..(' · 재확인 %d'):format(d.revised) end
    local function summary(title)
        if not detail then
            local hint=(d and d.pressure and '메모리 대기') or (d and d.skipped and d.skipped>0 and '미확인 '..d.skipped) or 'Alt+I'
            return title..' · '..hint
        end
        -- Keep phrases intact. Width is measured in approximate CJK cells
        -- so the readout also fits the default small mpv window.
        local lines={title}
        local tail=''
        local function width(t)
            local n=0
            for c in t:gmatch('[%z\1-\127\194-\244][\128-\191]*') do n=n+(#c>1 and 2 or 1) end
            return n
        end
        local rest=extra:gsub('^ · ',''):gsub(' · ','\n'):gsub(' %(','\n(')
        for piece in rest:gmatch('[^\n]+') do
            if tail~='' and width(tail..' · '..piece)>43 then
                lines[#lines+1]=tail
                tail=''
            end
            tail=tail=='' and piece or tail..' · '..piece
        end
        if tail~='' then lines[#lines+1]=tail end
        return table.concat(lines,'\n')
    end
    if d and d.phase and d.export_pc then
        local phase=({hear='음성 인식',check='보류 구간 대조',text='한국어 번역',complete='저장 완료'})[d.phase] or '전체 처리'
        return summary(('%s %d%% · %d문장 · 확인 필요 %d'):format(phase,d.export_pc,s.count,s.low))
    end
    return summary(('%d%% · %d문장 · 확인 필요 %d'):format(math.min(100,math.floor(100*(s['end']-run.from)/math.max(.01,run.duration-run.from)+.5)),s.count,s.low))
end
local function review_next(skipped)
    local r=run
    local status=r and r.status
    local d=status and status.device
    local positions=status and status.review
    if skipped then positions=d and d.incomplete end
    if type(positions)~='table' or #positions==0 then note('아직 확인할 대사가 없습니다');return end
    if r.save and r.request then note('저장이 끝나면 다시 들을 수 있어요');return end
    local delay=mp.get_property_number('sub-delay',0)
    local at=mp.get_property_number('time-pos',0)-delay
    local chosen=1
    local function getpos(row)
        if skipped then
            if type(row)~='table' then return nil end
            row=row[1]
        end
        if type(row)=='number' and row>=0 and row<=r.duration*1000 then return row/1000 end
    end
    for i,row in ipairs(positions) do
        local t=getpos(row)
        if not t then note('대사 위치를 읽지 못했습니다');return end
        if t>at+.30 then chosen=i;break end
    end
    local target=getpos(positions[chosen])
    if not target then note('대사 위치를 읽지 못했습니다');return end
    r.hold=nil;lastEnd=nil;repeatAt=nil
    mp.commandv('seek',math.max(0,target+delay-.22),'absolute+exact')
    mp.set_property_native('pause',false)
    local label='확인할 대사'
    if skipped then
        local why={memory='메모리',sync='시각·소리',speech='판독 불가',model='모델 파일',engine='인식기'}
        label='추가 대조 미확인 · '..(why[positions[chosen][2]] or '판독 불가')
    end
    note(('%s %d / %d · Alt+J 다시 듣기'):format(label,chosen,#positions))
end
local function editable(r)
    return r and r.lang=='ja' and (r.save or r.pair) and not r.request and r.loaded
        and r.status and r.status.media and (r.status.state=='saved' or r.status.state=='done')
end
local function editCurrent()
    local r=run
    if not editable(r) then
        note('일본어 자막을 저장하거나 저장한 한·일 자막을 열어 주세요')
        return
    end
    if r.edit then note('교정 창이 이미 열려 있습니다');return end
    local file=mp.get_property('path','')
    local cfg=read(u.join_path(dir,'study.json'))
    if not cfg or not cfg.python or not u.file_info(cfg.python) then note('자막 도우미를 확인하세요');return end
    if tostring(lookup(r,'.src.srt'))~=mp.get_property('sid') then
        note('먼저 틀음 일본어 자막 트랙을 선택하세요 · Alt+S');return
    end
    local time=mp.get_property_number('time-pos',0)-mp.get_property_number('sub-delay',0)
    local active=mp.get_property_number('sub-start')
    local finish=mp.get_property_number('sub-end')
    if active and finish and finish>active and active-.04<=time and time<=finish+.04 then
        time=active+math.min(.01,(finish-active)/2)
    end
    local rev=(r.status.device or {}).revision or 0
    local args={cfg.python,'-I','-B','-X','utf8',u.join_path(app,'study/ja_revision.py'),file,
        r.key,tostring(r.duration),tostring(rev),tostring(math.max(0,time))}
    mp.set_property_native('pause',true)
    r.edit=mp.command_native_async({name='subprocess',playback_only=true,capture_stdout=true,
        capture_stderr=true,capture_size=65536,args=args},function(ok,res)
        r.edit=nil
        if run~=r or file~=mp.get_property('path') then return end
        local message=ok and res and res.status==0 and u.parse_json(res.stdout or '') or {}
        local state=type(message)=='table' and message.state or 'review'
        if state=='updated' then
            mp.set_property_native('pause',true)
            start('ja',false,false,false,false,nil,true,true)
        else
            local info={cancelled='교정을 취소했습니다 · Space 계속',same='달라진 내용이 없습니다',
              move='교정할 대사로 이동해 주세요',unfinished='자막 저장을 마친 뒤 사용할 수 있어요',
              component='교정 도우미 파일을 확인하세요',unclear='원문과 한국어 확인 표시를 함께 확인하세요',
              newer='먼저 최신 교정본을 열어 주세요 · F11',content='자막 글자와 줄 수를 확인하세요',
              verify='기록은 남았지만 검증하지 못했습니다 · 원본 유지'}
            note(info[state] or errors[state] or errors.review)
        end
    end)
end
local function menu()
    local items={}
    local function row(title,hint,id,active)
        items[#items+1]={title=title,hint=hint,value=id,active=active or false}
    end
    row('대사 끝에서 멈추기',shadow and '켜짐 · Space 계속' or '따라 말하기','shadow',shadow)
    row('같은 문장 다시 듣기','Alt+J','replay')
    if editable(run) then row('현재 대사 교정','Alt+U · 원본 보존','edit-ja') end
    if run and run.status and (run.status.low or 0)>0 then
        row('다음 확인 대사 듣기',('확인 필요 %d개'):format(run.status.low),'review')
    end
    local d=run and run.status and run.status.device
    if run and run.save and not run.request and d and type(d.incomplete)=='table' and #d.incomplete>0 then
        row('추가 대조 못 한 대사 듣기',('원인 보기 · %d개'):format(#d.incomplete),'skipped')
    end
    row('번역 보이기 / 가리기','Alt+V','hide')
    row('현재 대사 반복 / 해제','Alt+R','loop')
    row('듣기 속도 전환','0.75 → 0.9 → 1배','rate')
    row('영어 → 한국어','여기부터 자동 자막','en')
    local current=mp.get_property('path','')
    if current:match('^%a:[/\\]') then
        local stem=current:gsub('%.[^%.\\/]+$','')
        local corrected=u.file_info(current..'.틀음교정')
        if corrected and corrected.is_dir then row('최신 교정본 열기','일본어 + 한국어','revised-ja') end
        local available=0
        if u.file_info(stem..'.srt') then
            for _,code in ipairs({'.ja','.jpn'}) do
                for _,ext in ipairs({'.srt','.vtt','.ass','.ssa'}) do
                    local info=u.file_info(stem..code..ext)
                    if info and info.is_file then available=available+1 end
                end
            end
        end
        if available==1 then
            row('저장한 한·일 자막 바로 보기','원문 자막 + 한국어 SRT','pair-ja')
        end
    end
    row('일본어 → 한국어','여기부터 빠른 자막','ja')
    row('일본어 정밀 대조','여기부터 · 파일 저장 없이','compare-ja')
    row('일본어 원문 → 한국어','SRT · VTT · ASS/SSA · 내장','srt-ja')
    row('영어 전체 저장','한·영 SRT','save-en')
    row('일본어 전체 저장','정밀 대조 · 한·일 SRT','save-ja')
    row('일본어 원문 번역 저장','원문 또는 내장 → 한국어 SRT','save-srt-ja')
    if run then row('자동 자막 종료','임시 자막 지우기','stop') end
    mp.commandv('script-message-to','uosc','open-menu',u.format_json({
        type='study',title='어학 연습  ·  F11',items=items,footnote=status(),search_style='disabled',
        callback={mp.get_script_name(),'study-event'}}))
end
local function action(v)
    if v=='en' or v=='ja' then start(v,false)
    elseif v=='revised-ja' then start('ja',false,false,false,false,nil,true,true)
    elseif v=='edit-ja' then editCurrent()
    elseif v=='pair-ja' then start('ja',false,false,nil,false,nil,true)
    elseif v=='srt-ja' then start('ja',false,true)
    elseif v=='save-srt-ja' then start('ja',true,true)
    elseif v=='compare-ja' then start('ja',false,false,nil,true)
    elseif v=='review' then review_next(false)
    elseif v=='skipped' then review_next(true)
    elseif v=='save-en' or v=='save-ja' then start(v:sub(-2),true)
    elseif v=='stop' then if run and run.edit then note('교정 창을 먼저 닫아 주세요') else stop(false) end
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
mp.add_key_binding('Alt+u','edit-caption',editCurrent)
mp.add_key_binding('Alt+j','replay',replay)
mp.add_key_binding('Alt+p','pause-after-line',pauseToggle)
mp.add_key_binding('Alt+i','progress',function()mp.osd_message(status(true),6)end)
mp.add_periodic_timer(.075,function()
    if run and run.request and (not run.poll or mp.get_time()>=run.poll) then
        update(run,false)
        if run then run.poll=mp.get_time()+((not run.ready or run.early) and .05 or .135) end
    end
end)
mp.add_periodic_timer(.04,function()
    if run and run.queued then flushTracks(run,false) end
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
mp.register_event('seek',function()
    lastEnd=nil;repeatAt=nil
    local r=run
    if not r or r.save or r.pair then return end
    if r.queued then flushTracks(r,true) end
    if r.debounce then r.debounce:kill() end
    local playing=r.hold or (r.resume and not r.ready) or not mp.get_property_native('pause')
    r.debounce=mp.add_timeout(.32,function()
        if run~=r then return end
        local now=mp.get_property_number('time-pos',0)
        local untilTime=r.status and r.status['end'] or r.at
        if now<r.from-.2 or (r.request and now>untilTime+8) then
            start(r.lang,false,r.sidecar,playing,r.compare,r.source)
        elseif r.hold and now<untilTime-.6 then
            resume(r)
        end
    end)
end)
mp.register_event('end-file',function() stop(true);repeatAt=nil;lastEnd=nil;shadow=false end)
mp.register_event('shutdown',function() stop(true) end)
