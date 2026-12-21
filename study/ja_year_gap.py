"""Japanese age intervals in an explicitly age-marked sentence only."""
import re,unicodedata
from ja_dialog import audit,counts,wrap
_AGE={'一回り':12,'ひと回り':12,'ひとまわり':12,'二回り':24,'ふた回り':24,'ふたまわり':24,
      '三回り':36,'1回り':12,'2回り':24,'3回り':36}
YRS='(?:'+'|'.join(_AGE)+')'
_SELF={'私':('저','나'),'僕':('저','나'),'俺':('저','나')}
_WHO={'彼':'그','彼女':'그녀','あの人':'그 사람','その人':'그 사람','この人':'이 사람','あなた':'당신',
      '母':'어머니','父':'아버지','夫':'남편','妻':'아내','妹':'여동생','弟':'남동생',
      '祖父':'할아버지','祖母':'할머니','友人':'친구','友達':'친구','先輩':'선배','後輩':'후배'}
_PEOPLE='(?:'+'|'.join([*_SELF,*_WHO])+')'
_REL=re.compile('(?:('+_PEOPLE+')は、?)?(?:('+_PEOPLE+')より(も)?、?)?('+YRS+')(くらい|ぐらい|ほど|近く)?(年上|年下)(なんだ|なんです|なの|ですか|です|だね|ですね|だよ|ですよ|だ|なんですね|でした|だった|な)?([。！？!?]?)')
def particle(n):
    return '은' if (ord(n[-1])-0xac00)%28 else '는'
def interval(t):
    return _AGE[t]

def checked(src,ko,age,terms):
    # Audit exactly one mathematically equivalent age claim. No generic
    # number exception is allowed. Preserve the actual Japanese track.
    if age not in _AGE or src.count(age)!=1:return False
    n=str(interval(age))
    test=src.replace(age,n+'歳',1)
    return counts(test)==[n] and counts(ko)==[n] and not audit(test,ko,terms)
def render(src,terms):
    if any(k in src for k,v in terms):return ''
    t=re.sub('[ 　]','',unicodedata.normalize('NFKC',src))
    m=_REL.fullmatch(t)
    if not m:return ''
    subj,obj,emph,y,approx,dirn,end,punct=m.groups()
    if subj and subj==obj or subj in _SELF and obj in _SELF:return ''
    if end in ('な','なの') or end=='ですか' and punct=='!':return ''
    formal='です' in (end or '') or end=='でした'
    def who(q):
        if not q:return ''
        return _SELF[q][0 if formal else 1] if q in _SELF else _WHO[q]
    prefix=who(subj)+particle(who(subj))+' ' if subj else ''
    if obj:prefix+=who(obj)+'보다'+('도' if emph else '')+' '
    num=str(interval(y))+'살'
    if approx in ('ぐらい','くらい','ほど'):num+='쯤'
    elif approx=='近く':num+=' 가까이'
    question=punct=='?' or end=='ですか'
    if end in ('だった','でした'):pred='많았어' if dirn=='年上' else '어렸어'
    elif end in ('だね','ですね','なんですね') and not question:pred='많네' if dirn=='年上' else '어리네'
    else:pred='많아' if dirn=='年上' else '어려'
    if formal:pred+='요'
    target=prefix+num+' '+pred+('?' if question else '!' if punct=='!' else '.')
    return wrap(target) if checked(t,target,y,terms) else ''
