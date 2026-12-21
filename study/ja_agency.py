"""Directions of lending and reported instructions. Work on complete clauses.
A past denial and an expression of regret do not have the same events.
A sender, the source of an instruction and its recipient need not coincide.
"""
import re
from ja_pragmatics import _PEOPLE,choice
from ja_dialog import audit,wrap

PERSON={**_PEOPLE,'妹':'여동생','弟':'남동생','妹の友達':'여동생 친구','弟の友達':'남동생 친구','友人':'친구','親友':'친한 친구',
    '上の人':'윗사람','担任':'담임 선생님','係長':'계장님','社長':'사장님','課長':'과장님','部長':'부장님','店長':'점장님',
    '先方':'상대방','相手':'상대','後輩':'후배','あの先生':'그 선생님','客':'손님','お客さん':'손님','あの店':'그 가게','会社':'회사',
    'お母さん':'엄마','お父さん':'아빠','祖母':'할머니','祖父':'할아버지','おばあちゃん':'할머니','おじいちゃん':'할아버지'}
WHO=choice(PERSON)
def agent(s):
    if s=='너':return '네가'
    return s+('이' if (ord(s[-1])-44032)%28 else '가')
def dat(s):
    return s+('에' if s in ('회사','그 가게') else '께' if s.endswith(('님','분')) else '한테')
def patient(s):
    return s+('을' if (ord(s[-1])-44032)%28 else '를')
def regret(t,q):
    if q:return ''
    m=re.fullmatch(r'(?:もう|やっぱり|あー|ああ)?('+WHO+r')(にだけは|には|に)(こんなこと|そんなこと|あんなこと|こんな話|そんな話)?(言う|いう|話す|連絡する|電話する|聞く|頼む|お願いする|教える|見せる|渡す|貸す|送る|相談する|打ち明ける|教えてあげる|話しておく|知らせる|聞かせる)んじゃなかった(な|なあ|なぁ|よ|よな|です|ですね)?',t)
    if not m:return ''
    who,part,obj,v,end=m.groups()
    subj=PERSON[who]
    if subj in ('너','당신') and end and 'です' in end:return ''
    action={'言う':'말하','いう':'말하','話す':'얘기하','連絡する':'연락하','電話する':'전화하','聞く':'물어보','頼む':'부탁하',
        'お願いする':'부탁하','教える':'알려 주','教えてあげる':'알려 주','見せる':'보여 주','渡す':'건네','送る':'보내','貸す':'빌려주',
        '相談する':'상담하','打ち明ける':'털어놓','話しておく':'얘기해 두','知らせる':'알리','聞かせる':'들려주'}[v]
    if obj:
        if v not in ('言う','いう','話す','聞く','頼む','お願いする','教える','相談する','打ち明ける'):return ''
        if v in ('言う','いう','話す'):
            thing='말' if '言' in v or v=='いう' else '얘기'
            action='하'
        else:thing='걸'
        obj=('이런 ' if obj.startswith('こ') else '그런 ')+thing+' '
    lead=dat(subj)+{'にだけは':'만큼은 ','には':'는 ','に':' '}[part]
    tail='말 걸 그랬어요.' if end and 'です' in end else '말걸…' if end in ('な','なあ','なぁ') else '말 걸 그랬어.'
    return lead+(obj or '')+action+'지 '+tail

TASKS={'送ら':'보내','出さ':'내','返さ':'돌려주','行か':'가','書か':'쓰','来':'오','持って来':'가져오','持ってこ':'가져오',
       '持っていか':'가져가','持って行か':'가져가','払わ':'내','言わ':'말하','待た':'기다리','読ま':'읽','買わ':'사',
       '連絡し':'연락하','教え':'알려 주','電話し':'전화하','提出し':'제출하','返信し':'답장하','参加し':'참석하',
       '作ら':'만들','急が':'서두르','届け':'갖다 주','渡さ':'건네','見せ':'보여 주','使わ':'쓰','書き直さ':'다시 쓰'}
WHEN={'今日':'오늘','明日':'내일','昨日':'어제','今週':'이번 주','来週':'다음 주','今月':'이번 달','今すぐ':'지금 바로',
      '今':'지금','今度':'이번','来月':'다음 달','今夜':'오늘 밤','朝':'아침','明後日':'모레','明日の朝':'내일 아침','明日の昼':'내일 낮'}
ITEM={'お金':'돈','資料':'자료','プリント':'유인물','返事':'답장','メール':'메일','書類':'서류','レポート':'보고서',
      'メッセージ':'메시지','荷物':'짐','写真':'사진','手紙':'편지','原稿':'원고','見積もり':'견적서','答案':'답안지','宿題':'숙제'}
def instructions(t,q):
    if q:return ''
    m=re.fullmatch(r'(?:('+WHO+r')(からは|から|には|に))?(?:('+choice(WHEN)+r')(までに|は|に)?)?(?:('+choice(ITEM)+r')(は|を|なら)?)?('+choice(TASKS)+r')なくて(?:も)?(?:いい|良い)(って|と)(言われ|言っ|言い|伝え|聞い|いわれ|いっ)(た|ました|たよ|たんです|たんだ|たけど|たんだけど|たんですけど|たの|たんだよ|たんですけどね|たんだよね)',t)
    if not m:return ''
    who,p,day,w,item,part,task,quot,verb,end=m.groups()
    # 言われ is passive, but 言いました is active.
    passive=verb in ('言われ','いわれ')
    if who and p.startswith('から') and not (passive or verb=='聞い'):return ''
    if who and not p.startswith('から') and passive:return ''
    if (verb in ('言っ','いっ') and end=='ました') or (verb=='言い' and end!='ました'):return ''
    honor=bool(who and PERSON[who].endswith(('님','분')) and passive)
    polite=end=='ました' or 'です' in end
    if who and polite and PERSON[who] in ('너','당신'):return ''
    head=''
    if who:
        person=PERSON[who]
        if passive:
            if honor:head=person+('께서는 ' if p.endswith('は') else '께서 ')
            elif p.endswith('は'):head=person+('은 ' if (ord(person[-1])-44032)%28 else '는 ')
            else:head=agent(person)+' '
        else:head=dat(person)+('는 ' if p.endswith('は') else ' ')
    at=(WHEN[day]+{'までに':'까지','は':'은' if (ord(WHEN[day][-1])-44032)%28 else '는','に':'에' if day not in ('今日','明日','明後日','昨日') else '',None:''}[w]+' ') if day else ''
    if not w and day in ('昨日','今度'):return ''
    if day in ('今','今すぐ') and w in ('までに','に'):return ''
    obj=''
    if item:
        word=ITEM[item]
        obj=(word+('은' if (ord(word[-1])-44032)%28 else '는') if part=='は' else word+'라면' if part=='なら' and not (ord(word[-1])-44032)%28 else word+'이라면' if part=='なら' else patient(word))+' '
    stem=TASKS[task]
    pred=stem+'지 않아도 된다고 '
    saying='하셨' if honor else '했' if passive or verb in ('言っ','いっ','言い') else '전했' if verb=='伝え' else '들었'
    if not who and passive:saying='들었'
    tail='는데요…' if 'けど' in end and polite else '는데…' if 'けど' in end else '어요.' if polite else '어.'
    return head+at+obj+pred+saying+tail

def loan(t,q):
    if q:return ''
    m=re.fullmatch(r'(?:(昨日|先週|この前|さっき))?('+WHO+r')(?:から|に)借りた(?:物|もの|やつ|の)(?:を)?(また|又|さらに)?(?:ほかの人|他の人|別の人)?に?貸し(た|ました|ちゃった|ちゃったんだ|ちゃったの|ちゃいました|てしまった|てしまいました)(よ|んだ|んです)?',t)
    if m:
        when,person,again,v,e=m.groups()
        extra=re.search(r'ほかの人|他の人|別の人',t)
        if not (again or extra):return ''
        if not extra and 'に貸し' in t:return ''
        if extra and not re.search('人に貸し',t):return ''
        if e and v.endswith(('だ','の','たんだ')):return ''
        opening={None:'','昨日':'어제 ','先週':'지난주에 ','この前':'저번에 ','さっき':'아까 '}[when]
        return (opening+dat(PERSON[person])+' 빌린 걸 '+('다른 사람한테 ' if extra else '')+
            ('또 ' if again else '')+('빌려줘 버렸' if 'しま' in v or 'ちゃ' in v else '빌려줬')+('어요.' if 'ました' in v or e=='んです' else '어.'))
    m=re.fullmatch(r'(?:(まだ|もう))?(貸した)(?:まま|っきり)(?:で)?(?:まだ|全然)?(返って(?:き|来)てない|返って(?:き|来)ていない|戻って(?:き|来)てない|返してもらってない)(じゃん|じゃない|んだ|んだけど|よ|よね|のよ|んだよ|んだよね|んです|んですけど)?',t)
    if m:
        return '빌려준 거 아직 못 돌려받'+{None:'았어.', 'じゃん':'았잖아.', 'んだけど':'았는데…','じゃない':'았잖아.',
            'んです':'았어요.','んですけど':'았는데요…','よね':'았지.','んだよね':'았거든.'}.get(m[4],'았어.')
    return ''

DEST={'ここ':'여기','そこ':'거기','あそこ':'저기','うち':'집','家':'집','自宅':'집','ご自宅':'댁','マンション':'아파트','実家':'본가',
      '駅':'역','駅前':'역 앞','ホテル':'호텔','会社':'회사','学校':'학교','入口':'입구','入り口':'입구','空港':'공항','バス停':'버스 정류장','病院':'병원'}
def travel(t,q,prev):
    if not q:
        m=re.fullmatch(r'(悪いけど|ごめん|ごめんね|じゃあ|お先に|ちょっと悪いけど|すまないけど)?(私(?:が|は)|僕(?:は|が)|俺(?:は|が))?(?:もう)?先に(帰る|行く|入る|始める|寝る|食べる|出る)(よ|ね|から|からね|からな|けど|よね|わ|ぞ|な)?',t)
        if m and (m[1] or m[2] or m[4] in ('よ','ね','から','からね','わ','ぞ')) and m[1]!='お先に' and m[4]!='よね':
            pre={None:'','悪いけど':'미안한데 ','ごめん':'미안해. ','ちょっと悪いけど':'미안한데 ','すまないけど':'미안한데 ',
                'ごめんね':'미안해. ','じゃあ':'그럼 '}[m[1]]
            do={'帰る':'들어갈','行く':'갈','入る':'들어갈','始める':'시작할','食べる':'먹을','寝る':'잘','出る':'나갈'}[m[3]]
            if m[4]=='けど':return ''
            return pre+('내가 ' if m[2] and m[2].endswith('が') else '난 ' if m[2] else '')+'먼저 '+do+(' 테니까…' if m[4] in ('から','からね','からな') else '게.')

    m=re.fullmatch(r'('+choice(DEST)+r')まで(迎えに)(?:きて|来て)(?:もら|貰)っ(た|たんだ|たんです|たよ|たの|たのよ|たけど|たんだけど|たんですけど|たんだよね)',t)
    if m and not q:
        verb='와 줬' if 'です' not in m[3] else '와 주셨'
        tail='는데요…' if m[3]=='たんですけど' else '는데…' if 'けど' in m[3] else '어요.' if 'です' in m[3] else '어.'
        return DEST[m[1]]+'까지 마중 '+verb+tail
    if not q:
        m=re.fullmatch(r'(悪いけど|ごめん|ごめんね|じゃあ|ちょっと悪いけど|すまないけど|急いでるなら|遅くなるから|遅くなりそうだから)?(先に|先|もう先に)(帰っ|行っ|入っ|始め|寝|食べ|飲ん|並ん|出|乗っ)(てて|ておいて|といて|でて|でおいて|どいて)(ね|よ|くれ|ください|くださいね|くれる)?',t)
        if m and not m[5]=='くれる' and ((m[3] in ('飲ん','並ん'))==(m[4][0] in 'でど')) and not (m[3].endswith('っ') and m[4]=='といて'):
            intro={None:'','悪いけど':'미안한데 ','ごめん':'미안해. ','ちょっと悪いけど':'미안한데 ','すまないけど':'미안한데 ',
                'ごめんね':'미안해. ','じゃあ':'그럼 ','急いでるなら':'급하면 ','遅くなるから':'늦을 테니까 ','遅くなりそうだから':'늦어질 것 같으니까 '}[m[1]]
            if m[3] in ('帰っ','行っ','入っ','出','乗っ','寝','並ん'):
                v={'帰っ':'들어가','行っ':'가','入っ':'들어가','出':'나가','乗っ':'타','寝':'자','並ん':'줄 서'}[m[3]]
                cmd=v+' 있어'
            else:cmd={'始め':'시작해','食べ':'먹어','飲ん':'마셔'}[m[3]]
            pol=m[5] and 'ください' in m[5]
            if pol and m[1] not in (None,'じゃあ'):return ''
            return intro+'먼저 '+cmd+(' 주세요.' if pol else ' 줘.' if m[5]=='くれ' else '.')
    m=re.fullmatch(r'('+choice(DEST)+r')までお送りしましょうか',t)
    if m and m[1] in ('ご自宅','駅前','駅','ホテル','家','空港','バス停','マンション'):
        if re.search(r'商品|住所|宅配|配送|宅急便|発送|荷物|郵|配達|送付|写真|書類|メール|伝票|お届け|プレゼント|買い物|資料|購入|お土産|おみやげ|手紙|贈|店員|注文|商品|客|書留',prev):return ''
        if m[1]=='ご自宅' and not re.search(r'車|遅く|暗|送っ|歩|酔|帰|終電|タクシー|駅|迎え|バス|乗っ|足元|歩い|一人',prev):return ''
        return DEST[m[1]]+'까지 모셔다 드릴까요?'
    return ''

def opinion(t,q):
    if q:return ''
    m=re.fullmatch(r'(もう|今すぐ|今日|明日|急に|どうしても|やっぱり|結局)?(帰ら|行か|来|言わ|見|買わ|払わ|出|やら|借り|待た|手伝わ|働か|し|連絡し|会わ|受け|受け取ら|乗ら|話さ|謝ら)(?:なくちゃ|なきゃ|なければ|なくては)(?:いけ|なら|行け)なくなっ(た|たんだ|たんです|たの|たんだよ|たよ|たけど|たんだけど|たんですけど)',t)
    if m:
        pre={None:'','もう':'이제 ','今すぐ':'지금 당장 ','今日':'오늘 ','明日':'내일 ','急に':'갑자기 ','どうしても':'꼭 ','やっぱり':'역시 ','結局':'결국 '}[m[1]]
        act={'帰ら':'돌아가','行か':'가','来':'와','言わ':'말해','見':'봐','買わ':'사','払わ':'내','出':'나가','やら':'해','待た':'기다려',
            '借り':'빌려','手伝わ':'도와','働か':'일해','し':'해','連絡し':'연락해','会わ':'만나','受け':'받아','受け取ら':'받아','乗ら':'타','話さ':'얘기해','謝ら':'사과해'}[m[2]]
        return pre+act+'야 하게 됐'+('는데요…' if m[3]=='たんですけど' else '는데…' if 'けど' in m[3] else '어요.' if 'です' in m[3] else '어.')
    return ''

def render(src,prev,terms):
    if not src or len(src)>64 or re.search(r'[「」『』【】…<>／\n\[\]]|[.。!?！？].+',src.rstrip('!?！？。.')) or any(k in src for k,v in terms):return
    t=re.sub(r'[、, \t]','',src.rstrip('!?！？。.'))
    q=bool(re.search('[?？]',src))
    value=range_of_time(src) if not q else ''
    if not value:value=regret(t,q) or instructions(t,q) or loan(t,q) or travel(t,q,prev) or opinion(t,q)
    if not value:value=colloquial(t,q,prev) or task_report(t,q)
    if value and not audit(src,value,terms):return wrap(value)


def colloquial(t,q,prev):
    # The verb 取る depends on what is being taken. Only infer a booking
    # from an explicit reservation cue, never from 名前 alone.
    m=re.fullmatch(r'(私|僕|俺|あたし|彼|彼女|君|あなた|自分)の名前で(?:ちゃんと)?(?:取っ|とっ)てくれた(んだっけ|っけ|の|よね|んだよね)',t)
    if m and re.search('予約|席の予約|予約席|予約名|予約した|予約して|予約取っ',prev) and not re.search('予約じゃ|予約では|予約を?取り消|キャンセル|別の|じゃなく|映画の|チケット|券|連絡',prev):
        name={'私':'내','僕':'내','俺':'내','あたし':'내','彼':'그 사람','彼女':'그 사람','君':'네','あなた':'당신','自分':'자기'}[m[1]]
        if name=='자기':return ''
        return name+' 이름으로 '+('제대로 ' if 'ちゃんと' in t else '')+'예약해 준 '+('거 맞지?' if m[2].endswith('よね') else '거야?' if m[2]=='の' else '거였지?')
    if q and not re.search('(?:です|でしょう)か$',t):return ''
    m=re.fullmatch(r'(誰か|だれか|誰かさん)(?:に)(名前を)?呼ばれた(?:ような|気がするような)気が(した|して|してさ|したんだ|したんです|したんだけど|したんですけど|してね)',t)
    if m and m[1]!='誰かさん' and not re.search(r'会社|上司|呼び出|案内|招待|社長|警察|来て|行って',prev):
        return '누가 '+('이름을 ' if m[2] else '')+'부른 것 같'+{'した':'았어.','して':'아서…','してさ':'아서 말이야.','したんだ':'았거든.',
            'したんです':'았어요.','したんだけど':'았는데…','したんですけど':'았는데요…','してね':'아서…'}[m[3]]
    m=re.fullmatch(r'(もう少し|もうちょっと|少し|ちょっと|もう少しだけ|もう一つ|一口)(?:だけ)?(?:いただいても|頂いても)(?:いい|良い)(?:です|でしょう)か',t)
    if m:
        quant={'もう少し':'조금 더','もうちょっと':'조금 더','少し':'조금','ちょっと':'조금','もう少しだけ':'조금만 더','もう一つ':'하나 더','一口':'한 입'}[m[1]]
        return quant+(' 먹어도 될까요?' if m[1]=='一口' else ' 받아도 될까요?')
    m=re.fullmatch(r'(何年|数年|何日|数日|何ヶ月|何か月|何カ月|何週間|何時間|何分|何秒)(か)?(?:たっ|経っ)てから(かな|かなあ|かなぁ|だと思う|だと思います|だったかな|かもしれない|だったかも|でしょうか)',t)
    if m and (m[2] or m[1].startswith('数')):
        count={'何年':'몇 년','数年':'몇 년','何日':'며칠','数日':'며칠','何ヶ月':'몇 달','何か月':'몇 달','何カ月':'몇 달','何週間':'몇 주','何時間':'몇 시간','何分':'몇 분','何秒':'몇 초'}[m[1]]
        return count+'쯤 지나고 나서'+('였나?' if m[3] in ('かな','かなあ','かなぁ','だったかな') else '였던 것 같아요.' if m[3]=='だと思います' else '였을까요?' if m[3]=='でしょうか' else '였던 것 같아.')
    m=re.fullmatch(r'(朝|午前中|午前|お昼|昼|昼過ぎ|夕方|午後|夜|明日|明後日|来週|再来週)に(?:ずらし|変更し)て(?:いただ|頂)いた(ので|から|のでね|んです|んですが|んですけど)',t)
    if m:
        when={'朝':'아침','午前中':'오전 중','午前':'오전','お昼':'점심때','昼':'점심때','昼過ぎ':'점심 지나서','夕方':'저녁','午後':'오후','夜':'밤','明日':'내일','明後日':'모레','来週':'다음 주','再来週':'다다음 주'}[m[1]]
        if m[1]=='昼過ぎ':when='점심 이후'
        return when+('로 ' if not (ord(when[-1])-44032)%28 or (ord(when[-1])-44032)%28==8 else '으로 ')+'옮겨 주'+('셨거든요.' if m[2]=='んです' else '셨는데요…' if m[2].startswith('ん') else '셔서요…')
    if re.search('試験|テスト|入試|受かっ|合格|大学受験|不合格',prev) and re.fullmatch(r'(?:てっきり|もう)?落ちたかと思った(?:よ|わ)?',t):
        return ('당연히 ' if t.startswith('てっきり') else '')+'떨어진 줄 알았어.'
    if re.search('電話|着信|通話|コール|携帯',prev) and re.fullmatch(r'(?:だ|です)から(?:取れ|出られ|出れ)なかったんだって(?:ば|ばよ)?',t):
        # Because of だから the utterance often rebuts a complaint. Do
        # not force that interpretation where a third party is in view.
        if not re.search('誰|さん|ちゃん|君|彼|父|母|友達|友人|上司|みんな|みなさん|両親|先生',prev) and re.search('よ[。!！]*$|[?？]',prev):
            return '그러니까 못 받았다니까.' if 'ってば' in t else '그래서 못 받았다고.'
    if re.search('マイク|音声|録音|声が聞こえ|音が聞こえ',prev) and re.fullmatch('ちゃんと入ってた(?:よ|よね|んだ|の|ね)?',t):
        return '소리 잘 들어갔어.' if not t.endswith('ね') else '소리 잘 들어갔네.'
    m=re.fullmatch(r'(?:(?:あの|その|この|こないだの))?(?:余興|よきょう)(?:を)?頼まれ(た|ました|ちゃって|ちゃった|ちゃいました|たんだ|たの|たのよ|たんです|たんだけど|たんですけど)',t)
    if m and re.search('挙式|披露宴|結婚式|結婚パーティー|新婦|新郎',prev) and t.startswith(('余興','よきょう')):
        return '축하 공연을 부탁받'+('아서…' if m[1]=='ちゃって' else '았는데요…' if m[1]=='たんですけど' else '았는데…' if m[1]=='たんだけど' else '았어요.' if 'ます' in m[1] or 'ました' in m[1] or 'です' in m[1] else '았어.')
    return ''

def task_report(t,q):
    if q:return ''
    place={'職員室':'교무실','教室':'교실','学校':'학교','会社':'회사','会場':'행사장','事務所':'사무실','部屋':'방','倉庫':'창고','店':'가게',
           '自宅':'집','家':'집','部室':'동아리방','図書館':'도서관','研究室':'연구실','控室':'대기실','台所':'부엌','病院':'병원','ここ':'여기','そこ':'거기'}
    m=re.fullmatch(r'('+WHO+r')(からは|から|が)(?:('+choice(place)+r')(に|へ))?(持ってくる|持って来る|持って行く|持っていく|来る|行く|入る|置く|戻る|電話する|連絡する|連れて行く|連れてくる|連れて来る)な(?:って|と)(言ってた|言ってたよ|言ってました|言われた|言われました|言っていた|言っていました)?',t)
    if m:
        w,p,d,r,v,end=m.groups()
        if not d and v in ('入る','置く','戻る'):return ''
        if p=='が' and end and '言われ' in end:return ''
        if d and v=='置く' and r=='へ':return ''
        person=PERSON[w]
        if person in ('너','당신'):return ''
        if p=='からは':name=person+('은 ' if (ord(person[-1])-44032)%28 else '는 ')
        elif person.endswith(('님','분')):name=person+'께서 '
        else:name=agent(person)+' '
        action={'持ってくる':'가져오','持って来る':'가져오','持って行く':'가져가','持っていく':'가져가','来る':'오','行く':'가','入る':'들어가',
            '置く':'두','戻る':'돌아가','電話する':'전화하','連絡する':'연락하','連れて行く':'데려가','連れてくる':'데려오','連れて来る':'데려오'}[v]
        dest=(place[d]+'에 ') if d else ''
        return name+dest+action+'지 말라고 '+('하셨' if person.endswith(('님','분')) else '했')+('어요.' if end and 'ました' in end else '어.')
    return ''

def range_of_time(text):
    from ja_dialog import numeric
    # 下手する can be literal skill, a risk, or the long end of a range.
    # Constrain the latter by requiring a first duration and a second,
    # longer duration. Never sort or harmonize conflicting clocks.
    if len(text)>54 or not re.search('下手|へた',text):return ''
    def length(s):
        m=re.fullmatch(r'([1-9][0-9]?)(時間|分|秒)(半)?',s)
        if not m or m[3] and m[2]!='時間':return
        value=int(m[1])*{'時間':3600,'分':60,'秒':1}[m[2]]+(1800 if m[3] else 0)
        return value,m[1]+{'時間':'시간','分':'분','秒':'초'}[m[2]]+(' 반' if m[3] else '')
    src=re.sub('[、, 　]','',numeric(text).rstrip('。．.!！'))
    d=r'([1-9][0-9]?(?:時間半?|分|秒))'
    m=re.fullmatch(r'(早くて|早くても|早ければ|早けりゃ|短くて|短くても|短ければ)'+d+r'(ぐらい|くらい|ほど)?(?:で)?(?:下手|へた)(?:すると|したら|すりゃ|すれば)'+d+r'(ぐらい|くらい|ほど)?(かかる|掛かる|かかるよ|かかります|かかるよね|かかるかも|かかるんだ|かかると思う|かかると思います)?',src)
    if not m:return ''
    lo=length(m[2]);hi=length(m[4])
    if not lo or not hi or lo[0]>=hi[0]:return ''
    adj='빠르' if m[1].startswith('早') else '짧으'
    head=('빨라도 ' if adj=='빠르' else '짧아도 ') if m[1].endswith('ても') else ('빠르면 ' if adj=='빠르' else '짧으면 ')
    tail={None:'.','かかる':'은 걸려.','掛かる':'은 걸려.','かかるよ':'은 걸려.','かかります':'은 걸려요.',
          'かかるよね':'은 걸리지.','かかるかも':'은 걸릴지도 몰라.','かかるんだ':'은 걸리거든.',
          'かかると思う':'은 걸릴 것 같아.','かかると思います':'은 걸릴 것 같아요.'}[m[6]]
    if m[6] and (m[5] or not (ord(hi[1][-1])-0xac00)%28):tail='는'+tail[1:]
    return head+lo[1]+(' 정도' if m[3] else '')+', 길면 '+hi[1]+(' 정도' if m[5] else '')+tail
