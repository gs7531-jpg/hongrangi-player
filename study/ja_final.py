"""Full Japanese export in three sequential steps.
No two large speech and translation engines need to compete for resources.
The second pass binds every interval to both PCM and to its original PTS.
Nothing here publishes a file or uses a microphone, the network or an API."""
import hashlib,time,gc
from ja_accel import mark
from ja_listen import Compare
from ja_voice import Line,detect
from ja_pipeline import Pipeline,Dialogue,ambiguous_audio
from ja_evidence import select

RATE=16000
def signature(samples):
    return hashlib.sha256(memoryview(samples)).digest()

def note_check(line,sound,origin,sense,wh,prob,case):
    # Bounded metadata, not an audio cache. A later window from a
    # neighbouring utterance must never be accepted as this one.
    if origin is None or len(sound)<9200 or len(sound)>RATE*11:return
    line.replay=(round(origin*RATE),len(sound),signature(sound),sense,wh,prob,case)

def segments(root,cfg,terms,a,file,blocks,add,progress):
    track=a.track
    listen=None
    rows=[]
    lines=[]
    edge=0.
    try:
        for offset,end,audio in blocks(file,track,0.,a.duration,True):
            spans=detect(audio,offset,end,a.duration,edge,True)
            if spans:
                edge=spans[-1][1]
                if listen is None:
                    listen=Pipeline(root,cfg,True,terms,0.,export=True)
                first=len(lines)
                for line,horizon in listen.segments(spans,audio,offset,end):
                    n=len(rows)
                    stop=min(max(line.end,line.start+.38),max(horizon,line.end))
                    add(rows,line.start,stop,line.text,None,round(a.duration*1000))
                    if len(rows)>n:
                        lines.append(line)
                        progress('hear',line.end/a.duration,line.end,len(rows))
                from ja_stitch import collect
                collect(listen.rec,lines,first,offset,audio,terms)
                from ja_fragments_clock import collect as short_windows
                short_windows(listen.rec,lines,first,offset,audio,terms)
            progress('hear',min(1.,max(end,edge)/a.duration),max(end,edge),len(rows))
    finally:
        if listen is not None:listen.close()
    if not rows:raise ValueError('silent')
    return lines,rows

def wait_for_memory(reader,data,allowance,notice):
    """One shared budget for an entire export, zero in the live path.
    Refuse to retry a damaged file, a missing model or a silent utterance.
    Keep the caller's verified PCM window, never replay a different one."""
    result=reader.ask(data)
    if result or getattr(reader,'problem','')!='memory' or reader.off or allowance<=0:
        return result,allowance
    from ja_listen import mb
    start=time.monotonic()
    limit=min(12.,allowance)
    mark('pressure',True)
    notice()
    try:
        while time.monotonic()-start<limit:
            time.sleep(min(.375,max(0.,limit-(time.monotonic()-start))))
            if mb()<3150:continue
            result=reader.ask(data)
            if result or reader.problem!='memory' or reader.off:break
    finally:mark('pressure',False)
    if result:mark('retried',True)
    return result,max(0.,allowance-(time.monotonic()-start))

def replay(lines,stream,reader,progress,meter=None):
    pending=[(i,t.replay) for i,t in enumerate(lines) if hasattr(t,'replay')]
    if not pending:return
    pointer=recovered=resumed=0
    allowance=24.
    held=[]
    misses={}
    def miss(i,reason):
        # Keep only the cue index and a fixed code. No transcript, path,
        # speaker, error object or PCM is written to the status channel.
        if reason not in ('speech','model','sync','memory','engine'):reason='engine'
        misses[i]=reason
    def accept(i,result,pcm):
        nonlocal recovered
        item=lines[i]
        item.additional=result
        _,_,_,sense,wh,prob,case=item.replay
        from ja_ordinals import conflict
        if conflict(item.text,sense,wh if prob>=.74 else '',getattr(getattr(item,'spoken',None),'text',''),result):
            item.reason='수치 확인 필요'
            return
        picked=None
        if case in ('temperature_quote','reported_claim') and getattr(item,'spoken',None):
            from ja_variants import heard
            picked=heard(case,item,sense,wh,prob,item.spoken,result)
        if not case and getattr(item,'spoken',None):
            from ja_attest import with_extra
            picked=with_extra(item,sense,wh,prob,item.spoken,result)
        if not picked:picked=select(item,sense,wh,prob,result,case)
        if not picked and not case and getattr(item,'spoken',None):
            from ja_overlap import compare
            item.heard_extra=True
            from ja_rescore import restore
            picked=compare(item,sense,wh,prob,item.spoken,result) or restore(item,sense,wh,prob,item.spoken,result)
        if picked and (not picked[1] or item.reason=='청취 불명'):
            lines[i]=Line(item.start,item.end,*picked,wh,item.score)
            recovered+=1
            mark('confirmed',recovered)
        elif not picked and not case and meter is not None:
            meter.examine(item,pcm)
    def resume():
        # Retry each earlier memory hold once when another valid result has
        # just established that the reader is active. No extra wait budget.
        nonlocal resumed
        if not held or reader.off:return
        from ja_listen import mb
        while held and not reader.off and mb()>=1730:
            i,at,digest,samples=held.pop(0)
            item=lines[i]
            if (not hasattr(item,'replay') or item.replay[:3]!=(at,len(samples),digest)
                    or signature(samples)!=digest):
                miss(i,'sync')
                continue
            result=reader.ask(samples)
            if not result:
                reason=getattr(reader,'problem','') or 'speech'
                miss(i,reason)
                if reason=='memory':break
                continue
            accept(i,result,samples)
            misses.pop(i,None)
            resumed+=1
            mark('backfilled',resumed)
    for offset,until,audio in stream:
        start=round(offset*RATE)
        stop=start+len(audio)
        while pointer<len(pending) and not reader.off:
            i,(absolute,count,proof,sense,wh,prob,case)=pending[pointer]
            # A subsequent block includes the necessary look-behind.
            if absolute+count>stop:break
            item=lines[i]
            pos=absolute-start
            data=audio[pos:pos+count] if pos>=0 else None
            if data is not None and len(data)==count and signature(data)==proof:
                result,allowance=wait_for_memory(reader,data,allowance,
                    lambda:progress('check',pointer/len(pending),item.end,len(lines)))
                if result:
                    accept(i,result,data)
                    resume()
                else:
                    reason=getattr(reader,'problem','') or 'speech'
                    miss(i,reason)
                    if (reason=='memory' and not reader.off and pointer+1<len(pending) and
                            len(held)<8 and getattr(data,'nbytes',704001)<=704000):
                        try:held.append((i,absolute,proof,data.copy()))
                        except MemoryError:pass
            else:miss(i,'sync')
            pointer+=1
            progress('check',pointer/len(pending),item.end,len(lines))
        if pointer==len(pending) or reader.off:break
    for i,_ in pending[pointer:]:
        miss(i,(getattr(reader,'problem','') or 'engine') if reader.off else 'sync')
    held.clear()
    if misses:
        reasons={}
        offsets=[]
        for i in sorted(misses):
            reason=misses[i]
            reasons[reason]=reasons.get(reason,0)+1
            offsets.append([round(lines[i].start*1000),reason])
        mark('skipped',len(offsets))
        mark('skip_causes',reasons)
        mark('incomplete',offsets)

def unchanged(file,before):
    current=file.stat()
    if (current.st_size!=before.st_size or current.st_mtime_ns!=before.st_mtime_ns or
        current.st_ino!=before.st_ino):raise ValueError('changed')

def export(root,cfg,terms,a,file,before,blocks,add,status,needs_review):
    last=None
    stamp=0.
    review=[]
    ranges={'hear':(0,44),'check':(44,19),'text':(63,36)}
    def progress(phase,proportion,end,count):
        nonlocal last,stamp
        now=time.monotonic()
        if phase==last and now-stamp<.42 and proportion<1.:
            from ja_accel import status as activity
            if not activity().get('pressure'):return
        base,width=ranges[phase]
        mark('phase',phase)
        mark('export_pc',base+int(width*max(0.,min(1.,proportion))))
        status('progress',min(end,a.duration),count,review)
        last=phase;stamp=now
    progress('hear',0.,0.,0)
    lines,rows=segments(root,cfg,terms,a,file,blocks,add,progress)
    gc.collect()
    unchanged(file,before)
    if any(hasattr(r,'replay') for r in lines):
        progress('check',0.,0.,len(rows))
        reader=Compare(root,True)
        stream=blocks(file,a.track,0.,a.duration,True)
        meter=None
        try:
            try:
                from ja_acoustic_gate import Review
                meter=Review(root,terms)
            except (ImportError,ValueError,RuntimeError,MemoryError,OSError,AttributeError):pass
            replay(lines,stream,reader,progress,meter)
        finally:
            if meter is not None:meter.close()
            stream.close()
            reader.close()
        del stream,reader
        gc.collect()
    from ja_stitch import promote
    held=[t if getattr(t,'inserts',None) else None for t in lines]
    from ja_shared_span import apply as shared_spans
    shared_spans(lines,rows,terms)
    promote(lines,rows,terms)
    from ja_relative import apply as same_period
    same_period(lines,rows,terms)
    from ja_passages import apply as passages
    passages(lines,rows,terms)
    from ja_fragments_clock import apply as fill_gaps
    fill_gaps(lines,rows,held,terms)
    del held
    from ja_closed_response import apply as short_replies
    short_replies(lines,rows,terms)
    from ja_matched_clause import apply as checked_phrases
    checked_phrases(lines,rows,terms)
    # If the final listener is unavailable, retain only an acoustically
    # attested fragment instead of losing that fragment on a whole-cue hold.
    for j,item in enumerate(lines):
        if (item.reason=='청취 불명' and getattr(item,'spoken',None) and getattr(item,'replay',None)
                and not getattr(item,'heard_extra',False) and not item.replay[-1]):
            from ja_overlap import compare
            _,_,_,sense,wh,prob,_=item.replay
            from ja_rescore import restore
            part=compare(item,sense,wh,prob,item.spoken) or restore(item,sense,wh,prob,item.spoken)
            if part:item.dialogue_partial=part
        if item.reason=='청취 불명' and getattr(item,'dialogue_partial',None):
            lines[j]=Line(item.start,item.end,*item.dialogue_partial,item.other,item.score)
    unchanged(file,before)
    progress('text',0.,0.,len(rows))
    tr=Dialogue(root,terms,True)
    tr.extra.export=True
    tr.extra.start(False)
    try:
        for i,(line,target) in enumerate(zip(lines,rows,strict=True)):
            # All MT and style decisions happen in chronological order,
            # only after optional hearing corrections have been applied.
            from ja_window import next_source
            tr.following=next_source(lines[i+1],line.end) if i+1<len(lines) else ''
            ko=tr.translate(line,2)
            if not line.reason:ko=ambiguous_audio(line.text,ko)
            target[2:]=[line.text,ko]
            if i:
                from ja_bridge import adjust
                adjust(rows[i-1],target,terms)
                from ja_register_flow import tail
                tail(rows[max(0,i-2):i+1],terms)
            if needs_review(target[-1]):review.append(target[0])
            progress('text',(i+1)/len(lines),line.end,len(lines))
    finally:tr.extra.close()
    if any(not r[2] or not r[3] for r in rows):raise ValueError('srt')
    unchanged(file,before)
    return rows,review
