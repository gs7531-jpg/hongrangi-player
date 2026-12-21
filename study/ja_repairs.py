"""Constrained appliance conversations; no guessed part names or dates.
For weak speech all readers must retain the exact object and predicate."""
import re
from ja_alignment import compact

_DEVICE={'冷蔵庫':'냉장고','エアコン':'에어컨','クーラー':'에어컨','洗濯機':'세탁기','炊飯器':'밥솥','レンジ':'전자레인지',
    '電子レンジ':'전자레인지','テレビ':'TV','パソコン':'컴퓨터','プリンター':'프린터','掃除機':'청소기','スマホ':'휴대폰',
    '携帯':'휴대폰','ファン':'팬','暖房':'난방','冷房':'냉방','扇風機':'선풍기','ヒーター':'히터','給湯器':'온수기',
    '加湿器':'가습기','ドライヤー':'드라이어','換気扇':'환풍기','食洗機':'식기세척기','空気清浄機':'공기 청정기',
    '時計':'시계','カメラ':'카메라','モーター':'모터','機械':'기계'}
_LOC={'寝室':'침실','居間':'거실','リビング':'거실','部屋':'방','キッチン':'부엌','台所':'부엌','うち':'우리 집',
    '実家':'본가','家':'집','子供部屋':'아이 방','子ども部屋':'아이 방','玄関':'현관','トイレ':'화장실',
    '職場':'직장','会社':'회사','店':'가게','自分の部屋':'내 방','私の部屋':'내 방'}
_YEAR={'今年':'올','去年':'작년','昨年':'작년','一昨年':'재작년','今度':'이번','この':'이번'}
_TIME={'春':'봄','夏':'여름','秋':'가을','冬':'겨울'}
_PART=r'(部分|ところ|所|部品|基板|センサー|スイッチ|ボタン)'
_THING={'部分':'부분','ところ':'부분','所':'부분','部品':'부품','基板':'기판','センサー':'센서','スイッチ':'스위치','ボタン':'버튼'}
_FAILURE=re.compile(r'(まだあるのよ|まだあるんです|まだあるの|まだあるんだ|まだあるよ|まだある|それで|それから|そうしたら|そしたら|でも|しかも|で)?'
    r'((?:今年|去年|昨年|一昨年|この|今度)(?:の)?(?:春|夏|秋|冬)(?:に|は|には)?|今朝|昨日|今日|さっき|先週|来月|先月|この前|この間)?'
    r'(次は|今度は|また)?(?:('+'|'.join(_LOC)+r')の)?('+'|'.join(_DEVICE)+r')(が|も|は)(次は|今度は|また)?'
    r'(壊れた|こわれた|潰れた|つぶれた|故障した|壊れちゃった|故障しちゃった|壊れてしまった|壊れました|故障しました|壊れてしまいました)'
    r'(んだ|の|んです|んですよ|んだよ|んだよね|んだよな|んだって|んだけど|んですけど|よ|ね|から|ので)?')
_REPORT=re.compile(_PART+r'が(潰れて|つぶれて|壊れて|こわれて|故障して)(ます|います|る|いる)(?:みたい|よう)(なんで|なので|です|で|だから|だ|なんだ|なんです)?')
def render(src):
    if not src or re.search(r'[？?／「」<>【】\n]',src):return ''
    t=re.sub(r'[、,\s]','',src.lstrip('…')).rstrip('。!！…')
    report=_REPORT.fullmatch(t)
    if report:
        subj=_THING[report[1]]+('이' if (ord(_THING[report[1]][-1])-44032)%28 else '가')
        say='고장 난 것 같'
        end='아서…' if report[4] in ('なんで','なので','で','だから') else '아요.' if report[4] in ('です','なんです') or not report[4] and report[3].endswith('ます') else '아.'
        return subj+' '+say+end
    t=t.replace('。','',1) if re.match('^(?:まだあるのよ|まだあるんです|まだあるの|まだあるんだ|まだあるよ|まだある)。',t) else t
    m=_FAILURE.fullmatch(t)
    if not m:return ''
    intro,when,prior,loc,device,p,after,action,tail=m.groups()
    if prior and after or when=='来月' or not any((when,loc,prior,after,intro)):return ''
    if tail=='んだって':return ''
    if action.endswith('ました') and tail in ('んだ','んです','の','んだよ'):return ''
    front={'それで':'그래서 ','それから':'그러고 나서 ','そうしたら':'그랬더니 ','そしたら':'그랬더니 ','でも':'그런데 ','しかも':'게다가 ','で':'그리고 '}.get(intro,'')
    if (intro or '').startswith('まだある'):
        front='아직 더 있어요. ' if 'です' in intro else '아직 더 있어. '
    day={'今朝':'오늘 아침','昨日':'어제','今日':'오늘','さっき':'아까','先週':'지난주','先月':'지난달','この前':'저번','この間':'얼마 전'}.get(when)
    if when and not day:
        yr=next((k for k in _YEAR if when.startswith(k)),None)
        season=next((v for k,v in _TIME.items() if k in when),None)
        if not yr or not season:return ''
        day=_YEAR[yr]+('' if yr=='今年' else ' ')+season
    order=prior or after
    if day:
        front+=day+('엔 ' if order in ('次は','今度は') else '에 ' if day not in ('어제','오늘','아까') else ' ')
    if order:front+=('또 ' if order=='また' else '이번엔 ' if not day else '이번에는 ' if order=='今度は' else '이어서 ')
    if day and order=='次は':front=front.removesuffix('이어서 ')
    if loc:front+=_LOC[loc]+' '
    noun=_DEVICE[device]
    consonant=noun!='TV' and (ord(noun[-1])-44032)%28
    suffix='도' if p=='も' else ('은' if consonant else '는') if p=='は' else '이' if consonant else '가'
    front+=noun+suffix+' '
    event='고장 나 버렸' if 'ちゃ' in action or 'しま' in action else '고장 났'
    if tail in ('から','ので'):return front+'고장 나서…'
    if tail in ('んですけど','んだけど'):return front+event+('는데요…' if 'です' in tail else '는데…')
    return front+event+('어요.' if 'です' in (tail or '') or 'ました' in action else '네.' if tail=='ね' else '어.')

def support(line,sense,wh,prob,heard):
    if (not heard or not sense or not -.36<=line.score<=0 or not -.106<=heard.score<=0 or
        not 1.2<=line.end-line.start<=9.8 or heard.stop<line.end-line.start-1.06 or heard.first>.58):return
    k,s,d,h=map(compact,(line.text,sense,heard.text,wh if prob>=.76 else ''))
    z=_FAILURE.fullmatch(d)
    if z and z[1] and z[1].startswith('まだある') and z[2] and z[4]:
        main=d[len(z[1]):]
        if k!=main or z[2] not in k or z[2] not in d or z[2].startswith(('来月','一昨年')):return
        intro,when,prior,loc,device,p,after,action,tail=z.groups()
        # Only a missing possessive の or an isolated filler うん after
        # the date is tolerated. Neither the room nor verb may change.
        right=main[len(when):]
        if not s.startswith(intro) or not s.endswith(right):return
        middle=s[len(intro):-len(right)]
        if middle not in {a+b for a in (when,when.replace('の','')) for b in ('','う','うん','え','ええ')}:return
        if h and h not in (d,main):return
        if not render(d):return
        return intro+'。'+main,''
    prefix=('する','つる','の','その','る','')
    for a in prefix:
        if not d.startswith(a):continue
        core=d[len(a):]
        m=_REPORT.fullmatch(core)
        if not m or not any(s==b+core for b in prefix):continue
        if h and not any(h==b+core for b in prefix):continue
        if k==core or k==d or k==s:continue
        if k not in ('みたいなんで','みたいなので','みたいだから','みたいなんです','みたいです','みたいなんだ') or not core.endswith(k):continue
        if a or s!=core:return '…'+core,'일부 청취 불명'
    return
