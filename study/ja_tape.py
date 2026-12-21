"""Time-anchored acoustic votes from independent Japanese readers.
An engine can contribute one vote, even if a word also appears in overlapping
buffers or an alternate-rate decode. No estimates across an unvoiced gap."""
from dataclasses import dataclass
import math,re,unicodedata,statistics
from difflib import SequenceMatcher

IGN=set('　 \t、。，,.!?？！「」『』…・▁《》~〜゛゜')
# Only surface variants which can be unambiguously compared in this
# context. Do not unify homophones, counts, personal names or inflections.
ALIASES={'ai':'AI','なんて言う':'なんていう','何でも':'なんでも','何か':'なんか','子ども':'子供','わから':'分から','わかる':'分かる','わかっ':'分かっ','仲良く':'仲よく',
    'いっしょ':'一緒','って言う':'っていう','って云う':'っていう',
    '今どき':'今時','しないかぎり':'しない限り','ほんとに':'本当に',
    'いろいろ':'色々','たぶん':'多分','入り交じ':'入り混じ'}
_ALIASES=re.compile('|'.join(map(re.escape,sorted(ALIASES,key=len,reverse=True))))
_BAD=re.compile(r'[\x00-\x08\x0b-\x1f<>\\{}\[\]＜＞｛｝［］【】\ufffd\u202a-\u202e\u2066-\u2069]|https?://|www[.]|[가-힣]',re.I)

@dataclass(frozen=True)
class Tape:
    model:str
    offset:float
    seconds:float
    text:str
    flat:str
    pos:tuple
    pts:tuple
    score:tuple
    def excerpt(self,l,h):
        if not 0<=l<h<=len(self.flat):return ''
        if l and self.pos[l]==self.pos[l-1]:return ''
        if h<len(self.flat) and self.pos[h]==self.pos[h-1]:return ''
        return self.text[self.pos[l]:self.pos[h] if h<len(self.flat) else len(self.text)].strip(' 、，,')
    def part(self,lo,hi):
        import bisect
        return bisect.bisect_left(self.pts,lo),bisect.bisect_right(self.pts,hi)
    def mean(self,l,h):
        return sum(self.score[l:h])/(h-l) if 0<=l<h<=len(self.flat) else -99.

def plain(s):
    return ''.join(z for z in unicodedata.normalize('NFKC',s) if z not in IGN)

def key(s):
    return _ALIASES.sub(lambda m:ALIASES[m[0]],plain(s))

def strip_spans(text,marks,log):
    base,indices=[],[]
    for i,x in enumerate(text):
        for c in plain(x):
            indices.append(i)
            base.append(c)
    before=''.join(base)
    out=[]
    at=0
    for m in _ALIASES.finditer(before):
        out.extend((base[w],indices[w]) for w in range(at,m.start()))
        word=ALIASES[m[0]]
        for w,c in enumerate(word):
            out.append((c,indices[m.start()+int(w*len(m[0])/len(word))]))
        at=m.end()
    out.extend((base[w],indices[w]) for w in range(at,len(base)))
    pos=tuple(i for _,i in out)
    return ''.join(x for x,_ in out),pos,tuple(marks[i] for i in pos),tuple(log[i] for i in pos)

def tape(family,offset,seconds,raw,words,times,scores):
    if family not in ('k','s','d','w'):return
    if (not math.isfinite(offset) or offset<0 or not .12<=seconds<=32. or not raw or len(raw)>420
        or not (0<len(words)==len(times)<=480) or _BAD.search(raw)
        or any(not isinstance(y,str) or len(y)>90 for y in words)):return
    if len(scores)!=len(words):
        if family!='s' or len(scores):return
        scores=[0.]*len(words)
    if (any(not math.isfinite(s) or not -1000.<=s<=.0001 for s in scores) or
          any(not math.isfinite(x) or x<0 or x>seconds+.18 or i and x<times[i-1] for i,x in enumerate(times))):return
    text=''.join(words)
    if not text or len(text)>540 or _BAD.search(text) or plain(raw)!=plain(text):return
    stamps=[offset+v for token,v in zip(words,times) for _ in token]
    probs=[v for token,v in zip(words,scores) for _ in token]
    flat,pos,pts,score=strip_spans(text,stamps,probs)
    if not flat or len(flat)>max(8,seconds*14.5) or key(text)!=flat:return
    return Tape(family,offset,seconds,text,flat,pos,pts,score)

def decode(model,family,pcm,start):
    import numpy as np
    if pcm.ndim!=1 or len(pcm)>16000*32 or len(pcm)<1920 or not np.all(np.isfinite(pcm)):return
    st=model.create_stream()
    st.accept_waveform(16000,pcm)
    model.decode_stream(st)
    v=st.result
    return tape(family,start,len(pcm)/16000,v.text,list(v.tokens),list(v.timestamps),list(v.ys_log_probs))

def aligned(anchor,other):
    # Align only near the common audio. Repeated backchannels with
    # identical words far apart must not confirm an unrelated one.
    if (anchor.model==other.model or anchor.offset>=other.offset+other.seconds
        or other.offset>=anchor.offset+anchor.seconds):return []
    lo,hi=max(anchor.offset,other.offset)-.42,min(anchor.offset+anchor.seconds,other.offset+other.seconds)+.42
    a,b=anchor.part(lo,hi)
    c,d=other.part(lo,hi)
    z=SequenceMatcher(None,anchor.flat[a:b],other.flat[c:d],autojunk=False)
    pairs=[]
    for x,y,n in z.get_matching_blocks():
        if n<2:continue
        shifts=[other.pts[c+y+j]-anchor.pts[a+x+j] for j in range(n)]
        shift=statistics.median(shifts)
        if abs(shift)>.54:continue
        # A streaming decoder can assign the first token to the start
        # of a long span. Do not transfer that timestamp to another word.
        for j,v in enumerate(shifts):
            if abs(v)<=.74 and abs(v-shift)<=.57:
                pairs.append((a+x+j,c+y+j))
    return pairs

def votes(anchor,others):
    votes=[set() for _ in anchor.flat]
    for other in others:
        if not other:continue
        for i,j in aligned(anchor,other):
            votes[i].add(other.model)
    return votes

def bound(family,pcm,result):
    # Only use full-rate decodes of the same sample sequence. A turn
    # issued during lookahead may not be the last utterance decoded.
    try:
        if not 18400<=len(pcm)<=176000:return
        from hashlib import sha256
        v=tape(family,0.,len(pcm)/16000,result.text,list(result.tokens),
               list(result.timestamps),list(getattr(result,'ys_log_probs',())))
        if v:return sha256(memoryview(pcm)).digest(),v
    except (TypeError,IndexError,AttributeError,OSError,ValueError,RuntimeError,MemoryError):pass


def remember(owner,family,pcm,result):
    """Keep only relative word times for an exact live PCM view. A file
    block reads several K2 utterances in advance, while a cropped probe
    can temporarily replace either reader's most recent result. Entries
    hold no copy of audio and cannot match a repeated phrase elsewhere."""
    import weakref
    if family not in ('k','s'):return
    table=getattr(owner,'_word_views',None)
    if table is None:table=owner._word_views={}
    token=(family,id(pcm))
    table.pop(token,None)
    entry=bound(family,pcm,result)
    if not entry:return
    try:ref=weakref.ref(pcm)
    except TypeError:return
    if len(table)>=64:
        for k in tuple(table):
            if table[k][0]() is None:del table[k]
        if len(table)>=64:table.pop(next(iter(table)))
    table[token]=(ref,entry)

def associated(rec,pcm,family):
    table=getattr(rec,'_word_views',None)
    if table is None:return getattr(rec,family+'_words',None)
    k=(family,id(pcm))
    item=table.get(k)
    if item is not None and item[0]() is pcm:return item[1]

def attach(rec,line,pcm,sense):
    if line.reason!='청취 불명' or not sense or len(pcm)>176000:return
    a,b=associated(rec,pcm,'k'),associated(rec,pcm,'s')
    if not a or not b or a[0]!=b[0]:return
    from hashlib import sha256
    if (a[0]!=sha256(memoryview(pcm)).digest() or a[1].flat!=key(line.text)
        or b[1].flat!=key(sense)):return
    line.traces=a[0],a[1],b[1]
