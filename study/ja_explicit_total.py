"""A spoken count followed by a repeated explicit total. No arithmetic.
Accept only a matching institution, identical values and the same counter
with the two occurrences independently located by all three decoders.
"""
import re
from ja_tape import key
from ja_passages import norm,blocked
from ja_dialog import number_ok
PATS=r'(同じ(?:大学|学校|お店|店|病院|場所|会社|ホテル|レストラン|会場|駅|公園|教室|高校|予備校|映画|本|番組|曲|動画|写真|問題))(を|に|で)([1-9一二三四五六七八九])回合計([1-9一二三四五六七八九])回(だよね|ですよね|でしたよね)'
PAT=re.compile(PATS)
NAMES={'大学':'대학','学校':'학교','お店':'가게','店':'가게','病院':'병원','場所':'장소','会社':'회사',
    'ホテル':'호텔','レストラン':'식당','会場':'행사장','駅':'역','公園':'공원','教室':'교실','高校':'고등학교','予備校':'입시 학원',
    '映画':'영화','本':'책','番組':'프로그램','曲':'곡','動画':'영상','写真':'사진','問題':'문제'}
DANGER=re.compile('合計じゃ|約|多くて|以下|以上|以内|より|ほど|くらい|間違|違う|ではな|じゃな|ない|なく|なかった|だったら|としたら|なら|って言|と思|わけ|かもしれ|というか|いや違|じゃなく|何回|第[0-9一二三四五六七八九]|じゃあ|代わり|別の')
def render(src,terms=()):
    if '合計' not in src or any(k in src for k,_ in terms) or re.search(r'[「」【】『』<>\n／\\]',src):return ''
    m=PAT.fullmatch(norm(src))
    if not m or m[3]!=m[4]:return ''
    word=NAMES[m[1][2:]]
    if m[2]=='で':word+='에서'
    elif m[2]=='に' or word in ('대학','대학원','고등학교','학교','입시 학원'):word+='에'
    else:word+='을' if (ord(word[-1])-44032)%28 else '를'
    qty=m[3]+'번'
    ending={'だよね':'인 거지','ですよね':'인 거죠','でしたよね':'이었죠'}[m[5]]
    result='같은 '+word+' '+qty+', 총 '+qty+ending+'?'
    return result if number_ok(src,result) else ''
def value(t):return re.findall(r'([0-9一二三四五六七八九]+)回',norm(t))
def repeat(t):return bool(t and '合計' in t and PAT.search(norm(t)))
def locate(x,readers,terms=()):
    from ja_fragments_clock import Short,matches
    from ja_passages import projected
    if (x.reason!='청취 불명' or not getattr(x,'replay',None) or x.replay[-1]
        or blocked(x.text) or DANGER.search(x.text)):return ()
    group=[projected(t) for t in readers if t]
    picks=[]
    for d in group:
        if d.model!='d':continue
        for m in PAT.finditer(d.flat):
            l,h=m.span();beg,end=d.pts[l],d.pts[h-1]
            if (beg<x.start-.06 or end>x.end+.02 or end-beg<1.48 or d.mean(l,h)<-.124
                or m[3]!=m[4] or not m[3].isdecimal() or d.pts[m.start(4)]-d.pts[m.start(3)]<.44):continue
            if l and not re.search(r'(?:にしても|でも|だから|で|それで|あの|なんか|ええ|まあ)$',d.flat[:l]):continue
            if h<len(d.flat) and not d.flat[h:].startswith(('これ','あれ','それ','うん','そう')):continue
            if d.flat.count(m[0])!=1 or not render(d.excerpt(l,h),terms):continue
            if any(d.pts[k]-d.pts[k-1]>.84 for k in range(l+1,h)):continue
            positions=[m.start(3),m.start(4)];item=m[3]+'回'
            confirmed=set();echo=set()
            for t in group:
                lo,hi=t.part(beg-.36,end+.36)
                local=t.flat[lo:hi]
                if m[1] not in local:continue
                if DANGER.search(local) or blocked(local):return ()
                actual=[k for k in range(lo,hi-1) if t.flat[k:k+2]==item]
                hits=value(local)
                if hits and any(k!=m[3] for k in hits):return ()
                if len(actual)!=2 or len(hits)!=2:continue
                if any(abs(t.pts[k+q]-d.pts[p+q])>.37 for p,k in zip(positions,actual,strict=True) for q in (0,1)):continue
                confirmed.add(t.model)
                if matches(t,m[0],d.pts[l:h]):echo.add(t.model)
            if {'k','s','d'}<=confirmed and 'k' in echo:
                picks.append(Short(d.excerpt(l,h).strip('。、 '),beg,end,2,True,d.mean(l,h)))
    return tuple(sorted(picks,key=lambda z:-z.trust)[:1])
def corroborate(obj,x,q,wh,p):
    raw=norm(obj.src)
    m=PAT.fullmatch(raw)
    if not m or m[3]!=m[4]:return False
    extra=(q,wh if p>=.76 else '')
    supported=False
    for v in (x.text,*extra):
        if not v:continue
        if blocked(v) or DANGER.search(v):return False
        actual=value(v)
        if any(k!=m[3] for k in actual) or len(actual)>2:return False
        if m[1] in norm(v) and actual==[m[3],m[3]]:supported=True
    return supported
