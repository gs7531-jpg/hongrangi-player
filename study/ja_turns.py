"""Bounded, productive patterns in casual Japanese dialogue.
No speaker identity or new value is inferred from the previous cue."""
import re
TRAIL=r'(?:なんか|何か|ちょっと|その|こう|あの|えっと|あのー|まあ|ほら)'
SELF={'私':'나','わたし':'나','あたし':'나','僕':'나','俺':'나','自分':'나','うち':'나','私たち':'우리','俺たち':'우리'}
EVERY={'友達':'친구','親':'부모님','親戚':'친척','親族':'친척','知り合い':'아는 사람','人':'사람','家族':'가족','同僚':'동료'}
ACTION={'家業':'가업을 이을','仕事':'일을 이어받을','本家':'집안의 대를 이을','家系':'집안의 대를 이을',
        '家名':'가문의 이름을 이을','店':'가게를 물려받을','会社':'회사를 물려받을','工場':'공장을 물려받을'}
def successor(src):
    # Beneficiary is not the agent of the succession. The preceding
    # 〜に phrase names the person who would carry it on.
    m=re.fullmatch(r'(?:こう|あの|その)?('+ '|'.join(ACTION)+r')(?:の跡)?(も|を)(?:継いで|引き継いで)(?:もらえる|貰える)じゃない(?:か|の)?(?:みたいな(?:こと|話)(?:とか)?(?:を)?(?:ね|さ)?|って|と)(?:言ってくる|言う|言ってる|言っている)('+ '|'.join(EVERY)+r')(?:とか)?(も|が)(?:いる|いるんだ|いるわけ|いるんだよ|いるのよ|いるんです|います)',src)
    if not m:return
    obj=ACTION[m[1]]
    if m[2]=='も':
        obj=re.sub(r'[을를] ', '도 ',obj,count=1)
    ask=' 수 있지 않겠냐는 '
    subject=EVERY[m[3]]
    return obj+ask+'말을 하는 '+subject+('도' if m[4]=='も' else '이' if (ord(subject[-1])-44032)%28 else '가')+(' 있어요.' if src.endswith(('ます','です')) else ' 있어.')

def agent(left,right,ko,following):
    if not right.endswith(('いる','いるんだ','いるわけ','いるのよ','いるんだよ','います','いるんです')):return
    if not successor(right) or not re.search('(?:이을|이어받을|물려받을) 수 있지 않겠냐는',following):return
    if not re.search('(?:子|子供|子ども|息子|娘|長男|長女|次男|次女|弟|妹|甥|姪)に$',left):return
    m=re.fullmatch(r'(.*?(?:아이|애|아들|딸|장남|장녀|동생|조카|둘째|첫째|자식))(?:에게|한테|이|가)',ko)
    if not m:return
    subject=m[1]
    return subject+('이' if (ord(subject[-1])-44032)%28 else '가'),following

def qualify(t):
    """Keep hesitations as hesitations, not questions or a new speaker."""
    m=re.fullmatch(r'(?:なんか|何か|で)?(?:あの|その)?(普段の生活|普段の日常生活|日々の生活|日常生活|普段|日常|家の中|仕事中|職場|学校|会社|家|外|電車の中|部屋|日本|韓国)(?:の中)?(?:だと|で(?:は|ね)?|って)(?:[、 ]?'+TRAIL+'){1,4}',t)
    if m:
        topic={'普段':'평소에는','普段の生活':'평소에는','普段の日常生活':'평소에는','日常生活':'일상생활에서는',
               '日々の生活':'평소에는','日常':'평소에는','家の中':'집에서는','家':'집에서는','仕事中':'일할 때는',
               '職場':'직장에서는','学校':'학교에서는','会社':'회사에서는','電車の中':'전철 안에서는','部屋':'방에서는',
               '外':'밖에서는','日本':'일본에서는','韓国':'한국에서는'}[m[1]]
        return topic+' 뭐랄까…'
    m=re.fullmatch(r'(?:なんか|何か|で)?(なんだろう?|何だろう?|なんていうか|なんて言うか|まあ)?(たまに|時々|ときどき|よく|結構|前に|最近)?('+'|'.join(SELF)+r')も(そういう|そういった|そんな|こういう|こういった|こんな)(日|時|とき|こと|事|経験)(?:が|も)(あって|あった|あったんだ|ある|あるんだよね|あるよ|あります|ありました|あるんです)',t)
    if m:
        pre='뭐랄까, ' if m[1] and m[1]!='まあ' else ''
        freq={'たまに':'가끔 ','時々':'가끔 ','ときどき':'가끔 ','よく':'자주 ','結構':'꽤 자주 ','前に':'전에 ','最近':'요즘 '}.get(m[2],'')
        kind={'日':'날','時':'때','とき':'때','経験':'경험'}.get(m[5],'일')
        who=SELF[m[3]]
        if m[6].endswith(('ます','ました','です')):who='저희' if who=='우리' else '저'
        part='그런 ' if m[4].startswith(('そ','そう')) else '이런 '
        end={'あって':'있어서…','あった':'있었어.','あったんだ':'있었거든.','あります':'있어요.','ありました':'있었어요.','あるんです':'있거든요.','あるんだよね':'있거든.'}.get(m[6],'있어.')
        return pre+who+'도 '+freq+part+kind+('이 ' if kind in ('날','일','경험') else '가 ')+end
    m=re.fullmatch(r'(それで|で|だから|でも|あと|それから)?(?:ね|さ)?(?:'+TRAIL+r'){1,3}(健康|安全|将来|仕事|家族|子供|子ども|勉強|生活|体|美容|節約|環境)のために(?:は|も)',t)
    if m:
        lead={'それで':'그래서 ','で':'그런데 ','だから':'그러니까 ','でも':'그런데 ','あと':'그리고 ','それから':'그리고 '}.get(m[1],'')
        word={'健康':'건강을','安全':'안전을','将来':'미래를','仕事':'일을','家族':'가족을','子供':'아이를','子ども':'아이를',
              '勉強':'공부를','生活':'생활을','体':'몸을','美容':'미용을','節約':'절약을','環境':'환경을'}[m[2]]
        return lead+word+(' 위해서도…' if t.endswith('も') else ' 위해서는…')
    return successor(t)

def frequency(src,t):
    # Limit this to an explicitly unfinished ことが clause. The speaker
    # may complete it with 多い or 少ない in a separate cue.
    if re.search('ことが[、… ]*$',src) and not re.search('少な|多い|めったに|ほとんど|そんなに|ぜんぜん',src):
        t=re.sub(r'((?:는|할|갈|볼) (?:일|경우|기회))이?가? (?:거의 |별로 )?(?:없|드물|많)(?:어|아|네|었어|어요|았어|아요|습니다|다|었다|았다|더라)[.… ]*$',
                 lambda m:m[1]+('이' if m[1].endswith('일') else '가')+'…',t)
    if re.search('基本(?:的に)?(?:は)?家に',src):
        t=t.replace('기본 집에','주로 집에').replace('기본적으로 집에','주로 집에')
    if re.search('(?:外に)?働きに出たり',src):
        t=t.replace('밖에 일하러 나가거나 그러지','밖에 일하러 나가지는').replace('나 일하러 밖에 나가거나 그러지','나 밖에 일하러 나가지는')
    return t

# Keep authored Japanese untouched. Only the model's copy uses the
# following contextual kanji for a kana time, object or common verb.
NOUN=r'(?:傘|かさ|本|ペン|鉛筆|自転車|スマホ|電話|携帯|車|お金|おかね|鍵|ノート|辞書|バッグ|かばん|鞄|カメラ|教科書|切符|切手|椅子|席|部屋|机|消しゴム|服|財布|地図|パソコン|充電器|ヘルメット|ハンカチ|上着|シャツ|時計|カード)'
def spelling(src):
    if not re.search('[ぁ-ゖ]',src):return src
    s=src
    times={'きのう':'昨日','あした':'明日','あさって':'明後日','おととい':'一昨日',
        'けさ':'今朝','こんや':'今夜','ゆうべ':'昨夜','きょう':'今日',
        'せんしゅう':'先週','らいしゅう':'来週','きょねん':'去年','らいねん':'来年','こんど':'今度'}
    def time_word(m):return m[1]+times[m[2]]
    s=re.sub(r'^((?:でも|あの|それで|たしか|そういえば|じゃあ|実は|そうだ|今|で|あれ|えっ)?[、 ]?)('+'|'.join(times)+r')(?=は|の|も|から|を|と|まで|に|なら|だけ|より|せんぱい|ともだち|わたし|ぼく|いつも|[、。！？?！, ]|[一-龥]|$)',time_word,s)
    if src.startswith('けさ') and re.search('袈裟|お坊さん|仏具|着る|着た|色|僧侶|お寺|脱ぐ|着用|法衣',src):
        s=src
    s=re.sub('わたし(?=の|が|を|も|に|と|は|たち|だけ|なら|には)','私',s)
    s=re.sub('ぼく(?=の|が|を|も|に|と|は|たち|だけ|なら|には)','僕',s)
    # はなし can be 話, 放し or 離し. Require a possessive context.
    s=re.sub(r'((?:さっき|あのとき|前|昨日|今日|先週|今朝|例|今|この前|さきほど|先ほど)の)はなし(?=もう|、|を|が|は|だ|です|と|なん|ね|に|で|も|しか|聞|きか|しよ|[。?!？！]|$)',r'\1話',s)
    s=re.sub(r'([話言葉])もういちど(?=聞|き|言|い|話|はな|教|おし)',r'\1、もう一度',s)
    s=re.sub(r'もういちど(?=聞|きかせ|言って|いって|話して|はなして|教えて|おしえて|見せ|お願い|だけ|やって|やろ|繰り返して|[。！?？])','もう一度',s)
    s=re.sub(r'(?<=一度)きかせて','聞かせて',s)
    s=re.sub(r'(?:きまった|きまって)(?=わけ|んだ|んです|ない|いる|るんだ|こと|よね|[。?!？！]|$)',lambda m:'決まった' if m[0].endswith('た') else '決まって',s)
    s=re.sub(r'(?<=いつも)よりも?','より',s)
    if re.search('貸|借|かして|かりた|かりて|かります|かりました',s):
        s=re.sub('かさ(?=を|は|が|なら|[、])','傘',s)
        s=re.sub(r'('+NOUN+r'(?:を|なら|は|が|[、])?)かし(?=て|た|ま|な|ちゃ|たい|ません)',r'\1貸し',s)
        s=re.sub(r'('+NOUN+r'(?:を|は|が|[、])?)かり(?=る|て|た|ま|な|ちゃ|たい|ません)',r'\1借り',s)
        s=re.sub('せんぱい(?=から|に|が|の|は)','先輩',s)
        s=re.sub('ともだち(?=から|に|が|の|は)','友達',s)
    return s

_THINGS={'傘':'우산','本':'책','スマホ':'스마트폰','自転車':'자전거','ペン':'펜','充電器':'충전기','携帯':'휴대폰','電話':'전화기',
         'ノート':'공책','鉛筆':'연필','パソコン':'컴퓨터','カメラ':'카메라','辞書':'사전','車':'차','地図':'지도','教科書':'교과서',
         '上着':'겉옷','お金':'돈','バッグ':'가방','鞄':'가방','ハンカチ':'손수건','消しゴム':'지우개','机':'책상','鍵':'열쇠'}
def speak(t):
    s=spelling(t)
    t=re.sub('[、 ]','',s)
    m=re.fullmatch(r'(?:あの|ねえ|その)?(さっき|昨日|今朝|今日|この前|先ほど|前)の話(?:を|について)?(?:もう一度|もう一回)(?:だけ)?(聞かせて|教えて|話して|言って)(くれる|くれない|もらえる|もらえない|くれますか|いただけますか|もらえますか|もらえませんか|ください|くれ|ほしい)?[？?]*',t)
    if m:
        when={'さっき':'아까','先ほど':'아까','昨日':'어제','今日':'오늘','今朝':'오늘 아침','この前':'지난번','前':'전에'}[m[1]]
        stem={'聞かせて':'들려','教えて':'알려','話して':'해','言って':'해'}[m[2]]
        polite=m[3] and m[3].endswith('か')
        ending=' 주실 수 있을까요?' if polite else {'くれ':' 줘.','ください':' 주세요.','ほしい':' 줬으면 해.'}.get(m[3],' 줄래?' if m[3] else ' 줘.')
        return when+' 하던 얘기 한 번만 더 '+stem+(ending.lstrip() if stem=='들려' else ending)
    m=re.fullmatch(r'(今度|明日|来週|次は|今日|今日は|もしよかったら|よかったら|じゃあ|今)?(私|僕|俺|あたし|わたし)?の?('+'|'.join(_THINGS)+r')(?:を)?貸して(あげるよ|あげるね|あげる|あげようか|あげます|あげますよ|あげよう|やるよ|やる)[？?！!]*',t)
    if m:
        when={'今度':'다음에 ','明日':'내일 ','来週':'다음 주에 ','今日':'오늘 ','今日は':'오늘은 ','今':'지금 ','次は':'다음엔 ','じゃあ':'그럼 ','もしよかったら':'괜찮으면 ','よかったら':'괜찮으면 '}.get(m[1],'')
        offer='ます' in m[4]
        thing=_THINGS[m[3]]
        pronoun=('제 ' if offer else '내 ') if m[2] else ''
        end='빌려줄까?' if m[4]=='あげようか' else '빌려줄게요.' if offer else '빌려줄게.'
        return when+pronoun+thing+('을 ' if (ord(thing[-1])-44032)%28 else '를 ')+end
    m=re.fullmatch(r'('+'|'.join(_THINGS)+r')を(?:貸して(?:もら|貰)(?:った|いました)|借りた|借りました)',t)
    if m:
        thing=_THINGS[m[1]]
        return thing+('을 ' if (ord(thing[-1])-44032)%28 else '를 ')+('빌렸어요.' if t.endswith('ました') else '빌렸어.')
    m=re.fullmatch(r'(昨日|今日|一昨日|今朝|この前|さっき)?(先輩|友達|親友|先生|同僚|上司|弟|妹|父|母|店員さん|友人)(?:から|に)('+'|'.join(_THINGS)+r')(?:を)?(?:貸して(?:もら|貰)った|貸して(?:もら|貰)いました|借りた|借りました)',t)
    if m:
        when={'さっき':'아까 ','昨日':'어제 ','今日':'오늘 ','今朝':'오늘 아침 ','この前':'지난번에 ','一昨日':'그저께 '}.get(m[1],'')
        whom={'先輩':'선배','友達':'친구','親友':'친한 친구','先生':'선생님','同僚':'동료','上司':'상사','弟':'남동생','妹':'여동생','父':'아버지','母':'어머니','店員さん':'직원','友人':'친구'}[m[2]]
        part='께 ' if m[2] in ('先生','父','母') else '한테 '
        thing=_THINGS[m[3]]
        return when+whom+part+thing+('을 ' if (ord(thing[-1])-44032)%28 else '를 ')+('빌렸어요.' if t.endswith('ました') else '빌렸어.')
    m=re.fullmatch(r'(まだ)?(?:そう|そうと|そういうことに|そういうふうに|そういう風に)決まったわけ(?:じゃ|では)(?:ない|ありません)(よ|よね|んだ|んです|から|けど)?',t)
    if m:
        return ('아직 ' if m[1] else '')+'그렇게 정해진 건 '+('아니에요.' if 'ません' in t or 'です' in t else '아니잖아.' if m[2]=='よね' else '아니니까…' if m[2]=='から' else '아닌데…' if m[2]=='けど' else '아니야.')



def check_roles(src,k):
    """Apply only to literal, overt objects, never 耳を貸す or 手を貸す."""
    if not re.search(r'貸|借|かし|かり|今朝|けさ|話|はなし',src):return ''
    s=spelling(src)
    if re.match(r'^(?:でも|あの|それで|で|[、 ])?今朝(?:は|も|の|から|より|[、一-龥])',s):
        if not re.search('아침|새벽|조간|오늘 오전|오전 일찍',k) and re.search('수술|검사|오후|어젯밤|전날|내일',k):return '시점 확인 필요'
    if re.search('(?:さっき|今朝|昨日|今日|この前)の話(?:[を、 ]*もう一度|を聞)',s) and '노래' in k and not re.search('歌|音楽|曲|唄',s):
        return '의미 확인 필요'
    if not re.search(r'(?:'+NOUN+r')(?:を|は|が|なら|[、 ])?(?:貸し|借り)',s):return ''
    # Check the narrow literal forms here, without rejecting Korean
    # 내게 빌려 주셨어 or an explicitly worded third person subject.
    if re.search('貸して(?:もら|貰|いただ|頂)|借り(?:た|まし)',s):
        if re.search(r'(?:내가|제가|우리가|나는|저는|저희가|난).{0,18}빌려 ?(?:줘|줄|주|줬|드리|드린|드립니다)',k):
            return '방향 확인 필요'
        if re.search(r'(?:한테|에게|께) .{0,18}빌려 ?(?:드렸다|드렸|줬어|줬다|줬습|줬지)',k) and not re.search(r'(?:나|우리|저|내게|내|저희)(?:한테|에게|께)|내게|제게',k):
            return '방향 확인 필요'
    if re.search(r'貸して(?:あげ|や)|貸しま(?:す|した)',s) and re.search(r'빌렸|빌린 거|빌릴게|빌려 ?받',k):
        return '방향 확인 필요'
    return ''

def time_shift(src):
    if 'いつも' not in src:return
    s=spelling(src).replace('、','')
    m=re.fullmatch(r'(今朝|今日は|今日|昨日|明日|今朝は|昨日は|明日は)[、 ]?いつもより(?:も)?([0-9一二三四五六七八九十百]+)(分|時間)(早く|遅く)(?:家を)?(出た|出ました|起きた|起きました|出る|出ます|起きます|起きる)',s)
    if not m:return
    if m[1].startswith('明日') and m[5].endswith('た'):return
    from ja_dialog import integer
    n=integer(m[2])
    if not n or n>999:return
    when={'今朝':'오늘 아침','今日':'오늘','昨日':'어제','明日':'내일'}[m[1].rstrip('は')]
    unit='분' if m[3]=='分' else '시간'
    how='일찍' if m[4]=='早く' else '늦게'
    tense=m[5].endswith('た')
    polite=m[5].endswith(('ます','ました'))
    if m[5].startswith('起き'):v=('일어났어' if tense else '일어나')
    elif '家を' in s:v=('집을 나섰어' if tense else '집을 나서')
    else:v='나왔어' if tense else '나가'
    return when+('엔' if m[1]=='今朝は' else '은' if m[1] in ('今日は','明日は') else '는' if m[1]=='昨日は' else '')+' 평소보다 '+str(n)+unit+' '+how+' '+v+('요.' if polite else '.')

def participant(src,t):
    # An explicit first person with a casual contracted predicate. Avoid
    # using the register or identity of a different speaker as evidence.
    if re.search('先生|さん|様|お客|ます|でした|ございます|です|ません|部長|いただ|ください|申します|[「『」』]',src):return t
    if re.search(r'^(?:しかも|なんか|で|あの|もう|あと|それで|でも|ま[あー]?|その|[、 ]){0,3}(?:私|わたし|僕|俺)',src) and re.search(r'とかしてない|やってない|してなくて|だよね|しないから|なんだけど|ふだん.*なくて|普段.*なくて|ちゃった|なんだよ|なんだよね',src):
        t=re.sub(r'(^|[ ,])(저는|제가|저도|저한테)(?= |,)',lambda m:m[1]+{'저는':'난','제가':'내가','저도':'나도','저한테':'나한테'}[m[2]],t)
        t=re.sub(r'(거든|잖아|더라|했어|없어|있어|같아|했지|맞아|다니까|는데|인데|더니)요([.…]*)$',r'\1\2',t)
    return t


def frequent(src):
    """Bare everyday activities, with an overt speaker and frequency."""
    s=src.replace('、','').replace(' ','')
    if not re.search('普段|ふだん|日常的|駅|そもそも|間違いない',s):return
    m=re.fullmatch(r'(?:なんか|何か|で)?(僕|私|俺|わたし|あたし)(?:は)?(?:普段|ふだん)(ほとんど|あまり|あんまり)?(運動|料理|勉強|散歩|外食|読書|掃除|買い物|仕事|残業|旅行|練習|通勤|洗濯)(?:を)?する(?:こと|機会)がなくて(?:何か|なんか)?(?:(?:普段|ふだん)?日常的に|普段は)?',s)
    if m:
        activity={'運動':'운동','料理':'요리','勉強':'공부','散歩':'산책','外食':'외식','読書':'독서','掃除':'청소','買い物':'쇼핑',
            '仕事':'일','残業':'야근','旅行':'여행','練習':'연습','通勤':'출퇴근','洗濯':'빨래'}[m[3]]
        degree='거의 ' if m[2]=='ほとんど' else '별로 ' if m[2] else ''
        chance='기회가 ' if '機会' in s else '일이 '
        return '난 평소에 '+activity+'할 '+chance+degree+'없어서…'
    m=re.fullmatch(r'(駅)(?:の)?(西|東|南|北|中央|正面)(?:口|出口)(?:で)(会おう|会いましょう|待ってる|待ってます|待ち合わせよう)(?:よ|ね)?',s)
    if m:
        loc={'西':'서쪽','東':'동쪽','南':'남쪽','北':'북쪽','中央':'중앙','正面':'정면'}[m[2]]
        end={'会おう':'만나자.','会いましょう':'만나요.','待ってる':'기다릴게.','待ってます':'기다릴게요.','待ち合わせよう':'만나자.'}[m[3]]
        return '역 '+loc+' 출구에서 '+end
    m=re.fullmatch(r'(絶対に?|確かに)?間違いない[。!！]?(それ|これ|あれ)は間違いないよ[。!！]?(?:もうね|もうさ|あのね|もう)?(?:あれだよ|あれだね|えっと|なんだろう)',s)
    if m:
        first='절대 틀림없어.' if m[1] and m[1].startswith('絶') else '틀림없어.'
        return first+' '+{'これ':'이건','それ':'그건','あれ':'저건'}[m[2]]+' 확실해. 뭐랄까…'

def spoken_lead(left,right,a,b):
    """A time adverbial, not a completed appointment or a question."""
    if not re.fullmatch(r'(?:(?:明日|今日|あした|きょう|今夜|来週)(?:の|は)?[、 ]?)?(?:朝|午前|午後|夜)?[0-9一二三四五六七八九十]+時(?:半|[0-9一二三四五六七八九十]+分)?(?:頃|ごろ)?に',left):return
    if not re.match(r'^(?:[一-龥ぁ-ゖァ-ヴー]{1,15}(?:で|に|へ))?(?:会[おいうっ]|行[きくこっ]|待[ちとつっ]|来[てまる]|着[きくい]|出[まかてる]|迎え|到着|集合|始ま|待ち合わせ|集ま)',right):return
    x=re.fullmatch(r'(.+?(?:시(?: 반)?|분)(?: ?쯤)?에)(?:요|예요|입니다|이에요)?',a)
    if x and not re.search('못 |아니|번역 확인',b):return x[1],b
