"""Context-limited rendering of common conversational Japanese.
Only the source text supplies quantities and arguments. Do not extend a
scene solely from the current system's guess at a person or a place."""
import re
from ja_dialog import numeric,number_ok,wrap,audit

def neat(t):
    return re.sub(r'[、, \t]','',t.strip(' 。…'))

def approved(t,k,terms):
    return bool(k and not any(z in t for z,_ in terms) and number_ok(t,k) and not audit(t,k,terms))

def benefit(src,local):
    """Do not turn a past benefit or a reported promise into a request."""
    t=neat(src)
    m=re.fullmatch(r'(?:もう)?(でも|だから|それで)?(?:まあ)?(しょうがない|仕方がない|どうしようもない|仕方ない)?(から|ので)?(基板|電子基板|基盤|バッテリー|画面|液晶|部品|鍵|ドア|窓|パンク|時計|自転車|車|タイヤ|エアコン|パソコン|冷蔵庫|洗濯機|携帯|スマホ|電池)を(直して|修理して|交換して|取り替えて|点検して|見て)(頂いて|いただいて|もらって|頂きました|いただきました|もらった|もらいました|もらったんだ)(んです|んだ|ね|さ)?',t)
    if m:
        start,why,rel,noun,verb,tense,end=m.groups()
        if bool(why)!=bool(rel):return ''
        if noun=='基盤' and not local:return ''
        if not why and not start and tense.endswith('て') and not end:return ''
        start={None:'','でも':'그래도 ','だから':'그래서 ','それで':'그래서 '}[start]
        why=('어쩔 수 없어서 ' if rel=='ので' else '어쩔 수 없으니까 ') if why else ''
        noun={'基板':'기판','電子基板':'기판','基盤':'기판','バッテリー':'배터리','画面':'화면','液晶':'액정','部品':'부품','鍵':'열쇠','ドア':'문','窓':'창문','パンク':'펑크','時計':'시계','自転車':'자전거','車':'차','タイヤ':'타이어','エアコン':'에어컨','パソコン':'컴퓨터','冷蔵庫':'냉장고','洗濯機':'세탁기','携帯':'휴대폰','スマホ':'스마트폰','電池':'건전지'}[noun]
        how={'直して':'수리','修理して':'수리','交換して':'교체','取り替えて':'교체','点検して':'점검','見て':'점검'}[verb]
        tail='받고…' if tense.endswith('て') else ('받았어요.' if tense.endswith('ました') else '받았어.')
        return start+why+noun+('을 ' if (ord(noun[-1])-44032)%28 else '를 ')+how+tail
    m=re.fullmatch(r'(今回|今日|今度|この日|この件)(だけ|に限って)(は)?(?:ちょっと)?(特別に|例外で)?(無償|無料|有料|有償)で(?:も)?(交換|修理|返品|対応|返金|再発行|再送|配達)させて(?:頂|いただ)きます(?:って|と)言ってくれた(んだ|の|よ|んです)?',t)
    if m:
        a,_,_,rare,cost,kind,tail=m.groups()
        limit={'今回':'이번','今日':'오늘','今度':'이번','この日':'이날','この件':'이 건'}[a]+'만 '
        why=('특별히 ' if rare=='特別に' else '예외적으로 ') if rare else ''
        price='무상으로 ' if cost in ('無償','無料') else '유상으로 '
        what={'交換':'교환','修理':'수리','返品':'반품 처리','対応':'처리','返金':'환불','再発行':'재발급','再送':'재발송','配達':'배달'}[kind]
        return limit+why+price+what+'해 주겠다고 했'+('어요.' if tail=='んです' else '어.')
    if local or '基板' in t:
        m=re.fullmatch(r'(?:で|それで)?(違う|別の)?(メーカー|業者|担当者|技術者)(?:さん)?(?:を|で|やって)?(?:呼んだら|読んだら)(?:電子)?(基板|基盤)が(?:壊れ|故障し)て(?:い)?ます(?:って|と)言われて',t)
        if m:
            if '読んだら' in t and (not local or 'メーカー' not in t):return ''
            whom={'メーカー':'제조사 직원','業者':'업체 직원','担当者':'담당자','技術者':'기술자'}[m[2]]
            return ('다른 ' if m[1] else '')+whom+('을 ' if (ord(whom[-1])-44032)%28 else '를 ')+'불렀더니 기판이 고장 났대서…'
    m=re.fullmatch(r'(?:もう)?(?:埒|らち)(?:が)?(?:明|あ)か(?:ない|へん)(?:から|ので)(?:まあ)?(メーカー|お店|業者|担当者|技術者|係員|係の人|店員)(?:さん)?を?呼んだら',t)
    if m:
        noun={'メーカー':'제조사 직원','お店':'가게 직원','業者':'업체 직원','担当者':'담당자','技術者':'기술자','係員':'직원','係の人':'담당자','店員':'점원'}[m[1]]
        return '도무지 해결이 안 돼서 '+noun+('을 ' if (ord(noun[-1])-44032)%28 else '를 ')+'불렀더니…'
    return ''

def period(t,topic=''):
    t=numeric(neat(t)).replace('保障期間','保証期間')
    m=re.fullmatch(r'(?:で|まあ|でまあ)?(今回|今度|今日|明日|昨日)?(?:は)?(?:なんか)?(ギリギリ|ぎりぎり)?(保証期間|有効期限|契約期間|賞味期限|消費期限|申込期限|期限)(?:が|は|まで|に)(あと|もう)?([1-9]\d?)([ヶかカケ]月|日間|週間|時間)(早かったら|早ければ|遅かったら|遅ければ)',t)
    if m:
        when,close,p,more,n,u,dir=m.groups()
        a={None:'','今回':'이번엔 ','今度':'이번엔 ','今日':'오늘은 ','明日':'내일은 ','昨日':'어제는 '}[when]
        what={'保証期間':'보증 기간','契約期間':'계약 기간','有効期限':'유효 기간','賞味期限':'품질유지기한','消費期限':'소비 기한','申込期限':'신청 기한','期限':'기한'}[p]
        length={'時間':'시간','週間':'주','日間':'일'}.get(u,'개월')
        lead=a+what+'이 '+('아슬아슬했어. ' if close else '')
        if u.endswith('月') and n=='1':num='한 달'
        else:num=n+length
        return lead+num+('만 더 ' if more else ' ')+('빨랐다면…' if dir.startswith('早') else '늦었다면…')
    if topic and re.search('保証|期限|期間|車検',topic):
        m=re.fullmatch(r'(?:切|着)れなかった(?:んです|んだ)?けど(?:もう|あと)?([1-9]\d?)([ヶかケカ]月|日間|週間|時間)?',t)
        if m and m[2]:
            num=('한 달' if m[2].endswith('月') and m[1]=='1' else m[1]+{'時間':'시간','週間':'주','日間':'일'}.get(m[2],'개월'))
            return '만료되지 않았을 텐데, '+num+'…'
    return ''

def ambient(t):
    t=numeric(neat(t)).replace('...','…')
    m=re.fullmatch(r'(暑|熱|寒|冷た)すぎる(?:ような)?気がする(?:から|ので)(?:ちょっと|少し)?(\d{1,2})度(ぐらい|くらい|ほど)?まで(一度|一回)?(下げ|上げ)よう(?:。…|。|…)?(冷たい|温かい|暖かい|熱い|涼しい)風(?:は|が)出て(?:い)?る気がするけど',t)
    if m:
        start={'暑':'더운','熱':'뜨거운','寒':'추운','冷た':'차가운'}[m[1]]
        air={'冷たい':'찬','温かい':'따뜻한','暖かい':'따뜻한','熱い':'뜨거운','涼しい':'시원한'}[m[6]]
        n=m[2]+'도'+('쯤' if m[3] else '')
        return '너무 '+start+' 것 같으니 '+('일단 ' if m[4] else '')+n+'까지 '+('내리자.' if m[5]=='下げ' else '올리자.')+'\n…'+air+' 바람은 나오는 것 같은데…'
    m=re.fullmatch(r'(?:しかも|それで|でも|だから)?(ちょっと|かなり|少し|だいぶ|とても|すごく)?(肌寒い|寒い|暑い|暖かい|涼しい|忙しい|大変な|多忙な)(時期|季節|時|頃|日)で(?:(暖房|冷房)を?つけても(?:なんか|何か)?)?',t)
    if m:
        how={None:'','ちょっと':'좀 ','かなり':'꽤 ','少し':'좀 ','だいぶ':'꽤 ','とても':'아주 ','すごく':'무척 '}[m[1]]
        what={'肌寒い':'쌀쌀한','寒い':'추운','暑い':'더운','暖かい':'따뜻한','涼しい':'시원한','忙しい':'바쁜','大変な':'힘든','多忙な':'바쁜'}[m[2]]
        when={'時期':'시기','季節':'계절','時':'때','頃':'때','日':'날'}[m[3]]
        s=('게다가 ' if t.startswith('しかも') else '')+how+what+' '+when+('였는데' if when in ('시기','때') else '이었는데')
        return s+(' '+('난방' if m[4]=='暖房' else '냉방')+'을 켜도' if m[4] else '')+'…'
    return ''

_COST={'受験':'입시','育児':'육아','教育':'교육','出産':'출산','結婚':'결혼','引っ越し':'이사','旅行':'여행','趣味':'취미 생활','車':'차 유지','家':'집','学費':'학비','保険':'보험료','ローン':'대출 상환'}
_STAGES={'大学':'대학','中学':'중학교','高校':'고등학교','小学校':'초등학교','幼稚園':'유치원','保育園':'어린이집','塾':'학원','大学院':'대학원','留学':'유학','学校':'학교','進学':'진학'}
def concerns(t):
    t=neat(t)
    m=re.fullmatch(r'([一-龥ぁ-ゖァ-ヶー]{1,9})貧乏に(なる|なっちゃう|なりそう)(?:みたい|みたいな|よね)?',t)
    if m and m[1] in _COST:
        word=_COST[m[1]]
        what=word+(' 때문에 ' if m[1] in ('学費','保険','ローン','家','趣味') else ' 비용 때문에 ')
        return what+('빈털터리가 되겠어.' if t.endswith(('なる','なっちゃう','よね')) else '빈털터리가 될 것 같아.')
    m=re.fullmatch(r'(?:いや|いやいや|やっぱり?)?([一-龥ぁ-ゖ]{2,6})(は|って)?大変(?:だね|なんだね|なんだ|だ|ですね)?',t)
    if m and m[1] in _STAGES:
        noun=_STAGES[m[1]]
        return noun+('은 ' if (ord(noun[-1])-44032)%28 else '는 ')+'정말 만만치 않'+('네요.' if t.endswith('ですね') else '네.')
    m=re.fullmatch(r'(?:いや|いやいや|やっぱり?|まあ)?(?:よく(?:さ)?(?:ほら)?)?(?:子育て|育児|教育)(?:で|は|だと)(?:一番|いちばん)(お金|時間|手間|費用)(?:が|の)?かか(?:る|ん)の(?:は)?(?:やっぱり?)?([一-龥ぁ-ん]{1,6})(?:だ)?(?:って|と)(?:いう|言う|いいます|言います)けど',t)
    if m and m[2] in _STAGES:
        unit={'お金':'돈이','時間':'시간이','手間':'품이','費用':'비용이'}[m[1]]
        what=_STAGES[m[2]]
        if what.endswith(('학','원','교')):what+=' 때'
        return '아이 키울 때 '+unit+' 제일 많이 드는 건\n'+what+'라고들 하잖아.'
    m=re.fullmatch(r'(?:で|それで|なんか)?(?:もし)?第([一二三四五六七八九1-9])(?:志望|希望)(?:校)?(?:とか)?(?:の(?:ほう|方))?(?:が|の|は)?(?:先に)?(?:合格)?結果が(?:先に)?出(?:ちゃったら|てしまったら|たら)(?:それも|そこも|そこにも)?(?:でも|まあ)?(?:保険|念のため)(?:として|で|に)?(?:さ)?(入学金|手付金|お金)?(?:を)?払わな(?:きゃ|くちゃ)いけない(?:でしょ|でしょう|よね)(?:[?？])?',t)
    if m:
        ordinal=m[1] if m[1].isdigit() else str('〇一二三四五六七八九'.index(m[1]))
        early='먼저 ' if '先に' in t else ''
        amount={None:'돈','入学金':'입학금','手付金':'계약금','お金':'돈'}[m[2]]
        return ordinal+'지망 결과가 '+early+'나오면\n혹시 모르니 거기도 '+amount+'을 내야 하잖아.'
    if re.fullmatch(r'(?:いや|え|ほら)?(?:なんか|何か)(?:え|えっ)?',t):return '뭐랄까…'
    m=re.fullmatch(r'(?:そう|それで|で)?(?:えっ?)?(マジ|まじ|本当|ほんと)か(?:な)?と(?:思|おも)って',t)
    if m:return '정말인가 싶어서…'
    m=re.fullmatch(r'(?:それ|これ|あれ)よりも?(?:先|さき)に',t)
    if m:return {'そ':'그','あ':'저','こ':'이'}[t[0]]+'것보다 먼저…'
    m=re.fullmatch(r'(しかも|で|それで|でも)?(?:もし)?(?:合格|入学)して(?:い)?たら(?:普通に)?(?:まあ)?(入学金|申込金|授業料|学費)(?:を)?払えば',t)
    if m:
        which='합격' if '合格' in t else '입학'
        what={'入学金':'입학금','申込金':'신청금','授業料':'수업료','学費':'학비'}[m[2]]
        return {'しかも':'게다가 ','それで':'그래서 ','で':'그래서 ','でも':'그런데 ',None:''}[m[1]]+which+'했으면 '+('그냥 ' if '普通に' in t else '')+what+('을' if what.endswith('금') else '를')+' 내면…'
    return ''

def heard_expression(t,topic,prior):
    # A time or cost may have been stated in a separate cue. If it was
    # not, preserve the ellipsis rather than supplying one from the story.
    if re.fullmatch(r'(?:いや|そっか|そうか)?(?:もう)?(?:そっ|そこ|その時)からなんだね(?:か)?かかるのって',t):
        if topic=='お金':return '벌써 그때부터 돈이 드는구나.'
        if re.search('時間|時間がかか|何日|何ヶ月|時間かか',prior) and not re.search('お金|費用|料金',prior):
            return '벌써 그때부터 시간이 걸리는구나.'
        return '그때부터 벌써 든다는 거네.'
    m=re.fullmatch(r'(?:えっ|え|あれ|あれっ)(ちょっと)?(なんか|何か)?(暑|寒|熱|厚|高|安|重|軽|苦|痛|遠)くない[？?]',t)
    if m:
        what={'暑':'덥지','寒':'춥지','熱':'뜨겁지','厚':'두껍지','高':'비싸지','安':'싸지','重':'무겁지','軽':'가볍지',
              '苦':'쓰지','痛':'아프지','遠':'멀지'}[m[3]]
        if m[3] in ('高','苦'):return ''
        return '어, '+('좀 ' if m[1] else '왠지 ' if m[2] else '')+what+' 않아?'
    m=re.fullmatch(r'(?:もう)?(めっちゃ|すごく|すごい|とても|超|ほんとに|本当に)?(凍え|冷え|暑い|寒い|眠い|怖い|熱い|しんどい|つらい|痛い)(?:る|んねん|てる)?(?:ねん|んだ|んです|よ|やん)?けど(?:みたいな|っていう|という)感じで(?:さ|ね)?(ハハ|はは|ははは|ハハハ)?',t)
    if m:
        term={'凍え':'얼어 죽겠는데','冷え':'몸이 식는데','暑い':'더운데','寒い':'추운데','眠い':'졸린데','怖い':'무서운데',
              '熱い':'뜨거운데','しんどい':'힘든데','つらい':'괴로운데','痛い':'아픈데'}[m[2]]
        return '“'+('진짜 ' if m[1] else '')+term+'?” 싶었어.'+(' 하하.' if m[3] else '')
    m=re.fullmatch(r'(いつも|普段|今朝|先月|先週|さっき|今月|去年|一昨日|昨日|今日|今年|この前)(?:は)?(ね|ねえ)',t)
    if m:
        word={'いつも':'늘','普段':'평소에','今朝':'오늘 아침에','先月':'지난달에','先週':'지난주에','さっき':'아까','今月':'이번 달에',
            '去年':'작년에','一昨日':'그저께','昨日':'어제','今日':'오늘','今年':'올해','この前':'지난번에'}[m[1]]
        return word+' 말이야.'
    return ''

def interrupted(t,local):
    m=re.fullmatch(r'(過ぎて|超えて|切れて|終わって|遅れて|済んで|変わって|間に合って)(?:い)?る(?:から|ので)…(.+)',t)
    if m:
        last=benefit(m[2],local)
        if not last:return ''
        lead={'過ぎて':'지나서','超えて':'넘어서','切れて':'끝나서','終わって':'끝나서','遅れて':'늦어서',
            '済んで':'이미 끝나서','変わって':'바뀌어서','間に合って':'제시간에 맞춰서'}[m[1]]
        return lead+'…\n'+last
    return ''

def context(src,prepared,local,topic,prior,terms):
    if not src or len(src)>100:return ''
    if any(name in src for name,_ in terms):
        from ja_supposition import literal
        return literal(src,terms)
    t=neat(src)
    if ' ／ ' in src or re.search(r'[「」『』<>【】\n]',src):return ''
    if '、' in src and '…' not in src:
        from ja_ranges import interval
        rough=interval(src,terms)
        if rough:return rough
    from ja_fragments_clock import simple as quick
    from ja_explicit_total import render as repeated
    from ja_open_clause import render as open_object
    from ja_supposition import resolve as mood
    direct=repeated(src,terms) or quick(src,terms) or open_object(src,terms) or mood(src,terms)
    if direct:return direct
    from ja_everyday_limits import resolve as limits
    story=limits(src,terms)
    if story:return story
    from ja_lessons import resolve as lessons
    from ja_conversation_topics import resolve as discussed
    detail=lessons(src,terms) or discussed(src,terms)
    if detail:return detail
    from ja_relay import resolve as relay
    from ja_exchange import resolve as exchange
    from ja_implication import resolve as hedged
    from ja_relative import translate as relative
    when=relative(src.strip('…'))
    if when:return when
    from ja_review_motion import resolve as voiced
    from ja_daily import resolve as routine
    from ja_quoted_wish import resolve as reported
    from ja_journeys import resolve as journey
    from ja_topic_speech import resolve as situate
    scene=situate(src,prior,terms)
    if scene:return scene
    structured=relay(src) or voiced(src.strip('…'),prior,terms) or journey(src) or reported(src) or routine(src) or exchange(src) or hedged(src)
    if structured and number_ok(src,structured):return structured
    from ja_repairs import render as machine
    from ja_pragmatics import resolve as pragmatic
    from ja_register import resolve as polite
    act=pragmatic(src) or polite(src)
    if act:return act
    from ja_ahead import paired_quote
    compound=paired_quote(src)
    if compound:return compound
    # A duplicated relative marker at a cut, e.g. 冷却する／する,
    # can only be reconciled with a directly repeated する.
    if t.startswith('する') and prior and not any(k in prior for k,_ in terms):
        if (re.search(r'(?:交換|換気|排気|循環|調節|制御|送風|洗浄|消毒|充電|接続|運転|冷却|固定|調整|排水|吸水|作動|回転|開閉)する(?:…)?$',prior)
                and not re.search('しない|ません|もしも|だとしたら|するな|わけでは|しなく|しなかっ|しなきゃ',prior)):
            tail=machine(t[2:])
            if tail and re.match(r'^(部分|部品|所|ところ|センサー|スイッチ|ボタン|基板)が',t[2:]):return tail
    clause=machine(src)
    if clause and number_ok(t,clause):return clause
    from ja_overlap import speech
    clause_ko=speech(t)
    if clause_ko and number_ok(t,clause_ko):return clause_ko
    if src.startswith('…'):
        back={'分かる':'알아.', 'わかる':'알아.', 'そうなのそうなの':'맞아, 맞아.', 'なるほどなるほど':'아, 그렇구나.', 'そうだねそうだね':'그러게, 그러게.', '分かる分かる':'알아, 알아.', 'そうですよねそうですよね':'그렇죠, 그렇죠.'}
        if t in back:return back[t]
        from ja_links import clause
        short=clause(t,benefit,local)
        if short and number_ok(t,short):return short
    if '…' in t and not re.search('よう。…',t):
        result=interrupted(t,local)
        return result if result and number_ok(t,result) else ''
    from ja_quotation import reported
    from ja_modals import resolve
    from ja_kansai import resolve as dialect
    from ja_requests import resolve as requests
    from ja_dialect import native_request
    from ja_perspective import resolve as stance
    from ja_speech_act import resolve as act
    from ja_surround import reading
    from ja_polarity import resolve as request_or_regret
    from ja_preparation import resolve as ready
    from ja_aspect import resolve as aspect
    from ja_comments import resolve as comment
    from ja_parties import resolve as parties
    from ja_colloquial import resolve as informal
    result=parties(src) or request_or_regret(src) or informal(src) or ready(src) or act(src) or requests(src) or stance(src) or aspect(src) or comment(src)
    if not result and '…' not in src:
        from ja_homophones import concern
        ask=bool(re.search(r'[？?]',src))
        result=reading(t.rstrip('.!?！？'),ask) or concern(t.rstrip('.!?！？'),ask)
    if not result and not re.search(r'[0-9／「」【】…\n]',src) and not re.search(r'[.。!！?？]',t.rstrip('.。!！?？')):
        result=native_request(t.rstrip('?!？！.'),bool(re.search(r'[?？][!！]*$',src)))
    if not result:result=resolve(src)
    # 二度と ... ない is idiomatic "never again". Only the structured
    # negative form qualifies, never a measured temperature or frequency.
    if (result and '다시는 ' in result and t.count('二度と')==1 and
        ('ないで' in t or 'たくない' in t or 'たくありません' in t) and number_ok(t.replace('二度と',''),result)):return result
    from ja_idioms import apply as idiom
    result=result or dialect(src) or idiom(src) or reported(t) or benefit(t,local) or period(t,topic) or ambient(t) or concerns(t) or heard_expression(t,topic,prior)
    if result:
        if not number_ok(t,result):return ''
        # The structured verbs above retain polarity, value/unit,
        # modality and direction. A Japanese negated obligation is
        # naturally positive in Korean (e.g. must pay), hence separate checks.
        return result
    if local:
        times=neat(t).replace('付けた','つけた')
        m=re.fullmatch(r'(ってことは|ということは)?同じ(タイミング|時期|頃|年|日にち)(?:に|で)?(つけ|買っ|入れ|設置し)た(やつ|もの|の)が(立て続けに|続けて|次々に|相次いで)',times)
        if m:
            when={'タイミング':'때','時期':'시기','頃':'무렵','年':'해','日にち':'날'}[m[2]]
            action={'つけ':'설치한','設置し':'설치한','買っ':'산','入れ':'들여놓은'}[m[3]]
            return ('그럼 ' if m[1] else '')+'같은 '+when+'에 '+action+' 것들이 잇따라…'
    return ''

def paired(src,local,topic,terms):
    if not src.count(' ／ ')==1 or any(key in src for key,_ in terms):return ''
    a,b=src.split(' ／ ')
    ka=context(a,a,local,topic,'',terms)
    if not ka:return ''
    kb=concerns(b)
    if local and not kb:
        m=re.fullmatch(r'([1-9]\d?)年目(ね|だね|ですね|か|だよ|です)?',numeric(b))
        if m:
            kb=m[1]+'년째'+{'ね':'네.','だね':'네.','ですね':'네요.','か':'인가?','だよ':'야.','です':'예요.',None:'.'}[m[2]]
    if not kb or not number_ok(a,ka) or not number_ok(b,kb):return ''
    if len(ka)+len(kb)>60 or '\n' in ka+kb:return ''
    return '– '+ka+'\n– '+kb

def daily(t):
    s=neat(t)
    # Avoid a literal translation of technical performance and a false
    # command in factual statements. The contrast is lexical in Japanese.
    m=re.fullmatch(r'(スペック|性能|処理速度|通信速度|回線速度)(?:が)?(上がって|良くなって|よくなって|向上して)(?:さらに|もっと)?(?:サクサク|さくさく)(動く|動きます|動くようになった|動き始めた|使える|動いている|動いてる)',s)
    if m:
        n={'スペック':'사양이','性能':'성능이','処理速度':'처리 속도가','通信速度':'통신 속도가','回線速度':'회선 속도가'}[m[1]]
        p='좋아져서' if m[1] in ('性能','スペック') else '빨라져서'
        end={'動く':'잘 돌아간다.','動きます':'잘 돌아가요.','動くようになった':'잘 돌아가게 됐다.',
            '使える':'쓸 수 있어.','動き始めた':'돌아가기 시작했어.','動いている':'돌아가고 있어.','動いてる':'돌아가고 있어.'}
        return n+' '+p+' 버벅임 없이 '+end[m[3]]
    m=re.fullmatch(r'(見だし|見出し|タイトル|冒頭|最初|一行目|サムネ|サムネイル|表紙)から(?:いきなり)?ネタバレ(?:を)?(すんな|するな|しないで|しないでよ|しないでください)[！!]*',s)
    if m:
        what={'見だし':'제목','見出し':'제목','タイトル':'제목','冒頭':'첫머리','最初':'처음','一行目':'첫 줄','サムネ':'썸네일','サムネイル':'썸네일','表紙':'표지'}[m[1]]
        return what+'부터 스포일러 하지 '+('마세요.' if m[2].endswith('ください') else '마!') 
    m=re.fullmatch(r'(好奇心|興味|素朴な疑問)(?:から|で)(質問します|聞きます|伺います|尋ねます|聞いてみた|聞いてみました)',s)
    if m:
        return ('순수하게 궁금해서 ' if m[1]=='素朴な疑問' else '궁금해서 ')+{'質問します':'질문드립니다.','聞きます':'물어봅니다.','伺います':'여쭤봅니다.','尋ねます':'여쭤봅니다.','聞いてみた':'물어봤어.','聞いてみました':'물어봤어요.'}[m[2]]
    m=re.fullmatch(r'(コロッケ|お惣菜|お総菜|パン|お菓子|ケーキ|弁当|コーヒー|果物|肉|魚)は(お店|専門店|店|市場|デパート|スーパー|商店街|コンビニ)で買うに限る([!！]*)',s)
    if m:
        what={'コロッケ':'고로케','お惣菜':'반찬','お総菜':'반찬','パン':'빵','お菓子':'과자','ケーキ':'케이크','弁当':'도시락','コーヒー':'커피','果物':'과일','肉':'고기','魚':'생선'}[m[1]]
        where={'お店':'가게','専門店':'전문점','店':'가게','市場':'시장','デパート':'백화점','スーパー':'마트','商店街':'상점가','コンビニ':'편의점'}[m[2]]
        return what+('은 ' if (ord(what[-1])-44032)%28 else '는 ')+where+'에서 사는 게 최고야'+('!' if m[3] else '.')
    return ''

def check_audio(t,ko):
    from ja_variants import unresolved
    if unresolved(t):return '[뜻 확인 필요]'
    from ja_exchange import caution
    result=caution(t,ko)
    if result:return result
    # Impossible to tell 行為的 and 好意的 apart from the sound alone.
    # Do not reinterpret an authored spelling using this acoustic test.
    if re.search(r'(?:好意|行為|後遺|厚意)的(?:直観|直感|な直観|な直感)',t):return '[뜻 확인 필요]'
    if re.fullmatch(r'(?:(?:でも|だから|もう|それで|まあ|しょうがないから|仕方がないから)+)?基盤を(?:直|修理|交換)して(?:頂|いただ)いて[。…]*',t) and not re.search('기판',ko):
        return '[뜻 확인 필요]'
    # A sentence may continue in the next subtitle. These are unresolved
    # duration fragments, not statements that a service never disconnected.
    if re.fullmatch(r'(?:切|着)れなかった(?:んです|んだ)?けど[、 ]?[一二三四五六七八九十0-9]{1,3}[ヶかカケ]月[。…]*',t) and not re.search('만료|기한|기간',ko):return '[뜻 확인 필요]'
    return ko

def fix_pair(left,right,terms):
    """Recompute only the dependent half when revisiting a held line."""
    if not 0<=right[0]-left[1]<960 or any(k in left[2]+right[2] for k,_ in terms):return False
    a,b=neat(left[2]),neat(right[2])
    u,v=left[-1],right[-1]
    if not a or not b or ' ／ ' in a+b or re.search('「|」|『|』|[?？]|【|】',a+b):return False
    from ja_overlap import refund
    if refund(left,right):return True
    if '[' in u.replace('[일부 청취 불명]','') or '[' in v and v!='[뜻 확인 필요]':return False
    if (re.search('お金|学費|料金|費用|出費|家賃|代金',a) and not re.search('時間|分間|遅|早|足りな',a+b)
           and re.search('돈|비용|요금|학비|지출|집세',u)):
        result=context(b,b,False,'お金','',terms)
        if result and '돈이 드는' in result:
            right[-1]=result
            return v!=result
    m=re.search(r'(保証期間|期限|契約期間|車検)(?:[はがまでに])*(?:あと|もう)?[一二三四五六七八九十0-9]{1,3}(?:[かヶケカ]月|週間|日間|時間)(?:早かったら|早ければ|遅かったら|遅ければ)$',a)
    if m and re.search('기간|기한|만료|보증',u):
        result=period(b,m[1])
        if result and number_ok(b,result):
            right[-1]=result
            return v!=result
    return False
