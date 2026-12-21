"""Agreement in overlapping windows on the media clock.
The candidate is always a time-local contiguous excerpt. Never splice
different speakers or use a translation as evidence of acoustic content.
"""
from dataclasses import dataclass
import re,math
from ja_tape import key,votes,tape
from ja_rescore import close,clean_risk,compatible,digits
from ja_alignment import grammatical,valid
from ja_dialog import counts
from difflib import SequenceMatcher

@dataclass(frozen=True)
class Relief:
    src:str
    start:float
    stop:float
    value:float
    width:int
    whole:bool
    mask_left:bool
    mask_right:bool
    @property
    def reason(self):return '' if self.whole else '일부 청취 불명'
    @property
    def text(self):
        return ('…' if self.mask_left else '')+self.src+('…' if self.mask_right else '')

_UNSAFE=re.compile(r'[\x00-\x1f<>【】\\\[\]「」『』／#@]|(?:[ァ-ヶー]{2,}|[一-龥]{1,5})(?:ちゃん|さん|くん|様|氏|先生)|(?:住所|番号|電話|個人情報|本名|市役所|郵便|パスワード|暗証)|[a-zA-Z]{4,}|ネットワーク|[가-힣]|http|www[.]|[。][。]')
_ALERT=re.compile(r'(?:言い間違|聞き間違|間違え|言い直|冗談|違うって|取り消|訂正|違った|いや違|とは限ら|撤回|実は違|嘘|うそだ|だめ|危険|ダメ|無償|有償|無料|有料|キロ|％|円|ドル|貸|借|発表|診断|支払|払っ|薬|禁止|罰金|歳|暗証|番線|約束|させられ)')
_UNCLEAR=re.compile(r'ないわけじゃない|てないんじゃ|しなきゃ|なかったら|なければ|なくちゃ|しないで|じゃないわけ|じゃないことは|じゃない限り|ない限り|言わせ|わけではない|まいか|だろうか|とは限ら|なくはない')
_NO_HEAD=re.compile(r'^(?:だろう|かなって|どうし(?:て|よう|ようも)|いいのか|みたい|じゃね|れる|うなの|そうもない|には|ときに|なのに|にはさ|ちゃん|から|だった|でき|くれ|とか|だけは|って|どうか|てる|てない|てい|とは|んだ|るの|らない|って|は|に|を|が|もん|ので|なし|ない|しか|みた|たり|そうに|とか|すぎ|まま|だけ|つもり|気が|したら|じゃな|すれば|です|ます|わけ|そのとき|けど|でしょ|それが|しない|ないし|ないか|なかった|だからといって|なきゃ|ほうが|ないと)')
_NO_TAIL=re.compile(r'(?:という|っていう|って|とか|みたいなこと|のが|ために|だけが|そうな|のに|られ|ような|なきゃ|なら|たり|すると|ないと|かもし|って言|なければ|できな|すぎて|としては|本当に|こんな|そういう|のところ|いくら|の話|なんか|について|んだっ|ないで|んだけどねえ)$')
_FOLLOW=re.compile(r'^(?:じゃなく|なくて|じゃない|とは|って|ことは|ような|だけが|そうじゃなくて|が違う|嘘|ではない|らしい|られ|しない|ことにし|という|とも言え|なんて|でもない|たくな|けれど|ない|まま|なら|あくまで|に過ぎ|ように|なく|わけ|かも|かと|みたいな|だなん|のに|のが|んじゃ|からと|と言|ようだ|たり|はず|なかった|ずに|いや違|でも違|ないんじゃ|じゃなくて|って言わ|さえ|なんだ|間違い)')
_END=re.compile(r'(?:だね|だよ|よね|みたいだね|そうなんだ|なんだな|感じがする|感じする|かもね|だったね|だったよ|なった|もんね|だろうね|だろうな|という感じ|だったんだ|だよね|でしたね|したの|ところもある|のかな|ですか|話です|そうですね|厳しい|おかしい|狭い|嬉しい|難しい|いいな|いいね|らしい|がする|いいよ|っていうかさ|使ってるから|っていうけど|感じで|諦めた|があった|なったね|だけど|って話|なったよ|できない|できる|だって|なんだけど)$')
def terminal(flat,raw):
    if _NO_TAIL.search(flat):return False
    if _END.search(flat) or close(flat):return True
    return bool(raw.endswith(('？','?')) and re.search('なの|ない|んだ|ます|る|い|た|ろう|か|よね',flat[-3:]))

def tail_later(raw,seq):
    return (raw.endswith(('?','？')) and re.match(r'(?:とか|って|みたい|なんて|だとか|と)',seq)
        or _FOLLOW.search(seq))

def ranges(d,a,b):
    """Candidate cut points are acoustic pauses or actual punctuation."""
    lo,hi=d.part(a-.14,b+.045)
    if hi-lo<7:return
    starts=set();ends=set()
    if lo==0:starts.add(lo)
    if hi==len(d.flat):ends.add(hi)
    for j in range(lo,hi+1):
        if j==0 or j==len(d.flat):continue
        join=d.text[d.pos[j-1]+1:d.pos[j]]
        pause=d.pts[j]-d.pts[j-1]
        if any(z in join for z in '。！？?!') or pause>.68:
            starts.add(j);ends.add(j)
        elif j==lo and (pause>.26 or '、' in join) and not _NO_HEAD.match(d.flat[j:]):
            starts.add(j)
        elif '、' in join and (pause>.36 or _END.search(d.flat[:j])):
            starts.add(j);ends.add(j)
    for i in sorted(starts):
        for j in sorted(ends,reverse=True):
            if (7<=j-i<=68 and d.pts[j-1]-d.pts[i]>=1.06 and d.pts[j-1]-d.pts[i]<=9.5):
                yield i,j

def live_at(t,a,b):
    l,h=t.part(a-.30,b+.48)
    return t.flat[l:h]
def word_risk(t):
    return bool(_UNSAFE.search(t) or _ALERT.search(t) or _UNCLEAR.search(t) or digits(t) or counts(t))
def near(other,part):
    if not other:return False
    if part in other:return True
    matches=SequenceMatcher(None,part,other,autojunk=False).get_matching_blocks()
    total=sum(n for a,b,n in matches if n>=2)
    return total>=len(part)*.76
def safe_end(phrase,r):
    # Do not promote a statement when the omitted end is a negation
    # or an attribution, even when every emitted word was correct.
    ix=r.find(phrase)
    if ix!=-1 and _FOLLOW.match(r[ix+len(phrase):]):return False
    return True
def lexical_dissent(base,witness,hit):
    """A short substitution strictly inside the clause, attested by
    three timed families even without the dissenting result. Never
    let a disputed number, a suffix or changed modality through."""
    if not base or word_risk(witness) or clean_risk(witness)!=clean_risk(re.sub('みたいな(?=いや)','…',base)):return False
    changed=False
    for tag,i,j,u,v in SequenceMatcher(None,base,witness,autojunk=False).get_opcodes():
        if tag=='equal':continue
        if tag=='insert' and (i==0 or j==len(base)):
            if _FOLLOW.match(witness[u:v]) or clean_risk(witness[u:v]) or _UNCLEAR.search(witness[u:v]):return False
            continue
        if tag=='delete' and j-i==1 and (base[i:i+2]=='いや' or base[max(i-2,0):i+1]=='だから') and len(hit[i])>=1:continue
        if (changed or tag!='replace' or i<1 or j>len(base)-3 or j-i>2 or v-u>2 or
                not re.fullmatch('[一-龥]{1,2}',base[i:j]) or not re.fullmatch('[一-龥]{1,2}',witness[u:v])):return False
        if re.search('否|無|不|禁|逆|嘘|違|婚|増|減|買|売|受|払|行|来|先|後|母|父|夫|妻|兄|弟|姉|妹|親|彼|子|上|下|右|左|入|出|前|後|倍|半|命|年',base[i:j]+witness[u:v]):return False
        if not all(len(m)>=3 for m in hit[i:j]):return False
        changed=True
    return changed

def proposal(d,l,h,tapes,hit,a,b,raw,previous,nex,terms,extra):
    src=d.excerpt(l,h)
    if not src or d.model!='d' or d.mean(l,h)<-.132:return
    part=d.flat[l:h]
    if not terminal(part,src) or _NO_HEAD.search(part) or word_risk(part) or word_risk(src):return
    if not valid(part,b-a) or not grammatical(part) or len(part)<9:return
    if any(word in part or word in src or word in raw for word,_ in terms):return
    if (d.pts[l]<a-.14 or d.pts[h-1]>b+.05 or d.pts[h-1]-d.pts[l]>9.4 or
        any(d.pts[j]-d.pts[j-1]>1.36 for j in range(l+1,h))):return
    x=d.pts[l];y=d.pts[h-1]
    lead,tail=d.flat[max(l-14,0):l],d.flat[h:h+14]
    if tail_later(src,tail) or _ALERT.search(lead) or _ALERT.search(tail):return
    if lead and l>0 and d.pts[l]-d.pts[l-1]<.32 and _UNCLEAR.search(lead):return
    if '？' in src[:-1] or '?' in src[:-1]:return
    missing=[i for i in range(l,h) if not hit[i]]
    if missing:
        if len(missing)!=1 or h-l<18:return
        m=missing[0]
        if m<=l+1 or m>=h-1 or d.flat[m] not in 'はねさ' or d.score[m]<-.24:return
        if len(hit[m-1])<2 or len(hit[m+1])<2:return
        shorter=d.flat[l:m]+d.flat[m+1:h]
        if not all(any(z.model==family and shorter in z.flat for z in tapes) for family in ('k','s')):return
    if sum(len(w)>1 for w in hit[l:h])<max(3,(h-l)*.20):return
    # Count each acoustic family once. A direct, near-complete
    # witness and another timed trace must both cover the interval.
    if max(sum(tag in w for w in hit[l:h]) for tag in ('k','s','w'))<.76*len(part):return
    if any(not any(all(z in w for w in hit[l+m.start():l+m.end()]) for z in ('k','s','w')) for m in re.finditer(r'ない|なかっ|だめ|無理|違う|なく|しない|きない|もら|くれ|じゃない|ません|できず|でした|なけれ|本人',part)):return
    if previous and len(previous)>=6 and (part in previous or part[:6] in previous[-12:]):return
    if nex and len(nex)>=6 and (part in nex or part[-6:] in nex[:12]):return
    if len(raw)>8 and not near(raw,part) and not near(part,raw):
        if not any(z in part for z in (raw[:6],raw[-6:])) and len(part)<16:return
    if word_risk(raw):return
    auth=[]
    support=set()
    for v in tapes:
        if v.model=='d' or v.offset>y or v.offset+v.seconds<x:continue
        r=live_at(v,x,y)
        if not r or len(r)<4:continue
        # A two-mora prefix of the negative may be all that fits in
        # the agreement window. Inspect the continuation on that reader.
        if part in r:
            x0,x1=v.part(x-.30,y+1.28)
            if not safe_end(part,v.flat[x0:x1]):return
        if part in r or missing and shorter in r:
            auth.append(r);support.add(v.model)
        elif near(r,part):
            if not safe_end(part,r):return
            if not compatible(part,r):
                if (not lexical_dissent(part,r,hit[l:h])
                    or not any(m.model==v.model and m is not v and part in live_at(m,x,y) for m in tapes)):return
                continue
            support.add(v.model)
    # When the readers cover different parts of a long turn, require
    # uninterrupted temporal support, a second witness at the join,
    # and no lexical/evidential contradiction. Only expose a fragment.
    complete=bool(auth and len(support)>=2)
    if not complete:
        density=[sum(f in w for w in hit[l:h])/len(part) for f in ('k','s')]
        if (not support or min(density)<.32 or max(density)<.81 or len(part)<12
                or d.mean(l,h)<-.102):return
        # A switch between devices needs a two-character shared anchor.
        for z in range(l+1,h):
            if not hit[z]&hit[z-1] and not (len(hit[z-1])>=2 or len(hit[z])>=2):return
    for z in (key(raw),*[key(v) for v in extra if v]):
        if len(z)>=5 and (near(z,part) or near(part,z)):
            if not safe_end(part,z) or not compatible(part,z):return
    if not all(safe_end(part,r) for r in auth):return
    # Never create a duplicate claim from a repeated adjacent window.
    head=x-a>.88 or l>0 and d.pts[l-1]>a+.12
    end=b-y>1.11 or h<len(d.flat) and d.pts[h]<b-.19
    if not head and not end:
        if not complete:return
        if raw and not near(raw,part) and not near(part,raw):return
        if len(raw)>len(part)+4:return
        if len(part)>len(key(raw))+6:
            prior=key(raw)
            if not (len(prior)>=10 and part.endswith(prior) and len(auth)>=1
                and min(len(z) for z in hit[l:h-len(prior)])>=2
                and len(part)-len(prior)<22 and re.search(r'[。！？]',src[:-1])):return
    if not head and tail and h<len(d.flat) and d.pts[h]<b-.3:end=True
    lo=max(a,x-.11) if head else a
    hi=min(b,y+.38) if end else b
    if hi-lo<1.1 or len(part)>max(12,(hi-lo)*12.8):return
    if head and lo-a<.44 or end and b-hi<.44:return
    core=src.strip(' 、。')
    if not core or not 7<=len(core)<=96:return
    if 'ai' in core and 'AI' in raw:core=core.replace('ai','AI')
    merit=len(part)+sum(len(z)>1 for z in hit[l:h])*.3+d.mean(l,h)*16-(2 if head else 0)-(2 if end else 0)
    return Relief(core,lo,hi,merit,len(part),not head and not end,head,end)

def suggest(tapes,a,b,raw,previous='',nex='',terms=(),extra=(),allow_short=False):
    if not 1.7<=b-a<=11. or a<0:return
    if not raw or word_risk(raw) or any(_UNSAFE.search(z) or _ALERT.search(z) for z in extra if z):return
    options=[]
    for v in tapes:
        if (v.model!='d' or v.offset>b-1.45 or v.offset+v.seconds<a+1.45):continue
        hit=None
        for i,j in ranges(v,a,b):
            if hit is None:hit=votes(v,tapes)
            pick=proposal(v,i,j,tapes,hit,a,b,raw,previous,nex,terms,extra)
            if pick:options.append(pick)
    if not options:return
    choice=max(options,key=lambda r:r.value)
    for item in options:
        if (item is not choice and item.value>=choice.value*.8 and abs(choice.start-item.start)<.68
              and not compatible(key(choice.src),key(item.src))):return
    return choice

RATE=16000
def whisper_trace(item,source):
    """Whisper start and end times are absolute. Ignore jitter outside
    the cue and never let punctuation or a duplicate engine cast a vote."""
    words=source.get((item.start,item.end),())
    if not words:return
    if any(not (item.start-.42<=a<=b<=item.end+.38 and 0.<=p<=1.) for a,b,v,p,_ in words):return
    if sum(q[3] for q in words)<.62*len(words):return
    x,y=item.start,item.end
    tokens=[z[2] for z in words]
    return tape('w',x,y-x,''.join(tokens),tokens,[max(0.,z[0]-x) for z in words],
            [math.log(max(.000001,z[3])) for z in words])

def original(item,offset,audio,wh_words):
    """Keep the wave identity as well as its clock. A copied utterance at
    another position must never inherit this turn's word times."""
    from hashlib import sha256
    from dataclasses import replace
    at,n,proof,sense,wh,prob,case=item.replay
    left=at-round(offset*RATE)
    if (case or left<0 or left+n>len(audio) or n<9200 or n>176000
        or not -.15<=item.start-at/RATE<=.79 or not -.23<=((at+n)/RATE-item.end)<=.42
        or sha256(memoryview(audio[left:left+n])).digest()!=proof):return
    def fix(t):
        if t.offset!=0. or round(t.seconds*RATE)!=n:return
        return replace(t,offset=at/RATE,pts=tuple(at/RATE+z for z in t.pts))
    result=[]
    trace=getattr(item,'traces',None)
    if trace and trace[0]==proof:result.extend([fix(t) for t in trace[1:]])
    d=getattr(getattr(item,'spoken',None),'trace',None)
    if d and d[0]==proof:result.append(fix(d[1]))
    if wh_words:result.append(whisper_trace(item,wh_words))
    return [t for t in result if t]

def slots(a,b,offset,total):
    """Use the six-second grid, clipped to known samples in this block.
    Every decoder sees identical PCM and its exact real duration."""
    start=round(offset*RATE)
    last=start+total
    for j in range(6*max(0,int((a-9)/6)),int(b+2.)+1,6):
        x=max(0,j-2)
        if min(b,x+11)-max(a,x)<min(1.68,(b-a)*.86):continue
        lo=max(0,x*RATE-start)
        if (start+lo)/RATE>a+.84 and (last-start-lo)/RATE<2.2:continue
        hi=min(last,x*RATE+11*RATE)
        if hi-start-lo<2*RATE:continue
        yield lo,hi-start

def survey_block(rec,lines,first,offset,audio,terms):
    """Stage 1 only. Reuse the foreground encoders. Free all PCM and all
    word grids after this block. The later replay can veto a proposal."""
    from ja_tape import decode
    from ja_listen import mb
    if first>=len(lines) or mb()<1440:return
    reader=getattr(rec,'turns',None)
    if not (getattr(reader,'precise',False) and getattr(reader,'decoder',None)
            and getattr(reader,'enabled',False) and rec.k2 and rec.sense):return
    from ja_passages import prepare,checkable
    warm={}
    for ix in range(first,len(lines)):
        obj=lines[ix]
        if (obj.reason!='청취 불명' or not 1.75<=obj.end-obj.start<=11.
                or not getattr(obj,'replay',None) or obj.replay[-1]
                or not obj.text or word_risk(obj.text) and not checkable(obj.text)
                or any(k in obj.text for k,v in terms)):continue
        if mb()<1220:return
        local=original(obj,offset,audio,getattr(rec,'wh_words',None))
        if local is None:continue
        for interval in slots(obj.start,obj.end,offset,len(audio)):
            if interval not in warm:
                lo,hi=interval
                window=audio[lo:hi]
                origin=(round(offset*RATE)+lo)/RATE
                readings=[]
                for kind,model in (('d',reader.decoder),('k',rec.k2),('s',rec.sense)):
                    z=decode(model,kind,window,origin)
                    if z:readings.append(z)
                    if mb()<1120:return
                warm[interval]=tuple(readings)
            local.extend(warm[interval])
        if not local:continue
        prepare(obj,local,terms)
        previous=key(lines[ix-1].text) if ix>0 and obj.start-lines[ix-1].end<.65 else ''
        following=key(lines[ix+1].text) if ix+1<len(lines) and lines[ix+1].start-obj.end<.65 else ''
        r=suggest(local,obj.start,obj.end,obj.text,previous,following,terms)
        if r:obj.clue=r

def collect(*args):
    try:survey_block(*args)
    except (TypeError,ArithmeticError,RuntimeError,ValueError,AttributeError,OSError,IndexError,MemoryError,ImportError):
        pass

def confirm(clue,item,following,terms):
    """Only replace unresolved speech. Preserve a more informative earlier
    partial, obey terminology, and allow a late disagreement to veto."""
    if item.reason!='청취 불명' or clue.start<item.start or clue.stop>item.end:return False
    part=key(clue.src)
    if not part or word_risk(part) or (not clue.whole and not (clue.mask_left or clue.mask_right)):return False
    if any(k in part or k in clue.src or k in item.text for k,v in terms):return False
    if following and len(following)>=6 and (part in key(following) or part[-6:] in key(following)[:12]):return False
    replay=getattr(item,'replay',None)
    if not replay or replay[-1]:return False
    extra=getattr(item,'additional','') or ''
    if extra:
        z=key(extra)
        if word_risk(z) or not safe_end(part,z) or not compatible(part,z):return False
        if len(z)>=7 and not near(z,part) and not near(part,z):return False
    prior=getattr(item,'dialogue_partial',None)
    if prior:
        old=key(prior[0])
        if not old or prior[1]!='일부 청취 불명' or old not in part or len(old)>=len(part):return False
    return True

def promote(lines,rows,terms):
    from ja_voice import Line
    from ja_accel import mark
    count=0
    for j,(obj,target) in enumerate(zip(lines,rows,strict=True)):
        pick=getattr(obj,'clue',None)
        if not pick:continue
        following=lines[j+1].text if j+1<len(lines) and lines[j+1].start-obj.end<.65 else ''
        if not confirm(pick,obj,following,terms):continue
        a=max(target[0],round(pick.start*1000))
        b=min(target[1],round(pick.stop*1000))
        if b-a<950 or abs(a/1000-pick.start)>.06 or abs(b/1000-pick.stop)>.06:continue
        lines[j]=Line(a/1000,b/1000,pick.text,pick.reason,obj.other,obj.score)
        target[:2]=[a,b]
        count+=1
    if count:mark('aligned',count)
    return count
