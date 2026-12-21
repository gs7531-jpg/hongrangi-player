"""Questions, degrees, and surprise in everyday product discussions.
Do not infer a command from a dangling ～にして in a multi-turn recording.
"""
import re
from ja_embedded_modal import full
from ja_daily import keys
from ja_dialog import number_ok
from ja_lessons import obj,via,particle
TALK={'エアコン':'에어컨','パソコン':'컴퓨터','テレビ':'TV','液晶テレビ':'LCD TV','有機ELテレビ':'OLED TV',
    'スマホ':'스마트폰','タブレット':'태블릿','スマートフォン':'스마트폰','冷蔵庫':'냉장고','電子レンジ':'전자레인지',
    'ドライヤー':'헤어드라이어','掃除機':'청소기','洗濯機':'세탁기','ゲーム機':'게임기','イヤホン':'이어폰',
    'カメラ':'카메라','ガラケー':'피처폰','モニター':'모니터','ブラウン管':'브라운관','家電':'가전제품','キッチン家電':'주방 가전',
    '車':'자동차','時計':'시계','家具':'가구','家':'집','家賃':'월세','旅行':'여행','お酒':'술','ビール':'맥주','自転車':'자전거',
    'ゲーム':'게임','野球':'야구','サッカー':'축구','映画':'영화','ファッション':'패션','服':'옷','スポーツ':'운동',
    '音楽':'음악','結婚':'결혼','恋愛':'연애','受験':'입시','勉強':'공부','読書':'독서','料理':'요리','政治':'정치'}
NOUN=keys(TALK)
_ATTR={'薄い':('얇','얇긴 한데'),'軽い':('가볍','가볍긴 한데'),'小さい':('작','작긴 한데'),'安い':('싸','싸긴 한데'),
       '静か':('조용하','조용하긴 한데'),'厚い':('두껍','두껍긴 한데'),'大きい':('크','크긴 한데')}
def focus(t,p):
    m=re.fullmatch(r'(でも|けど|いやでも)?(ほんまに?|本当に|ほんとに?|まじで|マジで)?('+NOUN+r')(とか|なんか|なんて)?(?:に|には|って|は|にも)?(?:全然|まったく|全く)?興味(?:が|は)?(なさすぎて|なさすぎる|なさ過ぎて|なさ過ぎる|ない|無い|ないんだよね|ないよ|なかった|なかったんだよね|ないんです|ある|あります|ありますか|あるの|なさそう)',t)
    if m:
        if m[5].startswith(('ある','あり')) and re.search('全然|全く|まったく',t):return ''
        target=TALK[m[3]]
        marker=(' 같은 건' if m[4] else '에는')
        lead=('근데 ' if m[1] else '')+('진짜 ' if m[2] else '')
        stem=m[5].replace('過','す')
        phrase={'なさすぎて':'관심이 너무 없어서…','なさすぎる':'진짜 관심이 없어.','ない':'관심 없어.','無い':'관심 없어.',
                'ないんだよね':'관심이 없거든.','ないよ':'관심 없어.','なかった':'관심 없었어.','なかったんだよね':'관심이 없었거든.',
                'ないんです':'관심이 없어요.','ある':'관심 있어.','あります':'관심 있어요.','ありますか':'관심 있으세요?',
                'あるの':'관심 있어?','なさそう':'관심이 없는 것 같아.'}.get(stem)
        if not phrase or p=='?' and stem.endswith('て') or stem=='あるの' and p!='?':return ''
        if '진짜' in lead:phrase=phrase.removeprefix('진짜 ')
        if re.search('全然|全く|まったく',t) and stem in ('ない','無い','ないんです','ないよ','なかった'):phrase='전혀 '+phrase
        return lead+target+marker+' '+(phrase[:-1]+'?' if p=='?' and phrase.endswith('.') else phrase)
    return ''

def things(t,p):
    m=re.fullmatch(r'(?:(?:えっ?|あの|まさかの|まさか|何|なに|いや|その)){0,6}('+NOUN+r')(とか|なんか)?(?:じゃない|ではない)(よね|ですよね|だよね|でしょうね|よな)',t)
    if m:
        if p not in ('?','') and 'まさか' not in t:return ''
        name=TALK[m[1]]
        subject=name+' 같은 건' if m[2] else name+'는' if name.endswith('TV') else particle(name,'은','는')
        return ('설마 ' if 'まさか' in t else '')+subject+(' 아니죠?' if m[3] in ('ですよね','でしょうね') else ' 아니지?')
    m=re.fullmatch(r'(?:え|いや)?('+NOUN+r')(?:とか)?(?:は)?(?:さ)?(?:もう)?(ちゃんと|ちゃんとした)?(最新モデル|最新型|新型|新しいモデル|新しいやつ)(?:とか)?に(して|した|したの|したのか|してる|してた|したんですか|したよ|替えた|変えた)(?:引っ越した(?:んやったら|んだったら))?',t)
    if m:
        if m[1] not in ('エアコン','パソコン','テレビ','スマホ','車','冷蔵庫','電子レンジ','タブレット','スマートフォン','洗濯機','ゲーム機','カメラ','イヤホン','掃除機','モニター','液晶テレビ'):return ''
        if m[4]=='して' and (p or '引っ越' in t or not ('とか' in t and 'さ' in t)):return ''
        name=TALK[m[1]]
        word={'最新モデル':'최신 모델','最新型':'최신형','新型':'신형','新しいモデル':'새 모델','新しいやつ':'새것'}[m[3]]
        stem=('이사했으면 ' if '引っ越' in t else '')+name+('도' if 'とか' in t.split(m[3])[0] else ' 말인데')+' '
        ending={'して':'바꾸고…','した':'바꿨어.','したの':'바꿨어?','したのか':'바꾼 거야?','してる':'바꿔서 쓰고 있어.',
           'してた':'바꿔서 쓰고 있었어.','したんですか':'바꾸셨어요?','したよ':'바꿨어.','替えた':'바꿨어.','変えた':'바꿨어.'}[m[4]]
        if '引っ越' in t and p!='?':return ''
        if p=='?' and ending.endswith('.'):ending=ending[:-1]+'?'
        return stem+via(word)+' '+ending
    m=re.fullmatch(r'('+keys(_ATTR)+r')(?:んだ)?けど\1(?:っていう)?体裁(?:は|を)保って(?:い)?る(?:けど|だけ)?(?:みたいな感じ(?:で|だよね|かな|です|なんだよね)?|みたいな|って感じ)?',t)
    if m and p!='?' and m[1]!='静か':
        return _ATTR[m[1]][1]+', 겨우 모양만 낸 정도'+('예요.' if t.endswith('です') else '랄까.')
    return ''

def respond(t,p):
    m=re.fullmatch(r'(?:でも|なんか|まあ|もう|もうなんか|ほんとに|本当に)?(寝たきり|破産|失敗|下り坂|赤字|別れ|倒産|ゴール|優勝|破局|結婚)(?:に向かって)?(?:まっしぐら|マッシグラ)(?:だよ|だよね|だね|だ|です|ですね|って感じ|じゃん)?',t)
    if m and p!='?':
        form={'寝たきり':'꼼짝없이 누워서만 지내게 생겼어','破産':'파산하게 생겼어','失敗':'실패하게 생겼어','下り坂':'계속 내리막길이야',
              '赤字':'적자를 면치 못하겠어','別れ':'헤어지는 건 시간문제야','倒産':'회사 망하는 건 시간문제야',
              'ゴール':'결승선을 향해 달려가는 거야','優勝':'우승을 향해 직진이야','破局':'곧 헤어지게 생겼어','結婚':'결혼까지 일사천리야'}[m[1]]
        if t.endswith(('です','ですね')) and not form.endswith('어'):return ''
        return ('이러다 ' if m[1] in ('寝たきり','破産','失敗','破局') else '')+form+('요.' if t.endswith(('です','ですね')) else '.')
    m=re.fullmatch(r'(?:でも|いやでも)?(これ|それ|あれ)(?:って|は)(?:さ)?(結構|けっこう|本当に|ほんとに|ちょっと|さすがに|結構ちょっと|かなり)?(衝撃|衝撃的|ショック|ショッキング|意外|びっくり)(?:だよね|だよな|だね|ですよね|だったよね|でしたね|だ|だった|でした)',t)
    if m and p!='?':
        who={'これ':'이건','それ':'그건','あれ':'저건'}[m[1]]
        degree={None:'','結構':'꽤 ','けっこう':'꽤 ','本当に':'정말 ','ほんとに':'정말 ','ちょっと':'좀 ','さすがに':'아무래도 ',
                '結構ちょっと':'꽤 ','かなり':'상당히 '}[m[2]]
        verb={'意外':'의외','びっくり':'놀랄 일','衝撃的':'충격적','ショッキング':'충격적'}.get(m[3],'충격')
        past=t.endswith(('だった','でした','だったよね','でしたね'))
        soft=t.endswith(('ですよね','でしたね','でした'))
        close='이었지' if past and verb!='의외' else '였지' if past else '이지' if verb!='의외' else '지'
        if t.endswith(('だ','だった','でした')):close=('이었어' if verb!='의외' else '였어') if past else '이야' if verb!='의외' else '야'
        if soft:close=close.replace('지','죠').replace('어','어요')
        return who+' '+degree+verb+close+'.'
    if t in ('いやでもそれにしても','いやそれにしても','でもそれにしても','それにしてもさ','それにしてもね') and p!='?':
        return ('아니, ' if t.startswith('いや') else '')+'그래도 그렇지.'
    return ''
def resolve(src,terms=()):
    if not src or any(k in src for k,_ in terms):return ''
    pair=full(src.strip('… '))
    if not pair:return ''
    t,p=pair
    out=focus(t,p) or things(t,p) or respond(t,p)
    return out if out and number_ok(src,out) else ''
