"""Common conditional promises, questions in negative form, and requests.
Translate the condition and the outer report separately. A negative statement
without a question mark may have the opposite intent, so do not guess it."""
import re
from ja_embedded_modal import full
from ja_verbs import BASIC

def keys(d):
    return '(?:'+'|'.join(map(re.escape,sorted(d,key=len,reverse=True)))+')'

# Potential and dictionary forms are distinct. ～たら is insufficient
# evidence of ability without the potential verb before it.
_CAN={
 '行け':'行く','来られ':'来る','来れ':'来る','帰れ':'帰る','会え':'会う','話せ':'話す',
 '遊びに行け':'遊びに行く','迎えに行け':'迎えに行く','迎えに来られ':'迎えに来る',
 '手伝え':'手伝う','食べられ':'食べる','食べれ':'食べる',
 '戻れ':'戻る','買え':'買う','読め':'読む','飲め':'飲む','書け':'書く','伝えられ':'伝える',
 '言え':'言う','見られ':'見る','見れ':'見る','呼べ':'呼ぶ',
 '払え':'払う','使え':'使う','返せ':'返す','会うことができ':'会う',
 '連絡でき':'連絡する','参加でき':'参加する','電話でき':'電話する','予約でき':'予約する',
 '確認でき':'確認する','運転でき':'運転する','準備でき':'準備する','相談でき':'相談する',
 '借りられ':'借りる','貸せ':'貸す'}
_CAP={k:v for k,v in _CAN.items() if v in BASIC}
_CASE={'今日':'오늘','明日':'내일','明後日':'모레','あとで':'이따가','後で':'이따가',
       '今夜':'오늘 밤에','今度':'다음에','その時':'그때','次は':'다음엔','私も':'나도','僕も':'나도','俺も':'나도'}
_QUOTE={'って言ってた':'고 하더라','って言ってたよ':'고 하더라','って言ってたね':'고 했지','って言っていた':'고 하더라',
        'って言ってました':'고 하더라고요','と言っていました':'고 했어요','って言った':'고 했어',
        'って言ったよ':'고 했어','って言ったよね':'고 했지','って言ったじゃん':'고 했잖아',
        'と伝えて':'고 전해 줘','って伝えて':'고 전해 줘','って言っといて':'고 말해 줘','と伝えてください':'고 전해 주세요'}
def reported(stem):
    x=ord(stem[-1])-44032
    if x%28==8:return stem[:-1]+chr(44032+x-8+4)+'다'
    if x%28:return stem+'는다'
    return stem[:-1]+chr(44032+x+4)+'다'

def polite(w):
    if w.endswith(('する','来る')):return w[:-2]+('します' if w.endswith('する') else '来ます')
    if w in ('食べる','見る','伝える','借りる'):return w[:-1]+'ます'
    ending={'く':'き','ぐ':'ぎ','す':'し','う':'い','る':'り','む':'み','つ':'ち','ぶ':'び'}
    return w[:-1]+ending.get(w[-1],w[-1])+'ます'

def potential(t,p):
    m=re.fullmatch('('+keys(_CASE)+r')?('+keys(_CAP)+r')たら(.+)',t)
    if not m or p=='?':return ''
    lead,root,main=m.groups()
    word=_CAP[root]
    formal=main.endswith(('ます','ました','いました','ください','ますよ','ますね'))
    who=_CASE.get(lead,'')
    if who=='나도' and formal:
        if lead=='俺も':return ''
        who='저도'
    if who:who+=' '
    stem,_,will=BASIC[word][-3:]
    opening=who+will+' 수 있으면 '
    formal_word=polite(word)
    if main in (word,word+'よ',word+'ね',word+'から',formal_word,formal_word+'よ',formal_word+'ね'):
        return opening+will+('게요' if formal else '게')+('…' if main.endswith('から') else '!' if p=='!' else '.')
    if not main.startswith(word):return ''
    ending=main[len(word):]
    report=_QUOTE.get(ending)
    if not report or p=='!':return ''
    return opening+reported(stem)+report+('?' if ending.endswith('よね') else '.')

_CLOSE={'窓':'창문','ドア':'문','扉':'문','玄関のドア':'현관문','玄関':'현관문',
        'ふた':'뚜껑','蓋':'뚜껑',
        '電気':'불','明かり':'불','エアコン':'에어컨','暖房':'난방','テレビ':'TV','電源':'전원'}
_ELEC={'電気','明かり','エアコン','暖房','テレビ','電源'}
_ENTRY={'窓','玄関','ドア','扉','玄関のドア','ふた','蓋'}
_PREP={
 '閉め':(_ENTRY,'닫아','닫는','닫지 않는'),
 '開け':(_ENTRY,'열어','여는','열지 않는'),
 '消し':(_ELEC,'꺼','끄는','끄지 않는'),
 '切っ':(_ELEC,'꺼','끄는','끄지 않는'),
 'つけ':(_ELEC,'켜','켜는','켜지 않는'),
 '付け':(_ELEC,'켜','켜는','켜지 않는')}
_NO={'閉め':'閉め','開け':'開け','つけ':'つけ','付け':'付け','消さ':'消し','切ら':'切っ'}
def obj(w):
    has='가'<=w[-1]<='힣' and (ord(w[-1])-44032)%28
    return w+('을 ' if has else '를 ')
def prep(t,p):
    m=re.fullmatch('(先に|もう|今のうちに|そろそろ)?('+keys(_CLOSE)+')(?:を)?(先に|もう|今のうちに|そろそろ)?(.+)',t)
    if not m or m[1] and m[3]:return ''
    front={None:'','先に':'먼저 ','もう':'이제 ','そろそろ':'슬슬 ','今のうちに':'지금 미리 '}[m[1] or m[3]]
    target,rest=m[2],m[4]
    lex=_CLOSE[target]
    v=re.fullmatch('('+keys(_PREP)+r')(といた|ておいた|た)(?:方|ほう)が(良くない|よくない|いいんじゃない|良いんじゃない|いいんじゃないですか|よくないですか|良くないですか)',rest)
    n=re.fullmatch('('+keys(_NO)+r')ない(?:方|ほう)が(いいんじゃない|いいんじゃないですか|よくない|良くない|よくないですか)',rest)
    if v or n:
        # Without punctuation よくない is also a statement against doing it.
        if p!='?' and not rest.endswith('ですか'):return ''
        form=v[1] if v else _NO[n[1]]
        allowed,action,now,opposite=_PREP[form]
        if target not in allowed:return ''
        reason=opposite if n else action+' 두는' if v[2]!='た' else now
        return front+obj(lex)+reason+' 게 낫지 않아'+('요?' if rest.endswith('ですか') else '?')
    v=re.fullmatch('('+keys(_PREP)+r')(といて|ておいて)(くれる|くれない|もらえる|くれますか|くれませんか|もらえますか|ね|よ|ください)?',rest)
    if not v:return ''
    allowed,action,*_=_PREP[v[1]]
    if target not in allowed:return ''
    tail={None:' 둬.','ね':' 둬.','よ':' 둬.','ください':' 두세요.',
          'くれる':' 둬 줄래?','くれない':' 둬 줄래?','もらえる':' 둬 줄 수 있어?',
          'くれますか':' 둬 주실래요?','くれませんか':' 둬 주실 수 있어요?','もらえますか':' 둬 주실 수 있어요?'}[v[3]]
    if v[3] in ('くれる','くれない','もらえる') and p!='?':return ''
    if tail.endswith('.') and p=='?':return ''
    return front+obj(lex)+action+tail

# Japanese normally distinguishes the cost いくら from duration どれくらい.
# An explicit noun outranks that shorthand. Don't turn an uncertain
# embedded question into an affirmative time or price.
_CASH={'お金','料金','費用','修理代','送料','手数料','代金','交通費','運賃'}
_CLOCK={'時間','日数'}
def quantity(t,p):
    m=re.fullmatch(r'(?:(?:これ|それ|あれ)(?:は)?)?(いくら|幾ら|どのくらい|どれぐらい|どれくらい|どのぐらい|何分|何日)(お金|時間|日数|費用|料金)?(?:が)?(?:かかる|掛かる)(か(?:は)?)(分からない|わからない|分かんない|わかんない|わかりません|分かりません|分かりますか|わかりますか|教えてください|分かる|わかる)(よ|ね|な|んだ|んです|の)?',t)
    if not m:
        m=re.fullmatch(r'(?:(?:これ|それ|あれ)(?:は)?)?('+keys(_CASH|_CLOCK)+r')(?:は|が|って)(いくら|幾ら|どのくらい|どれぐらい|どれくらい|どのぐらい|何分|何日)(?:かかる|掛かる)(か(?:は)?)(分からない|わからない|分かんない|わかんない|わかりません|分かりません|分かりますか|わかりますか|教えてください|分かる|わかる)(よ|ね|な|んだ|んです|の)?',t)
        if not m:return ''
        n,a,topic,final,post=m.groups()
        if n in _CASH and a in ('何分','何日'):return ''
    else:a,n,topic,final,post=m.groups()
    if (n=='日数' and a!='何日' or n in _CLOCK and a in ('いくら','幾ら')
        or a in ('何分','何日') and n in _CASH):return ''
    label={None:'','時間':'시간이 ','日数':'','お金':'돈이 ','料金':'요금이 ','費用':'비용이 ',
        '修理代':'수리비가 ','交通費':'교통비가 ','運賃':'차비가 ','代金':'대금이 ',
        '手数料':'수수료가 ','送料':'배송비가 '}[n]
    which={'これ':'이거 ','それ':'그거 ','あれ':'저거 '}.get(t[:2],'')
    if n in _CASH or a in ('いくら','幾ら'):
        root='얼마 나올지' if n in ('料金','運賃','代金') else '얼마 들지'
    elif n in _CLOCK or a in ('何分','何日'):
        root={'何分':'몇 분','何日':'며칠'}.get(a,'얼마나')+' 걸릴지'
    else:return ''
    body=which+label+root+('는 ' if topic=='かは' else ' ')
    if final.endswith('ますか') and not post:return body+'아세요?'
    if final.endswith('る') and (p=='?' or post=='の') and post in (None,'の'):return body+'알아?'
    if p=='?' or post=='の':return ''
    if final=='教えてください' and not post:return body+'알려 주세요.'
    if final.endswith('ません') and not post:return body+'모르겠어요.'
    if not final.endswith('ない'):return ''
    return body+{None:'모르겠어.','よ':'모르겠어.','ね':'모르겠네.','な':'모르겠네.',
                 'んだ':'모르겠어.','んです':'모르겠어요.'}[post]

_VEHICLE={'電車':'전철','新幹線':'신칸센','バス':'버스','列車':'열차','汽車':'기차','飛行機':'비행기','船':'배',
          '急行':'급행','快速':'쾌속열차','特急':'특급열차','地下鉄':'지하철','最終電車':'막차','終電':'막차','始発':'첫차'}
_PRED={'出発す':'출발','到着す':'도착','発車す':'출발','出':'출발','出発し':'출발','発車し':'출발','着':'도착','着き':'도착','到着し':'도착'}
def transit(t,p):
    m=re.fullmatch(r'(次の|この|その|最終の|朝の|明日の)?('+keys(_VEHICLE)+r')(は|って|が)?(何時|いつ)(?:に)?('+keys(_PRED)+r')(ますか|ます|る|ますでしょうか|るの|く|くの)',t)
    if not m:return ''
    mod,kind,sub,w,v,e=m.groups()
    if kind in ('飛行機','船') and v.startswith('発車'):return ''
    if w=='いつ' and 'いつに' in t:return ''
    if mod and kind in ('最終電車','終電','始発') and mod in ('次の','最終の'):return ''
    if e in ('ます','る','く','るの','くの') and p!='?':return ''
    if v.endswith(('す','し')) and v.endswith('す')!=e.startswith('る'):return ''
    if ((v=='着')!=e.startswith('く') or e.startswith('る') and v=='着き'):return ''
    lead={None:'','次の':'다음 ','この':'이 ','その':'그 ','最終の':'마지막 ','朝の':'아침 ','明日の':'내일 '}[mod]
    noun=_VEHICLE[kind]
    has=(ord(noun[-1])-44032)%28
    part=('이 ' if has else '가 ') if sub=='が' else ('은 ' if has else '는 ')
    return lead+noun+part+('몇 시에 ' if w=='何時' else '언제 ')+_PRED[v]+('하나요?' if e.startswith('ます') else '해?')

_PORTIONS={'私':'내','わたし':'내','僕':'내','俺':'내','自分':'자기','あなた':'네','君':'네','お母さん':'엄마','お父さん':'아빠','弟':'동생','妹':'동생','彼':'그 사람','子供':'아이','子ども':'아이'}
def portion(t,p):
    m=re.fullmatch(r'('+keys(_PORTIONS)+r')の(?:分|ぶん)(まで|も|は)(食べ|飲ま|使わ|取ら|捨て|開け)ないで(ね|よ|ください|くれる|ほしい|くださいね|くれない)?',t)
    if not m:return ''
    name,particle,v,end=m.groups()
    polite=(end or '').startswith('ください')
    noun=_PORTIONS[name]
    if polite and name=='俺' or noun=='자기':return ''
    if polite and noun=='내':noun='제'
    target=noun+' 몫'+{'まで':'까지','も':'도','は':'은'}[particle]
    action={'食べ':'먹','飲ま':'마시','使わ':'쓰','取ら':'가져가','捨て':'버리','開け':'열'}[v]
    if (end in ('くれる','くれない')) != (p=='?'):return ''
    suffix='말아 줄래?' if end in ('くれる','くれない') else '않았으면 좋겠어.' if end=='ほしい' else '마세요.' if polite else '마!'
    if suffix=='마!' and p!='!':suffix='마.'
    return target+' '+action+'지 '+suffix

def daily_idiom(t,p):
    m=re.fullmatch(r'(?:どうぞ)?(好き|自由)(?:に)(?:すれ(?:ば)|したら)(いい|良い)(?:よ|んだよ|んじゃない|んじゃないですか|ですよ|です)?',t)
    if m:
        q=p=='?' or t.endswith('ですか')
        if not q and t.endswith('んじゃない'):return ''
        if t.startswith('どうぞ') and q:return ''
        formal=t.endswith(('です','ですか','ですよ')) or t.startswith('どうぞ')
        return ('마음대로 ' if m[1]=='好き' else '자유롭게 ')+('하시면 ' if formal else '하면 ')+(
            ('되지 않을까요?' if formal else '되지 않아?') if q else ('돼요.' if formal else '돼.'))
    m=re.fullmatch(r'よく(こんな|あんな|そんな)(?:ところ|所|とこ)まで(来られ|来れ|たどり着け|辿り着け|行け)た(ね|な|よね|なあ|ねえ|んだね|んだな|よな|もんだ|もんですね)',t)
    if m and p!='?':
        place={'こんな':'이런','そんな':'그런','あんな':'저런'}[m[1]]
        motion='갔' if m[2]=='行け' else '찾아왔' if m[2] in ('たどり着け','辿り着け') else '왔'
        return place+' 데까지 용케 '+motion+('네요.' if t.endswith('ですね') else '네!' if p=='!' else '네.')
    m=re.fullmatch(r'(気が向い|時間ができ|時間が出来|都合がつい|落ち着い)たらで(いい|良い)(から|からね|よ|です|ですよ|んだよ|んです|ですからね)?',t)
    if m and p!='?':
        open_={'気が向い':'마음 내킬','時間ができ':'시간 날','時間が出来':'시간 날','都合がつい':'시간 될','落ち着い':'여유가 생길'}[m[1]]
        ending=m[3] or ''
        return open_+' 때 '+('하면 되니까요.' if ending=='ですからね' else '하면 돼요.' if 'です' in ending else '하면 되니까…' if ending=='から' else '하면 돼.')
    m=re.fullmatch(r'(別に|特に)?(それほど|そんなに)?(欲しく|使いたく|読みたく|食べたく|飲みたく|見たく|会いたく)て(買った|借りた|頼んだ|来た|行った|呼んだ|持ってきた|持って来た)(?:って)?わけ(?:じゃ|では)ない(よ|んだ|んです|んだよ|です|から|けど)?',t)
    if m and p!='?':
        why={'欲しく':'갖고','使いたく':'쓰고','読みたく':'읽고','食べたく':'먹고','飲みたく':'마시고','見たく':'보고','会いたく':'만나고'}[m[3]]
        action={'買った':'산','借りた':'빌린','頼んだ':'부탁한','来た':'온','行った':'간','呼んだ':'부른','持ってきた':'가져온','持って来た':'가져온'}[m[4]]
        if action=='부탁한' and m[3] in ('飲みたく','食べたく'):action='주문한'
        return ('딱히 ' if m[1] else '')+('그렇게까지 ' if m[2] else '')+why+' 싶어서 '+action+' 건 '+(
            '아니에요.' if (m[5] or '').endswith('です') else '아니니까…' if m[5]=='から' else '아닌데…' if m[5]=='けど' else '아니야.')
    return ''

def resolve(src):
    if not re.search('たら|すれば|閉め|開け|消(?:し|さ)|切(?:っ|ら)|つけ|付け|かかる|掛かる|何時|いつ|分|ぶん|よく|わけ',src or ''):return ''
    clean=full(src)
    if not clean:return ''
    t,p=clean
    return potential(t,p) or prep(t,p) or transit(t,p) or portion(t,p) or quantity(t,p) or daily_idiom(t,p)
