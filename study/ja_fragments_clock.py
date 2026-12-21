"""Recover short, closed turns, including a speaker in a gap.
Only an actual sequence of timestamped tokens can supply a phrase.
Never infer a speaker. An item never crosses a neighbour's retained cue.
"""
from dataclasses import dataclass
import re,statistics
from ja_passages import norm,blocked,guard
from ja_stitch import word_risk
from ja_tape import key

REACTIONS={
 'おめでとう':'축하해!','おめでとうございます':'축하드려요!','よかったね':'잘됐다.','よかったですね':'잘됐네요.',
 '良かったね':'잘됐다.','良かったですね':'잘됐네요.','よかったです':'다행이에요.','びっくりした':'깜짝 놀랐어.',
 'びっくりしたね':'깜짝 놀랐지.','びっくりするよね':'놀랄 만하지.','驚いたよ':'정말 놀랐어.',
 'すごいですね':'대단하네요.','えでもすごい':'와, 그래도 대단하다.','そうだろうね':'아마 그렇겠지.',
 'そうだよね':'그러게.','なるほどね':'그렇구나.','あなるほど':'아, 그렇구나.','そうなんだ':'그렇구나.',
 'そうなんですね':'그렇군요.','ほんとだね':'정말 그러네.','ありがとう':'고마워.','ありがとうございます':'고맙습니다.',
 'ありがとうございました':'고맙습니다.','どういたしまして':'천만에요.','気をつけてね':'조심해.',
 'お疲れ様でした':'수고하셨습니다.','おつかれさまです':'수고 많으세요.','失礼しました':'실례했습니다.',
 'どうしよう':'어떡하지?','そうかもね':'그럴지도 모르지.','ほんとだ':'정말이네.','ただいま':'다녀왔어.',
 'お帰りなさい':'어서 와요.','おかえりなさい':'어서 와요.','待ってください':'기다려 주세요.',
 'もう帰った':'벌써 돌아갔어.','もう終わった':'벌써 끝났어.','終わりました':'끝났어요.',
 '片付けた':'정리했어.','片づけた':'정리했어.','処分した':'처분했어.','廃棄した':'폐기했어.',
 '捨てちゃった':'버려 버렸어.','捨ててきた':'버리고 왔어.','買い替えた':'새로 샀어.',
 '壊れちゃった':'고장 나 버렸어.','間に合った':'시간에 맞췄어.','着きました':'도착했어요.',
 '分かったよ':'알았어.','分かりました':'알겠습니다.','気を付けてね':'조심해.','行ってきます':'다녀오겠습니다.',
 '行ってらっしゃい':'다녀오세요.','久しぶりだね':'오랜만이네.','ただいま帰りました':'다녀왔습니다.'}
ACTION={'買った':'샀어','選んだ':'골랐어','見た':'봤어','食べた':'먹었어','頼んだ':'주문했어','借りた':'빌렸어',
        '読んだ':'읽었어','聞いた':'들었어','撮った':'찍었어','使った':'썼어','探した':'찾아봤어','作った':'만들었어'}
QUERY={'どれを':'어느 걸','どんなの':'어떤 걸','どんなのを':'어떤 걸','何を':'뭘','どっちを':'어느 쪽을','どっち':'어느 쪽을'}
def convert(t,question=False):
    if t in REACTIONS and not question:return REACTIONS[t]
    if question:
        for q,k in QUERY.items():
            if t.startswith(q) and t[len(q):] in ACTION:return k+' '+ACTION[t[len(q):]]+'?'
    return ''
def simple(src,terms=()):
    if any(k in src for k,_ in terms) or re.search(r'[「」【】『』<>\n／\\]',src):return ''
    raw=src.strip('… ')
    if re.search('[?!。？！]',raw[:-1]):return ''
    return convert(key(raw),raw.endswith(('?','？')))

@dataclass(frozen=True)
class Short:
    src:str
    lo:float
    hi:float
    repeat:int
    question:bool
    trust:float

def turns(t):
    lo=0
    for i in range(1,len(t.flat)+1):
        join=t.text[t.pos[i-1]+1:t.pos[i] if i<len(t.pos) else None]
        if i!=len(t.flat) and not re.search(r'[。?？!！]',join):continue
        raw=t.excerpt(lo,i)
        if raw:
            q=raw.endswith(('?','？'))
            part=t.flat[lo:i]
            if convert(part,q):yield lo,i,part,q
            else:
                short=re.sub('^(?:えー?|えっ?|あっ?|あの|そう|いや)','',part,count=1)
                if short!=part and convert(short,q):yield i-len(short),i,short,q
        lo=i

def matches(t,phrase,times):
    if len(phrase)<4:return
    i=t.flat.find(phrase)
    if i<0 or t.flat.find(phrase,i+1)>=0:return
    j=i+len(phrase)
    if any(t.pts[z]-t.pts[z-1]>.78 for z in range(i+2,j)):return
    # Ignore a recognizer's arbitrary timestamp at the beginning of
    # its input. The interior and final tokens still have to agree.
    actual=t.pts[i:j]
    clipped=i==0 and actual[0]<=t.offset+.075 and actual[1]-actual[0]>.29
    delta=[abs(x-y) for x,y in zip(times,actual,strict=True)]
    if clipped:delta=delta[1:]
    if (max(delta)>.61 or statistics.median(delta)>.34 or
           abs(actual[-1]-times[-1])>.41 or not guard(phrase,t.flat[max(0,i-8):j+10])):return
    return i,j,actual,clipped

_CONFLICT=re.compile(r'^(?:じゃな|はず|わけ|けど違|んじゃ|って(?:言|い|思|聞|わけ|こと|いう)|と(?:言|い|思|聞|は)|ように|らしい|そうだと|かもし|ない|なかった|くない|いや違|なんて|なら|いけな|はいけ|ですか|だろう|んですか|んだろう|とは限ら|ものの|ではな|でしょ|かどうか)')
_HEAD=re.compile(r'(?:なら|だったら|としたら|でなければ|べき|しなきゃ|なけりゃ|ては|れば|と思ったら|まさか|なんて|って言|しないと|やっぱり違う|じゃなくて|を|が|でなきゃ)$')
_OPPOSITE=re.compile(r'(?:買わな|買ってな|捨ててな|選ばな|見てな|見なかっ|借りてな|読まな|食べてな|買っていな|帰ってな|終わってな|捨てなかっ|捨てていな|していな|しなかった|じゃなかった|してなかっ|とは言ってな|ではなかっ)')
def conflict(t,part,times):
    if not t:return False
    lo,hi=t.part(times[1]-.24,times[-1]+.30)
    v=t.flat[lo:hi]
    if not v:return False
    if _OPPOSITE.search(v):return True
    if part in v:
        pos=t.flat.find(part,lo,hi)
        head=t.flat[max(0,pos-10):pos]
        end=pos+len(part)
        tail=t.flat[end:end+12] if (end<len(t.pts) and t.pts[end]-t.pts[end-1]<.62) else ''
        if not guard(part,head+part+tail):return True
        if _CONFLICT.search(tail) or _HEAD.search(head):return True
    if len(v)>=4 and not guard(part,v):return True
    return False

def investigate(x,readers,terms=()):
    a,b=x.start,x.end
    if x.reason!='청취 불명' or not x.text or blocked(x.text) or any(k in x.text for k,v in terms):return ()
    if getattr(x,'replay',None) and x.replay[-1]:return ()
    long=b-a>=6.9
    found={}
    for d in readers:
        if not d or d.model!='d':continue
        for i,j,part,question in turns(d):
            times=d.pts[i:j]
            if (not 4<=len(part)<=15 or digits_in(part) or blocked(part) or d.mean(i,j)<-.175
                or terms and any(k in part for k,_ in terms) or not guard(part,x.text)):continue
            if times[-1]<a+.16 or times[-1]>b+.26 or times[1]<a-.65 or times[1]>b-.24:continue
            if times[-1]-times[1]<.10 or any(times[k]-times[k-1]>.7 for k in range(2,len(times))):continue
            if any(conflict(t,part,times) for t in readers):continue
            gs={'k':[],'s':[],'d':[]}
            for t in readers:
                if not t or t.model not in gs:continue
                c=matches(t,part,times)
                if not c:continue
                f,h,pts,lag=c
                if t.model=='d':
                    if t.mean(f,h)<-.19 or not any(z==f and w==h and q==question for z,w,_,q in turns(t)):continue
                elif t.model=='k' and t.mean(f,h)<-.54:continue
                item=(t.offset,t.seconds,pts,lag,t.mean(f,h))
                if not any(v[:2]==item[:2] for v in gs[t.model]):gs[t.model].append(item)
            if not all(gs.values()) or len(gs['d'])<2 or max(len(gs['s']),len(gs['k']))<2:continue
            if max(z[4] for z in gs['k'])<-.34 or max(z[4] for z in gs['d'])<-.11:continue
            if max(z[0] for z in gs['d'])-min(z[0] for z in gs['d'])<.13:continue
            knots=[]
            for h in range(len(part)):
                anchors=[]
                for kind in gs:
                    temp=[z[2][h] for z in gs[kind] if h or not z[3]]
                    if temp:anchors.append(statistics.median(temp))
                if not anchors or not h and len(anchors)<2:
                    if h:break
                    knots.append(None);continue
                knots.append(statistics.median(anchors))
            if len(knots)!=len(part):continue
            lo=knots[0] if knots[0] is not None else knots[1]-.145
            hi=knots[-1]
            if hi-lo<max(.27,len(part)/16.2) or hi-lo>4.35:continue
            if lo<a-.63 or lo>=b-.3 or hi<=a+.24 or hi>b+.16:continue
            if not long and (max(0.,min(hi,b)-max(lo,a))<.42*(hi-lo) or b-hi>1.08 or lo-a>.76):continue
            if long and not (question or part in norm(x.text)):continue
            size=min(4,min(len(gs['s']),len(gs['k']),len(gs['d'])))
            z=Short(part+('?' if question else ''),lo,hi,size,question,d.mean(i,j))
            key0=(part,question)
            if key0 not in found or z.trust>found[key0].trust:found[key0]=z
    return tuple(found.values())
def digits_in(s):
    return bool(re.search('[0-9一二三四五六七八九十百万億]',s))

def slots(x):
    a,b=x.start,x.end
    if x.reason!='청취 불명' or not x.text or blocked(x.text) or ' ／ ' in x.text:return
    if .62<=b-a<=3.6 and len(x.text)<=15 and not word_risk(x.text):
        yield a-.85,b+.47
        yield a-.24,b+1.
        yield a-1.7,b+1.1
    if 6.90<=b-a<=10.65 and len(x.text)<=7:
        yield a-.96,min(a+5.6,b+.18)
        yield max(a-.16,b-5.6),b+.8
        yield a+1.38,b-.54
    from ja_explicit_total import repeat
    if 4.35<=b-a<=11. and repeat(getattr(getattr(x,'spoken',None),'text','')):
        yield a-1.94,min(a+4.6,b+.12)

def scan(rec,lines,first,offset,audio,terms):
    from ja_listen import mb
    from ja_tape import decode
    from ja_explicit_total import locate,repeat
    from ja_stitch import original
    if first>=len(lines) or mb()<1720:return
    reader=getattr(rec,'turns',None)
    if not (getattr(reader,'precise',False) and getattr(reader,'decoder',None)
            and getattr(reader,'enabled',False) and rec.k2 and rec.sense):return
    origin=round(offset*16000)
    for x in lines[first:]:
        selected=list(slots(x))
        if not selected or any(k in x.text for k,_ in terms):continue
        if getattr(x,'replay',None):
            if x.replay[-1]:continue
            direct=original(x,offset,audio,None)
            if not direct:continue
        else:direct=[]
        low,high=round(x.start*16000)-origin,round(x.end*16000)-origin
        if low<0 or high>len(audio) or high<=low:continue
        cuts=[]
        for l,r in selected:
            lo=max(0,round(l*16000)-origin)
            hi=min(len(audio),round(r*16000)-origin)
            if not 12000<=hi-lo<=176000:continue
            for tag,model in (('d',reader.decoder),('k',rec.k2),('s',rec.sense)):
                if mb()<1350:return
                reading=decode(model,tag,audio[lo:hi],(origin+lo)/16000.)
                if reading:cuts.append(reading)
        options=locate(x,cuts+direct,terms) if repeat(getattr(getattr(x,'spoken',None),'text','')) else investigate(x,cuts,terms)
        if not options:continue
        x.inserts=(x.start,x.end,x.text,getattr(x,'replay',())[:3],options)

def collect(*args):
    try:scan(*args)
    except (RuntimeError,OSError,ImportError,KeyError,MemoryError,ArithmeticError,ValueError,TypeError,IndexError,AttributeError):
        pass
def consent(x,obj,terms):
    from ja_explicit_total import corroborate,repeat
    if (not x or x.reason!='청취 불명' or len(x.inserts)!=5 or
            (x.start,x.end,x.text,getattr(x,'replay',())[:3])!=x.inserts[:4]):return False
    if any(k in obj.src or k in x.text for k,_ in terms):return False
    q=getattr(x,'additional','') or ''
    r=getattr(x,'replay',None)
    wh,prob=r[4:6] if r else ('',0.)
    if repeat(obj.src):
        return bool(r and not r[-1] and corroborate(obj,x,q,wh,prob))
    phrase=key(obj.src)
    if not simple(obj.src,terms) or word_risk(phrase):return False
    if (x.end-x.start>=6.90 and (not obj.question or
            not any(phrase in key(o) for o in [q,wh if prob>=.74 else '']))):return False
    if obj.repeat<2 and not any(phrase in key(t) for t in (x.text,q,wh if prob>=.8 else '')):return False
    if x.end-x.start<3.61 and len(key(x.text))>=4 and phrase not in key(x.text) and key(x.text) not in phrase:return False
    for v in (q,wh if prob>=.74 else '',x.text):
        if not v:continue
        t=key(v)
        if not guard(phrase,v):return False
        if phrase in t:
            l,_,h=t.partition(phrase)
            if _HEAD.search(l) or _CONFLICT.search(h):return False
        elif _OPPOSITE.search(t) and (x.end-x.start<3.61 or any(a in t for a in QUERY if phrase.startswith(a))):return False
        if phrase not in t and t not in phrase and len(t)>=4 and x.end-x.start<3.61:
            if not (t in ('そうそう','うんうん') and obj.repeat>=2):return False
    return True

def interval(x,obj,y,row,prev,nex,terms):
    if not consent(x,obj,terms) or obj not in x.inserts[-1]:return
    if row[3] is not None or row[0]!=round(y.start*1000) or abs(row[1]-round(y.end*1000))>1:return
    if (prev and prev[1]>row[0] or nex and nex[0]<row[1]):return
    for z in (prev,nex):
        if z and key(obj.src) in key(z[2]):return
    long=x.end-x.start>=6.9
    new=y is not x
    if new:
        if (y.reason!='일부 청취 불명' or key(obj.src) in key(y.text)
                or key(y.text) in key(obj.src) or not long):return
        if obj.hi<=y.start-.15:
            side=-1
            low=round(x.start*1000)
            high=row[0]
        elif obj.lo>=y.end+.16:
            side=1
            low=row[1]
            high=round(x.end*1000)
        else:return
    else:
        if row[2]!=x.text or getattr(x,'dialogue_partial',None):return
        side=0
        low=round((x.start-(.62 if not long else .0))*1000)
        high=row[1]
    low=max(0,low,prev[1] if prev else 0)
    high=min(high,nex[0] if nex else high)
    a=max(low,round((obj.lo-.11)*1000))
    b=min(high,round((obj.hi+.39)*1000))
    if not long and abs(row[0]-a)<320:a=max(low,row[0])
    if not long and abs(row[1]-b)<380:b=high
    if (a-obj.lo*1000>210 or obj.hi*1000-b>110 or b-a<min(1050,620+45*(len(key(obj.src))-4))
        or len(key(obj.src))*1000>(b-a)*13.8):return
    if long and b-a<1090:return
    if ((prev and a-prev[1]<520 and _HEAD.search(key(prev[2]))) or
        (nex and nex[0]-b<520 and _CONFLICT.search(key(nex[2])))):return
    if side>0 and a-row[1]<520 and _HEAD.search(key(row[2])):return
    if side<0 and row[0]-b<520 and _CONFLICT.search(key(row[2])):return
    left=long and a>round(x.start*1000)+480
    right=long and b<round(x.end*1000)-480
    text=('…' if left else '')+obj.src+('…' if right else '')
    return side,a,b,text,('일부 청취 불명' if left or right else '')

def apply(lines,rows,held,terms):
    """Change only held cues. When another method already found a part,
    keep it intact and insert a second, disjoint, independently timed cue."""
    from ja_voice import Line
    from ja_accel import mark
    if len(lines)!=len(rows) or len(rows)!=len(held):return 0
    total=0
    for i in range(len(held)-1,-1,-1):
        x=held[i]
        if not x or not getattr(x,'inserts',None):continue
        try:
            prev=rows[i-1] if i else None
            nex=rows[i+1] if i+1<len(rows) else None
            values=[interval(x,t,lines[i],rows[i],prev,nex,terms) for t in x.inserts[-1]]
            options=[v for v in values if v]
            if len(options)!=1:continue
            side,a,b,text,reason=options[0]
            line=Line(a/1000,b/1000,text,reason,x.other,x.score)
            row=[a,b,text,None]
            if not side:lines[i],rows[i]=line,row
            else:
                at=i if side<0 else i+1
                lines.insert(at,line);rows.insert(at,row)
            total+=1
        except (OSError,ValueError,RuntimeError,ImportError,IndexError,AttributeError,TypeError,ArithmeticError):
            continue
    if total:mark('short_speech',total)
    return total
