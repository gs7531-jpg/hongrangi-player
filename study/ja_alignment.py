"""Cross-model Japanese alignment checks. No storage or model dependencies."""
import re,unicodedata
from difflib import SequenceMatcher
from ja_dialog import counts
JAPANESE=r'[ぁ-ゖァ-ヶ一-龥々]'

def compact(t):
    return re.sub(r'[\s、,。！？?!…・「」『』《》]','',unicodedata.normalize('NFKC',t))
def similar(x,y):
    if not x or not y:return 0.
    return SequenceMatcher(None,x,y,autojunk=False).ratio()
def spoken_compare(text):
    # Compare alternative transcripts without the most frequent speech
    # hesitations. Do not strip arbitrary kana, prices, negatives or names.
    t=compact(text)
    t=re.sub(r'([一-龥])んと(?=言ったら|いったら)',r'\1と',t)
    t=re.sub(r'って(?=言ったら|いったら)','と',t)
    t=re.sub('なんか|そのう|えーと|えっと|あのー','',t)
    t=re.sub(r'^(あれか|何か)(?=やっぱり?|そうだね|確かに|そういえば)','',t)
    t=re.sub('その(?=出かけ|帰って|行くに|行って|高い|安い|会う|食べて)','',t)
    t=t.replace('出掛け','出かけ').replace('出かけるうに','出かけるに')
    t=t.replace('いかなきゃ','行かなきゃ').replace('したほうが','した方が')
    return t

def align_spoken(primary,witness,context,confidence):
    """Rescue spontaneous speech when the dispute is only fillers, or
    output a clearly labelled fragment on triple word-level agreement."""
    if confidence<.72 or not context or not witness:return None
    raw=[compact(t) for t in (primary,witness,context)]
    if min(map(len,raw))<11:return None
    k,s,w=map(spoken_compare,raw)
    if len({neg(t) for t in raw})>1 or any(counts(t) for t in raw):return None
    covered=min(len(k)/len(t) for t in raw)
    if (len(k)>=11 and s==w==k and
        (covered>=.64 or (len(k)>=16 and len(k)>=len(raw[0])*.85 and covered>=.60))):
        return primary,''
    # A short overlapping reply may precede the agreed main speaker. Do
    # not promote the overlapping words. Mark the omission in both tracks.
    without=re.sub('^(?:そうだよね|そうだね|うんうん|なるほど|はいはい|そうなんだ|そうですね)','',s)
    if len(w)>=16 and without==w and similar(k,w)>=.78 and confidence>=.88:
        if (k[-9:]==w[-9:] and not key_conflict(k,s,w) and grammatical(context)):
            return ('…' if without!=s else '')+context,('일부 청취 불명' if without!=s else '')
    # The beginning may be a second simultaneous utterance. Preserve
    # a self-contained comment supported by both independent decoders
    # plus a clause heard by all three. No guessed speaker labels.
    best,sv,wh=raw
    if confidence>=.83 and len(wh)>=15 and len(best)>=14:
        for n in range(min(len(best)-2,len(wh)-4),9,-1):
            if best[-n:]!=wh[-n:]:continue
            head,tail=wh[:-n],wh[-n:]
            if not 4<=len(head)<=18 or not sv.startswith(wh):continue
            rest=sv[len(wh):]
            if rest and not re.fullmatch('(?:はい|うん|ああ|そう){1,6}',rest):continue
            if not re.match('^(?:どうしても|やっぱり|だから|だったら|本当に|とにかく|それでも)',tail):continue
            if re.search('ない|ません|もら|なんで|なぜ|どうして[?？]',head+tail):continue
            if not re.search('(?:し|よね|よ|じゃん|ですよね|わかる|そうだね)$',head):continue
            if re.search('[一-龥]',head) and not key_conflict(best,sv,wh):
                return head+' ／ …'+tail,'일부 청취 불명'
    # A long overlapping response can obscure just the connective.
    # Preserve a common complete closing clause. Keep its uncertainty
    # marker and never splice two statements into a fictitious sentence.
    if min(len(t) for t in (k,s,w))>=29 and confidence>=.82:
        def norm(t):
            t=t.replace('したほうが','した方が')
            return re.sub(r'してた(?=方がいい|方が良い)','した',t)
        m,n,o=map(norm,(k,s,w))
        for match in re.finditer(r'だったら|それなら|それだったら|それでも|要するに|だからこそ|そうなると|そうすると',m):
            fragment=m[match.start():]
            if (len(fragment)>=15 and len(fragment)<len(m) and len(fragment)>=.31*len(m)
                    and n.endswith(fragment) and o.endswith(fragment)
                    and not neg(fragment) and not counts(fragment) and grammatical(fragment)):
                return '…'+fragment,'일부 청취 불명'
    # Keep just the independently agreed tail if the front includes
    # conflicting content. A subordinate or negative tail standing on
    # its own is unsafe and must not be used as a complete statement.
    if min(map(len,raw))>=15 and confidence>.82:
        best,sv,wh=raw
        n=0
        for length in range(min(len(best),len(wh)),9,-1):
            tail=best[-length:]
            if wh.endswith(tail) and tail in sv:
                n=length;break
        if n and n<len(best) and n>=len(best)*.48:
            tail=best[-n:]
            if re.match('(?:どうしても|やっぱり|そうすると|それなら|だから|だったら|本当は|もしも|その後|例えば|これから|それでも|それだけ|わざわざ|ちゃんと)',tail) and not re.search('ない|なくて|もら|ません|から$',tail):
                return '…'+tail,'일부 청취 불명'
    return None

def valid(t,dur):
    return bool(t and re.search(JAPANESE,t) and len(t)<=min(110,max(9,dur*14))
                and not re.search(r'(.{4,})\1\1',t))
def neg(s):
    return bool(re.search('ません|なかった|ない|なくて|ずに',s))
def grammatical(t):
    return not re.search(r'を(?:傷つく|壊れる|閉まる|消える|落ちる|始まる|決まる)(?:だけ|[。、！？]|$)',t)
def counted_dispute(a,b):
    return bool(a and b and (counts(a)!=counts(b) or
                bool(re.search(r'[十百千万億][一-龥]',a))!=bool(re.search(r'[十百千万億][一-龥]',b)) and
                not counts(a) and not counts(b)))
def kanji_conflict(a,b,alt):
    if not a or not b:return False
    # Location disagreement on a content word even when the pronunciations
    # are close. Kana/kanji spelling variants alone are not a conflict.
    def changed(x,y):
        out=set()
        for op,i,j,k,l in SequenceMatcher(None,x,y,autojunk=False).get_opcodes():
            if op=='replace' and re.search('[一-龥]',x[i:j]) and re.search('[一-龥]',y[k:l]):
                out.update(range(max(0,i-1),j+1))
        return out
    return any(changed(a,b)&changed(a,compact(s)) for s in alt)

def key_conflict(primary,left,right):
    """Distinguish spelling variants from competing content words.
    Require two differing readings or three incompatible terms at a shared
    position. Punctuation, hiragana variants and fillers alone do not count."""
    if not primary or not left or not right or len(primary)<9:return False
    def conflicts(hyp):
        changed={}
        for op,i,j,k,l in SequenceMatcher(None,primary,hyp,autojunk=False).get_opcodes():
            word=primary[i:j]
            alt=hyp[k:l]
            if op!='replace' or not re.search('[一-龥ァ-ヶ]',word+alt):continue
            for pos in range(i,j):
                changed[pos]=(i,word,alt)
        return changed
    a=conflicts(left); b=conflicts(right)
    disputed=set()
    for i in a.keys()&b.keys():
        p,word,u=a[i]
        _,_,v=b[i]
        if u==v or similar(u,v)>.7:continue
        if (re.search('[ァ-ヶ]{2,}',word) and min(len(u),len(v))>=1 and
            re.search('[一-龥ァ-ヶ]',u) and re.search('[一-龥ァ-ヶ]',v)):
            return True
        if re.search('[一-龥]',word) and (re.search('[一-龥]',u) or re.search('[一-龥]',v)):
            disputed.add(p)
    return len(disputed)>=2

# A sentence may have high overall similarity even when a short change
# reverses a transaction, a direction, or the identity of the addressee.
# Require a disagreement at the same location. Homophones and spelling
# variants do not turn into positive evidence for a different person.
_CALL=re.compile(r'([一-龥]{1,4}|[ァ-ヶー]{2,8})(さん|ちゃん|くん|君|様|先生)(?=[はをとでがのにへもか、。!?一-龥]|$)')
_PIVOTS=(
    r'貸し|借り|買っ|売っ|返し|渡し|かけて|掛けて',
    r'払っ|もらっ|受け取っ',
    r'遅れ|早ま|過ぎ|間に合',
    r'右|左',r'午前|午後',r'明日|昨日|今日|明後日|一昨日',
    r'東口|西口|北口|南口',r'以上|以下|未満|以内',
    r'乗っ|降り|下り',r'送っ|届い|戻っ',
    r'閉め|開け',r'入れ|出し',r'出発|到着',
)
_CHOICE=tuple(map(re.compile,_PIVOTS))
def sensitive(t):
    from ja_homophones import risk as kana_risk
    return bool(kana_risk(t) or _CALL.search(t) or any(x.search(t) for x in _CHOICE))

def pivot_dispute(primary,second,third='',reading=None):
    """Give the main reading to the translator if corroborated by another
    recognizer. Repeated speed perturbations are not additional witnesses."""
    k,s,w=map(compact,(primary,second,third))
    if not k or not s or k in (s,w):return False
    if not sensitive(k):return False
    def eq(a,b):
        return a==b or bool(reading and reading(a) and reading(a)==reading(b))
    def compare(pat):
        first=pat.findall(k)
        if len(first)!=1:return False
        target=first[0]
        def differs(t):
            tokens=pat.findall(t)
            if len(tokens)!=1:return False
            name=tokens[0]
            if pat is _CALL:
                same=(name[1]==target[1])
                if not same or eq(name[0],target[0]):return False
                return True
            return name!=target
        return (differs(s) or differs(w)) and not any(
            (t and target in pat.findall(t))
            or (pat is _CALL and any(a[1]==target[1] and eq(a[0],target[0]) for a in pat.findall(t)))
            for t in (s,w))
    return compare(_CALL) or any(compare(pat) for pat in _CHOICE)

def two_part_support(primary,second,third,score,confidence):
    """Recover an unchanged K2 sentence only when two witnesses disagree
    with it at different, non-adjacent spans. Both sides must be supported
    through a multi-character shared overlap. Never invent a composite."""
    p,s,w=map(compact,(primary,second,third))
    if not (score>=-.29 and confidence>=.84 and 12<=len(p)<=60):return False
    if not s or not w or not pivot_dispute(p,s) or pivot_dispute(p,s,w):return False
    if any(counts(t) for t in (p,s,w)) or len({neg(t) for t in (p,s,w)})!=1:return False
    if not (grammatical(p) and grammatical(w)):return False
    if min(similar(p,s),similar(p,w))<.78:return False
    if any(re.search('(?:どうして|なぜ|ですか|ますか|でしょうか|ませんか|だろうか)$',t) for t in (p,s,w)):return False
    def side(t):
        changes=[(i,j,k,l) for op,i,j,k,l in SequenceMatcher(None,p,t,autojunk=False).get_opcodes() if op!='equal']
        if len(changes)!=1:return
        i,j,k,l=changes[0]
        if not (0<j-i<=4 and 0<l-k<=4):return
        return i,j
    a,b=side(s),side(w)
    return bool(a and b and (a[1]+3<=b[0] or b[1]+3<=a[0]) and
                max(a[1],b[1])<=len(p)-3)

def confirmed_count(main,sense,other,confidence):
    """Accept only a separated, sequential spoken list plus the repeated total.
    Do not attempt to re-segment an ordinary price or a written cardinal."""
    from ja_dialog import enumeration,numeric
    series=enumeration(other)
    if not series or confidence<=.82:return False
    seq,unit=series
    expected=''.join(map(str,seq+[seq[-1]]))+unit
    if any(neg(t) for t in (main,sense,other)):return False
    table=str.maketrans('一二三四五六七八九','123456789')
    witness=compact(sense).translate(table)
    if not witness.startswith(expected) or unit not in main:return False
    plain=compact(numeric(main)).translate(table)
    ending=r'(?:ある|いる|あるん|いるん|だ|だっ|です|あります|います)(のよ|よ|ね|の|んです|んだ)?'
    return plain.startswith(expected) and all(
        re.fullmatch(ending,t[len(expected):]) for t in (witness,plain))

