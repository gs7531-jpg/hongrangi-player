"""Honorific motion vs residence, apology prefixes and expression repair."""
import re,unicodedata
from ja_broadcast import alt,squash,obj
from ja_dialog import wrap
_PLACES={'日本':'일본','フランス':'프랑스','アメリカ':'미국','韓国':'한국','イギリス':'영국','ドイツ':'독일',
        'カナダ':'캐나다','中国':'중국','イタリア':'이탈리아','オーストラリア':'호주','オーストリア':'오스트리아',
        'ソウル':'서울','東京':'도쿄','大阪':'오사카','釜山':'부산','台北':'타이베이','京都':'교토',
        'ここ':'여기','そこ':'거기','あそこ':'저기','海外':'해외','外国':'외국','田舎':'시골','横浜':'요코하마',
        'シンガポール':'싱가포르','タイ':'태국','福岡':'후쿠오카','ロンドン':'런던','ニューヨーク':'뉴욕'}
def residences(t):
    m=re.fullmatch(r'(?:あの|えっと)?(僕|私|わたし|先生|ご両親|お父様|お母様)?(?:は)?('+alt(_PLACES)+r')(には|に|で|へ|では)'
       r'(?:もう)?(何年|何年間|何ヶ月|何か月|何日|何日間|どれくらい|どのくらい)?'
       r'(いらしたんですか|いらっしゃったんですか|いらっしゃいましたか|いらっしゃいますか|いらしたの|'
       r'(?:す|住)んで(?:います|いますか|る|いる|ます|いますよ|いました|た|いましたか|たの|もいいですか))[。?]?',t)
    if not m:return
    prefix={None:'','僕':'저는 ','私':'저는 ','わたし':'저는 ','先生':'선생님은 ','ご両親':'부모님은 ',
           'お父様':'아버님은 ','お母様':'어머님은 '}[m[1]]
    at=_PLACES[m[2]]+('에는 ' if 'は' in m[3] else '에 ')
    how={None:'','何年':'몇 년 ','何年間':'몇 년 동안 ','何ヶ月':'몇 달 ','何か月':'몇 달 ','何日':'며칠 ',
         '何日間':'며칠 동안 ','どれくらい':'얼마나 ','どのくらい':'얼마나 '}[m[4]]
    if m[5].startswith('いら'):
        if not m[4] or m[1] in ('僕','私','わたし') or m[3]=='へ':return
        return prefix+at+how+('계세요?' if m[5]=='いらっしゃいますか' else '계셨어요?')
    verb=m[5][3:]
    tails={'います':'살고 있어요.','いますか':'살고 있나요?','る':'살아.','いる':'살고 있어.',
        'ます':'살고 있어요.','いますよ':'살고 있어요.','いました':'살았어요.','た':'살았어.',
        'いましたか':'살았어요?','たの':'살았어?','もいいですか':'살아도 될까요?'}
    if verb not in tails:return
    end=tails[verb]
    if m[1] in ('先生','ご両親','お父様','お母様'):return
    if verb in ('る','いる','た','たの'):prefix=prefix.replace('저는','나는')
    if m[4] or t.endswith('?'):end=end.rstrip('.?')+'?'
    return prefix+at+how+end
def smiles(t):
    place={'彼女':'그녀','彼':'그','あの子':'그 아이','あの人':'그 사람','うちの子':'우리 애',
           '私':'나','娘':'딸','息子':'아들','赤ちゃん':'아기','先生':'선생님'}
    m=re.fullmatch(r'('+alt(place)+r')?(?:は|が)?(いつも|ずっと|毎日)?(?:にこにこ|ニコニコ|にっこり|ニッコリ)'
        r'(してる|している|してます|しています|してた|していた|してました|していました|する|します|した)'
        r'(?:から('+alt(place)+r')?(?:は|が)?(幸せ|元気|楽し|うれし|嬉し|機嫌がいい)(?:そう|みたい)(です|だ)?)?[。!]*',t)
    if not m:return
    if m[1] and m[4] and m[1]!=m[4]:return
    who=place.get(m[1] or m[4],'')
    if who:who+=('은 ' if (ord(who[-1])-44032)%28 else '는 ')
    word='방긋 ' if 'っ' in t or 'ッ' in t else '싱글벙글 '
    freq={'いつも':'늘 ','ずっと':'계속 ','毎日':'날마다 ',None:''}[m[2]]
    polite=bool(m[6]=='です' or 'ます' in m[3] or 'ました' in m[3])
    if polite:who=who.replace('나는 ','저는 ')
    past=m[3].endswith('た')
    if m[5]:
        end={'幸せ':'행복','元気':'건강','楽し':'즐거워','うれし':'기뻐','嬉し':'기뻐','機嫌がいい':'기분이 좋아'}[m[5]]
        if end in ('행복','건강'):end+='해'
        return who+freq+word+('웃었으니 ' if past else '웃는 걸 보니 ')+end+(' 보여요.' if polite else ' 보여.')
    return who+freq+word+('웃었어' if past else '웃어')+('요.' if polite else '.')
def reply(t):
    m=re.fullmatch(r'(彼|彼女|私|あの人|あいつ)?(?:は)?(?:(きつい|ひどい|厳しい|酷い|強い)(言葉|こと|事)を言われても)?'
         r'(一言も|ひと言も|何も)?言い返(せない|せなかった|せる|す|した|さなかった|せません|せませんでした)'
         r'(?:(本当に|ほんとに|まったく)?(情けない|だらしない)(やつ|奴|人)(だ|です))?[。!]*',t)
    if m:
        head={'彼':'그는 ','彼女':'그녀는 ','私':'나는 ','あの人':'그 사람은 ','あいつ':'그 녀석은 ',None:''}[m[1]]
        if 'ません' in t or m[9]=='です':head=head.replace('나는','저는')
        if m[2]:head+='심한 말을 들어도 '
        if m[4]:head+='아무 말도 ' if m[4]=='何も' else '한마디도 '
        if m[7]:
            if m[5]!='せない':return
            q='한심한 ' if m[7]=='情けない' else '한심한 '
            return head+'대꾸 못 하는 '+('정말 ' if m[6] else '')+q+('사람' if m[8]=='人' else '녀석')+('이에요.' if m[9]=='です' else '이야.')
        return head+{'せない':'말대꾸를 못 해.','せなかった':'대꾸하지 못했어.','せる':'받아칠 수 있어.',
           'す':'말대꾸를 해.','した':'말대꾸했어.','さなかった':'말대꾸하지 않았어.','せません':'대꾸할 수 없어요.','せませんでした':'대꾸하지 못했어요.'}[m[5]]
    if re.fullmatch(r'(?:きつい|ひどい|厳しい|酷い)(?:言葉|こと|事)を言われた[。]?',t):return '심한 말을 들었어.'
def setting(t):
    m=re.fullmatch(r'(すみません|すいません|あの|あのう|ちょっと)?(この|その|注文した)?(スープ|スパゲッティ|パスタ|コーヒー|お茶|サラダ|料理|ご飯|カレー|ラーメン|水|味噌汁|ジュース|紅茶|サンドイッチ)に'
           r'(髪の毛|毛|虫|ゴミ|異物|髪|ビニール|プラスチック|石)が入って(た|いた|います|ます|いました|る|いる)(んですけど|んですが|んだけど|のですが|よ)?[。!]*',t)
    if m:
        start='죄송한데, ' if m[1] in ('すみません','すいません') else '저기요, ' if m[1] else ''
        start+={None:'','この':'이 ','その':'그 ','注文した':'주문한 '}[m[2]]
        x={'スープ':'수프','スパゲッティ':'스파게티','パスタ':'파스타','コーヒー':'커피','お茶':'차','サラダ':'샐러드','料理':'음식','ご飯':'밥','カレー':'카레','ラーメン':'라면','水':'물','味噌汁':'된장국','ジュース':'주스','紅茶':'홍차','サンドイッチ':'샌드위치'}[m[3]]
        y={'髪の毛':'머리카락','毛':'털','虫':'벌레','ゴミ':'이물질','異物':'이물질','髪':'머리카락','ビニール':'비닐','プラスチック':'플라스틱','石':'돌'}[m[4]]
        past=m[5].endswith('た')
        polite=any(k in t for k in ('すみません','すいません','ます','ました','です'))
        tail=('있던데' if past and polite else '있었는데' if past else '있는데') if m[6] and m[6]!='よ' else ('있었어' if past else '있어')
        return start+x+'에 '+y+('이' if (ord(y[-1])-44032)%28 else '가')+' 들어 '+tail+('요.' if polite else '…' if tail.endswith('데') else '.')
def presents(t):
    """X が欲しい (speaker's wish) vs X が欲しい物 (relative clause).
    Never promote a third person's wish, question or negative to the first."""
    m=re.fullmatch(r'(サンタさん|サンタクロースさん|サンタのおじさん)?(僕は|私は|ぼくは|わたしは)?'
        r'(誕生日|クリスマス|卒業|入学|就職)(?:の)?(?:プレゼント|お祝い)(?:には|に|として)'
        r'(彼女|彼氏|友達|友だち|恋人|本|カメラ|時計|パソコン|自転車|犬|猫|ギター|ゲーム機|スマホ)が'
        r'(欲しい|ほしい)(です|んです|な|なあ|んだ|よ)?[。!]*',t)
    if not m:return
    when={'誕生日':'생일','クリスマス':'크리스마스','卒業':'졸업','入学':'입학','就職':'취업'}[m[3]]
    reason=when+(' 축하' if '祝い' in t else '')+' 선물로 '
    noun={'彼女':'여자친구','彼氏':'남자친구','友達':'친구','友だち':'친구','恋人':'애인',
        '本':'책','カメラ':'카메라','時計':'시계','パソコン':'컴퓨터','自転車':'자전거',
        '犬':'강아지','猫':'고양이','ギター':'기타','ゲーム機':'게임기','スマホ':'스마트폰'}[m[4]]
    intro='산타 할아버지, ' if m[1] else ''
    polite=m[6] in ('です','んです')
    if m[2]:intro+='저는 ' if polite else '나는 '
    if m[4] in ('彼女','彼氏','友達','友だち','恋人'):
        content=noun+('이' if (ord(noun[-1])-44032)%28 else '가')+' 생기면 좋겠'
    else:content=obj(noun)+' 받고 싶'
    return intro+reason+content+('어요.' if polite else '어.')
def surface(src,terms):
    if not src or len(src)>130 or '\n' in src or any(k in src for k,_ in terms):return
    t=squash(src)
    if not re.search('いら|すんで|住んで|にこ|ニコ|っこり|ッコリ|言い返|言われ|入って|に入|プレゼント|祝い',t):return
    value=residences(t) or smiles(t) or reply(t) or setting(t) or presents(t)
    if value:return wrap(value)

def borrowed(src,t,terms):
    """Flag generated lowercase words outside the source and glossary.
    Keep brand case, transliterations explicitly present and script marks."""
    if not t or not re.search('[a-z]',t):return False
    words=re.findall(r'(?<![A-Za-z0-9])[a-z]{4,}(?![A-Za-z0-9])',t)
    if not words:return False
    known=unicodedata.normalize('NFKC',src+' '+' '.join(v for k,v in terms if k in src)).casefold()
    safe={'wifi','email','gmail','google','youtube','bluetooth','twitter','instagram','netflix','spotify','tiktok','facebook','apple','windows','android','iphone','ipad','zoom','line','online','offline','amazon','cafe','linux','chrome','okay','yeah'}
    return any(word not in known and word not in safe for word in words)

def safe_output(src,ko,terms):
    if ko and borrowed(src,ko,terms):return '[번역 확인 필요]'
    if re.search('皆さんも|みなさんも',src) and '여러분' not in ko and not re.search('私|僕|俺|われわれ|我々|わたし|ぼく',src):
        if not any(k in src for k,_ in terms):ko=re.sub(r'(?<![가-힣])우리(?:들도|도| 모두)(?= )','여러분도',ko,count=1)
    return ko
