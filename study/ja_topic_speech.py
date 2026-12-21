"""Sparse topic cues in spoken Japanese.
Only an immediately preceding, unambiguous equipment noun licenses
a mechanical sense of 潰れる. Never use that sense for a shop or a business.
A school subject is not automatically an examination outside school talk.
"""
import re
from ja_repairs import _DEVICE
from ja_embedded_modal import full
from ja_daily import keys
from ja_dialog import number_ok

_EQUIP={k:v for k,v in _DEVICE.items() if k not in ('ファン','レンジ','時計','冷房','暖房')}
_EQUIP.update({'TV':'TV','自動車':'자동차','照明':'조명','タブレット':'태블릿','スマートフォン':'스마트폰',
               'スマホの画面':'휴대폰 화면','電子辞書':'전자사전','電子機器':'전자 기기','ミシン':'재봉틀'})
_PATTERN=keys(_EQUIP)
_AVOID=re.compile(r'メーカー|屋|電機会社|会社|店|企業|事業|放送局|番組|東京テレビ|テレビ局|市場|工場|開発|商売|倒産|映画|仕事|生産|ブランド|交通事故|事故で|衝突|落と|踏ん|物理的|圧力|重さ|体重|押し|押され|下敷|画面が割|下敷き|割れ')
def equipment(s):
    if not s or len(s)>90 or _AVOID.search(s) or re.search(r'[「」『』／…\n]',s):return False
    return bool(re.search(_PATTERN+r'(?:の|も|は|なん|や|が|を|って|さ|だ|なら|を|と|なんや|な|を|とか|[。?!？、！]|$)',s))

def subj(noun):
    return noun+('이' if noun!='TV' and (ord(noun[-1])-44032)%28 else '가')
def broken(t,p,prev):
    if _AVOID.search(t):return ''
    m=re.fullmatch(r'(うち|うちの|家|家の|実家|実家の)?(?:さ|は|では)?(?:('+_PATTERN+r')(も|は)(?:さ|ね)?)?(一番|いちばん|最初に|真っ先に|早く)?(潰れ|つぶれ|壊れ|こわれ|故障し)て(欲しい|ほしい)の(?:が|は)('+_PATTERN+r')(なんやけど|なんだけど|やねん|なんだ|なんだよ|やけど|だけど|です|なんですけど|なんですよ|だよ|なの|やん|な)?',t)
    if m:
        place,first,focus,order,kind,request,obj,ending=m.groups()
        if p=='?' or first and first!=obj or not ending:return ''
        where='본가' if (place or '').startswith('実家') else '우리 집' if place else ''
        formal=ending in ('です','なんですけど','なんですよ')
        if formal and where=='우리 집':where='저희 집'
        sooner={'一番':'제일 ','いちばん':'제일 ','最初に':'제일 먼저 ','真っ先に':'제일 먼저 ','早く':'빨리 ',None:''}[order]
        name=subj(_EQUIP[obj])
        if place and (first or order):where+=('도 ' if focus=='も' else '에선 ')
        elif place:where+=' '
        if order in ('一番','いちばん','最初に','真っ先に') and ending.endswith('けど'):
            end='인데요…' if formal else '인데…'
            return where+'제일 먼저 고장 났으면 하는 게 '+_EQUIP[obj]+end
        finish='는데요…' if ending=='なんですけど' else '는데…' if ending.endswith('けど') else '잖아.' if ending=='やん' else ('어요.' if formal else '어.')
        return where+name+' '+sooner+'고장 났으면 좋겠'+finish
    m=re.fullmatch(r'(?:いや|でも|ほんまに|本当に|だけど)?(そんなん|そういうの|そういうやつ|そういうもん|ああいうの|それ|こんなん|こんなの|そういうもの|'+_PATTERN+r')(に限って|こそ|って)(なかなか|全然|ほんま|ほんまに)?(潰れ|つぶれ|壊れ|こわれ|故障し)(へん|ひん|ない|ません)(やんか|やん|ねん|で|ねんな|もんや|よね|じゃん|よ|ですね|んだよね|よな|けど|ね)?',t)
    if m:
        target,restriction,adv,kind,negative,end=m.groups()
        if target not in _EQUIP and not equipment(prev):return ''
        noun=_EQUIP.get(target,{'こんなん':'이런 거','こんなの':'이런 거','ああいうの':'저런 거','それ':'그거'}.get(target,'그런 거'))
        target=noun+('만' if restriction=='に限って' else '야말로' if restriction=='こそ' else ('은' if noun!='TV' and (ord(noun[-1])-44032)%28 else '는'))
        if target.endswith('거만'):target=target[:-2]+'것만'
        lead='근데 ' if t.startswith(('でも','だけど')) else ''
        if restriction=='に限って':lead+='꼭 '
        manner='좀처럼 ' if adv=='なかなか' else '통 ' if adv=='全然' else '정말 ' if adv else ''
        verb='고장이 안 '
        if end in ('やん','やんか','よね','じゃん','んだよね','よな'):finish='나잖아'
        elif negative=='ません':finish='나네요' if end=='ね' else '나요'
        elif end=='けど':finish='나는데'
        elif end in ('ねん','ねんな','もんや'):finish='나더라'
        elif end in ('ね','ですね'):finish='나네' if end=='ね' else '나네요'
        else:finish='나'
        return lead+target+' '+manner+verb+finish+('?' if p=='?' else '…' if end=='けど' else '.')
    return ''

def service(t,p):
    m=re.fullmatch(r'(で|あと|それで|でも|いや)?(ほら|さ)?(店員さん|店員|スタッフ|従業員|レジの人|受付の人|係員|駅員さん|駅員|窓口の人|運転手|運転手さん|配達員|社員)(とか|なんか)?(も|が|は|って)?(徐々に|だんだん|段々|少しずつ|どんどん|もう)(いなくなっ|減っ)(てって|ていって|ていく|ていくよね|ていくんだよね|てる|てるよね|ているよね|てきた|てきたよね|ていった|ていったよね)',t)
    if m and p!='?':
        link,attention,noun,soft,focus,adv,verb,tense=m.groups()
        n={'店員さん':'매장 직원','店員':'점원','スタッフ':'직원','従業員':'직원','レジの人':'계산원','受付の人':'접수 직원','係員':'담당 직원',
           '駅員さん':'역무원','駅員':'역무원','窓口の人':'창구 직원','運転手':'운전기사','運転手さん':'기사','配達員':'배달원','社員':'직원'}[noun]
        particle='도' if focus=='も' else '은' if focus=='は' else '이'
        pace='갈수록 ' if adv=='どんどん' else '조금씩 ' if adv=='少しずつ' else '이젠 ' if adv=='もう' else '점점 '
        lead={'で':'그리고 ','それで':'그래서 ','あと':'그리고 ','でも':'근데 ','いや':'아니, ',None:''}[link]
        action='줄어들' if verb=='減っ' else '사라지'
        if tense.endswith('って'):done=action+'고…'
        elif re.search('きた|いった',tense):done=('줄어들었' if verb=='減っ' else '사라졌')+('잖아.' if tense.endswith('ね') else '어.')
        else:done=action+('고 있잖아.' if tense.endswith('ね') or attention=='ほら' else '고 있어.')
        return lead+n+'들'+particle+' '+pace+done
    m=re.fullmatch(r'(対人|対面|人が対応する|人と話す)(みたいな|のような|っていう)?(?:の|もの|サービス|こと)(は|って|も)(結構|かなり|すごく|もっと|相当)?(高コストな|コストの高い|コストがかかる|コストのかかる|お金がかかる|高額な|高い)サービスに(なる|なるよね|なると思う|なってくる|なるんじゃない|なっちゃう|なりそう|なります|なりますよね)',t)
    if m:
        label,weak,particle,degree,price,ending=m.groups()
        if ending=='なるんじゃない' and p!='?':return ''
        if p=='?' and ending not in ('なるよね','なりますよね','なるんじゃない'):return ''
        desc={'対人':'사람이 직접 응대하는','対面':'대면','人が対応する':'사람이 응대하는','人と話す':'사람과 직접 대화하는'}[label]
        service=desc+' 서비스'+(' 같은 건' if weak else '는')
        if particle=='も':service=desc+' 서비스도'
        emph={'結構':'꽤 ','かなり':'상당히 ','相当':'상당히 ','すごく':'정말 ','もっと':'더 ',None:''}[degree]
        if price in ('高額な','高い'):cost='요금이 '+emph+'비싸질'
        else:cost='비용이 '+emph+'많이 들'
        finish={'なる':' 거야.','なるよね':' 거야, 그치?','なると思う':' 것 같아.','なってくる':' 거야.',
                'なるんじゃない':' 거 아냐?','なっちゃう':' 거야.','なりそう':' 것 같아.','なります':' 거예요.','なりますよね':' 거예요, 그렇죠?'}[ending]
        return service+' '+cost+finish
    return ''
def resolve(src,prev='',terms=()):
    if not src or not re.search('いなくなっ|減っ|潰れ|つぶれ|壊れ|こわれ|故障し|サービス',src):return ''
    if any(name in src for name,_ in terms):return ''
    clean=full(src)
    if not clean:return ''
    if any(name in prev for name,_ in terms):prev=''
    t,p=clean
    out=broken(t,p,prev) or service(t,p)
    return out if out and number_ok(src,out) else ''
