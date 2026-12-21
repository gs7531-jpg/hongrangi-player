"""Small contextual distinctions for conversational Japanese.
Keep the original source cue unchanged. Only the translation input is
disambiguated. Context expires on time and cannot override an explicit use."""
import re

SERVICE=re.compile(r'エアコン|冷蔵庫|暖房|洗濯機|テレビ|乾燥機|食洗機|パソコン|スマホ|プリンタ|家電|室外機|給湯器')
PERIOD=re.compile(r'保証期間|契約期間|有効期限|車検|有効期間|賞味期限|消費期限|期限切れ|保証が|期限が')
def disambiguate(src,context=''):
    t=src
    if re.search('お金|時間|手間|費用',t):
        t=re.sub(r'(お金|時間|手間|費用)(?:が)?かかるの(?:は)?(?:やっぱり?|なんと)',r'\1がかかるのはやはり',t)
    # A locative fragment ends in の. It cannot ask the viewer to travel.
    if re.search('都内|市内|郊外|県内|町内|駅前|近所|東京|大阪|周辺|近く|学校|大学|病院|近辺|中心部',t):
        t=re.sub(r'(都内|市内|郊外|県内|町内|駅前|近所|東京|大阪|周辺|近く|近辺|中心部)(?:とかの|などの)(?=[。…]?$)',r'\1などにある',t)
    t=re.sub('^で何か(?=[一-龥]{2,}から)','それで、',t)
    if re.search('学校|大学|高校|進学|学費|出身|私立|国公立',t+context):
        t=re.sub('都市までもいかない(?=地方|田舎)','都市とまでは言えない',t)
        t=re.sub('(?:地方)?都市だとさ(?:都市とまでは言えない)','都市とまでは言えない',t)
        t=re.sub('地方出身だからさ(?:何か)?自分自身はその','地方の出身だから、私の地元は',t)
        t=re.sub('地方の田舎だとさ(?:あんま|あまり)?[。…]*$','田舎だったから、',t)
        t=re.sub('有名私立(?=を目指)','有名な私立大学',t) if re.search('大学|国公立',context+t) else t
    t=re.sub(r'えっ?ちょ待って[。…]?$','えっ、ちょっと待って。',t)
    if context=='お金' and not _TIME.search(t) and re.search('^(?:[掛か]かる|かかって)',t):
        t='お金が'+t
    if re.search('無償|無料',t) and re.search('交換|修理',t):
        t=re.sub('本当はアウトなんですけど','本来は対象外ですが、',t)
    t=re.sub('って(?:いう|言う)感覚がなかった','という意識がなかった',t)
    t=re.sub('って(?:いう|言う)感覚はなかった','という意識はなかった',t)
    if context=='お金' and re.search('そっから|そこから|そんなに|あの時',t) and 'かかるの' in t:
        t=t.replace('そっから','そこから').replace('かかるのって','お金がかかるのは')
        if 'そこからなんだね' in t:
            t=re.sub(r'そこからなんだねお金がかかるのは','そこからお金がかかるんだね',t)
    if re.search(r'会場|会議|集まり|宴会|パーティー|飲み会|式場',t):
        t=t.replace('退散する','その場を立ち去る').replace('退散した','その場を立ち去った')
    # 〜って言ってて is reported speech. A plain 〜って言って
    # can still be an imperative and is deliberately left alone.
    t=re.sub(r'(?:とか|って|と)言ってて(?=[。…、]|$)','と言っていた',t)
    t=re.sub(r'^(?:あー?|えー?)?ってことは','ということは、',t)
    t=re.sub(r'(?<=[一-龥ぁ-んァ-ヶー])やねん(?=[。！？!?]|$)','なんだよ',t)
    t=re.sub(r'凍えんねんけど','凍えそうなくらい寒いんだけど',t)
    t=re.sub(r'それで(?:すごく)?寒ない[？?]','それで寒くない？',t)
    t=re.sub('いづれ(?=白日|明らか|分かる|わかる|判明)','いずれ',t)
    if (PERIOD.search(context+t) or '保障期間' in t) and not re.search(r'服|上着|ドレス|スーツ|シャツ|着物|コート|新調',t):
        t=re.sub('着れなかった','切れなかった',t)
        t=t.replace('保障期間','保証期間')
        t=re.sub(r'(?<=たら)切れなかった','期限が切れなかった',t)
        t=re.sub(r'(?<=[かヶカ]月)早かったら期限が切れなかった','早ければまだ期限内だった',t)
        t=re.sub('本当はアウトなんですけど','本来は対象外なのですが、',t)
    if re.search('無償|無料',t):
        t=re.sub(r'((?:無償|無料)で)も(?=交換させて|修理させて)',r'\1',t)
        t=re.sub(r'((?:交換|修理)させて)(?:頂|いただ)きますって',r'\1いただくと',t)
    if SERVICE.search(t) and re.search(r'引っ?越|引越|新居|入居|リフォーム|新築|工事',t):
        t=re.sub(r'(?:つけ|付け)た(?=(?:エアコン|暖房器具|食洗機|給湯器|テレビ|照明|カメラ|インターホン))','設置した',t)
    if SERVICE.search(t+context):
        if not re.search('携帯電話会社|体制|データ|技術|サーバー|会社の|へこ|落と|踏|重さ|つぶして|ぶつか|車に|押し|外装|箱|会社|店が|業界|店も|事業|生活|経営|企業|社会',t):
            t=re.sub('潰れた|つぶれた','故障した',t)
            t=re.sub('基盤(?=を(?:直|修理|交換)|が壊れ|が故障)','電子基板',t).replace('基板が壊れ','基板が故障し')
            t=re.sub(r'(?<!電子)基板(?=を直|を修理|を交換|が故障)','電子基板',t)
            t=re.sub(r'((?:電子)?基板を)(?:直して|修理して|交換して)(?:頂|いただ)いて(?=[、。…]|$)',
                     lambda m:m[1]+('交換' if '交換して' in m[0] else '修理')+'してもらって、',t)
            t=re.sub('メーカーさん(やって|だったので|で)?読んだら',r'メーカーの人を呼んだら',t)
            t=re.sub('(?<=[0-9])代目(?=って|が|の|も|[。、])','台目',t) if '回目' in t else t
            t=re.sub(r'([一二三四五六七八九])代目(?=って|が|も|[。、])',r'\1台目',t) if '回目' in t else t
            t=re.sub('(?<=回目)壊れました','の故障でした',t)
            t=re.sub(r'(?<=台目)ってこんな','、こんな',t)
            t=re.sub(r'こんな(不幸|災難|偶然|幸運)あると言っていた',r'こんな\1があるのかと言っていた',t)
        if ('設置した' in context or re.search(r'引っ?越|入居|工事',context)) and re.search('同じ(?:タイミング|時期|頃)',t):
            t=re.sub(r'(?:つけ|付け)(?=た|[。…]|$)','設置し',t)
            t=re.sub(r'設置し(?=[。…]|$)','設置して',t)
    return t

def refine(src,t):
    if '退散' in src and '퇴근' in t and not re.search(r'職場|仕事|会社|勤務|オフィス|出社',src):
        t=t.replace('퇴근했','자리를 떴').replace('퇴근하','자리를 뜨')
    if '電子基板' in src:t=re.sub(r'(?:전자 ?)?(?:기반|기판|회로판|회로 기판)','기판',t)
    if '設置した' in src and 'エアコン' in src:
        t=t.replace('켰던 에어컨','설치했던 에어컨').replace('켠 에어컨','설치한 에어컨')
    if re.search(r'パーティー|宴会|飲み会',src) and '立ち去' in src:
        t=t.replace('퇴근하는','빠져나가는').replace('퇴근했','빠져나갔')
    if '修理してもらって' in src or '交換してもらって' in src:
        t=re.sub(r'(수리|교환|교체)(?:해|해 ?달라고|해 ?주라고) ?(?:줘|해|주세요|하세요|주십시오|달라|달래)[.!?… ]*$',r'\1받았고…',t)
        if re.search('달라고|주세요|부탁|달라|주라고|주십시오',t):return ''
    if '故障した' in src and '次は' in src:
        t=t.replace('고장났','고장 났')
        m=re.fullmatch(r'(.{1,28}?(?:이|가)) 다음에는 (고장 났(?:어|어요))([.?!…]*)',t)
        if m:t='그다음엔 '+m[1]+' '+m[2]+m[3]
    if re.search('と言っていた|って言ってた|とか言ってた',src) and re.search('말해 ?줘|말해 ?주세요|말해라|전해 ?줘',t):return ''
    if re.search('無償|無料',src) and re.search('交換|修理',src):
        t=t.replace('무상으로라도','무상으로').replace('무료로라도','무료로')
    if '保証期間' in src:t=t.replace('보장 기간','보증 기간').replace('보증기간','보증 기간')
    if '年目' in src:t=re.sub(r'(\d+)년차',r'\1년 차',t)
    if 'か月' in src or 'ヶ月' in src:t=re.sub(r'(\d+) 개월',r'\1개월',t)
    if '故障' in src:t=t.replace('고장 했','고장 났').replace('고장했','고장 났').replace('고장났','고장 났')
    if '寒い' in src and '凍えそう' in src:
        t=t.replace('얼어붙을 정도로','얼어 죽을 만큼').replace('엄청 얼 것 같은 추운데','얼어 죽을 만큼 춥다는').replace('그런 느낌으로.','그런 느낌이었어.')
    if '同じタイミング' in src and '設置して' in src:
        t=re.sub('^그런건 |^있긴 ', '그러니까 ',t)
        t=re.sub(r'같은 타이밍에 설치해[.!…]*$', '같은 시기에 설치한 게…',t)
    if 'という意識がなかった' in src or 'という意識はなかった' in src:
        t=re.sub('(다는|겠다는) 의식(이|은) 없',r'\1 생각\2 없',t)
        t=t.replace('가겠다는 생각이 없었','간다는 생각이 없었')
    if '期限内' in src and re.search('끊|입었|끊을|입지',t):return ''
    if 'お金がかか' in src and '걸' in t and not re.search('돈이|비용이',t):return ''
    if '先月' in src and 'なんと' in src:t=t.replace('얼마나 지난달','놀랍게도 지난달')
    if re.search('だけ|本来は|対象外',src) and re.search('と言ってくれた',src) and not re.search('[？?]',src):
        t=re.sub(r'(해 주신다고|해 주겠다고) (?:해 주셨어|하셨어|했어)[?？\.…]*$',r'\1 하셨어.',t)
    if 'がかかるのは' in src:t=re.sub(r'(돈이 많이 드는) ([가-힣]{2,5}) (?:역시|또) \2',r'\1 건 역시 \2',t)
    if '2回目' in src and re.search('2台目|二台目',src):
        t=t.replace('두 번째 두 번째','두 번째, 두 대째').replace('두 번째 2대째','두 번째, 두 대째')
    if src.endswith(('などにある。','などにある')) and re.search('가시나요|가나요|[?？]$',t):return ''
    if 'そっから' in src or 'そこから' in src:
        t=t.replace('아니 벌써부터 거기서 돈이 드는구나','벌써 그때부터 돈이 드는구나')
    return t

_COST=re.compile(r'費用|授業料|家賃|料金|お金|金額|値段|学費|運賃|出費|予算|旅費|修理代|代金')
_TIME=re.compile(r'何分|何時|時間|所要|到着|着く|通勤|通学|電車で|歩いて|[分時]間|日数|どのくらいで')
_ACK=re.compile(r'(?:ああ|あっ|えっ|うん|ええ|はい|そうか|そうなんだ|そうだね|そう|そっか|ね|なるほど|ふーん|へえ|そうそう){1,6}[。!！?？]*$')

def topic_history(dialog,line):
    """Use a short unambiguous topical anchor for a dropped argument.
    Do not carry names, full utterances, or alleged identities across scenes."""
    start,end,text=line.start,line.end,line.text
    if start<dialog.anchor_at-.1 or start>dialog.anchor_end:dialog.anchor=''
    if line.reason and (line.reason!='일부 청취 불명' or end-start>3.0):
        if end-start>1.6:dialog.anchor=''
        return ''
    if _TIME.search(text) and not _COST.search(text):dialog.anchor=''
    old=dialog.anchor
    if _COST.search(text) and not _TIME.search(text):
        dialog.anchor='お金'
    elif PERIOD.search(text) or '保障期間' in text:
        dialog.anchor='保証期間'
    elif not _ACK.fullmatch(text):dialog.anchor=''
    if dialog.anchor and not _ACK.fullmatch(text):
        dialog.anchor_at=start
        dialog.anchor_end=end+6.
    if old=='お金' and 'かかるの' in text and re.search('そっから|そこから|そんなに|あの時',text):return old
    if old=='お金' and re.fullmatch(r'(?:(?:それ|いくら|そんなに|けっこう|そっから|すごく|ちょっと|本当に)[、 ]*)?(?:[掛か]かる|かかって)(?:のって|のか|って|んだ|の|んだね|のよ|んですね|なんて|ね|よ)?[。!?！？…]*',text):
        return old
    if old=='保証期間' and re.search('切れな|着れな|アウト|[ヶかカ]月|期限|対象外',text):
        return old
    return ''

def reported_clause(text):
    return bool(re.search(r'(?:っていう|って言う|という|と言う)$',text)
                and not re.search(r'なんて|何て|何と|どうやって|誰が|名前を|そうやって',text))

def nominalize(t):
    """An unfinished attributive clause does not assert a reported fact."""
    return re.sub(r'(다|라)고 (?:한다|해요|했어|해|합니다|했어요|했다)([.。… ]*)$',r'\1는…',t)
