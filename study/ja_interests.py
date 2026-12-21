"""Dialogue about interests and outings. Whole, bounded constructions.
Quotations, names, recommendations and narrative reports stay on the
regular path. Never infer a personal preference from an isolated noun."""
import re,unicodedata
from ja_dialog import audit,wrap
_HOBBY={'料理':'요리','散歩':'산책','読書':'독서','運動':'운동','旅行':'여행','ゲーム':'게임','カメラ':'카메라',
        'ランニング':'달리기','ジョギング':'조깅','筋トレ':'근력 운동','キャンプ':'캠핑','釣り':'낚시','カフェ巡り':'카페 탐방',
        '映画鑑賞':'영화 감상','映画':'영화','音楽':'음악','日本語':'일본어','勉強':'공부','日本語の勉強':'일본어 공부',
        '韓国語の勉強':'한국어 공부','英語の勉強':'영어 공부','推し活':'덕질','アニメ':'애니메이션','ドラマ':'드라마','マンガ':'만화',
        '漫画':'만화','パン作り':'빵 만들기','お菓子作り':'과자 만들기','ピアノ':'피아노','陶芸':'도예','サウナ':'사우나',
        '編み物':'뜨개질','コーヒー':'커피','登山':'등산','水泳':'수영','バドミントン':'배드민턴','ヨガ':'요가'}
_DEST={'お店':'가게','店':'가게','カフェ':'카페','本屋':'서점','図書館':'도서관','美容院':'미용실','美容室':'미용실',
       '喫茶店':'찻집','レストラン':'식당','映画館':'영화관','場所':'곳','公園':'공원','ホテル':'호텔','ところ':'곳'}
_LEISURE={'旅行先':'여행지','お出かけ先':'나들이할 곳','出かける先':'나들이할 곳','行き先':'갈 곳','目的地':'목적지',
          'デート先':'데이트할 곳','観光地':'관광지','引っ越し先':'이사 갈 곳','引越し先':'이사 갈 곳','旅先':'여행지'}
_LOOK={'景色':'경치','風景':'풍경','街':'거리','町':'동네','空':'하늘','水':'물','空気':'공기','海':'바다',
       '川':'강','部屋':'방','空間':'공간','道':'길','夜景':'야경','庭':'정원','店内':'가게 안','公園':'공원','山':'산'}
def pat(d):return '('+'|'.join(map(re.escape,sorted(d,key=len,reverse=True)))+')'
def post(t,last='이',other='가'):return last if (ord(t[-1])-44032)%28 else other
def informal(z):return z not in ('です','ですか','ですね','ですよ','なんです','でした','ます','ませんか','ありますか')
_HOB=pat(_HOBBY)
_PLACE=pat(_DEST)
_RECENT=r'(?:(?:私|僕|俺)の)?(?:最近の|今の|いまの|今月の)?(?:私の|僕の|俺の)?'
_MOOD=r'(です|だ|だよ|ですか|ですね|ですよ|なんだ|なんです|だった|でした|かな)?'
_ASK=re.compile(r'(?:(?:今度|こんど|たまには|一緒に|いっしょに|二人で|よかったら|良かったら|もしよければ|せっかくだし|ちょっと|この後|あとで|今から)){1,3}(?:気分転換|お茶|散歩|食事|練習|勉強|休憩|ランチ|ゲーム|買い物|運動|ジョギング|ドライブ)(?:を)?し(?:ない|ませんか)')
_ACT={'気分転換':'기분 전환','お茶':'차 한잔','散歩':'산책','食事':'식사','練習':'연습','勉強':'공부',
      '休憩':'잠깐 쉬','ランチ':'점심 먹','ゲーム':'게임','買い物':'쇼핑','運動':'운동','ジョギング':'조깅','ドライブ':'드라이브'}
_WHEN={'今度':'다음에','こんど':'다음에','たまには':'가끔은','一緒に':'같이','いっしょに':'같이',
       'よかったら':'괜찮으면','良かったら':'괜찮으면','もしよければ':'괜찮으면','せっかくだし':'이왕 이렇게 된 거',
       'ちょっと':'잠깐','この後':'이따가','あとで':'나중에','今から':'지금부터'}
def invitation(t,q):
    if not _ASK.fullmatch(t) or ('二人で' in t or not q and not t.endswith('ませんか')):return ''
    m=re.fullmatch(pat(_WHEN)+r'(一緒に|いっしょに|ちょっと)?'+pat(_ACT)+r'を?し(ない|ませんか)',t)
    if not m or m[1]==m[2]:return ''
    at,extra,action,neg=m.groups()
    if at in ('一緒に','いっしょに') and extra in ('一緒に','いっしょに'):return ''
    prep=_WHEN[at]+(' '+_WHEN[extra] if extra else '')
    if action=='休憩':
        if '잠깐' not in prep:prep+=' 잠깐'
        stem='쉴'
    elif action=='ランチ':stem='점심 먹을'
    else:stem=_ACT[action]+'할'
    return prep+' '+stem+('래?' if neg=='ない' else '래요?')
def invite_ok(src,target):
    if not ('しない' in src and src.rstrip().endswith(('?','？')) and '?' in target):return False
    v=flat(src)
    if not v.endswith('?'):return False
    exact=invitation(v[:-1],True)
    return bool(exact and target.strip()==exact)
def flat(s):
    return re.sub('[ 　、,]','',unicodedata.normalize('NFKC',s))
def favorite(t,q):
    if '今月' in t or len(re.findall('(?:私|僕|俺)の',t))>1:return ''
    if q and re.search('(?:私|僕|俺)の',t):return ''
    m=re.fullmatch(_RECENT+r'マイブーム(?:って|は)(?:何|なに|何か|なにか)(ですか|です|なの|なんですか|ある|ありますか|がある|がありますか)?',t)
    if m and (q or m[1] in ('ですか','なんですか','ありますか','がありますか')):
        if re.search(r'何か|なにか',t):
            if not m[1] or not m[1].endswith(('ある','ありますか')):return ''
            return '요즘 푹 빠진 게 있'+('어?' if m[1].endswith('ある') else '어요?')
        return '요즘 뭐에 푹 빠져 있'+('어요?' if 'です' in t else '어?')
    if q:return ''
    if re.fullmatch(_RECENT+r'マイブーム(?:じゃない|ではない|じゃありません|ではありません)(?:んです|よ)?',t):
        return '요즘 푹 빠진 건 아니'+('에요.' if 'ません' in t or 'です' in t else '야.')
    if re.fullmatch(r'(?:最近の|今の)?マイブーム'+_MOOD,t):
        m=re.search(_MOOD+'$',t)
        if not m or m[1]=='ですか':return ''
        if m[1] in ('だった','でした'):return '한동안 푹 빠져 있었'+('어요.' if m[1]=='でした' else '어.')
        if not m[1]:return '요즘 푹 빠진 것'
        if m[1]=='かな':return '요즘 푹 빠진 건가 봐.'
        return '요즘 푹 빠져 있'+('어.' if informal(m[1]) else '어요.')
    a=re.fullmatch(_RECENT+r'マイブームは'+_HOB+_MOOD,t)
    b=re.fullmatch(_HOB+r'が'+_RECENT+r'マイブーム'+_MOOD,t)
    m=a or b
    if m and m[2]!='ですか':
        item=_HOBBY[m[1]];tag=m[2]
        subject=('제가 ' if not informal(tag) else '내가 ') if any(x in t for x in ('私の','僕の','俺の')) else ''
        if tag in ('だった','でした'):
            return '한동안 '+subject+item+'에 푹 빠져 있었'+('어.' if tag=='だった' else '어요.')
        if tag=='かな':return '요즘 '+item+'에 푹 빠진 것 같아.'
        if t.startswith('今月') or '今月の' in t:return ''
        ending='야.' if informal(tag) else '예요.'
        if post(item)=='이':ending='이야.' if informal(tag) else '이에요.'
        if a:return '요즘 '+subject+'푹 빠진 건 '+item+ending
        return '요즘 '+subject+item+'에 푹 빠져 있'+('어.' if informal(tag) else '어요.')
    m=re.fullmatch(r'(?:最近の|今の)?マイブーム(?:というか|っていうか|って言うか)(?:最近の|最近)?(お気に入り(?:の)?|よく行く)(楽しみな|楽しみの)?'+_PLACE+r'(かもしれない|かも|かな|なんです|だよ|なんだ|です)?',t)
    if not m:return ''
    quality,fun,place,end=m.groups()
    place=_DEST[place]
    start='요즘 푹 빠졌달까, '
    if quality=='よく行く':pred='자주 가는 '
    elif fun:pred='마음에 쏙 들어서 갈 때마다 기대되는 '
    else:pred='특히 마음에 드는 '
    base=start+pred+place
    if end in ('かもしれない','かも'):return base+'일지도 몰라.'
    if end=='かな':return base+'인 것 같아.'
    if not end:return base+'…'
    f=not informal(end)
    return base+(('이에요.' if f else '이야.') if post(place)=='이' else ('예요.' if f else '야.'))
def interest(t,q):
    m=re.fullmatch(r'(最近|いま|今|この頃|今何か|最近何か|最近なんか)?(?:は|って)?(?:ハマ|はま|嵌ま)って(?:い)?る(?:もの|物|こと|事)(?:が|って|は)?(ある|ありますか|あるの|あります|何|何ですか)',t)
    if m and (q or m[2].endswith('か')):
        if m[2].startswith('何'):return '요즘 뭐에 빠져 있'+('어요?' if 'です' in m[2] else '어?')
        return '요즘 빠져 있는 게 있'+('어요?' if 'ます' in m[2] else '어?')
    m=re.fullmatch(r'(?:最近|いま|今|この頃)?(?:は)?(?:何|なに)に(?:ハマ|はま|嵌ま)って(?:い)?(るの|る|るんですか|ますか|いるの|るんだ)',t)
    if m and (q or m[1].endswith('か')):return '요즘 뭐에 빠져 있'+('어요?' if 'すか' in m[1] else '어?')
    if q:return ''
    if re.fullmatch(r'(?:前|昔)は(?:ハマ|はま)って(?:い)?たけど(?:ね|さ)?',t):return '예전엔 푹 빠져 있었는데…'
    m=re.fullmatch(r'(?:最近|いま|今|この頃)?'+_HOB+r'に(?:ハマ|はま)って(?:い)?(ます|る|た|ました)(?:よ|んだ)?',t)
    if m:
        if m[2] in ('た','ました'):
            if re.match('今|いま',t):return ''
            return ('요즘' if t.startswith(('最近','この頃')) else '한동안')+' '+_HOBBY[m[1]]+'에 푹 빠져 있었'+('어요.' if m[2]=='ました' else '어.')
        return ('요즘 ' if t.startswith(('最近','この頃')) else '')+_HOBBY[m[1]]+'에 푹 빠져 있'+('어요.' if m[2]=='ます' else '어.')
    return ''
def outings(t,q,prior,posttext):
    if q:
        m=re.fullmatch(pat(_LEISURE)+r'はどこ(ですか|なの|にする|にしようか|にしますか)?',t)
        if m:
            prefix={'旅行先':'여행은','お出かけ先':'나들이는','行き先':'목적지는'}.get(m[1])
            if m[2] in ('にする','にしようか','にしますか'):
                dest=_LEISURE[m[1]]
                return dest+post(dest,'은','는')+' 어디로 ' + ('할까요?' if m[2]=='にしますか' else '할까?')
            if prefix:return prefix+' 어디로 가'+('세요?' if m[2]=='ですか' else '?') if m[1]!='行き先' else '목적지는 어디'+('예요?' if m[2]=='ですか' else '야?')
    if q:return ''
    place=re.fullmatch(pat(_LEISURE)+'としては(?:ね|さ)?',t)
    if place:return _LEISURE[place[1]]+'으로는…' if post(_LEISURE[place[1]])=='이' else _LEISURE[place[1]]+'로는…'
    if t in ('ところがあって','とこがあって','そういうところがあって','そういうとこがあって'):
        if 'そういう' in t or re.search(r'(?:みたいな|そうな|らしい|よく行く|綺麗な|きれいな|お気に入りの|がある|にある)[。…]?$',prior):
            return '그런 곳이 있는데…'
        return '그런 데가 있는데…'
    m=re.fullmatch(r'(ジビール|地ビール|ビール|コーヒー|お茶|日本酒|焼酎|ワイン|紅茶|チョコレート)の(?:なんか|何か)?(ワイン|ビール|お茶|コーヒー|紅茶|日本酒|焼酎|チョコレート)(?:版|バージョン)みたいな(ところがあって|の|感じ)?',t)
    if m and m[1]!=m[2]:
        native={'地ビール':'지역 맥주','ジビール':'지역 맥주','ビール':'맥주','ワイン':'와인','コーヒー':'커피',
                '日本酒':'사케','焼酎':'일본 소주','紅茶':'홍차','お茶':'차','チョコレート':'초콜릿'}
        if m[1]=='ジビール' and m[2] not in ('ワイン','日本酒','焼酎'):return ''
        if m[1] in ('地ビール','ジビール') and m[2]=='ビール':return ''
        base=native[m[1]]+'의 '+native[m[2]]+' 버전 같은'
        if m[3]=='ところがあって':return base+' 곳이 있는데…'
        if m[3]=='感じ':return base+' 느낌이야.'
        if not m[3] and posttext.startswith(('ところ','とこ','お店','店','場所')):return base+'…'
        return base+' 거야.'
    if re.fullmatch('(?:なんか|何か)?(?:ね|さ)?(?:水|景色|空気|風景|街|海|川|夜景|山|庭|公園|空|店内|部屋)が(?:きれい|綺麗|キレイ)だと',t):
        if re.match(r'^(?:(?:は|も|だけ|そう|って)|思|言|い[ういっわえ]|聞|考え|感じ|書|知|話|教え|願|伝え|信じ|分か|わか|勘違|認|判|決|勧|思っ|嬉|うれし)',posttext):return ''
        loc=re.search(pat(_LOOK)+'が',t)[1]
        name=_LOOK[loc]
        a='깨끗' if loc in ('水','部屋','空気','街','庭','店内','公園','川') else '예쁘'
        return ('있잖아, ' if t.startswith(('なんかね','何かね')) else '')+name+post(name)+(' 깨끗하면…' if a=='깨끗' else ' 예쁘면…')
    m=re.fullmatch(pat(_LOOK)+r'が(?:きれい|綺麗|キレイ)ってことは(?:それだけ)?自然が多いから(?:結構|けっこう)?道中(?:も)?',t)
    if m:
        name=_LOOK[m[1]]
        word='깨끗하다' if m[1] in ('水','空気','川') else '예쁘다'
        return name+post(name)+' '+word+'는 건 그만큼 자연이 풍부하단 거니까, 가는 길에도…'
    if re.fullmatch(r'分厚い(?:液晶|液晶テレビ|液晶モニター)みたいな',t):
        return '두꺼운 '+('액정 TV' if 'テレビ' in t else '액정 모니터' if 'モニター' in t else '액정')+' 같은 거.'
    return ''
def render(src,prior,following,terms):
    if not src or len(src)>78 or any(a in src for a,b in terms):return ''
    if re.search('[\\n\\t/／【】「」『』《》\\[\\]<>”“"‘’♪]|ブランド|商標|という名|題名|店名|商品名|社名|タイトル',src):return ''
    if re.search('(?:ブランド|商標|名前|題名|店名|商品名|社名|タイトル)(?:って|は|なら|が|はね|ですか)?[？?。…!！]?$',prior):return ''
    if re.match('(?:という|っていう|って言う|と呼|の意味|の名前|の商標|ってどういう|のブランド|というお店)',following):return ''
    word=flat(src)
    if any(c in word[:-1] for c in ('!','?','。','…')):return ''
    q=word.endswith('?')
    t=word.rstrip('。!?…')
    if not t or not re.search(r'マイブーム|ハマ|はまっ|嵌まっ|としては|みたいな|綺麗|きれい|キレイ|ところがあって|とこがあって|しない|しませんか|どこ',t):return ''
    ans=favorite(t,q) or interest(t,q) or outings(t,q,flat(prior),flat(following)) or invitation(t,q)
    if not ans or audit(src,ans,terms):return ''
    return wrap(ans)
