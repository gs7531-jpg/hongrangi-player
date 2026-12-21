"""Preserve the force of topics, comparisons and hesitant conversation.
Only complete syntactic frames are interpreted, without borrowing subjects
from another turn. Repeated informal particles are never content words."""
import re
from ja_dialog import number_ok

def trim(s):return re.sub(r'[、, \t]','',s)
def alternatives(d):return '|'.join(sorted(map(re.escape,d),key=len,reverse=True))
def particle(noun,heavy,light):
    return noun+(heavy if '가'<=noun[-1]<='힣' and (ord(noun[-1])-0xac00)%28 else light)
def voc(n):return particle(n,'은','는')
def subject(n):return '그게' if n=='그거' else particle(n,'이','가')
_FAMILY={
    '連れ子':'재혼할 때 데려온 아이','つれ子':'재혼할 때 데려온 아이',
    '連れ子ちゃん':'재혼할 때 데려온 아이',
    '血筋':'핏줄','血のつながり':'혈연관계','血の繋がり':'혈연관계','実の子':'친자식','実子':'친자식',
    '跡継ぎ':'후계자','家族':'가족','親戚':'친척',
    '親族':'친족','一族':'집안사람들','再婚':'재혼','結婚':'결혼','離婚':'이혼','同居':'같이 사는 것',
    '相続':'상속','養子':'입양한 자녀','孫':'손주','甥っ子':'남자 조카','姪っ子':'여자 조카',
    '家業':'가업','婚約':'약혼','婚約者':'약혼자','彼氏':'남자 친구'}
# 義父 / 義母 can mean in-laws as well as step-parents. 彼女 can be
# a third-person pronoun. Don't force that distinction here.
_TOPICS={**_FAMILY,'仕事':'일','転職':'이직','進学':'진학','留学':'유학','進路':'진로','将来':'앞날',
    '費用':'비용','生活費':'생활비','学費':'학비','子育て':'육아','引っ越し':'이사','引越し':'이사',
    '運転':'운전','免許':'면허','出張':'출장','入院':'입원','試験':'시험','卒業':'졸업','旅行':'여행',
    '練習':'연습','大会':'대회','学校':'학교','会社':'회사','塾':'학원','先生':'선생님',
    'それ':'그거','そこ':'거기','その話':'그 얘기','その子':'그 아이','あの子':'그 아이',
    'あの人':'그 사람','あの時':'그때','この話':'이 얘기','今の話':'방금 한 얘기'}
_HEAD={'ごめん':'미안한데, ','ごめんね':'미안한데, ','悪い':'미안한데, ',
    '悪いんだ':'미안한데, ','悪いんです':'죄송한데, ','申し訳ない':'미안한데, ',
    '申し訳ないんだ':'미안한데, ','申し訳ないんです':'죄송한데요, ',
    '申し訳ありません':'죄송한데요, ','すみません':'죄송한데요, ','すいません':'죄송한데요, '}
_TOPIC=re.compile(r'(?:('+alternatives(_HEAD)+r')(?:けど|が|けれども)?)?(?:その|あの|えっと|あのさ|ていうか)?('+
            alternatives(_TOPICS)+r')(っていうのは|っていうのも|というのは|ってのは|ってさ|ってね|って|の話ってさ|の話だけど|の話なんだけど|についてなんだけど|のことなんだけど|のことだけど|のことだけどさ|のことなんですが|の話なんですが|って何|ってどういう意味|ってどういうこと|って何ですか|ってどういう意味ですか)')
def topic(t,q):
    m=_TOPIC.fullmatch(t)
    if not m:return ''
    head,item,act=m.groups()
    n=_TOPICS[item];lead=_HEAD.get(head,'')
    if act.startswith(('って何','ってどういう')):
        if act.startswith('って何'):
            return lead+subject(n)+(' 뭐예요?' if act.endswith('ですか') else ' 뭐야?')
        return lead+subject(n)+(' 무슨 뜻이에요?' if act.endswith('ですか') else ' 무슨 말이야?' if 'こと' in act else ' 무슨 뜻이야?')
    if q:
        if act=='って':return lead+particle(n,'이라고','라고')+'?'
        return ''
    if act=='っていうのも':return lead+n+'도…'
    if 'です' in act:return lead+n+' 얘기인데요…'
    if '話' in act or 'こと' in act or 'について' in act:return lead+n+' 얘긴데…'
    if act in ('ってさ','ってね'):return lead+n+' 말이야…'
    if not lead and act=='って' and item not in _FAMILY:return ''
    return lead+voc(n)+'…'

_REPORTER={'親戚':'친척들','親族':'친척들','家族':'가족들','一族':'집안사람들','親族一族':'집안사람들',
    '本人':'본인','親':'부모','両親':'부모님','先生':'선생님','会社':'회사','上司':'상사','お客さん':'손님',
    '店':'가게','子供':'아이','子ども':'아이','お母さん':'어머니','私':'나','僕':'나','俺':'나','周り':'주변 사람들'}
_VIEW={'仲よくなっ':'친해져','仲良くなっ':'친해져','仲が良くなっ':'친해져',
    '頑張っ':'열심히 해','努力し':'노력해','説明し':'설명해','謝っ':'사과해','練習し':'연습해',
    '説得し':'설득해','反対し':'반대해','頼ん':'부탁해','納得し':'납득해','我慢し':'참아','稼い':'벌어',
    '準備し':'준비해','勉強し':'공부해','理解し':'이해해','手伝っ':'도와줘','時間をかけ':'시간을 들여'}
_HOW={'継がせる':'물려줄','任せる':'맡길','渡す':'줄','譲る':'넘겨줄','教える':'알려 줄','残す':'남겨 줄',
      '見せる':'보여 줄','預ける':'맡길','頼む':'부탁할','あげる':'줄','払う':'지불할','話す':'말할'}
_WHO={'そこ':'그쪽','あそこ':'저쪽','こっち':'이쪽','あの人':'그 사람','その人':'그 사람','あの子':'그 아이',
     'その子':'그 아이','自分':'자기','あなた':'너','私':'나','誰':'누구','子ども':'아이','子供':'아이',
     '会社':'회사','上司':'상사','他人':'남','相手':'상대','他の人':'다른 사람','あいつ':'걔','君':'너'}
_ANGLE=re.compile(r'(?:(?:いくら|どんなに)(?:ね|さ)?('+alternatives(_VIEW)+r')(?:[ただ]としても|[てで]も)(?:ね|さ)?)?'
    r'(?:('+alternatives(_REPORTER)+r')(?:の立場)?(?:から見ると|から見たら|からすると|にしてみたら|としては|からすれば|にとっては))?'
    r'(?:('+alternatives(_WHO)+r')に)?(全部|全部を|全て|すべて|みんな)?('+alternatives(_HOW)+r')(のか|のかな|んですか|の|んだ)(みたいな|みたいな感じ|とか|っていう|っていう話|っていうこと|ってこと|って思う|って思うよね)?')
def viewpoint(t,q):
    m=_ANGLE.fullmatch(t)
    if not m:return ''
    frame,who,recipient,scope,action,ask,tail=m.groups()
    if not tail:return ''
    if ask not in ('のか','のかな','の'):return ''
    if recipient=='自分' or action=='払う' and recipient in ('あの子','その子'):return ''
    if tail in ('とか','っていう'):return ''
    if not frame and not who and not scope:return ''
    lead='아무리 '+_VIEW[frame]+'도 ' if frame else ''
    if who:
        role=_REPORTER[who]
        lead+=('내' if role=='나' else role)+' 입장에선 '
    if recipient:lead+=_WHO[recipient]+('에 ' if recipient in ('会社','そこ','あそこ','こっち') else '한테 ')
    if scope:lead+='다 '
    head=lead+_HOW[action]
    if ask=='のかな':
        if tail in ('って思う','って思うよね'):return head+'까 싶'+('지.' if tail.endswith('ね') else '어.')
        return ''
    if tail=='って思うよね' and not q:return head+' 거냐고 생각하겠지.'
    if tail=='って思う' and not q:return head+' 거냐는 생각이 들어.'
    if q:return head+' 거냐는 얘기야?'
    if tail.startswith('みたいな'):return head+' 거냐는 식이지.'
    if tail in ('ってこと','っていう話','っていうこと'):return head+' 거냐는 얘기야.'
    return ''

_COUNTER={'弟':'남동생','妹':'여동생','兄':'형제','姉':'자매','息子':'아들','娘':'딸','友達':'친구','友人':'친구',
    '親戚':'친척','親族':'친척','他人':'남','家族':'가족'}
_BONDS={'血筋':'핏줄','親':'부모','家族':'가족','子ども':'아이','子供':'아이','他人':'남',
    '友達':'친구','仕事':'일','約束':'약속','責任':'책임','ルール':'규칙','法律':'법','先生':'선생님','兄弟':'형제','プロ':'프로','親戚':'친척'}
def bond(t,q):
    if q:return ''
    m=re.fullmatch(r'(?:(?:たとえ)?('+alternatives(_COUNTER)+r')(の子供|の子ども|の子)?(?:だ)?(?:とはいえ|と言っても|といっても|だとしても))?('+
            alternatives(_BONDS)+r')は\3(だ|だよ|だよね|だし|だから|だからね|だろ|です|ですよ|ですから|ですからね)(みたいな|みたいな感じ|って感じ|っていうこと|ってこと)?',t)
    if m:
        member,kid,rel,end,tail=m.groups()
        if member in ('兄','姉') and not kid:return ''
        if member and not kid and member==rel:return ''
        intro=''
        if member:
            if kid:
                if member in ('兄','姉'):return ''
                n=_COUNTER[member]+'의 아이'
            else:n=_COUNTER[member]
            intro=particle(n,'이라','라')+' 해도 '
        name=_BONDS[rel]
        mid=intro+(voc(name) if rel!='親' else '부모는')+' '+name
        if tail:
            if end not in ('だ','だから'):return ''
            return intro+voc(name)+' '+particle(name,'이','')+('니까, 뭐 그런 거지.' if end=='だから' else '라는 얘기지.')
        finish={'だ':'야.','だよ':'야.','だよね':'이지.','だし':'이기도 하고…','だから':'이니까.','だからね':'이니까.',
            'だろ':'이잖아.','です':'예요.','ですよ':'예요.','ですから':'이니까요.','ですからね':'이니까요.'}[end]
        if (ord(name[-1])-0xac00)%28:
            if finish in ('야.','예요.'):finish={'야.':'이야.','예요.':'이에요.'}[finish]
        elif finish.startswith('이'):finish=finish[1:]
        return mid+finish
    m=re.fullmatch(r'(?:いや|いやいや)?('+alternatives(_BONDS)+r')(?:だ)?から(?:とか|っていうこと)?(?:じゃ|では)ない(から|よ|んだよ|んです|からね)?(みたいな|っていうか|とか)?',t)
    if m:
        word,ending,hedge=m.groups()
        if ending=='んです' and hedge:return ''
        noun=_BONDS[word]
        pre=('아니, ' if t.startswith('いや') else '')+particle(noun,'이라','라')+'서 그런 건 '
        if hedge:return pre+('아니라고, 뭐 그런 얘기지.' if hedge!='っていうか' else '아니랄까.')
        return pre+('아니에요.' if ending=='んです' else '아니니까.' if ending in ('から','からね') else '아니야.')
    return ''

def resolve(src):
    if not src or len(src)>90 or re.search(r'[\d「」『』【】<>／/\\A-Za-z\n]',src):return ''
    t=trim(src.strip('… '))
    q=bool(re.search(r'[？?][!！]*$',t))
    t=t.rstrip('。！!？?.')
    if not t:return ''
    if re.search(r'[。！!？?.…]',t):return combined(src)
    k=topic(t,q) or viewpoint(t,q) or bond(t,q) or witness(t,q) or analogy(t,q)
    return k if k and number_ok(t,k) else ''

def witness(t,q):
    if q:return ''
    m=re.fullmatch(r'(いや|いやいや|いやあ|うん|え|えっ)?(でも|だけど|けど)?(ちょっと|ちょっ|ちょ|ちょい|ちょっとだけ|少し)?待って(よ|ね|くれる|ください|くださいよ|くださいね|くれ|くれよ)?(あの|あのさ)?',t)
    if m:
        lead,turn,brief,request,again=m.groups()
        if request in ('くれる',) or not (lead or turn or brief):return ''
        pre={'いや':'아니, ','いやいや':'아니, 아니, ','いやあ':'아니, ','うん':'응, ','え':'어, ','えっ':'어, '}.get(lead,'')
        if turn:pre+='근데 '
        if brief and request is None:return pre+'잠깐만.' if not again else pre+'잠깐만, 저기…'
        polite=(request or '').startswith('ください')
        phrase=('잠깐 ' if brief else '')+('기다려 주세요.' if polite else '기다려 줘.' if request in ('くれ','くれよ') else '기다려.')
        return pre+phrase
    m=re.fullmatch(r'(?:で|いや|でも|えっ?)?(待って){2,4}(みたいな|みたいに|って感じ|みたいな感じ|みたいな感じで)?',t)
    if m:
        count=t.count('待って')
        line='잠깐'+', 잠깐'*(count-1)
        if not m[2]:return line+'!'
        return '“'+line+'!”'+(' 하는 식으로…' if m[2].endswith(('に','で')) else ' 하는 거지.')
    m=re.fullmatch(r'(それ|これ|そういうの|そういうこと|あれ|そこ|あの人|彼|彼女)が(嫌|いや|苦手|好き|心配|怖い|こわい|嬉しい|うれしい)(な|なの|なんだ|なんだよ|なんです|なのよ|なわけ|な人)',t)
    if m:
        what,emotion,ending=m.groups()
        if what in ('彼','彼女'):return ''
        n={'それ':'그게','これ':'이게','あれ':'저게','そういうの':'그런 게','そういうこと':'그런 게','そこ':'거기가','あの人':'그 사람이'}[what]
        verb={'嫌':('싫','싫은'),'いや':('싫','싫은'),'苦手':('어려워','어려운'),'好き':('좋','좋은'),
              '心配':('걱정돼','걱정되는'),'怖い':('무서워','무서운'),'こわい':('무서워','무서운'),'嬉しい':('기뻐','기쁜'),'うれしい':('기뻐','기쁜')}
        adjective=verb[emotion][1]
        if ending in ('な','な人'):
            if emotion not in ('嫌','いや','苦手','好き','心配'):return ''
            return n+' '+adjective+('…' if ending=='な' else ' 사람')
        return n+' '+adjective+(' 거예요.' if ending=='なんです' else ' 거야.')
    return ''

_MEDIA={'動画':'영상','ビデオ':'영상','映像':'영상','ニュース':'뉴스','テレビ':'TV','映画':'영화','ドラマ':'드라마',
    'アニメ':'애니메이션','写真':'사진','画面':'화면','雑誌':'잡지','新聞':'신문','本':'책','人':'사람들','子供':'아이들',
    '子ども':'아이들','周り':'주변','ネット':'인터넷','音楽':'음악','ラジオ':'라디오','話':'이야기','曲':'노래','歌':'노래'}
def analogy(t,q):
    if q:return ''
    m=re.fullmatch(r'(あれじゃん|あれでしょ|ほら|だって|でも|だから|あのさ)?(?:なんか|何か)?(最近|今|今は)?('
            +alternatives(_MEDIA)+r')(とか|なんか|とかを|を|をずっと)?(見|聞い|聴い|読ん)(て|で)(?:い)?ても(さ|ね|さあ|なんか)',t)
    if not m:return ''
    head,time,item,example,act,join,end=m.groups()
    if act=='読ん' and join!='で' or act!='読ん' and join!='て':return ''
    intro={None:'','あれじゃん':'있잖아, ','あれでしょ':'그거 있잖아, ','ほら':'봐, ','だって':'왜냐면 ',
        'でも':'근데 ','だから':'그러니까 ','あのさ':'있잖아, '}[head]
    intro+={'最近':'요즘 ','今':'지금 ','今は':'지금은 '}.get(time,'')
    obj=_MEDIA[item]
    mid=' 같은 걸 ' if example in ('なんか','とか','とかを') else ('를 ' if obj=='TV' else particle(obj,'을 ','를 ')[len(obj):])
    if example=='をずっと':mid+='계속 '
    return intro+obj+mid+{'見':'보다 보면','聞い':'듣다 보면','聴い':'듣다 보면','読ん':'읽다 보면'}[act]+' 말이야…'

def combined(src):
    """Breaks with a clear interjection, never an ordinary conjunction."""
    t=trim(src.strip('… 。'))
    m=re.fullmatch(r'((?:で|いや|でも)?(?:待って){2,4}(?:みたいな|って感じ|みたいな感じ)?)。((?:いや|でも|いやいや).{6,51})',t)
    if not m:return ''
    head=witness(m[1],False)
    end=bond(m[2],False)
    if head and end:
        end=end.removesuffix(', 뭐 그런 얘기지.')+'.' if end.endswith(', 뭐 그런 얘기지.') else end
        return head+'\n'+end
    return ''

def caution(src,ko):
    """Unclear dictation is not an implied command. Keep written
    Japanese out of this audio-only check."""
    t=trim(src.rstrip('。！？!? '))
    if re.fullmatch(r'(?:それとも|つまり|だったら|じゃあ|要するに)(?:ただ|単純に|早く|直接)?(?:つげ|すげ|告げ)(?:っていう|という|って|って言う)(?:話|意味|こと|事)(?:なの|ですか)?',t):
        return '[뜻 확인 필요]'
    if (re.search(r'(?:連れ子|つれ子)',t) and re.search('일행|동행|아이를 데리고|일행의 아이|동반자|동반객',ko)):
        return '[관계 확인 필요]'
    m=re.fullmatch(r'(そうだよね|そうね|確かに|そうそう|まあね)?((?:今時|今どき|なんか|何か|でも)?違うとか)(いや(?:でも|だけど)?(?:ちょっ?|ちょっと|ちょい)待って(?:よ|ね|あの)?)',t)
    if m:
        # Acoustic alternatives can break at a different word boundary.
        # Keep what is clear on either side instead of guessing the noun.
        head={None:'','そうだよね':'그러게. ','そうね':'그러게. ','そうそう':'맞아. ','確かに':'그렇지. ','まあね':'뭐, 그렇지. '}[m[1]]
        end=witness(m[3],False)
        if end:return head+'[일부 청취 불명] …'+end
    return ''
