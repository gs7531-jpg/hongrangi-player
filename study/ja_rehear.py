"""When the contextual transcript covers only the end of a cue, ask
the *same* Whisper instance about the exact same PCM once. Never
substitute a rival transcript, even if its confidence number is higher."""
import math,re,hashlib
from ja_tape import key

def target(k,s):
    from ja_matched_clause import _AT
    a=_AT.search(key(k));b=_AT.search(key(s))
    if a and b and a[0]==b[0]:return a[0]
    return ''
def eligible(k,s,prior,p):
    if not 0<=p<.67 or len(key(prior))>=min(9,len(key(k))*.44):return False
    focus=target(k,s)
    if not focus:return False
    if prior:
        if re.search(r'[0-9〇一二三四五六七八九十百千万億円名歳時?？]|[ぁ-ん]|[A-Za-z]',key(prior)):return False
        from ja_matched_clause import _EVENT,_PLACES
        if any(s in prior for s in (*_EVENT,*_PLACES)):return False
        if any(ch in key(prior) for ch in focus):return False
        if re.search('無|不|未|否|禁|別|違|逆|前|後|左|右',prior):return False
    return True
def fresh(rec,line,pcm,origin,w,p,sense):
    if (not getattr(rec,'whisper',None) or origin is None or line.reason!='청취 불명'
        or not getattr(line,'traces',None) or getattr(line,'dialogue_partial',None)
        or not eligible(line.text,sense,w,p) or not 33200<=len(pcm)<=176000):return
    from ja_listen import mb
    if mb()<2700 or hashlib.sha256(memoryview(pcm)).digest()!=line.traces[0]:return
    try:
        from ja_boundaries import review_words
        from ja_accel import mark
        start,stop=line.start,line.end
        if not -.02<=start-origin<=.65 or not -.065<=origin+len(pcm)/16000-stop<=.56:return
        t,prob=review_words(rec.whisper,[(start,stop,pcm)],pcm,origin).get((start,stop),('',0.))
        if not .72<=prob<=1. or len(t)>124:return
        phrase=target(line.text,sense)
        if not phrase or key(t).replace('ときに','時に').count(phrase)!=1:return
        # A previous timestamped word *in* this phrase is a disagreement.
        # An empty transcript or a very short, unrelated tail is allowed.
        a,b=line.traces[1:3]
        last=max(q.pts[q.flat.index(phrase)+len(phrase)-1] for q in (a,b))
        old=getattr(rec,'wh_words',{}).get((start,stop),())
        if w and (not old or any(not math.isfinite(v[0]) or v[0]<origin+last+.15 for v in old)):return
        if any(u in t for u,_ in getattr(rec,'source_terms',())):return
        rec.localized_count=1+getattr(rec,'localized_count',0)
        mark('isolated_context',rec.localized_count)
        line.isolated_result=(start,stop,line.text,round(origin*16000),len(pcm),line.traces[0],sense,w,p,t,prob)
    except (RuntimeError,OSError,MemoryError,ImportError,ValueError,AttributeError,IndexError,KeyError,ArithmeticError,TypeError):pass
def vote(x,at,n,proof,s,w,p):
    v=getattr(x,'isolated_result',None)
    if (v and len(v)==11 and v[:9]==(x.start,x.end,x.text,at,n,proof,s,w,p)
            and eligible(x.text,s,w,p) and .72<=v[10]<=1.):
        return v[9],v[10]
    return w,p

def prepare_live(rec,line,pcm):
    """Schedule on the contextual model's own thread only. The result
    stays with its original row and is never injected into general ASR."""
    from ja_listen import mb
    if (not getattr(rec,'pool',None) or not getattr(line,'later',None)
        or not getattr(line,'replay',None) or not getattr(line,'supplement',(None,))[0]):return
    pending,sense=line.later
    if pending is None or not target(line.text,sense) or not getattr(line,'traces',None):return
    if getattr(rec,'clause_job',None) and not rec.clause_job.done():return
    import copy
    from types import SimpleNamespace
    snapshot=copy.copy(line)
    if mb()<3940:return
    def local(clip):
        try:
            from ja_recheck import finished
            observation=finished(pending)
            if not observation or not getattr(rec,'extra',None) or not hasattr(observation,'words'):return
            key0=(snapshot.start,snapshot.end)
            other=observation.get(key0)
            w,p=snapshot.replay[4:6]
            if other and other[0] and other[1]>=p:w,p=other
            if not eligible(snapshot.text,sense,w,p):return
            view=SimpleNamespace(whisper=rec.extra,wh_words=observation.words,source_terms=getattr(rec,'source_terms',()))
            fresh(view,snapshot,clip,snapshot.replay[0]/16000,w,p,sense)
            return getattr(snapshot,'isolated_result',None)
        except (RuntimeError,OSError,MemoryError,ValueError,TypeError,AttributeError,IndexError,KeyError):pass
    rec.clause_job=rec.pool.submit(local,pcm.copy())
    line.short_whisper=rec.clause_job
