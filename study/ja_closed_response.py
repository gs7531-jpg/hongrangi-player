"""Short re-listens on the original samples. All spans need consensus
from at least three acoustic decoders, including two independent clocks.
Do not attach speaker names or count another crop as a new witness."""
from dataclasses import dataclass
import math,re,statistics
from ja_tape import key
from ja_stitch import Relief
from ja_dialog import audit,wrap
from ja_fragments_clock import REACTIONS
from ja_shared_span import evidence,prefer
from ja_voice import Line

_TO_KO={**REACTIONS,'そうだよね':'그렇지.','確かにそうだね':'그러게, 정말 그렇네.',
 'なるほどなるほど':'아, 그렇구나.','そうかもしれないね':'그럴지도 모르겠네.','そうかもしれませんね':'그럴지도 모르겠네요.',
 'それはすごい':'그거 대단하다.','そうだと思う':'그런 것 같아.','そうだと思います':'그런 것 같아요.',
 'えでもすごい':'와, 그래도 대단하다.','えでもすごいね':'와, 그래도 대단하네.',
 'そういうことね':'그런 얘기구나.','本当ですね':'정말 그러네요.','それはよかった':'그거 잘됐다.',
 'それは良かった':'그거 잘됐다.','それはそうだね':'그건 그렇네.','それはそうですね':'그건 그렇네요.',
 'うらやましいな':'부럽다.','羨ましいな':'부럽다.','びっくりしました':'깜짝 놀랐어요.'}
_SKIP=re.compile(r'[-―／「」『』【】<>※\n]|(?:じゃな|ではな|しない|かどうか|なかった|ない限り|わけじゃ|ことはない|なきゃ|まさか|言ってな|訂正|違って|じゃなく|と聞|って聞|言った|だめ|禁止|ないで|もしも|しかない|じゃん|なければ|けれど|とは限ら|としたら|だけど|だけなら|るなら|じゃない)')
_FILL=re.compile(r'(?:(?:ええ?|うん|あっ?|はい|いや|そう|まあ|あの|で|それで|ああ)){0,4}')
def lex(s):
    return key(s).replace('えー','え').replace('すごーい','すごい').replace('凄い','すごい')
def normalized(t,transform=None):
    # Keep the original timestamp of the corresponding character. No
    # proportional interpolation through a silence or arbitrary kanji.
    swap={'えー':'え','すごーい':'すごい','凄い':'すごい'}
    if transform:swap.update(transform)
    out=[];when=[];qs=[]
    i=0
    while i<len(t.flat):
        k=next((w for w in swap if t.flat.startswith(w,i)),None)
        if not k:k=t.flat[i]
        v=swap.get(k,k)
        for j,w in enumerate(v):
            z=i+int(len(k)*j/len(v))
            out.append(w);when.append(t.pts[z]);qs.append(t.score[z])
        i+=len(k)
    return ''.join(out),when,qs
def locate(t,phrase,swap=None):
    f,seconds,scores=normalized(t,swap)
    if not phrase or f.count(phrase)!=1:return
    a=f.index(phrase);b=a+len(phrase)
    bound=-.21 if t.model=='d' else -.48
    if t.model=='d' and swap and phrase in _POSITION and statistics.mean(scores)>-.12:bound=-.285
    if t.model!='s' and (min(scores[a:b])<-4.8 or statistics.mean(scores[a:b])<bound):return
    if any(v-u>1.6 for u,v in zip(seconds[a+1:b-1],seconds[a+2:b])):return
    return f[:a],f[b:],seconds[a:b]
def clocks(pairs,skip_head=False,min_width=.28):
    if len(pairs)<2 or any(not z for z in pairs):return
    readings=[q[-1] for q in pairs]
    if len({len(y) for y in readings})!=1:return
    times=[]
    for i,col in enumerate(zip(*readings,strict=True)):
        if not i and skip_head and len(col)==3 and col[0]<.05 and min(col[1:])>=.62:
            if len(readings[0])<3 or readings[0][1]<.54 or abs(readings[0][1]-max(col[1:]))>.56:return
            col=col[1:]
        if max(col)-min(col)>.64:return
        times.append(statistics.median(col))
    if len(times)<4 or any(v-u>1.64 for u,v in zip(times,times[1:])):return
    if times[-1]-times[0]<min_width or len(times)>15*(times[-1]-times[0]+.16):return
    return times[0],times[-1]

@dataclass(frozen=True)
class Portion:
    phrase:str
    korean:str
    times:tuple
    left:bool=False
    right:bool=False

def response(tx,xs):
    k,s,d=tx
    kw,sw,dw,w,q=map(lex,xs)
    if len(kw)>24 or not q or any(_SKIP.search(v) for v in xs):return
    if any(re.search('[?？]',v) for v in xs):return
    for phrase,tr in _TO_KO.items():
        if len(phrase)<5 or phrase not in dw or phrase not in q:continue
        ps=locate(s,phrase);pd=locate(d,phrase)
        if not pd:continue
        if ps and not any((ps[0],ps[1],pd[0],pd[1])):
            if (kw!=phrase and not re.fullmatch(r'(?:そう|ええ|そうね|そうだ|あそう|うん|はい|ほんと|ああ|そうそう|なるほど)',kw)):continue
            if len(kw)>2 and kw not in phrase:continue
            ok=True
            for word in (w,q):
                if not word:continue
                prefix,sep,suf=word.partition(phrase)
                if not sep or not _FILL.fullmatch(prefix) or not _FILL.fullmatch(suf):ok=False;break
            if not ok:continue
            ts=clocks((ps,pd))
            if not ts or ts[0]>.47 or ts[1]<.48:continue
            return Portion(phrase,tr,ts,False,bool(q.split(phrase)[1]))
        if (phrase.startswith('えでも') and kw==phrase and dw.endswith(phrase)
                and q.replace('ええでも','えでも').endswith(phrase)
                and sw.endswith(phrase[1:]) and w.endswith(phrase[1:])):
            if not re.fullmatch('(?:そうかも|そうなの|そうですね|そうかな|そうなんだ|そう|なるほど)',pd[0]):continue
            if lex(d.text).count(phrase)!=1 or not re.search(r'[。!！]\s*え',d.text):continue
            tail=phrase[1:]
            ts=clocks(tuple(locate(t,tail) for t in tx))
            if not ts or ts[0]<1.08 or ts[1]-ts[0]<.36 or d.seconds-ts[1]>.84:continue
            if not .18<ts[0]-pd[2][0]<.86:continue
            return Portion(phrase,tr,(pd[2][0],ts[1]),True,False)
def echo(tx,xs):
    # Repeated requests followed by an audible quotative. Preserve the
    # latter, even when an imperative alone sounds more natural.
    k,s,d=tx
    kw,sw,dw,w,q=map(lex,xs)
    if not w or not q or len(dw)>74:return
    for stem,ko in {'待って':'잠깐만','ちょっと':'잠깐','見て':'봐','やめて':'그만해',
            '違う':'아니야','聞いて':'들어 봐','大丈夫':'괜찮아'}.items():
        m=re.match(r'^(?:いや|あ|え|や|で)?((?:'+stem+r'){2,4}みたいな)',dw)
        if not m or '。' not in d.text:continue
        phrase=m[1]
        if any(v.count(phrase)!=1 for v in (sw,dw,w,q)):continue
        if any(v.count(stem)!=phrase.count(stem) for v in (sw,dw,w,q)):continue
        if any(not _FILL.fullmatch(v.partition(phrase)[0]) and v.partition(phrase)[0]!='や' for v in (sw,dw,w,q)):continue
        if any(re.match('(?:ことは|って|気持ち|[なけはを]|意|顔|態度|雰囲気|ことじゃな|ことを|人|もの|のに|んだ)',v.partition(phrase)[2]) for v in (sw,dw,w,q)):continue
        if not re.search(re.escape(phrase)+'[。!！]',re.sub('[ 、]','',d.text)):continue
        if 'みたいな' not in sw or not any(dw.endswith(c) for c in ('みたいな','のに','って','らしい','だね','だった','よね','です','なんだ','かも')):continue
        pair=[locate(t,phrase) for t in (s,d)]
        ts=clocks(pair,min_width=.82)
        if not ts or ts[0]>.52 or ts[1]>3.90 or d.seconds-ts[1]<1.38:continue
        if kw and phrase not in kw and (len(k.pts)<2 or k.pts[1]<ts[1]+.065):continue
        if any(re.search(r'ないで|やめないで|なけれ|わけでは|禁止|言ってな|じゃなく',v[:v.index(phrase)+len(phrase)]) for v in (sw,dw,w,q)):continue
        return Portion(phrase,'“'+', '.join([ko]*phrase.count(stem))+'” 이런 식으로',ts,False,True)

_SUFFIX={'スタッフ':'직원','店員':'점원','店員さん':'점원','家族':'가족','人':'사람','子供':'아이','子ども':'아이',
         '先生':'선생님','母':'엄마','父':'아빠','父親':'아버지','母親':'어머니','友達':'친구','猫':'고양이',
         '犬':'강아지','AI':'AI','お客さん':'손님','警備員':'경비원','みんな':'다들'}
_POSITION={'後ろ':'뒤','前':'앞','裏':'뒤','奥':'안쪽','中':'안','向こう':'건너편','隣':'옆','外':'밖'}
_RENDER={'うしろ':'後ろ','エーアイ':'AI','エイアイ':'AI','となり':'隣','むこう':'向こう','おく':'奥','子ども':'子供'}
def background(tx,xs):
    k,s,d=tx
    if any(re.search(r'もし|いない|居ない|いなく|はいけ|てな|たら|いると|では|じゃな|はず|いって|言った|っていう|[0-9?？]',v) for v in xs):return
    pat=re.compile(r'(なんでも|何でも|その|あの|この|それで|だから|そこに|そこは|でも|また|すぐ|ずっと|いつも)?('+
        '|'.join(_POSITION)+r')に?は?('+'|'.join(_SUFFIX)+r')が(?:い|居)て')
    words=[normalized(t,_RENDER)[0] for t in tx]
    ms=[pat.fullmatch(y) for y in words]
    if not all(ms) or len(set(m.group(1,2,3) for m in ms))!=1:return
    pre,pos,noun=ms[0].group(1,2,3)
    if noun=='みんな' or pre in ('あの','この','そこに','そこは'):return
    if any(not re.search('(?:には|に|は)'+re.escape(noun)+'が(?:い|居)て$',w) for w in words):return
    if pre in ('なんでも','何でも') and noun!='AI':return
    extra=xs[3:]
    if not extra[0] or not extra[1]:return
    def word(z):
        v=key(z)
        for t,r in _RENDER.items():v=v.replace(t,r)
        return v
    for t in extra:
        y=word(t)
        if not re.search(re.escape(pos)+r'(?:には|に|は)'+re.escape(noun)+'が(?:い|居)て',y):return
        if any(l!=noun and l in y and l not in noun for l in _SUFFIX):return
        if len(y)>len(words[0])+7:return
        suffix=y.split('がいて')[-1].split('が居て')[-1]
        if re.match('も|は|こそ|くれ|ほし|欲し|ほう|ほか|ばかり|は困|はだめ|いい|不安|怖|しか|おか|なけ',suffix):return
    head=pre or pos
    first=[locate(t,head,_RENDER) for t in tx]
    core=[locate(t,pos,_RENDER) for t in tx]
    tail=[locate(t,noun+'がいて',_RENDER) for t in tx]
    if not all(first+core+tail) or any(x[0] for x in first) or any(x[1] for x in tail):return
    for series in (first,core,tail):
        for times in zip(*(f[2] for f in series),strict=True):
            if series is first and times[0]<=.01 and max(times)<.78 and abs(times[1]-times[2])<=.38:continue
            if max(times)-min(times)>.64:return
    left,right=(statistics.median(f[2][0] for f in first),statistics.median(t[2][-1] for t in tail))
    if left>.82 or right-left<1.18 or k.seconds-right>2.00:return
    front={'その':'그','それで':'그래서 ','だから':'그러니까 ','でも':'근데 ','また':'또 ','すぐ':'바로 ',
           'いつも':'항상 ','ずっと':'계속 ','なんでも':'뭐든 ','何でも':'뭐든 '}.get(pre,'')
    atom=_SUFFIX[noun]
    particle='가' if atom=='AI' or (ord(atom[-1])-0xac00)%28==0 else '이'
    ko=front+_POSITION[pos]+('에는 ' if 'は' in words[0] else '에 ')+atom+particle+' 있어서'
    return Portion(k.text.strip(' 。、'),ko,(left,right),False,True)

def extract(line,turn,w,p,q,terms):
    if not q or not turn or not 0.<=p<=1.:return
    tx=evidence(line,turn,terms)
    if not tx:return
    k,s,d=tx
    texts=(k.text,s.text,d.text,w if p>=.62 else '',q)
    if any(re.search(r'[<>\r\n【】\[\]『』「」／♪#@\\]|https?://|[\u202a-\u202e]|[가-힣]',z) for z in texts):return
    if any(name in text for name,value in terms for text in texts):return
    selected=(response(tx,texts) if k.seconds<=4.6 else None)
    if not selected and p>=.8:selected=echo(tx,texts)
    if not selected and p>=.66:selected=background(tx,texts)
    if not selected:return
    text=selected.phrase
    if audit(text,selected.korean,terms):return
    if not any(lex(text) in lex(x) for x in texts[:3]):return
    origin=line.replay[0]/16000
    a,b=[z+origin for z in selected.times]
    if a<line.start-.4 or b>line.end+.10:return
    left,right=selected.left or a>line.start+.61,selected.right or b<line.end-.92
    lo=max(line.start,a-.14) if left else line.start
    hi=min(line.end,b+.5) if right else line.end
    if hi-lo<max(1.10,len(key(text))*.073) or len(selected.korean.replace(' ',''))>(hi-lo+.16)*12.5:return
    pick=Relief(text,lo,hi,len(text),len(text),not left and not right,left,right)
    out=Line(lo,hi,pick.text,pick.reason,line.other,line.score)
    if not pick.whole:out.aligned=pick
    kr=selected.korean
    if left:kr='[일부 청취 불명] …'+kr.lstrip('. …')
    if right:kr=kr.rstrip('. …')+('…' if left else '… [일부 청취 불명]')
    out.confirmed_phrase=(pick.text,pick.reason,lo,hi,wrap(kr))
    return out
def render(line,terms):
    value=getattr(line,'confirmed_phrase',None)
    if not value or (line.text,line.reason,line.start,line.end)!=value[:4]:return ''
    if any(k in line.text for k,_ in terms):return ''
    return value[4]
def query(*args):
    try:return extract(*args)
    except (ValueError,KeyError,IndexError,ArithmeticError,OSError,TypeError,RuntimeError,MemoryError,AttributeError):pass
def live(x,future,terms):
    if x.reason!='청취 불명' or not getattr(x,'replay',None):return
    from ja_recheck import finished
    extra,w,p,case=getattr(x,'supplement',(None,'',0.,''))
    turn=getattr(x,'turn',None)
    if case or not extra or any(o and not o.done() for o in (future,extra,turn)):return
    now=(finished(future) or {}).get((x.start,x.end))
    if now and now[0] and now[1]>=p:w,p=now
    return query(x,finished(turn) or getattr(x,'spoken',None),w,p,finished(extra) or '',terms)
def apply(lines,rows,terms):
    from ja_accel import mark
    count=0
    for i,(x,old) in enumerate(zip(lines,rows,strict=True)):
        if x.reason!='청취 불명' or not getattr(x,'replay',None) or not getattr(x,'spoken',None):continue
        if getattr(x,'dialogue_partial',None):continue
        if (len(old)!=4 or old[2]!=x.text or old[3] is not None or old[0]!=round(x.start*1000)
            or abs(old[1]-round(x.end*1000))>1):continue
        _,_,_,_,w,p,_=x.replay
        out=query(x,x.spoken,w,p,getattr(x,'additional',''),terms)
        if not out:continue
        alternative=getattr(x,'clue',None)
        if alternative:
            # A second crop is a veto, never a vote. Only an intact first
            # sentence with its own audible boundary is allowed through.
            if (not alternative.whole or not out.text.endswith('みたいな…') or
                out.text.startswith('…') or abs(out.start-alternative.start)>.04 or
                abs(alternative.stop-x.end)>.06 or alternative.stop-out.end<.82):continue
            parts=re.split('[。!！]',alternative.src,1)
            if len(parts)!=2 or not parts[1].strip() or lex(parts[0])!=lex(out.text):continue
        a,b=round(out.start*1000),round(out.end*1000)
        if not old[0]<=a<b<=old[1] or b-a<1100:continue
        if i and rows[i-1][1]>a or i+1<len(rows) and rows[i+1][0]<b:continue
        if any(key(out.text) in key(z.text) for z in lines[max(i-1,0):i+2] if z is not x):continue
        lines[i]=out
        old[:2]=[a,b]
        count+=1
    if count:mark('closed_parts',count)
    return count
