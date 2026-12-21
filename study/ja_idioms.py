"""Context-sensitive colloquialisms and quotations. A full utterance
must support the idiomatic reading. A fragment or a contradictory object
goes back to the translator, not to a substring substitution."""
import re
from ja_verbs import NEG, root_and_prefix

def terminal(src):
    if not src or len(src)>72 or re.search(r'[【\[\]】<>…／「」『』\r\n\d]',src):return ''
    text=re.sub(r'[\s、,]','',src)
    t=text.rstrip('。.!！?？')
    if re.search('[。.!！?？]',t):return ''
    question=bool(re.search(r'[?？]',text[len(t):]))
    return t,question

def together(t,q):
    # 付き合う alone may mean dating. A concrete activity or explicitly
    # limited occasion plus a thank-you licenses the accompanying reading.
    if q:return ''
    m=re.fullmatch(r'(今日|今夜|昨日|この前|さっき|遅くまで|最後まで|朝まで|わざわざ)?(は)?(?:私の|僕の|俺の)?(?:(買い物|買物|練習|仕事|相談|話|おしゃべり|散歩|食事|飲み|雑談|お願い|愚痴|わがまま|我儘|用事|残業|勉強)に)?(付き合|つきあ|付きあ)って(くれて|くださって|いただいて|頂いて)(本当に|ほんとに|どうも)?(ありがとう|ありがと|助かった|助かりました)(ね|な|ございます|ございました|よ)?',t)
    if not m:return ''
    a,wa,b,_,form,amp,thanks,tail=m.groups()
    if not a and not b or wa and not a:return ''
    if not a and b in ('仕事','練習') and 'の' in t:return ''
    if not b and re.search('私の|僕の|俺の',t):return ''
    if not b and a not in ('今日','今夜','昨日','この前','さっき','遅くまで','最後まで','朝まで'):return ''
    when={None:'','今日':'오늘','今夜':'오늘 밤','昨日':'어제','この前':'지난번에','さっき':'아까',
          '朝まで':'아침까지','遅くまで':'늦게까지','最後まで':'끝까지','わざわざ':'일부러'}[a]
    phrase={None:'함께해','買い物':'같이 장 봐','買物':'같이 장 봐','練習':'같이 연습해',
            '仕事':'일을 도와','相談':'고민을 들어','話':'얘기를 들어','おしゃべり':'같이 수다 떨어',
            '散歩':'같이 산책해','食事':'같이 밥 먹어','飲み':'술자리에 함께해','雑談':'얘기 상대가 돼',
            'お願い':'부탁을 들어','愚痴':'푸념을 들어','わがまま':'어리광을 받아','我儘':'어리광을 받아',
            '用事':'볼일 보러 같이 가','残業':'같이 야근해','勉強':'같이 공부해'}[b]
    honor=form!='くれて'
    polite=tail in ('ございます','ございました') or thanks=='助かりました'
    if thanks.startswith('助か'):end='큰 도움이 됐어요.' if polite else '큰 도움이 됐어.'
    elif polite:end='감사합니다.' if tail=='ございます' else '감사했어요.'
    else:end='고마워.'
    return (when+' ' if when else '')+phrase+(' 주셔서 ' if honor else ' 줘서 ')+('정말 ' if amp else '')+end

def mutual(t,q):
    if q:return ''
    m=re.fullmatch(r'(困った|大変な|つらい|辛い|苦しい|こういう|そんな|こういった|いざという)(?:時|とき)(?:には|は)?(?:お互い様|お互いさま|おたがいさま)(だよ|だから|だからね|だし|ですよ|です|だね|ですね|ですから|ですからね|なんだから|だろ|じゃん)?',t)
    if m:
        when={'困った':'어려울','大変な':'힘들','つらい':'힘들','辛い':'힘들','苦しい':'힘들','こういう':'이럴',
              'そんな':'그럴','こういった':'이럴','いざという':'급할'}[m[1]]
        return when+' 땐 서로 돕는 '+('거죠.' if m[2] and 'です' in m[2] else '거잖아.' if m[2] in ('なんだから','じゃん','だからね') else '거야.')
    m=re.fullmatch(r'(?:なに|何|なんで|どうして)?(?:そんなに|今更|いまさら)?遠慮して(?:るの|んの|いるの|るんだ|んだ|るんだよ|んねん|るんですか|るのよ)(?:もう)?(?:水くさい|水臭い|みずくさい)(な|なあ|なぁ|じゃない|よ|ぞ|ですよ|ですね|です|ね|わ)?',t)
    if m:
        return '왜 그렇게 사양하세요? 우리 사이에 섭섭하게요.' if 'です' in t else '왜 그렇게 사양해? 우리 사이에 섭섭하게.'
    # 間に合う is normally about timing. In a polite decline, it means
    # that the listener already has enough, not that they have arrived.
    m=re.fullmatch(r'(?:いえ|いや|いいえ)?(もう|十分|今は|うちは|あいにく|すでに|既に|今のところ)?(?:間に合って|間にあって)(います|ます|おります|いる|る)(ので|から)(?:もう)?(結構です|結構ですから|結構|いりません|要りません|必要ありません|いらないです|大丈夫です)',t)
    if m:
        first={'今は':'지금은 ','うちは':'저희는 ','あいにく':'','今のところ':'지금은 '}.get(m[1],'')
        a='필요 없어요.' if m[4] in ('いりません','要りません','必要ありません','いらないです') else '사양할게요.' if m[4]!='大丈夫です' else '괜찮아요.'
        return first+'이미 충분해서 '+a
    return ''

def pretend(t,q):
    # 見なかったことにする means to pretend, not to forget or to stop.
    m=re.fullmatch(r'(.{1,20}?)なかった(こと|事)に(してください|して下さい|してくれない|してくれる|して|してね|してほしい|してほしいです|しよう|しましょう|しました|した|します|するよ|するね|する|しておく|しとく|しておきます|してくれますか)',t)
    if not m:return ''
    r=root_and_prefix(m[1],NEG)
    if not r:return ''
    lead,row=r
    if any(z in lead for z in ('다시','같이','나한테','아직')):return ''
    phrase={'見る':'못 본','聞く':'못 들은','話す':'얘기 안 한','言う':'말 안 한','知る':'몰랐던','会う':'만나지 않은',
            '読む':'안 읽은','行く':'안 간','来る':'안 온','する':'안 한','やる':'안 한','受け取る':'못 받은','連絡する':'연락 안 한'}.get(row[0])
    if not phrase:return ''
    if q and m[3] not in ('してくれない','してくれる','してくれますか'):return ''
    ending={'してください':'해 주세요.','して下さい':'해 주세요.','してくれない':'해 줄래?','してくれる':'해 줄래?',
        'して':'해 줘.','してね':'해 줘.','してほしい':'해 줬으면 해.','してほしいです':'해 주셨으면 해요.',
        'しよう':'하자.','しましょう':'하죠.','しました':'했어요.','した':'했어.','します':'할게요.','するよ':'할게.','するね':'할게.',
        'する':'할게.','しておく':'해 둘게.','しとく':'해 둘게.','しておきます':'해 둘게요.','してくれますか':'해 주실래요?'}[m[3]]
    return lead+phrase+' 걸로 '+ending

def offers(t,q):
    m=re.fullmatch(r'(すみません|すいません|あの|申し訳ありませんが|恐れ入りますが|ごめんなさい)?(もう少し|もうちょっと|少し|ちょっと)(?:そちらに|奥に|向こうに|そっちに)?(?:詰めて|つめて)(いただけますか|頂けますか|いただけませんか|頂けませんか|もらえますか|くれますか|くれませんか|もらえませんか|もらってもいいですか|ください|下さい|くれる|くれない|もらえる|もらっていい|もらっていいですか|もらってもいい|ほしいんですが)',t)
    if m:
        if m[3] in ('ください','下さい') and q:return ''
        intro={'すみません':'죄송한데 ','すいません':'죄송한데 ','申し訳ありませんが':'죄송하지만 ',
               'あの':'저기, ','恐れ入りますが':'죄송하지만 ','ごめんなさい':'미안한데 '}.get(m[1],'')
        goal='안쪽으로 ' if '奥に' in t else '그쪽으로 ' if re.search('そちら|そっち|向こう',t) else ''
        amount='조금만 더 ' if m[2].startswith('もう') else '조금만 '
        tail='주시겠어요?' if m[3].endswith('か') else '주세요.' if m[3] in ('ください','下さい') else '주셨으면 해요.' if m[3].endswith('ですが') else '줄래?'
        return intro+goal+amount+'붙어 '+tail
    m=re.fullmatch(r'(?:ちょっと|もう少し)?(落ち着いて|一息ついて|ひと息ついて|帰って|着いて|終わって|食べて|見て|聞いて|考えて|寝て|起きて|確認して|相談して|慣れて|帰宅して|治って|元気になって)からで(いい|良い|大丈夫)(です|ですよ|よ|ですから|だから|ですか|でしょうか|かな|んだよ|んです|ですって)?',t)
    if m:
        if t.startswith(('ちょっと','もう少し')) and m[1] not in ('落ち着いて','考えて','慣れて'):return ''
        a={'落ち着いて':'진정한','一息ついて':'한숨 돌린','ひと息ついて':'한숨 돌린','帰って':'돌아간','着いて':'도착한',
           '終わって':'끝난','食べて':'먹은','見て':'본','聞いて':'들은','考えて':'생각해 본','寝て':'잔','起きて':'일어난',
           '確認して':'확인한','相談して':'상의한','慣れて':'익숙해진','帰宅して':'집에 돌아간','治って':'나은','元気になって':'기운을 차린'}[m[1]]
        if m[3]=='ですって':return ''
        prefix='조금 더 ' if t.startswith('もう少し') else '좀 ' if t.startswith('ちょっと') else ''
        tail=m[3] or ''
        if q or tail in ('ですか','でしょうか','かな'):
            end='될까요?' if tail in ('ですか','でしょうか') else '돼요?' if 'です' in tail else '될까?'
        else:end='돼요.' if 'です' in tail else '돼.'
        return prefix+a+' 다음에 해도 '+end
    return ''

def apply(src):
    item=terminal(src)
    if not item:return ''
    t,q=item
    return together(t,q) or mutual(t,q) or pretend(t,q) or offers(t,q) or casual(t,q)

def casual(t,q):
    # Reported refusal vs a question about the other person's intentions.
    m=re.fullmatch(r'(そういう|そんな|こんな|そういった|そういったような|こういう|こういった)(意味|つもり)で(言った|話した|聞いた|書いた|やった|した)(?:ん|の)(じゃない|ではない|じゃなかった|ではなかった)(の|よ|のよ|んだよ|んだ|んです|んですよ|です|から|んだから|ですから|のに)?',t)
    if m:
        pron='이런' if m[1].startswith('こ') else '그런'
        reason='뜻' if m[2]=='意味' else '의도'
        act={'言った':'말한','話した':'얘기한','聞いた':'물어본','書いた':'쓴','やった':'한','した':'한'}[m[3]]
        head=pron+' '+reason+('으로 ' if reason=='뜻' else '로 ')+act+' 게 '
        polite=bool(m[5] and 'です' in m[5])
        old=m[4].endswith('かった')
        if q and m[5] not in (None,'の','です'):return ''
        if not q and m[5] in ('んだから','から','ですから'):return head+('아니었으니까' if old else '아니니까')+('요.' if polite else '.')
        if not q and m[5]=='のに':return head+('아니었는데도…' if old else '아닌데…')
        return head+(('아니었어요' if polite else '아니었어') if old else ('아니에요' if polite else '아니야'))+('?' if q else '.')
    m=re.fullmatch(r'(それ|これ|あれ|その|この|あの)?(?:話|はなし)(?:が|は)?(?:ちょっと|少し|あまりに|あまりにも)?(?:うま|ウマ|旨)すぎ(?:ない|ません)(?:か|の|かな|でしょうか)?',t)
    if m and (q or t.endswith(('か','かな'))):
        ref={'それ':'그거, ','これ':'이거, ','あれ':'저거, ','その':'그건 ','あの':'저건 ','この':'이건 ',None:''}[m[1]]
        return ref+'너무 솔깃한 얘기 '+('아닌가요?' if 'ません' in t or t.endswith('でしょうか') else '아니야?')
    m=re.fullmatch(r'(?:うっかり|つい|いつの間にか)?(?:気が?付いたら|気が?ついたら|気づいたら|気がつくと|気づくと|気付くと|いつの間にか)(?:もう)?(寝|眠っ|寝落ちし|居眠りし|寝入っ|泣い|笑っ|忘れ|朝になっ)(?:て(?:しまっ)?|ちゃっ)(?:て)?(?:い)?(た|たんだ|たよ|ました|たんです|たの|たんだけど|てた|てました|ていた|ていました|たんだよね)',t)
    if m and not q:
        action={'寝':'잠들어','眠っ':'잠들어','寝落ちし':'잠들어','居眠りし':'졸고','寝入っ':'잠들어',
                '泣い':'울고','笑っ':'웃고','忘れ':'잊고','朝になっ':'아침이 되어'}[m[1]]
        intro='어느새 ' if m[1]=='朝になっ' else '나도 모르게 '
        return intro+action+' 있었'+('어요.' if m[2].endswith(('です','ました')) else '는데…' if m[2].endswith('けど') else '어.')
    m=re.fullmatch(r'(?:ちょっと|ほんとに|本当に|ほんまに|もう|今日は|昨日は)?(えらい|大変な|ひどい|酷い|怖い|痛い|散々な)(?:目|め)に(?:遭っ|あっ|あい|遭い)(た|たよ|たね|たな|たなあ|ました|ましたね|たわ|たんだ|たんです|たんだよ|たんだけど)',t)
    if m and not q:
        label={'えらい':'혼났','大変な':'고생했','ひどい':'호되게 당했','酷い':'호되게 당했',
               '怖い':'무서운 일을 겪었','痛い':'쓴맛을 봤','散々な':'고생했'}[m[1]]
        when='오늘은 ' if t.startswith('今日は') else '어제는 ' if t.startswith('昨日は') else ''
        if t.startswith('ちょっと'):return ''
        return when+'정말 '+label+('네요.' if m[2]=='ましたね' else '어요.' if m[2] in ('ました','たんです') else '네.' if m[2] in ('たね','たな','たなあ') else '는데…' if m[2]=='たんだけど' else '어.')
    m=re.fullmatch(r'(?:ちょっと)?(何|なに)(?:を)?(してる|している|やってる|やっている|してん|やってん)(んですか|ですか|の|んだ|だ|のよ|んだよ)(こんなところで|こんな所で|ここで|そこで|あそこで|こんな時間に|こんな夜中に|今頃|今ごろ|こんな朝早く)',t)
    if m:
        intro={'こんなところで':'이런 데서','こんな所で':'이런 데서','ここで':'여기서','そこで':'거기서','あそこで':'저기서',
               'こんな時間に':'이 시간에','こんな夜中に':'이 야밤에','今頃':'이제 와서','今ごろ':'이제 와서','こんな朝早く':'이렇게 이른 아침에'}[m[4]]
        return intro+(' 뭐 하세요?' if 'です' in m[3] else ' 뭐 하는 거야?')
    return ''