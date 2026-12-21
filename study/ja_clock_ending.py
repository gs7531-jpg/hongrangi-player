"""Rescan a counted Japanese clause when one decoder pins its ending
several seconds inside the following turn. Only an identical reading
before and after a narrow acoustic cut may serve as the third vote."""
import re
from ja_passages import norm,counts,guard,blocked,checkable
RATE=16000
_END='なんだけど'
def plan(job,k,s,left,count):
    a,b=job.a,job.b
    if not 6.6<=b-a<=10.5 or a-left/RATE<1.88:return
    if not (k.flat and s.flat and len(k.pts)>=17 and len(s.pts)>=17):return
    raw=norm(k.flat)
    if (not raw.endswith('なんですけど') or not checkable(raw) or blocked(k.flat)
            or len(counts(raw))!=1 or k.pts[-2]-k.pts[-3]<1.15):return
    body=raw[:-4]+_END[-3:]
    if (not norm(s.flat).startswith(body) or len(body)<18 or len(body)>=len(s.pts)
        or not guard(body,s.flat) or not guard(body,k.flat)):return
    # The second reader must finish the common ending in the first 4.2s.
    last=s.pts[len(body)-1]
    if not a+1.85<=last<=a+4.17 or abs(s.pts[0]-a)>.55:return
    start=max(0,round((a-1.94)*RATE)-left)
    stop=min(count,round((a+4.6)*RATE)-left)
    if stop-start<6.1*RATE or (stop+left)/RATE>=(b-.7):return
    return start,stop
def preceding(body,pick,cut,group,w,p,q):
    # The first token is occasionally timestamped at the start of a
    # contextual decode. Require all *remaining* words to line up.
    if (not w or not .81<=p<=1. or pick.mask_left or not pick.mask_right or
        len(body)<18 or not body.endswith(_END) or not checkable(body)
        or not norm(w).startswith(body) or not guard(body,w)
        or not guard(body,q) or not norm(cut.flat).startswith(body) or
        len(body)!=len(cut.flat) or len(counts(body))!=1):return False
    if q and re.search('じゃな|なかっ|ない|なく|ダメ|だめ|違|ちが|しなきゃ|禁止|無理|他の|訂正|しか|以下|以上|以内|聞いてない|言ってない|言ってません',q):return False
    qty=counts(body)
    if not re.match(r'(?:私|俺|僕|だから|でも|あの|その|それ|これ|あれ|今|最初|去年|友達|この前|本当|確か|なんか|なんとなく)',body):return False
    if any(counts(norm(v)) and counts(norm(v))!=qty for v in (q,w) if v):return False
    if not (1.79<=pick.start-cut.offset<=2.09 and abs(cut.pts[0]-cut.offset)<.14 and
            abs(cut.pts[1]-pick.start)<.32 and cut.pts[-1]<pick.stop+.32 and
            cut.mean(0,len(body))>=-.32):return False
    near=set()
    for other in group:
        if other is cut or not other.flat:continue
        whole=norm(other.flat)
        if not guard(body,other.flat) or counts(whole)!=qty:return False
        if other.model in ('s','d'):
            if not whole.startswith(body):continue
            if abs(other.pts[0]-pick.start)>.52 or other.pts[len(body)-1]>pick.stop+.25:continue
            if max(abs(other.pts[i]-cut.pts[i]) for i in range(1,len(body)))>.84:continue
            near.add(other.model)
        elif other.model=='k' and whole==body[:-3]+'ですけど':
            if (abs(other.pts[0]-pick.start)>.45 or other.pts[-2]-other.pts[-3]<1.15
                or max(abs(other.pts[i]-cut.pts[i]) for i in range(1,len(body)-3))>.71):continue
            near.add('k')
    return near=={'s','k','d'}

# Context for a confirmed count. This does not add a subject from
# another speaker. No lookahead from a different file or across a seek.
_SCHOOL=re.compile(r'^(?:[あうーんえとっ]|まあ){0,7}(?:大学|学校|高校|専門学校|受験)(?:は|が|も|に|の|で|よ|ね|へ|だ|選|受|って|なん|んだ|$)')
_BLOCK=re.compile('病院|医者|仕事|治療|面接|授業|講義|検査|企業|会社|手術|歯医者|薬|診察|ワクチン|予防|研修|手当|注文|電話|契約|カウンセリング|以下|以内|以上|違う|でもない|とかじゃ|ないって')
def school(src,sense,wh,prob,q=''):
    t=norm(src)
    if (not sense or not wh or not .80<=prob<=1. or not t.endswith('なんだけど')
            or len(t)<16 or '受けて' not in t or len(counts(t))!=1 or counts(t)[0][-1]!='つ'
            or _BLOCK.search(t+sense+wh+q)):return False
    for z in (sense,wh):
        s=norm(z)
        if (not s.startswith(t) or not _SCHOOL.search(s[len(t):]) or re.search('ない|じゃな|ではな|なく|ちが|違|だめ|無理',s[len(t):]) or counts(s)!=counts(t)
                or not guard(t,s)):return False
    if q and counts(norm(q)) and counts(norm(q))!=counts(t):return False
    return True
def scoped(src,ko,sense,wh,p,q=''):
    from ja_lessons import scoped
    if ' 개 정도는 괜찮다고' in ko and school(src,sense,wh,p,q):
        return scoped(src,ko)
    return ko
