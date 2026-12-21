"""Allow a deferred independent reading to repair a held cue.
No synchronous retry or speaker attribution in the update loop."""
import re,copy
from ja_dialog import counts,fixed
from ja_voice import compact,neg,valid,grammatical,Line,spoken_compare,align_spoken

def same_without_filler(primary,witness,score,stability):
    # Exact agreement on the content words after normalising hesitation
    # and an immediate repeated noun. Never use this to adjudicate a
    # difference in quantity, polarity, identity or a short ambiguous word.
    p,s=map(compact,(primary,witness))
    if min(len(p),len(s))<14 or score<-.22 or stability<.82:return False
    if counts(p) or counts(s) or neg(p)!=neg(s):return False
    def norm(t):
        t=spoken_compare(t)
        t=re.sub('^あの(?=[一-龥]{2,}の)','',t)
        t=re.sub(r'([一-龥]{2,5}の)\1',r'\1',t)
        t=re.sub('元もと|元々','もともと',t)
        t=re.sub('はいはい(?:は)?て(?:いう|言う)','っていう',t)
        return t
    a,b=norm(p),norm(s)
    return len(a)>=14 and len(a)>=.81*len(p) and len(a)>=.57*len(s) and a==b

def verify_late(line,sense,text,confidence):
    if not text or not sense or line.reason not in ('청취 불명','수치 확인 필요'):return None
    a,b=line.start,line.end
    p,q,w=map(compact,(line.text,sense,text))
    if not p or not w or not valid(text,b-a) or not grammatical(text):return None
    if line.reason=='수치 확인 필요':
        from ja_alignment import confirmed_count
        if confirmed_count(line.text,sense,text,confidence):
            return Line(a,b,text,'',sense,line.score)
        return None
    if counts(p)!=counts(w) or neg(p)!=neg(w) or counts(p):return None
    if (p==w and confidence>=.84 and line.score>-.59
            and (len(p)>=4 or len(p)>=2 and confidence>=.945 and fixed(line.text))
            and not re.fullmatch('(?:はい|うん|ええ|ああ|ん){1,5}',p)):
        return Line(a,b,line.text,'',text,line.score)
    from ja_alignment import two_part_support
    if two_part_support(line.text,sense,text,line.score,confidence):
        return Line(a,b,line.text,'',text,line.score)
    result=align_spoken(line.text,sense,text,confidence)
    if not result:
        from ja_consensus import recover_clause
        result=recover_clause(line.text,sense,text,line.score,confidence)
    if result and valid(result[0],b-a) and grammatical(result[0]):
        return Line(a,b,result[0],result[1],text,line.score)
    return None

def finished(f):
    if not f or not f.done() or f.cancelled():return
    try:return f.result()
    except (OSError,RuntimeError,ValueError,MemoryError,ImportError):return

def follow(line,future,sense):
    extra,wh,prob,case=getattr(line,'supplement',(None,'',0.,''))
    turn=getattr(line,'turn',None)
    running=any(x and not x.done() for x in (future,extra,turn))
    evidence=(finished(future) or {}).get((line.start,line.end))
    if evidence and evidence[0] and evidence[1]>=prob:wh,prob=evidence
    if '第' in line.text+sense+wh:
        from ja_ordinals import conflict
        spoken=finished(turn) or getattr(line,'spoken',None)
        readings=(line.text,sense,wh if prob>=.74 else '',getattr(spoken,'text',''),finished(extra) or '')
        if conflict(*readings):return None,False
        if running:return None,True
    if wh and prob>=.76 and not case:
        from ja_ranges import clash,continuation
        if clash(line.text,sense,wh):
            suffix=continuation(line,sense,wh,prob)
            if suffix:return Line(line.start,line.end,*suffix,wh,line.score),False
            return None,False
    head=getattr(line,'onset_candidate','')
    if not case and head and wh and prob>=.83:
        from ja_gaps import norm
        if (norm(wh)==norm(head)==norm(sense) and head.endswith('、'+line.text)
                and valid(head,line.end-line.start) and grammatical(head)):
            return Line(line.start,line.end,head,'',wh,line.score),False
    proposed=finished(turn) or getattr(line,'spoken',None)
    fallback=None
    if proposed:
        from ja_conversation import decide
        new=decide(line,sense,wh,prob,proposed,case)
        if new:
            fallback=Line(line.start,line.end,*new,wh,line.score)
            if not fallback.reason:return fallback,False
    if not case and wh:
        fixed_line=verify_late(line,sense,wh,prob)
        if fixed_line and not fixed_line.reason:return fixed_line,False
    else:fixed_line=None
    from ja_evidence import select
    q=finished(extra) or ''
    if q or (wh and hasattr(line,'supplement')):
        answer=None
        if q and proposed and case in ('temperature_quote','reported_claim'):
            from ja_variants import heard
            answer=heard(case,line,sense,wh,prob,proposed,q)
        if q and proposed and not case:
            from ja_attest import with_extra
            answer=with_extra(line,sense,wh,prob,proposed,q)
        if not answer:answer=select(line,sense,wh,prob,q,case)
        if answer and (not answer[1] or line.reason=='청취 불명'):
            fixed_line=Line(line.start,line.end,answer[0],answer[1],wh,line.score)
    if running and (not fixed_line or fixed_line.reason):return None,True
    if not fixed_line and not case and proposed:
        from ja_overlap import compare
        from ja_rescore import restore
        part=compare(line,sense,wh,prob,proposed,q) or restore(line,sense,wh,prob,proposed,q)
        if part:return Line(line.start,line.end,*part,wh,line.score),False
    if (not fixed_line and not fallback and not case and not running
            and getattr(line,'scan',None) and line.reason=='청취 불명'):
        from ja_scan import review
        return review(line,proposed,wh,prob,q)
    return fixed_line or fallback,False

class Revisit:
    def __init__(self):
        self.held=[]
        self.recovered=0
        self.withdraw=[]
    def defer(self,r,dialog):
        info=getattr(r,'later',None)
        if r.reason not in ('청취 불명','수치 확인 필요','일부 청취 불명') or not info:return
        # Retain at most 48 recent live cues for replay. Models and
        # dictionary objects are shared, language history is per cue.
        future,sense=info
        if not sense:return
        snapshot=copy.copy(dialog)
        snapshot.names=dict(dialog.names)
        live=[item for item in self.held if r.start-item[0].end<88][-47:]
        ids={id(item) for item in live}
        for item in self.held:
            if id(item) not in ids and getattr(item[0],'shown',None):
                # Retire only four small row fields, never a Future or PCM.
                self.withdraw.append(item[0].shown)
        self.held=live
        self.held.append((r,future,sense,snapshot))
    def update(self,rows,limit=0):
        revised=0
        rest=[]
        from ja_preview import seen,stage,withdraw
        for applied in self.withdraw:
            revised+=withdraw(applied,rows)
        self.withdraw.clear()
        for line,future,sense,dialog in self.held:
            if limit and revised>=limit:
                rest.append((line,future,sense,dialog));continue
            reading,wait=follow(line,future,sense)
            if not wait and line.reason=='청취 불명' and (not reading or reading.reason):
                from ja_shared_span import live
                aligned=live(line,future,reading,getattr(dialog,'terms',()))
                if aligned:reading=aligned
                elif not reading:
                    from ja_closed_response import live as closed
                    reading=closed(line,future,getattr(dialog,'terms',()))
                    job=getattr(line,'acoustic',None)
                    if not reading and job:
                        tight=getattr(line,'short_whisper',None)
                        if job.done() and (not tight or tight.done()):
                            from ja_live_clause import live as phrase
                            reading=phrase(line,future,getattr(dialog,'terms',()))
                        else:wait=True
            changed=0
            if line.reason=='청취 불명':
                # Only a marked, supported part may precede a complete
                # answer. Revalidate it each time new evidence arrives.
                current=seen(line,future,sense,getattr(dialog,'terms',())) if wait or not reading else None
                pick=None
                if not current and wait and getattr(line,'scan',None):
                    from ja_scan import peek
                    found=peek(line,future,getattr(dialog,'terms',()))
                    if not found:
                        from ja_glance import peek as alternative
                        found=alternative(line,future,getattr(dialog,'terms',()))
                    if found:pick,current=found
                if not current and wait:
                    from ja_shared_span import early
                    found=early(line,future,getattr(dialog,'terms',()))
                    if found:pick,current=found
                if not current and wait and '番組' in line.text:
                    from ja_clause_core import early_title
                    found=early_title(line,future,getattr(dialog,'terms',()))
                    if found:pick,current=found
                if not current and wait and getattr(line,'acoustic',None):
                    from ja_live_clause import partial
                    found=partial(line,future,getattr(dialog,'terms',()))
                    if found:pick,current=found
                changed=stage(line,rows,current,pick)
                revised+=changed
            if wait:
                rest.append((line,future,sense,dialog));continue
            if reading is None:continue
            old=next((x for x in reversed(rows[-200:]) if x[0]==round(line.start*1000)
                    and abs(x[1]-round(line.end*1000))<=1
                    and x[2]==line.text and (x[3]=='['+line.reason+']' or
                    line.reason=='일부 청취 불명' and '[일부 청취 불명]' in x[3])),None)
            if old is None:continue
            # This translation never blocks on a second translation model.
            ko=dialog.translate(reading,0)
            if getattr(line,'replay',None) and reading.reason=='일부 청취 불명' and '受けて' in reading.text:
                from ja_clock_ending import scoped
                more,wh,p,case=getattr(line,'supplement',(None,'',0.,''))
                response=(finished(future) or {}).get((line.start,line.end))
                if response and response[0] and response[1]>=p:wh,p=response
                if not case:
                    enabled=scoped(reading.text,ko.replace('\n',' '),sense,wh,p,finished(more) or '')
                    if enabled!=ko.replace('\n',' '):
                        from ja_dialog import wrap
                        ko=wrap(enabled)
            if not ko or (ko.startswith('[') and '[일부 청취 불명]' not in ko and not ko.startswith('[수치 확인 필요]\n')):continue
            if not reading.reason:
                from ja_pipeline import ambiguous_audio
                ko=ambiguous_audio(reading.text,ko)
            if old[2]==reading.text and old[3]==ko:continue
            if hasattr(reading,'aligned'):
                from ja_scan import adjust
                if (not '[일부 청취 불명]' in ko or not adjust(reading.aligned,line,old,rows)):continue
                self.retimed=getattr(self,'retimed',0)+1
                from ja_accel import mark
                mark('aligned',self.retimed)
            old[2:4]=[reading.text,ko]
            if (not reading.reason and not ko.startswith('[')) or (
                    reading.reason=='일부 청취 불명' and '[일부 청취 불명]' in ko):
                # A newly confirmed argument can finish a dependent cue.
                # Only adjust the in-memory pair for which the input and
                # timestamp still match. Never replace a source file.
                if reading.reason:
                    from ja_scenes import fix_pair as adjust
                else:
                    from ja_bridge import adjust
                for i in range(len(rows)-1,max(-1,len(rows)-201),-1):
                    if rows[i] is old:
                        if i>0:adjust(rows[i-1],old,getattr(dialog,'terms',()))
                        if i+1<len(rows):adjust(old,rows[i+1],getattr(dialog,'terms',()))
                        break
            if not changed:revised+=1
        self.held=rest
        self.recovered+=revised
        if revised:
            from ja_accel import mark
            mark('revised',self.recovered)
        return revised


def streaming_finish(listener,refresh):
    """Publish corrected cues while the optional live readers wind down.
    Playback already has every first-pass cue. All file output and all
    foreground translation stay on the calling thread. Never add a wait
    for a new model or a new task after the original shutdown completes."""
    from concurrent.futures import ThreadPoolExecutor,FIRST_COMPLETED,wait
    if not listener.revisit.held:
        listener.close()
        return
    def pending():
        jobs=set()
        for line,first,_,_ in listener.revisit.held:
            extras=getattr(line,'supplement',(None,))[0]
            from ja_glance import pending as focus
            for f in (first,extras,getattr(line,'turn',None),getattr(getattr(line,'scan',None),'future',None),focus(line),getattr(line,'acoustic',None),getattr(line,'short_whisper',None)):
                if f is not None and not f.done():jobs.add(f)
        return jobs
    try:
        with ThreadPoolExecutor(1,thread_name_prefix='ja-finish') as pool:
            stop=pool.submit(listener.rec.close)
            while not stop.done() and listener.revisit.held:
                # Snapshot before refreshing. A result arriving during the
                # refresh will either be published now or wake wait().
                jobs=pending()
                refresh()
                if not jobs or not listener.revisit.held:break
                wait(jobs|{stop},return_when=FIRST_COMPLETED)
            stop.result()
            refresh()
    finally:
        listener.dialog.extra.close()

def live_ready(listener):
    """Only a finished reader can justify a mid-iteration refresh."""
    if listener.visible_through is None or not listener.revisit.held:return False
    for line,pending,_,_ in listener.revisit.held:
        clock=getattr(line,'acoustic',None)
        tight=getattr(line,'short_whisper',None)
        if clock is not None and clock.done() and (not tight or tight.done()):return True
        scan=getattr(getattr(line,'scan',None),'future',None)
        if scan is not None and scan.done():return True
        from ja_glance import pending as focus
        f=focus(line)
        if f is not None and f.done():return True
        turn=getattr(line,'turn',None)
        if turn is not None and turn.done() and not turn.cancelled():return True
        extra=getattr(line,'supplement',(None,))[0]
        if extra is not None and extra.done() and not extra.cancelled():return True
        if pending is not None and pending.done() and not pending.cancelled():return True
    return False

def checkpoint(listener):
    """Poll only on the foreground thread and only after an actual
    transition. Never advance the horizon beyond the last complete cue."""
    if (listener.visible_through is None or not listener.revisit.held or
            not getattr(listener,'refresh',None)):return
    from ja_glance import pending as focus
    stage=[]
    for line,pending,_,_ in listener.revisit.held:
        job=getattr(line,'scan',None)
        probes=(pending,getattr(line,'turn',None),getattr(line,'supplement',(None,))[0],
                getattr(job,'future',None),focus(line),getattr(line,'acoustic',None),getattr(line,'short_whisper',None))
        stage.extend(id(f) for f in probes if f is not None and f.done() and not f.cancelled())
    if not stage:return
    ticket=(listener.visible_through,tuple(stage))
    if getattr(listener,'check_at',None)==ticket:return
    listener.check_at=ticket
    listener.refresh()
