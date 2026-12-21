"""Detect multiple readings of a spoken number and retain verified context.
e.g. 二三百, 2,300, 200300. Never promote an ambiguous string to an
exact number, even if two decoders merged it in the same way."""
import re,unicodedata

FIG='一二三四五六七八九'
UNITS='歩|円|点|人|名|個|台|枚|本|回|分|日|時間|年|冊|件|キロ|メートル|ページ|ドル'
DIGITS='0123456789〇零'+FIG+'十百千万億'
_GROUP=re.compile(r'(?<!['+DIGITS+r'.])(['+DIGITS+r']{1,10}(?:[,、]['+DIGITS+r']{1,7})?)('+UNITS+r')(?!道|数計|行者|時|分間)')
_GROUPED=re.compile(r'([1-8])([0]{1,4})([2-9])\2$')
_APPROX=re.compile(r'([一二三四五六七八])(?:、)?([二三四五六七八九])([十百千万])\3?$')

def scale(t):
    """Candidate adjacent magnitudes only. A warning is not a rewrite."""
    x=_APPROX.fullmatch(t)
    if x and FIG.index(x[2])==FIG.index(x[1])+1:
        return (FIG.index(x[1])+1,'十百千万'.index(x[3])+1)
    x=_GROUPED.fullmatch(t.replace(',',''))
    if x and int(x[1])+1==int(x[3]):return int(x[1]),len(x[2])
    return

def risks(t):
    from ja_dialog import integer
    seen=[]
    for m in _GROUP.finditer(unicodedata.normalize('NFKC',t)):
        tok,unit=m.groups()
        if not tok:continue
        encoded=scale(tok)
        exact=integer(tok.replace(',',''))
        merged=scale(str(exact)) if exact is not None else None
        if encoded or merged:
            i,n=encoded or merged
            seen.append((i,n,unit,tok,m.end()))
        elif exact is not None:
            for value in range(1,5):
                group=(10*10**value)
                if (exact%group)%10**value==0 and exact//group in range(1,9) and (exact//10**value)%10==exact//group+1:
                    seen.append((exact//group,value,unit,tok,m.end()))
    return seen

def clash(*reads):
    # One spelling could be a genuine 200,300. Insist on at least
    # two incompatible surfaces, bound to the same counter and order.
    forms={}
    for i,read in enumerate(reads):
        pairs=risks(read)
        if len(pairs)!=1:continue
        a,n,u,tok,b=pairs[0]
        forms.setdefault((a,n,u),[]).append((i,tok))
    for key,values in forms.items():
        if len(values)<2 or not any(i==0 for i,_ in values):continue
        explicit=any(_APPROX.fullmatch(t) for _,t in values)
        looks_joined=any(scale(t.replace(',','')) and t[0].isdecimal() for _,t in values)
        from ja_dialog import integer
        amounts={integer(t.replace(',','')) for _,t in values}
        if (explicit and len({t for _,t in values})>=2 or looks_joined and len(amounts)>1):
            return key

_END=re.compile(r'歩(?:ぐらい|くらい|ほど|程度)で(?:一日|1日)(?:が)?(?:終わっちゃう|終わってしまう|終わる)(?:こと|時|とき|日)(?:が|も)(?:多くて|あって|あった|ある|あります|あるんです|あるんだ)')
_ROOM={'自分の部屋':'내 방','私の部屋':'내 방','僕の部屋':'내 방','家':'집','うち':'집','自宅':'집','実家':'본가','部屋':'방','居間':'거실','廊下':'복도',
       '寝室':'침실','台所':'부엌','キッチン':'부엌','トイレ':'화장실','洗面所':'세면실','玄関':'현관','風呂場':'욕실','お風呂':'욕실',
       'リビング':'거실','庭':'마당','スーパー':'마트','コンビニ':'편의점','会社':'회사','事務所':'사무실','店':'가게','職場':'직장',
       '駅':'역','学校':'학교','病院':'병원','工場':'공장','大学':'대학','教室':'교실','図書館':'도서관','公園':'공원'}
_SPOT='(?:'+'|'.join(sorted(_ROOM,key=len,reverse=True))+')'
_PLACES=re.compile(r'^(?:なんだろう|なんだろ|なんか|何か|えっと|ほら)?('+_SPOT+'(?:と'+_SPOT+'){1,3})')
def places(k,s,w):
    # Preserve concrete nouns independently of a contested restriction
    # (e.g., しか versus an incomplete と). Never make up an itinerary,
    # direction or frequency, including when the name list is identical.
    matched=[_PLACES.match(t) for t in (k,s,w)]
    if not all(matched):return ''
    a,b,c=matched
    name=a[1]
    if name!=b[1] or name!=c[1]:return ''
    if len(set(_ROOM[key] for key in name.split('と')))!=len(name.split('と')):return ''
    tail=[t[it.end():t.index('歩')] for it,t in zip(matched,(k,s,w))]
    for j,t in enumerate(tail):
        if not re.fullmatch(r'[ぁ-ゖァ-ヶー一-龥々]{2,31}['+DIGITS+r']{1,13}',t):return ''
        if re.search(r'(?:[らなま]いわけ|とは限ら|嘘|実際は|むしろ|ではなく|じゃなく|ても|それと|から駅|に加え|だけじゃ|と(?:'+_SPOT+'))',t):return ''
        if j!=1 and not re.search(r'^(?:と|等|どう|から|を|って)?(?:と|しか|を|まで|の間|との間|としか)?(?:往復|行き来)',t):return ''
        if re.search(r'[\d一二三四五六七八九十百千万億](?!['+DIGITS+r']*$)',t):return ''
    return name

def listed(t):
    m=re.fullmatch('('+_SPOT+'(?:と'+_SPOT+'){1,3})…(' + _END.pattern + ')',t)
    if not m:return
    names=[_ROOM[key] for key in m[1].split('と')]
    if len(set(names))!=len(names):return
    lead=', '.join(names)
    if len(lead)>17:return
    if m[2].endswith(('ます','です')):lead=lead.replace('내 방','제 방')
    return lead,m[2]

def continuation(line,sense,wh,prob):
    """Return a separately marked acoustic suffix only if the unit and
    the entire predicate were corroborated. Never expose the disputed sum."""
    from ja_alignment import compact
    if (not sense or not wh or not .82<=prob<=1 or not -.30<=line.score<=0 or
        line.end-line.start<1.5 or line.reason not in ('','청취 불명','수치 확인 필요')):return
    key=clash(line.text,sense,wh)
    if not key or key[-1]!='歩':return
    k,s,w=[compact(t).replace('1日','一日') for t in (line.text,sense,wh)]
    if any(t.count('歩')!=1 for t in (k,s,w)):return
    a=_END.search(k)
    if not a or a.end()!=len(k) or a[0][:5] not in s or a[0] not in w:return
    tail=w[w.index(a[0])+len(a[0]):]
    if tail and not re.fullmatch(r'(?:そうなの|そうそう|うん|はい|ええ){1,5}',tail):return
    if any(re.search('ない|なく|ません|なかった|だけ|少な|以上|以下|未満|近く|違う|多すぎ',t[t.index('歩'):]) for t in (k,s,w)):return
    head=places(k,s,w)
    return '…'+(head+'…' if head else '')+a[0]+'…','일부 청취 불명'

def caption(src,terms):
    if not src.startswith('…') or not src.endswith('…') or any(j in src for j,_ in terms):return ''
    t=src[1:-1]
    item=listed(t)
    if item:
        head,tail=item
        end='많아' if tail.endswith('多くて') else '있었어' if tail.endswith('あった') else '있어요' if tail.endswith(('ます','です')) else '있어'
        return '[수치 확인 필요]\n'+head+'… 하루에 …보쯤 걷는 날'+('이 ' if end=='많아' else '도 ')+end+'…'
    if not _END.fullmatch(t):return ''
    tail='끝날 때가 많아…' if t.endswith('多くて') else (
        '끝날 때가 있었어…' if t.endswith('あった') else
        '끝날 때도 있어요…' if t.endswith(('ます','です')) else '끝날 때도 있어…')
    return '[수치 확인 필요]\n…그 정도 걷고 하루가 '+tail

def interval(src,terms):
    """An explicit written approximation, restricted to complete clauses.
    Do not reinterpret a Western comma, a time of day, or an unpunctuated
    string. This function never changes a number in the Japanese track."""
    if not src or '、' not in src or any(j in src for j,_ in terms):return ''
    # Explicit, adjacent, single-digit endpoints with a duration and a
    # predicate. No clock time, bare list, western thousands or merged ASR.
    m=re.fullmatch(r'(?:あと|もう|だいたい|たぶん)?([一二三四五六七八1-8])、([二三四五六七八九2-9])(分|秒|時間|日|週間|か月|ヶ月)(?:くらい|ぐらい|ほど)?で(着く|着きます|着きそうです|終わる|終わります|帰る|帰ります|行ける|行けます|戻る|戻ります|届く|届きます|できる|できます|始まる|始まります|到着する|到着します)(と思う|と思います|よ|ね|かな)?[。！!]*',src)
    if m:
        a,b,u,p,e=m.groups()
        if a.isdigit()!=b.isdigit() or p.endswith('です') and e:return ''
        start,stop=[int(v) if v.isdigit() else FIG.index(v)+1 for v in (a,b)]
        if start+1!=stop or p.endswith('ます') and e in ('と思う','と思います','かな'):return ''
        u={'分':'분','秒':'초','時間':'시간','日':'일','週間':'주','か月':'개월','ヶ月':'개월'}[u]
        verb={'着く':'도착할','着きます':'도착할','着きそうです':'도착할','終わる':'끝날','終わります':'끝날',
            '帰る':'돌아갈','帰ります':'돌아갈','行ける':'갈 수 있을','行けます':'갈 수 있을',
            '戻る':'돌아올','戻ります':'돌아올','届く':'도착할','届きます':'도착할','できる':'완성될',
            'できます':'완성될','始まる':'시작할','始まります':'시작할','到着する':'도착할','到着します':'도착할'}[p]
        # できる can denote either an ability or completion.
        if p in ('できる','できます'):return ''
        polite=p.endswith(('ます','です')) or e=='と思います'
        tail='까?' if e=='かな' else (' 것 같' if e in ('と思う','と思います') or p.endswith('です') else ' 거')
        tail+=('아요.' if polite else '아.') if tail.endswith('같') else (('예요.' if polite else '야.') if tail.endswith('거') else '')
        lead='한 ' if src.startswith('だいたい') else '아마 ' if src.startswith('たぶん') else ''
        return lead+str(start)+'~'+str(stop)+u+('이면 ' if (ord(u[-1])-44032)%28 else '면 ')+verb+tail
    m=re.fullmatch(r'(?:(約|だいたい|およそ|ざっと))?(['+FIG+r'])、(['+FIG+r'])([十百千万])(円|人|冊|名|枚|台|歩|件|本|個|分|時間|ドル|ページ)(ぐらい|くらい|程度|ほど)?(です|だ|だよ|ですか|でした|だった|かな)?[。?？!！]*',src)
    if not m or FIG.index(m[3])!=FIG.index(m[2])+1 or not m[1] and not m[6]:return ''
    unit={'円':'엔','名':'명','人':'명','冊':'권','枚':'장','台':'대','歩':'보','件':'건','本':'개','個':'개','分':'분','時間':'시간','ドル':'달러','ページ':'쪽'}[m[5]]
    scale=10**('十百千万'.index(m[4])+1)
    a=(1+FIG.index(m[2]))*scale
    b=a+scale
    last={'です':'쯤이에요.','だ':'쯤이야.','だよ':'쯤이야.','ですか':'쯤인가요?','でした':'쯤이었어요.','だった':'쯤이었어.','かな':'쯤일까?',None:'쯤.'}[m[7]]
    if src.rstrip().endswith(('?','？')) and not last.endswith('?'):last=last.rstrip('.')+'?'
    return format(a,',')+'~'+format(b,',')+unit+last
