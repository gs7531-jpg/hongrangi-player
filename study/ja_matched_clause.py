"""Only *contiguous* clauses with a bounded reading and a second check of
the original waveform. A text model may neither propose nor approve words
here. The same decoder, running twice, never adds a vote.
"""
from dataclasses import dataclass
import math,statistics,re,hashlib
from ja_tape import key
from ja_closed_response import locate
from ja_stitch import Relief
from ja_voice import Line
from ja_dialog import audit,wrap
from ja_year_gap import checked,interval,YRS
from ja_accel import mark

@dataclass(frozen=True)
class Proposal:
    focus:str
    anchor:tuple
    phrase:str
    ko:str
    left:bool
    right:bool
    age:str=''

_GUARD=re.compile(r'[\x00-\x1f<>{}『』「」／#@\[\]【】\\?？♪]|https?:|[가-힣]|\ufffd|[\u202a-\u202e\u2066-\u2069]|危険|申し込|無料|有料|金額|住所|支払|診断|薬|治療|手術|病院|本名|パスワード|禁止|間違え|訂正|まちが|嘘|勘違い|なくて|ないで|しなきゃ|るはず|ないわけ|なかった|ないけど|ないん|言った|聞いた|思い直してきたわけ|らしい|わけでは|わけじゃ|とは限ら|たらしい|ふりを|じゃなく')
def inputs(x,terms,preview=False):
    if x.reason!='청취 불명' or getattr(x,'dialogue_partial',None) or getattr(x,'clue',None):return
    if not -.41<=x.score<=.001 or not 2.10<=x.end-x.start<11:return
    if not getattr(x,'replay',None) or not getattr(x,'traces',None) or not preview and not getattr(x,'additional',''):return
    at,n,proof,s,w,p,case=x.replay
    if getattr(x,'isolated_result',None):
        if any(k in w for k,v in terms):return
        from ja_rehear import vote
        w,p=vote(x,at,n,proof,s,w,p)
    minimum=.60 if not preview and getattr(x,'word_proof',None) else .67
    if (not minimum<=p<=1. or not w or case or not isinstance(proof,bytes) or len(proof)!=32
        or proof!=x.traces[0] or not isinstance(at,int) or not isinstance(n,int)
        or at<0 or not 33000<=n<=176000 or not -.03<=x.start-at/16000<=.65
        or not -.065<=(at+n)/16000-x.end<=.56):return
    k,ss=x.traces[1:]
    turn=getattr(x,'spoken',None)
    d=None
    if turn:
        if (not -.24<=turn.score<=.001 or not getattr(turn,'trace',None) or proof!=turn.trace[0]):return
        d=turn.trace[1]
    readings=(x.text,s,turn.text if turn else '',w,x.additional)
    for j,a in enumerate(readings):
        checked_text=a
        if j==2 and d is not None and 'としては' in a and a.strip().endswith('。'):
            checked_text=re.sub(r'[?？](?=\s*(?:だから|でも|ですから|なので|それで)、?[^?？]{1,8}としては。\s*$)','。',a)
        if (j in (3,4) and d is not None and 'としては' in a
                and re.search(r'じゃない[?？]だから、?[^?？]{1,8}としては。\s*$',d.text)):
            # A boundary じゃない？ + で、だから is distinct from a
            # single unbroken negative request. Only the new topic may
            # pass; the preceding words stay entirely masked.
            checked_text=re.sub(r'じゃないで(?=だから[^?？]{1,8}としては(?:それ)?。?$)','じゃない。で',a)
        if len(a)>155 or _GUARD.search(checked_text) or any(nm in a for nm,_ in terms):return
    for t,source,tag in zip((k,ss,d),readings[:3],'ksd',strict=True):
        if t is None:
            if tag!='d' or source:return
            continue
        if (t.model!=tag or t.offset!=0 or round(t.seconds*16000)!=n or t.flat!=key(source) or not t.flat
                or t.flat!=key(t.text) or len(t.flat)>145 or not len(t.flat)==len(t.pts)==len(t.score)
                or any(not 0<=pt<=t.seconds+.11 or j and pt<t.pts[j-1] for j,pt in enumerate(t.pts))
                or any(not -1000<=sc<=.001 for sc in t.score)):return
    return (k,ss,d),tuple(key(t) for t in readings)
def markers(spans,pinned=False):
    if len(spans)<2 or not all(spans):return
    points=[r[2] for r in spans]
    result=[]
    for j,v in enumerate(zip(*points,strict=True)):
        if j==0 and pinned and len(v)==3 and v[0]<=.055 and min(v[1:])>=.72:
            if (points[0][1]<.65 or max(abs(z-points[0][1]) for z in v[1:])>.42):return
            v=v[1:]
        if max(v)-min(v)>.57:return
        result.append(statistics.median(v))
    if not result or not .74<=result[-1]-result[0]<8.6:return
    if any(not 0<=b-a<=.8 for a,b in zip(result,result[1:])):return
    return tuple(result)

# Transparent subordinate clauses with a fully supported clock on each
# side. In particular, do not infer which subject an omitted object means.
_PLACES={'塾':'학원','学校':'학교','大学':'대학','中学校':'중학교','高校':'고등학교','小学校':'초등학교',
    '幼稚園':'유치원','保育園':'어린이집','予備校':'입시 학원','専門学校':'전문학교','会社':'회사','職場':'직장'}
_EVENT={'面談':'상담','個人面談':'개별 상담','三者面談':'학생·학부모·선생님 면담','説明会':'설명회','授業':'수업',
    '試験':'시험','テスト':'시험','入試':'입학시험','会議':'회의','研修':'연수','面接':'면접','懇談会':'간담회','行事':'행사',
    '入学式':'입학식','卒業式':'졸업식','運動会':'운동회','保護者会':'학부모 모임','文化祭':'학교 축제'}
_AT=re.compile('('+'|'.join(sorted(_PLACES,key=len,reverse=True))+')の('+'|'.join(_EVENT)+')(とかが?|が)あった時に')
def occasion(tx,v):
    k,s,d=tx
    ks,ss,ds,w,q=(u.replace('ときに','時に') for u in v)
    m=_AT.search(ks)
    if not m:return
    phrase=m[0]
    loc,ev,em=m.groups()
    if loc in ('会社','職場') and ev in ('授業','面談','個人面談','入試','運動会','文化祭','卒業式','保護者会','入学式'):return
    if ev=='三者面談' and loc in ('会社','職場','大学','保育園','幼稚園'):return
    tails=[]
    for j,z in enumerate((ks,ss,ds,w,q)):
        if not z:continue
        if j==3 and phrase not in z:
            # A single alternate reading may drop the optional に after
            # 時. Both clocks, the full original wording, and the extra
            # reading must still attest it. Never rewrite the source.
            rest=ks.partition(phrase)[2]
            stem=phrase[:-2]
            if len(rest)<5 or not rest.startswith(('そういう','そうやって','それから','その時','その場','どういう','なんか','あのね','こういう')):return
            hits=list(re.finditer(re.escape(stem)+r'(?:とき|時)(?='+re.escape(rest[:5])+r')',z))
            if len(hits)!=1:return
            match=hits[0]
            z=z[:match.start()]+phrase+z[match.end():]
        if z.count(phrase)!=1 or z.count('あった')!=1:return
        head,_,tail=z.partition(phrase)
        if not re.fullmatch(r'(?:(?:それ|だから|から|で|なんか|まあ|あの|ああ|その|そう|それで|ええ|うん|えっと|あ|あと|あとね)){0,7}',head):return
        if re.match(r'でも|しか|だけ|限[りっ]|言|かぎ|な|は限|すぎ|はな|だ[けろ]|って|もな|見せ|だけじゃ',tail):return
        if not tail or re.search('なかっ|なさ|ずに|なんて|だったら|行けない|というより|間違|はず|ない',tail[:9]):return
        tails.append(tail)
    if len(tails)<4 or len({u[:3] for u in tails})!=1 or min(map(len,tails))<4:return
    anchors=markers([locate(t,phrase,{'ときに':'時に'}) for t in tx if t])
    if not anchors or k.seconds-anchors[-1]<.84:return
    noun=_EVENT[ev]
    particle='이' if (ord(noun[-1])-0xac00)%28 else '가'
    desc=noun+(' 같은 게' if em.startswith('とか') else particle)
    return Proposal(phrase,anchors,phrase,_PLACES[loc]+'에서 '+desc+' 있었을 때',True,True)
_ADJ={'古い':'오래된','新しい':'새','安い':'싼','高い':'비싼','小さい':'작은','大きい':'큰','軽い':'가벼운',
    '重い':'무거운','黒い':'검은','白い':'흰','短い':'짧은','長い':'긴'}
_USE=re.compile('^('+'|'.join(_ADJ)+')(やつ|の)(を?)(使ってて|使っていて)')
def appliance(tx,v,preview=False):
    k,s,d=tx
    ks,ss,ds,w,q=v
    if not d:return
    m=_USE.match(ss)
    if not m or m[1]=='高い':return # price vs height
    focus=m[0]
    witnesses=(ss,ds,w) if preview and not q else (ss,ds,w,q)
    if not all(z.startswith(focus) and z.count(focus)==1 for z in witnesses):return
    if any(re.search('^[もはなけかだいほ]|はいけ|たら|くれ|ほしい|欲し|られ|とかいう|って言',z[len(focus):len(focus)+6]) for z in witnesses):return
    # Reject other uses of やつ and omit the part *after* this clause.
    device=r'テレビ|モニター|電池|エアコン|パソコン|冷蔵庫|携帯|スマホ|カメラ|マイク|イヤホン|洗濯機|自転車|ゲーム機|スマートフォン|タブレット|ノートPC|プリンター'
    devices=[re.search(device,z[0 if j==0 else len(focus):]) for j,z in enumerate((ks,*witnesses))]
    if not all(devices) or len({e[0] for e in devices})!=1:return
    a=markers([locate(t,focus) for t in (s,d)])
    if not a or a[0]>.32 or k.seconds-a[-1]<1.38:return
    if not ks.startswith(focus):
        if (len(k.pts)<3 or k.pts[1]<a[-1]-.02 or k.pts[1]>a[-1]+.84 or
            any(x in ks[:6] for x in _ADJ) or not re.match('(?:こ[のん]|そ[のん]|あの|もう|今|それ|これ)',ks)):return
    return Proposal(focus,a,focus,_ADJ[m[1]]+' 걸 쓰고 있어서',False,True)
_PERS={'私':'난','僕':'난','俺':'난','私たち':'우린','僕たち':'우린','私達':'우린','俺たち':'우린'}
_ADV={'結構':'꽤','意外と':'생각보다','案外':'의외로','かなり':'상당히','意外に':'의외로','結局':'결국'}
_MODAL={'楽しんでる':'즐기고 있는','楽しんでいる':'즐기고 있는','頑張ってる':'열심히 하고 있는','頑張っている':'열심히 하고 있는',
    '疲れてる':'피곤한','疲れている':'피곤한','無理してる':'무리하고 있는','無理している':'무리하고 있는',
    '気にしてる':'신경 쓰고 있는','気にしている':'신경 쓰고 있는','緊張してる':'긴장하고 있는','緊張している':'긴장하고 있는',
    '変わってきた':'달라진','慣れてきた':'익숙해진','間違ってる':'틀린','間違っている':'틀린'}
_NOW={'って今思い直してきた':'지금 다시 생각해 보니 ','って今思い始めた':'지금 들어서 드는 생각인데, ',
 'って思い始めた':'이제 드는 생각인데, ','って今思った':'방금 든 생각인데, ','って今気づいた':'지금 보니 '}
def opt(m):return '('+'|'.join(sorted(m,key=len,reverse=True))+')'
_REASSESS=re.compile(opt(_ADV)+opt(_PERS)+'は'+opt(_MODAL)+'かもしれない'+opt(_NOW))
def rethink(tx,v):
    k,s,d=tx
    if not d:return
    ks,ss,ds,w,q=v
    m=_REASSESS.search(ks)
    if not m:return
    adv,who,what,now=m.groups()
    core=m[0];lead=adv+who+'は';tail='かもしれない'+now
    if not core in w:return
    forms={what}
    if what in ('楽しんでる','楽しんでいる'):forms.update(('楽しいの','楽しんの','楽しんで','楽しんでいる','楽しんでる'))
    elif 'ている' in what or 'てる' in what:
        forms.update((what.replace('ている','てる'),what.replace('てる','ている')))
    matches=[]
    for t in v:
        if not t or t.count(lead)!=1 or t.count(tail)!=1 or t.count(who+'は')!=1:return
        head,_,r=t.partition(lead)
        middle,_,after=r.partition(tail)
        if middle not in forms or re.search('あんまり|あまり|もし|なんて|だって言|みたいな|そんな|なんか違う|じゃない|彼が|彼女が|本当は違',head):return
        if after and re.match('(?:ら|なら|なかった|こと|のは|わけ|っていう|という|じゃ|ふり|ければ|のか|のに|ならば|から|つもり|人|そうだ|よう|とは|とはいえ|みたい|でしょ)',after):return
        if t in (ss,ds,q,w) and len(after)<3:return
        matches.append(lead+middle+tail)
    # At least one punctuation boundary, plus clocks before *and* after
    # the disputed contraction. Do not fuse the most likely individual words.
    if not re.search(re.escape(now[3:] if now.startswith('って今') else now[2:])+r'[。！]',re.sub('[、, ]','',d.text)):return
    cells=[locate(t,r) for t,r in zip(tx,matches[:3],strict=True)]
    if not all(cells):return
    for j,wt in enumerate((len(lead)+2,-len(tail))):
        guides=[(e[0],e[1],e[2][:wt] if j==0 else e[2][wt:]) for e in cells]
        # Validate all timestamps that can be compared without interpolating
        # a different form of the predicate.
        for col in zip(*(g[2] for g in guides),strict=True):
            if max(col)-min(col)>.54:return
    a=tuple(cells[0][2])
    if any(not 0.<=b-a0<=.56 for a0,b in zip(a,a[1:])):return
    if a[0]<.53 or a[-1]-a[0]<1.64 or k.seconds-a[-1]<.89:return
    return Proposal(core,a,core,_NOW[now]+_PERS[who]+' '+_ADV[adv]+' '+_MODAL[what]+'지도 모르겠어',True,True)

_CHILDS={'自分の子':'자기 아이','自分の子供':'자기 아이','子供':'아이','実の子':'친자식'}
_CONDITION=re.compile('('+YRS+')(とか|くらい|ぐらい|ほど)?違う(方|人)(とか)?(じゃないと|でないと)(?:まあ)?'+opt(_CHILDS)+'(っていうのは|を持つのは|ってのは|というのは)(多分)?(厳しい|難しい)$')
def family(tx,v):
    k,s,d=tx
    if not d:return
    ks,ss,ds,w,q=v
    m=_CONDITION.search(ks)
    if not m or not ds.endswith(m[0]):return
    age,approx,noun,_,neg,n,topic,hedge,adjective=m.groups()
    if not (hedge and approx):return
    focus=ks[m.start():m.end(5)]
    if not ss.count(focus)==1 or age+approx+'違う'+noun not in w:return
    # Require the full age reading in K, S, D and W. A fifth recognizer
    # may hear 双回り (same sound) but never gains a confirming vote for it.
    for j,z in enumerate(v):
        if j==4 and age=='二回り':z=z.replace('双回り','二回り')
        if z.count(age)!=1 or z.count('回り')+z.count('まわり')!=1:return
        if j in (1,2,3,4) and not re.search(r'(?:年下|年上|下|上)の(?:方|人)と結婚しない限り(?:そうそう)?'+re.escape(age),z):return
        if j==4 and not z.replace('まあ','').endswith(m[0].replace('まあ','')):return
        if j==3 and not re.search(re.escape(noun)+r'(?:とか)?(?:じゃ|で)ない(?:の|と)(?:まあ)?'+re.escape(n+topic+hedge+adjective[0]),z):return
        if j==1:
            clean=z.replace('自分のこって','自分の子って').replace('厳い','厳しい')
            if not clean.endswith(m[0]):return
        if re.search(r'[0-9]|一回り|二回り|三回り|歳|年齢|わけ|と言|無理じゃ|厳しく|難しく|なくても|違わな|違って|苦しい',z.replace(age,'')):return
    loc=[locate(t,focus) for t in tx]
    anchors=markers(loc,True)
    if not anchors or anchors[0]<.92 or not 1.45<=anchors[-1]-anchors[0]<=4.84:return
    tail=[locate(t,n+topic+hedge+adjective) for t in (k,d)]
    if not all(tail) or not markers(tail):return
    if any(r[2][0]-anchors[-1]>.75 or r[2][0]<anchors[-1]-.15 or k.seconds-r[2][-1]>.83 for r in tail):return
    goal=_CHILDS[n]
    ko='나이가 '+str(interval(age))+'살'+('쯤' if approx else '')+' 차이 나는 사람이 아니면 '+goal+('을' if goal.endswith('식') else '를')+' 갖긴 아마 힘들 거야.'
    return Proposal(focus,anchors,m[0],ko,True,False,age)
def plan(line,terms):
    data=inputs(line,terms)
    if not data:return
    tapes,readings=data
    from ja_turn_scope import transition,supported
    low=line.replay[5]<.67 and not getattr(line,'isolated_result',None)
    only_tail=low or any(_GUARD.search(u) for u in (tapes[0].text,tapes[1].text,getattr(tapes[2],'text',''),line.replay[4],line.additional))
    order=(transition,) if only_tail else (occasion,rethink,appliance,family,transition)
    for f in order:
        choice=f(tapes,readings)
        if choice and not any(u in choice.phrase for u,v in terms):
            if low and not supported(line,choice):return
            if choice.age:
                if not checked(choice.phrase,choice.ko,choice.age,terms):return
            elif audit(choice.phrase,choice.ko,terms):return
            return choice

def select(x,c,score,terms):
    from ja_acoustic_gate import acceptable
    if not acceptable(score) or len(score.times)!=len(c.focus) or plan(x,terms)!=c:return
    if getattr(x,'word_proof',None) and x.replay[5]<.67 and not getattr(x,'isolated_result',None) and (score.penalty>.01 or score.lost):return
    if c.age and (score.penalty>.01 or score.lost or score.confidence<-.4):return
    if len(c.focus)<18 and (score.penalty>.25 or score.lost):return
    at=x.replay[0]/16000
    if score.start<0 or score.end+at>x.end+.06:return
    lo=max(x.start,at+score.start-.16) if c.left else x.start
    hi=min(x.end,at+score.end+.47) if c.right else x.end
    if (not c.left and at+score.start-x.start>.45 or hi-lo<max(1.1,len(c.phrase)*.065)
        or len(c.ko.replace(' ',''))>(hi-lo+.15)*12.5):return
    return (lo,hi)
def apply(lines,rows,terms):
    n=0
    for i,(x,old) in enumerate(zip(lines,rows,strict=True)):
        entry=getattr(x,'frame_match',None)
        if not entry:continue
        start,end,text,proof,c,(lo,hi)=entry
        if (x.start,x.end,x.text)!=(start,end,text) or not getattr(x,'replay',None) or x.replay[2]!=proof:continue
        if old!=[round(start*1000),round(end*1000),text,None] or not start<=lo<hi<=end:continue
        a,b=round(lo*1000),round(hi*1000)
        if b-a<1100 or (i and rows[i-1][1]>a) or (i+1<len(rows) and rows[i+1][0]<b):continue
        if any(key(c.phrase) in key(z.text) for z in lines[max(i-1,0):i+2] if z is not x):continue
        try:
            if plan(x,terms)!=c:continue
        except (ValueError,KeyError,TypeError,IndexError,ArithmeticError,AttributeError):continue
        r=Relief(c.phrase,lo,hi,len(c.phrase),len(c.phrase),False,c.left,c.right)
        y=Line(lo,hi,r.text,r.reason,x.other,x.score)
        y.aligned=r
        ko=('[일부 청취 불명] …' if c.left else '')+c.ko+('…' if c.right or c.ko.endswith('입장에서는') else '')
        if not c.left:ko+=' [일부 청취 불명]'
        y.confirmed_phrase=(y.text,y.reason,lo,hi,wrap(ko))
        lines[i]=y
        old[:2]=[a,b]
        n+=1
    if n:mark('acoustic_applied',n)
    return n
