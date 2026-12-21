"""Validate a relative duration without treating unlike counts as aliases.
All three token streams must agree on ALL words, unit, direction and value.
Values are compared on the same sound, never copied from a nearby cue."""
import math,re,statistics
from ja_tape import key
from ja_dialog import number_ok

_SINGLE='一二三四五六七八九'
_UNIT=r'年|週間|か月|カ月|ヶ月|時間|日|分|秒'
_UNITKO={'年':'년','日':'일','週間':'주','時間':'시간','か月':'개월','カ月':'개월','ヶ月':'개월','分':'분','秒':'초'}
_DIGIT=re.compile(r'[\d零〇一二三四五六七八九十百千万億兆壱弐参]')
_REL=re.compile(r'([1-9一二三四五六七八九])('+_UNIT+')(前|後)')
_BLACK=re.compile('以前|以後|以来|昨年|去年|今年|来年|明日|昨日|円|無料|料金|払|禁止|危険|違うって|無償|有料|申請|契約|期限|締め切|番線|くらいしか|じゃなく|じゃない|訂正|間違|手術|[薬錠￥$%％度]|歳|第|[A-Za-z]|[ァ-ヶー]{3,}|住所|名前|番号|電話|医師|診断|命令|約束|正しくは|言い直|ではな|取り消|ではなく|[一-龥ぁ-ゖ]さん')
def numeral(x):
    return str(_SINGLE.index(x)+1) if x in _SINGLE else x

def scanned(t):
    if not t or _BLACK.search(t) or len(t)>100:return
    # The surface change is one character only. It cannot shift a stamp.
    if re.search(r'\d[.,．，]\d|[.．][0-9]|[＋\-−+][0-9一二三四五六七八九]|[\n\r/\\「」【】<>…]',t):return
    word=key(t)
    matches=list(_REL.finditer(word))
    if len(matches)!=1 or len(_DIGIT.findall(word))!=1:return
    m=matches[0]
    return word[:m.start()]+numeral(m[1])+word[m.start()+1:],m.start(),m.end()

def qualify(text):
    return bool(text and len(text)>=9 and _REL.search(text) and scanned(text))

def translate(t):
    # A trailing とか/ぐらい is an approximation, not an extra period.
    clean=scanned(t)
    if not clean or re.search(r'[?？!！…]|[.。．].',t.strip()):return ''
    w=clean[0]
    m=re.fullmatch(r'(全然|いや|でも|いやでも|なんか)?([1-9])('+_UNIT+r')前(とか|くらい|ぐらい|ほど)?(は|までは)(まだ)?(判断が?ついてた|判断が?ついていた|見分けが?ついてた|見分けが?ついていた|区別できた|区別できてた|区別できていた|分かってた|分かっていた|分かった|分かってました|分かっていました|できてた|できていた|できた|覚えてた|覚えていた|覚えてました)(気がする|気がします|と思う|と思います|と思うんだ|と思いますよ)?(ね|よ|な)?',w)
    if not m:return ''
    intro,n,unit,approx,particle,still,action,guess,stop=m.groups()
    if stop=='よ' and guess and guess.endswith('よ'):return ''
    if intro=='全然' and not still:return ''
    lead={None:'','全然':'','いや':'아니, ','でも':'근데 ','いやでも':'아니, 근데 ','なんか':'왠지 '}[intro]
    period=n+_UNITKO[unit]+' 전'+('쯤' if approx else '')
    period+=('까지는 ' if particle=='までは' else '만 해도 ')
    if action.startswith(('見分け','判断','区別')):v='구분할 수 있었'
    elif action.startswith('分か'):v='알았'
    elif action.startswith('覚え'):v='기억하고 있었'
    else:v='할 수 있었'
    if guess:
        if action.endswith('ました'):return ''
        tail='던 것 같'+('아요' if 'ます' in guess else '아')
        if guess.endswith('んだ'):tail='던 것 같아'
        if stop=='ね':tail='던 것 같'+('네요' if 'ます' in guess else '네')
    else:
        tail='어요' if action.endswith('ました') else '어'
        if stop=='ね':tail='네요' if action.endswith('ました') else '네'
    out=lead+period+('아직 ' if still else '')+v+tail+'.'
    return out if number_ok(t,out) else ''

def extract(line,turn,wh,prob,q,terms):
    """Small deterministic exception to the blanket digit veto.
    Keep it isolated from the generic live preview and the number audit."""
    if (line.reason!='청취 불명' or not qualify(line.text)
        or getattr(line,'dialogue_partial',None) or not turn or not -.34<=line.score<=0):return
    check=getattr(line,'replay',None)
    pair=getattr(line,'traces',None)
    dtrace=getattr(turn,'trace',None)
    if not check or not pair or not dtrace or len(check)!=7 or check[-1]:return
    at,n,proof,sense,old,score,_=check
    if (proof!=pair[0] or proof!=dtrace[0] or len(proof)!=32 or at<0 or not 28000<=n<=176000
        or not -.15<=line.start-at/16000<=.79 or not -.23<=(at+n)/16000-line.end<=.42):return
    k,s=pair[1:];d=dtrace[1]
    if (k.flat!=key(line.text) or s.flat!=key(sense) or d.flat!=key(turn.text)
        or tuple(t.model for t in (k,s,d))!=('k','s','d')):return
    if any(t.offset!=0. or round(t.seconds*16000)!=n for t in (k,s,d)):return
    if d.mean(0,len(d.flat))<-.12 or k.mean(0,len(k.flat))<-.29:return
    folded=scanned(line.text)
    if not folded:return
    body,lo,hi=folded
    if not 9<=len(body)<=65 or not translate(line.text):return
    for t in (k,s,d):
        if scanned(t.text)!=folded or len(t.pts)!=len(body) or any(
             b-a>1.6 or b<a for a,b in zip(t.pts,t.pts[1:])):return
        if any(name in t.text or name in t.flat or name in body for name,_ in terms):return
    if len(d.text)>120 or not (0<=prob<=1 and 0<=score<=1):return
    for stronger in (wh,old,q):
        if not stronger:continue
        comparative=scanned(stronger)
        if not comparative:return
        heard=comparative[0]
        if not body.startswith('で') and heard.startswith('で'+body):heard=heard[1:]
        if heard not in (body,body+'ね',body+'よ',body+'な'):return
    # A second view of a disputed word never counts as another voice.
    # Clipped first tokens may be anchored too early. They cannot license
    # a number or a unit; those must agree on all three clocks.
    centers=[]
    for i,col in enumerate(zip(k.pts,s.pts,d.pts)):
        mid=statistics.median(col)
        if not all(math.isfinite(w) for w in col):return
        if max(abs(z-mid) for z in col)>(.52 if lo<=i<hi else 1.22 if i==0 else .78):return
        if max(col)-min(col)>(.80 if lo<=i<hi else 1.26):return
        centers.append(at/16000+mid)
    start,end=centers[0],centers[-1]
    if start<line.start-.18 or end>line.end+.06 or end-start<1.1 or (end-start)*13<len(body):return
    # Both sides can have overlapping background speech. Never stretch a
    # transcription across the unconfirmed beginning or end.
    left=start-line.start>.62
    right=line.end-end>1.06
    if not (left or right) and not any((wh and prob>=.84,old and score>=.84,q)):return
    a=max(line.start,start-.13) if left else line.start
    b=min(line.end,end+.36) if right else line.end
    if b-a<1.2:return
    from ja_stitch import Relief
    return Relief(line.text,a,b,len(body),len(body),not left and not right,left,right)

def recover(*args):
    try:return extract(*args)
    except (OSError,RuntimeError,AttributeError,IndexError,ValueError,
            TypeError,ArithmeticError,ImportError,MemoryError,KeyError):return

def apply(lines,rows,terms):
    from ja_voice import Line
    from ja_accel import mark
    total=0
    for i,(line,row) in enumerate(zip(lines,rows,strict=True)):
        r=getattr(line,'replay',None)
        if not r or line.reason!='청취 불명' or not qualify(line.text):continue
        if row[2]!=line.text or row[3] is not None or row[0]!=round(line.start*1000) or abs(row[1]-round(line.end*1000))>1:continue
        if any(key(line.text) in key(v.text) for v in lines[max(i-1,0):i+2] if v is not line):continue
        item=recover(line,getattr(line,'spoken',None),r[4],r[5],getattr(line,'additional',''),terms)
        if not item:continue
        a,b=round(item.start*1000),round(item.stop*1000)
        if not row[0]<=a<b<=row[1]:continue
        if (i and rows[i-1][1]>a or i+1<len(rows) and rows[i+1][0]<b):continue
        lines[i]=Line(a/1000,b/1000,item.text,item.reason,line.other,line.score)
        row[:2]=[a,b];total+=1
    if total:mark('relative',total)
    return total
