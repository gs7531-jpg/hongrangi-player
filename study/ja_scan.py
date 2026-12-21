"""Bounded look-behind for a missed live turn.
Reuse already measured K2 / CTC word times. Add only an asynchronous
TDT window at the lowest priority. Never run a decoder in this callback.
Audio lives only as long as a queued decode. Timings use the media clock.
"""
from dataclasses import dataclass,replace
from hashlib import sha256

RATE=16000

@dataclass(frozen=True)
class Scan:
    a:float
    b:float
    raw:str
    previous:str
    proof:bytes
    n:int
    origin:int
    local:tuple
    future:object
    extra:tuple
    terms:tuple

def interval(a,b,offset,count):
    # Use the same grid as the whole-file stage when possible. Clip to
    # actual audio, never synthesize right-side samples during a seek.
    from ja_stitch import slots
    left=round(offset*RATE)
    def score(part):
        i,j=part
        x=(left+i)/RATE;y=(left+j)/RATE
        return min(1.25,a-x)+min(.6,y-b)-.3*max(0.,a-x-.75)+min(0.,a-x)*2
    # If a long original straddles two grid windows, a window
    # ending just short of its tail may still support a complete
    # initial clause. Never use it to infer the cropped words.
    if count<=0 or a<0 or b<=a or a*RATE<left-1 or b*RATE>left+count+1:return
    def includes_head(i,j):
        x,y=(left+i)/RATE,(left+j)/RATE
        return x<=a+.04 and (y>=b-.13 or (
            b-a>=6.4 and x<=a-.5 and y>=b-1.55 and y-a>=(b-a)*.8))
    choices=[(i,j) for i,j in slots(a,b,offset,count)
        if 0<=i<j<=count and 2.7*RATE<=j-i<=11*RATE
        and includes_head(i,j)]
    return max(choices,key=score) if choices else None

def shifted(observation,proof,origin,count):
    if (not observation or not getattr(observation,'trace',None)
        or len(observation.trace)!=2 or observation.trace[0]!=proof):return
    d=observation.trace[1]
    if (origin<0 or d.model!='d' or d.offset!=0. or round(d.seconds*RATE)!=count
        or not .55<=d.seconds<=11.):return
    x=origin/RATE
    return replace(d,offset=x,pts=tuple(p+x for p in d.pts))

def stage(p,line,audio,offset):
    if (p.quality or not p.total or line.reason!='청취 불명' or not getattr(line,'later',None)
        or not getattr(line,'replay',None) or not 3.65<=line.end-line.start<=10.5
        or line.replay[-1] or len(line.text)<9 or getattr(line,'scan',None)):return
    from ja_listen import mb
    from ja_stitch import original,word_risk
    from ja_tape import key
    from ja_relative import qualify,translate
    timing=qualify(line.text) and bool(translate(line.text))
    from ja_passages import checkable
    filtered=word_risk(line.text)
    if ((not timing and filtered and not checkable(line.text)) or ' ／ ' in line.text
        or any(k in line.text for k,_ in p.dialog.terms)):return
    base=original(line,offset,audio,None)
    if base is None:return
    at,n,proof=line.replay[:3]
    prev=p.dialog.prev if -.02<=line.start-p.dialog.stop<.65 else ''
    rec=p.rec
    when=interval(line.start,line.end,offset,len(audio))
    window=None;more=()
    lead=p.lead(line.start)
    if (not timing and not filtered and lead>5.4 and {t.model for t in base}>={'k','s'} and when
          and mb()>=2870 and getattr(rec,'turns',None)
          and rec.turns.enabled and rec.turns.backlog is not None):
        i,j=when
        # Only one extra job per original line. A part which extends
        # by almost nothing is unlikely to tell the reader anything new.
        left=round(offset*RATE)+i
        queue=rec.turns.backlog
        if (j-i>=n+3600 and (at-left>=4000 or left+j-i-at-n>=6000)
            and (queue.queued()==0 or lead>10. and queue.queued()<=2)):
            wave=audio[i:j]
            digest=sha256(memoryview(wave)).digest()
            window=queue.ask(wave,-1)
            if window:
                more=(left,len(wave),digest)
                from ja_accel import mark
                p.looks=getattr(p,'looks',0)+1
                mark('windows',p.looks)
    if not more and len(base)<2:return
    line.scan=Scan(line.start,line.end,line.text,key(prev),proof,n,at,tuple(base),window,more,tuple(p.dialog.terms))
    from ja_glance import schedule
    schedule(p,line,audio,offset)

def offer(*args):
    try:stage(*args)
    except (RuntimeError,OSError,ValueError,TypeError,KeyError,MemoryError,
            ImportError,AttributeError,IndexError,ArithmeticError):pass

def choose(line,turn,wh,prob,q):
    job=getattr(line,'scan',None)
    if not job or line.reason!='청취 불명' or (line.start,line.end,line.text)!=(job.a,job.b,job.raw):return None,False
    if not getattr(line,'replay',None) or line.replay[:3]!=(job.origin,job.n,job.proof) or line.replay[-1]:return None,False
    from ja_stitch import suggest,confirm
    from ja_recheck import finished
    tapes=list(job.local)
    direct=shifted(turn,job.proof,job.origin,job.n)
    if direct:tapes.append(direct)
    if job.future is not None:
        if not job.future.done():return None,True
        if job.extra:
            start,count,digest=job.extra
            d=shifted(finished(job.future),digest,start,count)
            if d:tapes.append(d)
    from ja_glance import pending,result
    f=pending(line)
    if f is not None and not f.done():return None,True
    focused=result(line,job)
    if len(tapes)<3:return None,False
    from ja_relative import recover
    precise=recover(line,turn,wh,prob,q,job.terms)
    if precise:
        from ja_voice import Line
        partial=Line(precise.start,precise.stop,precise.text,precise.reason,wh,line.score)
        if not precise.whole:partial.aligned=precise
        return partial,False
    pick=suggest(tapes,job.a,job.b,job.raw,job.previous,'',job.terms,
                 (wh if wh and prob>=.82 else '',q or ''))
    # A late result that differs in polarity or numbers is a veto.
    if q:line.additional=q
    if pick:
        if (pick.whole or pick.width<10 or pick.src.startswith(("さ、","ね、","。","が、"))
                or not confirm(pick,line,'',job.terms)):return None,False
    elif direct:
        from ja_passages import survey,decide
        choices=survey(job.a,job.b,job.raw,tapes+([focused] if focused else []),job.terms)
        pick=decide(choices,job.a,job.b,job.raw,q,wh,prob,job.previous,'',job.terms,
            getattr(line,'dialogue_partial',None))
    if not pick or pick.whole or pick.width<10:return None,False
    if job.extra:
        cutoff=(job.extra[0]+job.extra[1])/RATE
        if cutoff<job.b-.13 and (not pick.mask_right or pick.stop>cutoff-.18):
            return None,False
    if pick.stop-pick.start<1.5 or pick.start<job.a or pick.stop>job.b:return None,False
    from ja_voice import Line
    r=Line(pick.start,pick.stop,pick.text,pick.reason,wh,line.score)
    r.aligned=pick
    return r,False

def review(*args):
    try:return choose(*args)
    except (RuntimeError,OSError,ValueError,TypeError,KeyError,MemoryError,
            ImportError,AttributeError,IndexError,ArithmeticError):return None,False

def adjust(pick,line,old,rows):
    """Retiming is allowed only *inside* the same, still-unresolved row."""
    if (not pick or old[3]!='[청취 불명]' or old[2]!=line.text or pick.whole
        or old[0]!=round(line.start*1000) or abs(old[1]-round(line.end*1000))>1):return False
    j=next((j for j in range(len(rows)-1,max(-1,len(rows)-201),-1) if rows[j] is old),None)
    if j is None:return False
    a=round(pick.start*1000);b=round(pick.stop*1000)
    if not old[0]<=a<b<=old[1] or b-a<1100:return False
    from ja_tape import key
    t=key(pick.src)
    if (j and rows[j-1][1]>a or j+1<len(rows) and rows[j+1][0]<b):return False
    for i in (j-1,j+1):
        if 0<=i<len(rows):
            adjacent=key(rows[i][2])
            if t in adjacent or (len(t)>=6 and len(adjacent)>=6 and (
               i==j-1 and t[:6] in adjacent[-12:] or i==j+1 and t[-6:] in adjacent[:12])):return False
    old[:2]=[a,b]
    return True


def core_agreement(pick,first,window,local):
    """Three independent families, an additional boundary and no inferred
    words. A second pass by the same reader is only a timing check."""
    import re
    from ja_tape import key
    from ja_stitch import word_risk,tail_later
    body=key(pick.src)
    if (not 16<=len(body)<=70 or pick.mask_left or not pick.mask_right
        or word_risk(body) or re.search(r'言った|言って|頼ま|命令|もら|くれ|本当は|だめ|禁止|てほし|て欲し|じゃなく|なけれ|なくちゃ|なきゃ|たらいい|た方が|べき|使っていい|許可|してもいい|いけない|らしい|でしょうか',body)):return False
    if len(local)!=2 or {v.model for v in local}!={'k','s'} or first.model!='d' or window.model!='d':return False
    if first.offset==window.offset and first.seconds==window.seconds:return False
    if not first.flat.startswith(body) or window.flat.count(body)!=1:return False
    i=window.flat.index(body)
    if min(first.mean(0,len(body)),window.mean(i,i+len(body)))<-.095:return False
    near=first.pts[:len(body)]
    other=window.pts[i:i+len(body)]
    if (not near or other[0]<pick.start-.14 or max(near[-1],other[-1])>pick.stop+.04
        or min(near[-1],other[-1])<pick.stop-.84):return False
    # Some transducers timestamp the first fused token at PCM zero.
    # A second, longer context must locate it at the actual boundary.
    if near[0]<pick.start-.20 and not (near[0]==first.offset
            and near[0]>=pick.start-.32 and other[0]-window.offset>.46
            and near[2]>=pick.start-.12 and any(t.pts[0]>=pick.start-.075 for t in local)):return False
    if any(tail_later(pick.src,z) for z in (first.flat[len(body):],window.flat[i+len(body):])):return False
    if max(abs(a-b) for a,b in zip(near,other,strict=True))>.58:return False
    # The colloquial topic particle may be omitted by both encoders
    # at a noun boundary. Never collapse は in a negative or quotation.
    readings={body}
    if body.count('ってことは')==1 and re.search('ってことは(?:多分|もう|かなり|すごく|とても|ちょっと|やっぱり)',body):
        readings.add(body.replace('ってことは','ってこと'))
    for match in readings:
        if not all(t.flat.startswith(match) for t in local):continue
        if any(tail_later(pick.src,t.flat[len(match):]) or re.match(r'^(?:じゃ|では|けど|とか言|ません|なんかじゃ|どころ)',t.flat[len(match):]) for t in local):continue
        if min(v.mean(0,len(match)) for v in local)<-.31:continue
        dx=near
        if match!=body:
            at=body.index('ってことは')+4
            dx=near[:at]+near[at+1:]
        if all(max(abs(a-b) for a,b in zip(t.pts[:len(match)],dx,strict=True))<.79 for t in local):
            return True
    return False

def peek(line,first,terms):
    """A temporary cue cannot wait on the translator or a model load.
    When a separate sentence check lags, require the same audible
    prefix from all local readers before temporarily showing it.
    Three timestamped families and a deterministic reading are required.
    Its range and content are restored together when a later check vetoes it.
    """
    try:
        from ja_recheck import finished
        from ja_scenes import context,check_audio
        from ja_dialog import number_ok,wrap
        from ja_polarity import check
        from copy import copy
        job=getattr(line,'scan',None)
        if not job or job.terms!=tuple(terms) or not job.extra:return
        extra,w,p,case=getattr(line,'supplement',(None,'',0.,''))
        slow_first=first is not None and not first.done()
        slow_extra=extra is not None and not extra.done()
        if case or not (slow_first or slow_extra) or not job.future or not job.future.done():return
        turn=getattr(line,'turn',None)
        if not turn or not turn.done() or turn.cancelled():return
        if first and first.cancelled():return
        proof=(finished(first) or {}).get((line.start,line.end))
        if proof and proof[0] and proof[1]>=p:w,p=proof
        active=finished(turn)
        source=shifted(active,job.proof,job.origin,job.n)
        if not source:return
        start,n,digest=job.extra
        d=shifted(finished(job.future),digest,start,n)
        if not d or {t.model for t in job.local}!={'k','s'}:return
        if not slow_first and (not w or not .76<=p<=1.):return
        q=finished(extra) or ''
        answer,_=choose(copy(line),active,w,p,q)
        if answer is None or answer.reason!='일부 청취 불명':return
        pick=answer.aligned
        if pick.mask_left or not pick.mask_right or pick.width<14:return
        if slow_first and not core_agreement(pick,source,d,job.local):return
        src=pick.src
        # Explicit masks only. No live second translation or inferred argument.
        ko=context(src,src,'','',job.previous,terms)
        if not ko or '[' in ko or not number_ok(src,ko) or check(src,ko) or check_audio(src,ko)!=ko:return
        if (slow_extra and extra.done()) or (slow_first and first.done()):return
        return pick,(answer.text,wrap(ko.rstrip(' .…')+'… [일부 청취 불명]'))
    except (RuntimeError,ValueError,TypeError,ArithmeticError,IndexError,KeyError,
            ImportError,OSError,MemoryError,AttributeError):return
