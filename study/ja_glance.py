"""Second window on the media clock for clipped live Japanese speech.

One background job, one private recognizer, no decoder waits in playback.
A cropped window may repair an existing vote, never add a fourth family.
Unresolved lines alone are eligible. No new words from the translator.
"""
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor

RATE=16000
class Focus:
    def __init__(self,root):
        self.root=root
        self.pool=ThreadPoolExecutor(1,thread_name_prefix='ja-left')
        self.active=None
        self.reader=None
    def close(self):
        self.pool.shutdown(wait=True,cancel_futures=True)
        self.reader=None
    def idle(self):
        return not self.active or self.active.done()
    def start(self,key,wave):
        if not self.idle():return
        self.active=self.pool.submit(self.decode,key,wave.copy())
        return self.active
    def decode(self,key,wave):
        try:
            from ja_listen import mb
            from ja_voice import make_k2
            from ja_tape import decode
            if (len(wave)!=key[-2] or sha256(memoryview(wave)).digest()!=key[-1]
                    or mb()<(2700 if self.reader else 3900)):return
            if not self.reader:self.reader=make_k2(self.root,False)
            return key,decode(self.reader,'k',wave,key[-3]/RATE)
        except (RuntimeError,OSError,ValueError,TypeError,KeyError,MemoryError,
            ImportError,AttributeError,IndexError,ArithmeticError):
            return

def identity(job):
    return job.a,job.b,job.raw,job.origin,job.n,job.proof

def crop(job,left,count):
    if not job or not 5.86<=job.b-job.a<=10.5:return
    pair={t.model:t for t in job.local if t}
    if set(pair)!={'k','s'}:return
    k,s=pair['k'],pair['s']
    from ja_clock_ending import plan
    retry=plan(job,k,s,left,count)
    if retry:return retry
    # A typical failure: a single early timestamp then the rest of K
    # starts several seconds after the beginning of the other transcript.
    if (len(k.pts)<6 or len(s.pts)<len(k.pts)+5 or k.pts[2]-job.a<1.95
        or s.pts[2]-job.a>1.42 or s.pts[2]>k.pts[2]-1.3):return
    l=max(0,round((job.a-.96)*RATE)-left)
    h=min(count,round(min(job.a+5.6,job.b+.18)*RATE)-left)
    if h-l<4.8*RATE or left+l>round(job.a*RATE) or left+h>round((job.b-.15)*RATE):return
    return l,h
def schedule(p,line,audio,offset):
    job=getattr(line,'scan',None)
    if not job or not p.total or p.quality or not getattr(p.rec,'root',None) or getattr(line,'focus',None):return
    advance=p.lead(line.start)
    # Only a second engine that has already heard substantial missing
    # speech can justify a follow-up with less than seven seconds in hand.
    if advance<7.:
        from ja_tape import key as plain
        r=getattr(line,'replay',None)
        if (advance<4.6 or job.future or not r or len(r)!=7 or r[-1] or not .765<=r[5]<=1.
                or len(plain(r[4]))<len(plain(job.raw))+8):return
    left=round(offset*RATE)
    coords=crop(job,left,len(audio))
    if not coords:return
    from ja_listen import mb
    if mb()<(4096 if advance>=7. else 4800):return
    i,j=coords
    worker=getattr(p.rec,'focus',None)
    if not worker:p.rec.focus=worker=Focus(p.rec.root)
    if not worker.idle():return
    wave=audio[i:j]
    key=identity(job)+(left+i,j-i,sha256(memoryview(wave)).digest())
    f=worker.start(key,wave)
    if f:
        line.focus=(key,f)
        from ja_accel import mark
        p.focused=getattr(p,'focused',0)+1
        mark('focused',p.focused)

def pending(line):
    return getattr(line,'focus',(None,None))[1]
def result(line,job):
    from ja_recheck import finished
    key,f=getattr(line,'focus',(None,None))
    if (not key or not f or key[:-3]!=identity(job) or line.reason!='청취 불명' or
        not getattr(line,'replay',None) or line.replay[-1] or line.replay[:3]!=(job.origin,job.n,job.proof)
        or (line.start,line.end,line.text)!=(job.a,job.b,job.raw)):return
    v=finished(f)
    if not v or v[0]!=key:return
    t=v[1]
    if (t and t.model=='k' and round(t.offset*RATE)==key[-3] and round(t.seconds*RATE)==key[-2]
            and key[-3]<=round(job.a*RATE) and key[-2]<=7*RATE):return t

def voting(pick,tapes,w,p,q):
    """Require literal timed words in all three families, or two and
    an independent full transcript while all three support the interval."""
    from ja_passages import norm,guard
    from ja_stitch import word_risk
    s=norm(pick.src)
    from ja_passages import checkable,counts
    qty=counts(s)
    counted=bool(len(qty)==1 and qty[0][-1:] in ('つ','個','回') and checkable(s))
    if (len(s)<10 or word_risk(s) and not counted or pick.whole or pick.stop-pick.start<1.5 or
            not (pick.mask_left or pick.mask_right)):return False
    exact=set()
    for t in tapes:
        lo,hi=t.part(pick.start-.38,pick.stop+.32)
        # At the start of a cut K2 may pin the first grapheme to
        # zero. Only credit its text if every subsequent time is local.
        if (t.model=='k' and lo==1 and len(t.pts)>1 and t.pts[0]-t.offset<.16
                and t.pts[1]-t.pts[0]>1.02 and abs(t.pts[1]-pick.start)<.53 and
                norm(t.flat).startswith(s) and not counted):
            lo=0
        if t.model=='k' and lo==1 and counted:
            from ja_clock_ending import preceding
            if preceding(s,pick,t,tapes,w,p,q):lo=0
        text=norm(t.flat[lo:hi])
        if s in text or (t.model=='k' and s.endswith('なんだけど') and
                len(s)>17 and s[:-3]+'ですけど' in norm(t.flat) and text.endswith(s[:-3]+'で')
                and hi+2<len(t.pts) and t.pts[hi+1]-pick.stop<=.86):
            if not guard(s,text):return False
            exact.add(t.model)
    if not ('d' in exact and exact & {'k','s'}):return False
    if counted:
        for u in (q,w if p>=.74 else ''):
            if u and counts(norm(u)) and counts(norm(u))!=qty:return False
        return len(exact)==3
    return bool(len(exact)>=3 or (w and .75<=p<=1. and s in norm(w)) or q and s in norm(q))

def lookup(line,job,active,w,p,q,terms):
    from ja_passages import decide,survey
    from ja_scan import shifted
    from ja_recheck import finished
    from ja_scenes import context,check_audio
    from ja_dialog import number_ok,wrap
    from ja_polarity import check
    source=shifted(active,job.proof,job.origin,job.n)
    if not source or {t.model for t in job.local}!={'k','s'}:return
    group=list(job.local)+[source]
    if job.extra and job.future and job.future.done():
        start,n,digest=job.extra
        d=shifted(finished(job.future),digest,start,n)
        if d:group.append(d)
    k=result(line,job)
    if k:group.append(k)
    choices=survey(job.a,job.b,job.raw,group,terms)
    pick=decide(choices,job.a,job.b,job.raw,q,w,p,job.previous,'',terms,
        getattr(line,'dialogue_partial',None))
    if not pick or not voting(pick,group,w,p,q):return
    if job.extra:
        end=(job.extra[0]+job.extra[1])/RATE
        if end<job.b-.13 and (not pick.mask_right or pick.stop>end-.18):return
    src=pick.src
    ko=context(src,src,'','',job.previous,terms)
    if not ko or '[' in ko or not number_ok(src,ko) or check(src,ko) or check_audio(src,ko)!=ko:return
    from ja_clock_ending import scoped
    ko=scoped(src,ko,line.replay[3],w,p,q)
    out=('…' if pick.mask_left else '')+ko.lstrip('… .')
    if pick.mask_right:out=out.rstrip('… .')+'…'
    if pick.mask_left:out='[일부 청취 불명] '+out
    else:out+=' [일부 청취 불명]'
    return pick,(pick.text,wrap(out))
def peek(line,first,terms):
    try:
        from ja_recheck import finished
        job=getattr(line,'scan',None)
        if not job or job.terms!=tuple(terms) or line.reason!='청취 불명' or (
                line.start,line.end,line.text)!=identity(job)[:3]:return
        if not getattr(line,'replay',None) or line.replay[:3]!=(job.origin,job.n,job.proof) or line.replay[-1]:return
        check,w,p,case=getattr(line,'supplement',(None,'',0.,''))
        jobs=(first,check,job.future,pending(line))
        flags=tuple(v is None or v.done() for v in jobs)
        if case or all(flags) or any(v and v.cancelled() for v in jobs):return
        active=finished(getattr(line,'turn',None)) or getattr(line,'spoken',None)
        if not active:return
        proof=(finished(first) or {}).get((line.start,line.end))
        if proof and proof[0] and proof[1]>=p:w,p=proof
        q=finished(check) or ''
        token=(id(job),id(active),flags,w,p,q,getattr(line,'dialogue_partial',None),id(pending(line)))
        previous=getattr(line,'temporary_part',None)
        if not previous or previous[0]!=token:
            previous=line.temporary_part=(token,lookup(line,job,active,w,p,q,terms))
        if flags!=tuple(v is None or v.done() for v in jobs):return
        return previous[1]
    except (ArithmeticError,RuntimeError,OSError,ValueError,KeyError,TypeError,
            ImportError,AttributeError,IndexError,MemoryError):
        return
