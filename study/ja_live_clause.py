"""Optional, clock-bound corroboration of an unresolved live clause.
One owner. At most two clips in flight. The playback thread never waits
for an acoustic result. No transcript or audio is saved in a cache."""
from concurrent.futures import ThreadPoolExecutor
import hashlib,os,re,copy
from ja_accel import mark
from ja_tape import key

def likely(text,sense):
    t=key(text);s=key(sense)
    if not t or not s or max(len(s),len(t))>146:return False
    return bool(
        ('年' in s or '結婚' in s) and '回り' in t and '回り' in s
        or re.search(r'(?:の|やつ)を?使って(?:い)?て',s[:12])
        or re.search(r'あった(?:とき|時)に',t) and re.search(r'あった(?:とき|時)に',s)
        or 'かもしれないって' in t and 'かもしれないって' in s
        or s.endswith('としては'))
def stamp(x):
    items=getattr(x,'replay',None)
    if not items or items[-1] or x.reason!='청취 불명':return
    at,n,h=items[:3]
    if (not isinstance(h,bytes) or len(h)!=32 or not 33000<=n<=176000 or at<0
        or not -.03<=x.start-at/16000<=.65 or not -.065<=(at+n)/16000-x.end<=.56):return
    return (x.start,x.end,x.text,x.reason,at,n,h)

class Clock:
    def __init__(self,root):
        self.root=root
        self.queue=[]
        self.pool=None
        self.engine=None
        self.dead=False
        self.used=0
    def close(self):
        if self.pool:self.pool.shutdown(wait=True)
        self.pool=None
        self.engine=None
        self.queue.clear()
        self.dead=True
    def frames(self,identity,pcm):
        if self.dead or not identity or len(pcm)!=identity[-2]:return
        try:
            from ja_listen import mb
            from ja_acoustic_gate import measure,projection,ort
            import sys
            if (hashlib.sha256(memoryview(pcm)).digest()!=identity[-1]
                or sys.version_info[:2]!=(3,12) or getattr(ort,'__version__','')!='1.32.0'):return
            if mb()<(2740 if self.engine else 3400):return
            if self.engine is None:self.engine=projection(self.root,2)
            if mb()<2310:self.engine=None;return
            out=measure(pcm,self.engine)
            if out:
                self.used+=1
                mark('acoustic_checks',self.used)
                return identity,out
        except Exception:
            self.dead=True
            self.engine=None
            mark('acoustic_unavailable',True)
    def submit(self,x,pcm):
        if self.dead:return
        self.queue=[q for q in self.queue if not q.done()]
        identity=stamp(x)
        if len(self.queue)>=2 or not identity:return
        if self.pool is None:self.pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix='ja-clock')
        job=self.pool.submit(self.frames,identity,pcm.copy())
        self.queue.append(job)
        return job
def acquire(rec,x):
    if (not getattr(rec,'root',None) or not stamp(x) or not getattr(x,'traces',None)
        or not likely(x.text,x.replay[3]) or os.environ.get('TEUREUM_WAVE_CHECK')=='0'):return
    if not getattr(rec,'clock',None):rec.clock=Clock(rec.root)
    return rec.clock

def arm(rec,x,pcm,slack):
    # Extra work is optional and stays well away from the playhead.
    if slack<5.5 or not getattr(x,'replay',None) or not getattr(x,'supplement',(None,))[0]:return
    try:
        from ja_listen import mb
        if mb()<(3440 if slack>14. else 4450) or getattr(x,'acoustic',None):return
        clock=acquire(rec,x)
        if clock:
            x.acoustic=clock.submit(x,pcm)
            if x.acoustic and slack>=14.:
                from ja_rehear import prepare_live
                prepare_live(rec,x,pcm)
    except (OSError,RuntimeError,MemoryError,TypeError,ValueError,ImportError,IndexError,AttributeError):pass

def answer(x,measurements,terms):
    if not measurements or not stamp(x) or measurements[0]!=stamp(x):return
    from ja_matched_clause import plan,select,apply
    from ja_acoustic_gate import audited
    c=plan(x,terms)
    if not c:return
    p=audited(measurements[1],c.focus,c.anchor[0],c.anchor[-1],c.anchor)
    out=select(x,c,p,terms)
    if not out:return
    x.frame_match=(x.start,x.end,x.text,x.replay[2],c,out)
    lines=[x]
    rows=[[round(x.start*1000),round(x.end*1000),x.text,None]]
    if apply(lines,rows,terms):return lines[0]

def live(line,future,terms):
    job=getattr(line,'acoustic',None)
    if not job or not job.done() or job.cancelled() or not stamp(line):return
    from ja_recheck import finished
    extra,w,p,case=getattr(line,'supplement',(None,'',0.,''))
    turn=getattr(line,'turn',None)
    if (not extra or case or any(f and not f.done() for f in (turn,future,extra))):return
    try:
        recorded=finished(job)
        if not recorded or recorded[0]!=stamp(line):return
        q=finished(extra)
        if not q:return
        other=(finished(future) or {}).get((line.start,line.end))
        if other and other[0] and other[1]>=p:w,p=other
        x=copy.copy(line)
        x.replay=(*x.replay[:4],w,p,case)
        x.spoken=finished(turn) or getattr(x,'spoken',None)
        x.additional=q
        if 'としては' in x.replay[3]:
            from ja_turn_scope import words
            words(x,getattr(finished(future),'words',{}))
        alt=finished(getattr(x,'short_whisper',None))
        if alt:x.isolated_result=alt
        return answer(x,recorded,terms)
    except (OSError,RuntimeError,MemoryError,TypeError,ValueError,AttributeError,IndexError,KeyError,ImportError):pass
def accurate(rec,line,pcm,origin,sense,wh,p,q,turn):
    if not q or not getattr(line,'traces',None) or not likely(line.text,sense):return
    try:
        from ja_matched_clause import plan
        from ja_final import note_check
        x=copy.copy(line)
        note_check(x,pcm,origin,sense,wh,p,'')
        x.additional=q
        x.spoken=turn
        terms=getattr(rec,'source_terms',())
        if 'としては' in sense:
            from ja_turn_scope import words
            words(x,getattr(rec,'wh_words',{}))
        if not plan(x,terms):return
        clock=acquire(rec,x)
        if clock:return answer(x,clock.frames(stamp(x),pcm),terms)
    except (OSError,RuntimeError,MemoryError,TypeError,ValueError,AttributeError,IndexError,KeyError,ImportError):pass

def partial(line,future,terms):
    """Provisional *object* clause only, before the last reader, never
    a receipt of consensus. Require two clocks, another full transcript,
    a zero-cost acoustic path, an unambiguous device and an open ending."""
    from ja_recheck import finished
    from ja_matched_clause import inputs,appliance
    from ja_acoustic_gate import audited
    from ja_dialog import audit,wrap
    from ja_stitch import Relief
    if line.reason!='청취 불명' or not stamp(line):return
    more,w,p,case=getattr(line,'supplement',(None,'',0.,''))
    if not more or more.done() or case:return
    job=getattr(line,'acoustic',None)
    turn=getattr(line,'turn',None)
    if not job or not turn or not turn.done() or not job.done() or (future and not future.done()):return
    try:
        result=finished(job)
        if not result or result[0]!=stamp(line):return
        answers=(finished(future) or {}).get((line.start,line.end))
        if answers and answers[0] and answers[1]>=p:w,p=answers
        if not w or not .757<=p<=1.:return
        x=copy.copy(line)
        x.spoken=finished(turn)
        x.additional=''
        x.replay=(*x.replay[:4],w,p,case)
        originals=inputs(x,terms,preview=True)
        if not originals:return
        tapes,readings=originals
        c=appliance(tapes,readings,preview=True)
        if (not c or c.left or not c.right or c.focus!=c.phrase or c.age or
            not c.phrase.startswith(('古い','新しい','白い','黒い','大きい','小さい'))):return
        score=audited(result[1],c.focus,c.anchor[0],c.anchor[-1],c.anchor)
        if not score or score.penalty>.001 or score.lost or score.confidence<-.31:return
        at=x.replay[0]/16000
        if not -.08<=at+score.start-x.start<=.35 or score.end>4.4:return
        stop=min(x.end,at+score.end+.47)
        if stop-x.start<1.10 or x.end-stop<1.10 or audit(c.phrase,c.ko,terms):return
        if more.done():return
        pick=Relief(c.phrase,x.start,stop,len(c.phrase),len(c.phrase),False,False,True)
        return pick,(pick.text,wrap(c.ko+'… [일부 청취 불명]'))
    except (OSError,RuntimeError,MemoryError,TypeError,ValueError,AttributeError,IndexError,KeyError,ImportError):pass
