"""Narrow Japanese constructions that are ambiguous in isolation.
Keep entity spelling, inflection, quotation and sentence boundaries.
Never use these surface forms to alter a user's source subtitles."""
import re
from ja_dialog import audit,wrap
KNOWN={
'ChatGPT':'챗GPT','チャットGPT':'챗GPT','チャットジーピーティー':'챗GPT',
'Google Gemini':'구글 제미니','Gemini':'제미니','ジェミニ':'제미니',
'YouTube':'유튜브','ユーチューブ':'유튜브','TikTok':'틱톡','ティックトック':'틱톡',
'Instagram':'인스타그램','インスタグラム':'인스타그램','インスタ':'인스타',
'Google':'구글','グーグル':'구글','iPhone':'아이폰','アイフォン':'아이폰',
'Netflix':'넷플릭스','ネットフリックス':'넷플릭스','Claude':'클로드','Microsoft':'마이크로소프트',
'Spotify':'스포티파이','スポティファイ':'스포티파이','スマホ':'스마트폰','スマートフォン':'스마트폰',
'タブレット':'태블릿','携帯電話':'휴대폰'}
_PERSON={'俺':'나','僕':'나','僕ら':'우리','私':'나','私たち':'우리','俺ら':'우리','お前':'너','君':'너'}
_BODY={'肩':'어깨','手':'손','足':'발','目':'눈','耳':'귀','声':'목소리','口':'입','体':'몸','顔':'얼굴','腕':'팔'}
PRODUCT='(?:'+'|'.join(map(re.escape,sorted(KNOWN,key=len,reverse=True)))+')'
def particle(word,yes='이',no='가'):
    final=word[-1]
    return yes if ('가'<=final<='힣' and (ord(final)-44032)%28) else no

def polish(t):
    t=re.sub(r'\.{3,}$','…',t)
    # A quoted suggestion with a rhetorical ending has positive force.
    if not re.search('なかったら|やめたら|なくちゃ|ないほう|だめ|ダメ|禁止|いけない|なくて',t):
        t=re.sub(r'たら(?:いい|良い)んじゃない(?:の|かな|か)?(?:みたいな|っていう|という)(話|提案|意見)が出てきて[…。]?$',r'たらどうかという\1が出てきて、',t)
    t=re.sub(r'^((?:現在|今)は?[二三四五六七八九2-9]人で(?:暮らして|住んで)い?る)と(?=(?:男|女|大人|子供|学生|家族|友達))',r'\1んだけど、',t)
    if re.search('家族|実家に入|同居|両親|結婚',t):
        t=re.sub('(?:擬実家|義実家)(?=に|を|で|から|と|の|へ)','配偶者の実家',t)
    t=re.sub(r'((?:見せ|聞かせ|教え|伝え)てあげ)る(?:こと|とか)ができなかったわけ(?:だ|よ)[。…]?$',r'\1られなかったんだよ。',t)
    # Non-action ゆっくりする at home is rest. Do not change an
    # explicit manner adverb, e.g. slowly reading, eating or speaking.
    t=re.sub(r'((?:実家|自宅|家|うち|部屋|宿|旅館|ホテル)で)(?:ゆっくり|のんびり)し(?:てた|た)(?:ほう|方)が(?:いい|良い)かな(?:みたいな|って感じ)[。…]?$',r'\1のんびり休むほうがいいかなって。',t)
    t=re.sub(r'((?:実家|自宅|家|うち|部屋|宿|旅館|ホテル)で)ゆっくりする(?=[。…]|つもり|のが|だけ|よ|$)',r'\1のんびり休む',t)
    t=re.sub(r'(?<=で)すごい(?=一人で|ひとりで|二人で)','',t)
    t=re.sub(r'(?:めっちゃ|すごく|ものすごく)?大酒を飲(?=み|む|ん|ま|め|も)','お酒をたくさん飲',t)
    t=re.sub(r'暖房(?:を)?つけても(?:何か|なんか)[。…]?$','暖房をつけても、',t)
    t=re.sub(r'^(?:これが)?しかも(?=ちょっと|少し|かなり|すごく|すごい|とても)','しかも',t)
    t=re.sub(r'(?:そういう|そんな)ことをやったりとかしてる人','そういうことをやっている人',t)
    # Reported statements can end in a benefit construction without
    # being a question. Do not add a request, command or implication of
    # asking someone else to pass on the words.
    if re.search('(?:交換|修理|変更|対応|返金|取り替え|配達)',t):
        t=re.sub(r'((?:無償|無料)で)(交換|修理|対応|変更|返金|配達)させて(?:頂|いただ)きます(?:って|と)言ってくれた[。…]?$',r'\1\2してくれると言ってくれた。',t)
    if re.search('学校|進学|進路|大学|高校|入学',t):
        t=re.sub(r'選抜隊だけが(?=(?:国公立|私立|国立|公立)?(?:大学|高校|学校|専門学校)に(?:行|進|入))','選ばれた生徒だけが',t)
    t=re.sub(r'((?:学校|大学|高校|専門学校|学院|大学院|私立|国公立|国立|公立)を目指す)(?:みたいな|ような)(?:ところ|とこ|こと)はあるんだろうけど[。…、]?$',r'\1人もいるだろうけど。',t)
    # A hesitation after 気がする often starts a new thought.
    t=re.sub(r'ところはまだある(?:の)?かなって(?:いう|言う)気はして(?:い)?る','部分はまだあると思う',t)
    t=re.sub(r'(?:あれ|それ)だけでも便利になったよねとは思うけどね','それだけでも便利になったと思うけどね',t)
    t=re.sub(r'(?:だいぶ|大分)性能も(?:すごい|すごく)?上がった(?:な)?って感じだし','性能もずいぶん良くなった気がするし',t)
    t=re.sub(r'^(?:ほんと|本当)(?:に)?そういう','本当にそういう',t)
    t=re.sub('今まで検索してたのをただ[。…、]?$','これまで検索していたものを、',t)
    t=re.sub(r'^(?:いや|そんな)?(?:何か|なんか)?私が使って(?:い)?るのは(?:なんか|何か)?(?:あの)?([一-龥]{2,6})とか[。…]?$',
             r'私が使うのは\1などだよ。',t)
    return t

def cleanup(src,t):
    t=re.sub(r'(그런|이런|저런|같은|그럴|있는|하는|없는|했던|그랬던)것(?=도|만|부터|까지|에|[은을이가]|[ .,…?!]|$)',r'\1 것',t)
    t=re.sub(r'(^| )나 (평소에|집에서|학교에서|밖에|직장에서) ',r'\1난 \2 ',t) if re.search(r'(?:私|わたし|俺|僕).*(?:してないから|なくて|だよね)',src) else t
    if re.fullmatch(r'(?:なんか|なんとなく)?(?:悲し|寂し|さびし|楽し|嬉し|うれし)くなる[。…]*',src):
        t=re.sub('진다[. ]*$','지네.',t).replace('뭔가 ','왠지 ')
    if 'のんびり休' in src or 'ゆっくりし' in src:
        t=t.replace('쉬는게','쉬는 게').replace('천천히 하는 게','느긋하게 쉬는 게').replace('천천히 하는게','느긋하게 쉬는 게')
        t=t.replace('느긋하게 쉬는 게 좋겠어.','느긋하게 쉬는 게 낫겠어.')
    if '立てかけ' in src:
        if re.search('들이닥|들이대|들이받|임대|빌리|들이밀|대여서',t):return ''
    if 'ながら' in src and re.search('ながら[。…]?$' ,src) and not re.search('残念|昔ながら|我ながら|恥ずかし|僭越',src):
        t=re.sub('면서[. ]*$','면서…',t)
    if 'ジェミニ' in src and '재민' in t:return ''
    if '達してない' in src and re.search(r'レベル|域|水準|段階|領域',src):
        t=t.replace('역량에','수준에').replace('단계는 아직 도달','단계에 아직 도달')
    if re.search(r'分かるから一応|一応分かるから',src):t=t.replace('알겠으니까 일단','일단 알긴 하니까').replace('일단 알겠으니까','일단 알긴 하니까')
    if 'エアコン' in src:t=t.replace('에어콘','에어컨')
    if re.search(r'暖房(?:を)?つけても',src):
        t=t.replace('난방해도','난방을 켜도')
        if src.rstrip('。,、…').endswith('ても'):t=t.rstrip('. …')+'…'
    if 'ChatGPT' in src or 'チャットGPT' in src:
        t=re.sub(r'(?:[Cc]hat|[Cc]at|챗|챈트|채팅|챠트|차트|채트|챕|채팅창) *GPT','챗GPT',t)
        if '챗GPT' not in t:return ''
    if (re.search(r'(?:交換|修理|変更|返金|対応|取り替え|配達)',src) and
            re.search('言ってくれた|言っていただいた|言って下さいました',src) and
            not re.search('[?？]|でしょうか|ましたか|くれたか',src)):
        t=t.replace('대상외','대상 외')
        t=re.sub('해 ?주신다고 해 ?주셨어요[.?!]?$', '해 주신다고 했어요.',t)
        t=re.sub('해 ?주신다고 해 ?주셨어[.?!]?$', '해 주신다고 했어.',t)
        t=re.sub('해 ?준다고 해 ?줬어([요]?)[.?!]?$',r'해 준다고 했어\1.',t)
        if t.endswith('?'):t=t[:-1]+'.'
    if '期限内だった' in src and re.search('早ければ|早かったら',src):
        t=re.sub(r'(\d+개월|한 달|두 달|세 달|일주일|하루) (?:더 )?(?:빠르면|빨랐으면|빨랐다면)',r'\1만 더 빨랐으면',t)
    if re.search('(?:始め|受け|行|通|進|当たり|目指|選ばれ)',src) and '私立大学' in src:
        t=t.replace('사립 대학을','사립대를').replace('사립대학을','사립대를').replace('사립 대학이','사립대가')
    if '国立大学' in src and '選ばれた生徒' in src:
        t=t.replace('선발된 학생만이','뽑힌 학생들만').replace('국립대학에','국립대에')
    if '部分はまだあると思う' in src:
        t=t.replace('부분은 아직도 있을 것이라고','부분은 아직 있다고')
    if 'だよ' in src and src.startswith('私が使うのは'):
        t=t.replace('등이야.',' 같은 거야.').replace(' 등이다.',' 같은 거야.')
    return t

def usable(src,t,terms):
    return t and not t.startswith('[') and not audit(src,t,terms)

def direct(src):
    """Resolve micro-constructions when all roles are lexically present."""
    from ja_units import activity
    clean=src.strip(' 。…')
    from ja_turns import qualify,speak,time_shift,frequent
    continuation=qualify(clean) or speak(clean) or time_shift(clean) or frequent(clean)
    if continuation:return continuation
    if re.search('歩|目指せ|アプリ|スマホ|携帯|タブレット|パソコン|iPhone',clean):
        result=activity(clean)
        if result:return result
    if re.fullmatch('(?:まあ|まず)?(?:そもそも)?(?:かなり|すごく|とても|すごい)?少ない(?:です|んです|んだ)?',clean):
        level='아주 ' if re.search('かなり|すご|とても',clean) else ''
        return ('애초에 ' if 'そもそも' in clean else '')+level+('적어요.' if clean.endswith('です') else '적어.')
    if re.fullmatch(r'(?:で)?(?:なんか|何か)?何に?もしないんだな(?:あ|ー)?みたいな(?:の|こと)があるから',clean):
        return '정말 아무것도 안 하는구나 싶을 때가 있어서…'
    m=re.fullmatch(r'(?:で)?(?:その)?(?:たまに|時々)(?:その)?(iPhone|アイフォン|スマホ|携帯|タブレット)(?:とか|や)?(?:その)?(?:携帯の|スマホの|携帯のスマホの|の)?アプリ(?:のやつ)?で(?:こう)?見ると(?:なんか|何か)?(?:本当に?|ほんとに?)?',clean)
    if m:
        device={'iPhone':'아이폰','アイフォン':'아이폰','スマホ':'스마트폰','タブレット':'태블릿'}.get(m[1],'휴대폰')
        sep=' 같은 걸로 앱을' if 'とか' in clean else ' 앱을'
        return '가끔 '+device+sep+' 보면'+(', 정말…' if re.search('本当|ほんと',clean) else '…')
    m=re.fullmatch(r'(だからって|だからといって|かといって|といっても)?(家の中|家|部屋|外|公園|ジム)で(筋トレ|運動|ストレッチ|体操|ランニング)(?:を)?しようとか(?:体|身体)(?:を)?動かそうとか(?:って|と)?(あんまり|あまり|ほとんど|全然)しない(から|んだよね|です|ので|けど)?',clean)
    if m:
        where={'家の中':'집에서','家':'집에서','部屋':'방에서','外':'밖에서','公園':'공원에서','ジム':'헬스장에서'}[m[2]]
        act={'筋トレ':'근력 운동을','運動':'운동을','ストレッチ':'스트레칭을','体操':'체조를','ランニング':'달리기를'}[m[3]]
        freq={'ほとんど':'거의','全然':'전혀'}.get(m[4],'별로')
        tail={'から':'없으니까…','んだよね':'없거든.','です':'없어요.','ので':'없어서…','けど':'없지만…'}.get(m[5],'없어.')
        return ('그렇다고 ' if m[1] else '')+where+' '+act+' 하거나 몸을 움직이는 일도 '+freq+' '+tail
    t=src.strip(' 。…')
    m=re.fullmatch(r'(?:(?:で|なんか|何か)?('+PRODUCT+r')とかで(?:見てるとさ|見てると|見ていると)[、 ]?)?(?:くだらない|くっだらない|つまらない)(?:の|もの)(?:ばっかり|ばかり)しか見て(?:い)?ない(?:んだ)?けど',t)
    if m:
        return (KNOWN[m[1]]+' 같은 데선 ' if m[1] else '')+'시시한 것만 보긴 하는데…'
    if re.fullmatch(r'(?:って|そう|こう)?なってくると(?:なんか|何か)?こう(?:その|あの|えっと)',t):
        return '그렇게 되면, 뭐랄까…'
    if re.fullmatch('(?:で)?(?:そこ|あそこ|ここ)が本家なんだけど',t):
        return ('여기가' if 'ここ' in t else '저기가' if 'あそこ' in t else '거기가')+' 본가인데…'
    # A separate, attested reason before an inheritance clause cannot
    # change who takes over the company or the family business.
    m=re.fullmatch(r'(?:で)?(?:あの|その)?(子ども|子供|息子|娘|家族|親|兄弟|姉妹|仲間|友達|両親)がいる(?:から|ので)[、。 ]*(?:で)?((?:本家|家系|家業|家名|会社|店|工場)(?:の跡)?を継ぐ人がいないと.{2,49})',t)
    if m:
        topic={'子供':'아이','子ども':'아이','息子':'아들','娘':'딸','兄弟':'형제','姉妹':'자매','家族':'가족','親':'부모님','両親':'부모님','仲間':'동료','友達':'친구'}[m[1]]
        second=direct(m[2])
        if second:
            polite=m[2].endswith(('でしょう','んです'))
            if m[2].endswith('からね'):
                second=re.sub('곤란하니까[.]$','곤란하잖아.',second)
            return topic+particle(topic)+' 있으니까'+('요. ' if polite else '. ')+second
    m=re.fullmatch(r'((?:本家|家系|家名|家業|店|会社|工場)(?:の跡)?)を継ぐ人がいないと(?:まあ?)?(今後|これから|将来)?(?:いろいろ|色々)?(困る|大変)(からね|から|よね|んだよ|んです|でしょう|よ)',t)
    if m:
        thing=m[1].replace('の跡','')
        obj={'店':'가게를 물려받을','会社':'회사를 물려받을','家業':'가업을 이을','工場':'공장을 물려받을','家名':'가문의 이름을 이을'}.get(thing,'집안의 대를 이을')
        when='앞으로 ' if m[2] else ''
        phrase='여러모로 ' if re.search('いろいろ|色々',t) else ''
        stem='곤란하' if m[3]=='困る' else '힘들'
        end={'からね':'곤란하니까.' if m[3]=='困る' else '힘들 테니까.',
             'から':'곤란하니까…' if m[3]=='困る' else '힘들 테니까…',
             'よね':stem+'겠지.','でしょう':stem+'겠죠.','んです':stem+'거든요.',
             'んだよ':stem+'거든.','よ':'곤란해.' if m[3]=='困る' else '힘들어.'}[m[4]]
        return obj+' 사람이 없으면 '+when+phrase+end
    m=re.fullmatch(r'(?:なんか|何か)?(俺ら|僕ら|私たち|俺|僕|私|君|お前)(?:には|に|は|って)?(肩|手|足|目|耳|声|口|体|顔|腕)(?:が|なんて|は)?(?:無い|ない)(?:んだ)?けどね',t)
    if m:
        who,part=_PERSON[m[1]],_BODY[m[2]]
        return who+particle(who,'은','는')+' '+part+particle(part)+' 없는데.'
    m=re.fullmatch(r'('+PRODUCT+r')(?:とか|など)にして(?:い)?る(?:みたいな|みたい|感じ|みたいだ)',t)
    if m and m[1] not in ('タブレット','携帯電話','iPhone','アイフォン','スマホ','スマートフォン'):
        return KNOWN[m[1]]+' 같은 걸 쓰는 것 같아.'
    m=re.fullmatch(r'(?:で)?(まだ(?:ほかにも|他にも)?あるのよ|まだあるんだよ|まだあるんだ|もう一つあるのよ)(今年|去年|昨年|来年)の(春|夏|秋|冬)に',t)
    if m:
        event='하나 더 있어.' if '一つ' in m[1] else '아직 더 있어.'
        year={'今年':'올','去年':'작년 ','昨年':'작년 ','来年':'내년 '}[m[2]]
        return event+' '+year+{'春':'봄','夏':'여름','秋':'가을','冬':'겨울'}[m[3]]+'에…'
    return ''

def fit_end(src,ko,prior='',domain=''):
    """Restore a modifier, open ending or afterthought, not a new subject."""
    if not ko or ko.startswith('['):return ko
    s=src.strip('。、 …')
    from ja_turns import frequency,participant
    t=participant(s,frequency(s,ko))
    if 'どうかしたの' in s:
        t=t.replace('어쩌다 그래?', '무슨 일 있어?').replace('?” 라고','?”라고')
    if re.search('最初にどこ(?:へ|に)',s):
        t=t.replace('어디어디 갈까','어디부터 갈까')
    if '波打ち際' in s:
        t=t.replace('파도받이','물가')
        if '拾いながら' in s:t=t.replace('줍고 ','주우며 ')
    if re.search('花嫁(?:さん)?を(?:見せ|紹介)',s):
        t=t.replace('신부님','신부').replace('보여주지','보여 주지')
    if '継ぐ人' in s and '本家' in s:t=t.replace('큰 집을 물려받을','집안의 대를 이을')
    if '配偶者の実家' in s or re.search('家族.*(?:義|擬)実家',s):
        t=t.replace('배우자의 본가','배우자 본가').replace('배우자의 친정','배우자 본가').replace('배우자 친정','배우자 본가')
        t=t.replace('가족이 통째로','가족이 다 같이').replace('가족 전원이','온 가족이')
        if re.search('に入って$',s):t=re.sub(r'들어가[.,… ]*$','들어가서…',t)
    if re.search('たら(?:いい|良い)んじゃない.*(?:提案|話|意見)が出てきて',s):
        t=re.sub('나와서[.,… ]*$','나와서…',t)
    if '暮らしてると' in s and re.search('人だから',s):
        t=t.replace('살면','살고 있는데').replace('이니까 역시','이라 아무래도').replace('아무래도 아무래도','아무래도')
        t=t.replace('둘이니까 아무래도','둘이라 아무래도').replace('살고 있는데 남자','사는데 남자')
    if '死ぬまで' in s and re.search('(?:言い続け|言ってい|言ってた|言ってる)',s):
        t=re.sub(r'(어머니|엄마|아버지|아빠)(는|가|은)가? (?:계속,? |자꾸 )?죽을 때까지(?:도)? (?:자꾸 |계속 )?',r'\1\2 돌아가실 때까지 ',t)
        t=t.replace('계속 말하고 그러니까…','계속 말씀하셨거든. 그래서…').replace('해, 빨리 결혼해라고','하라고')
    if re.search('倒れ(?:ちゃった|た|てしまった)',s) and not re.search('木|建物|家が|ドミノ|地震|風で|棚|いす|椅子',s):
        t=t.replace('넘어지는 느낌인데','쓰러진 것 같은데').replace('쓰러진 느낌인데','쓰러진 것 같은데')
    if 'だから' in s and re.search('花嫁|見せてあげ',s):
        t=t.replace('그래도 그래서','그래서').replace('신부 보여','신부를 보여')
    if re.search(r'親戚から(?:なんか|何か)?(?:うちら|私たち|私達|自分たち)が$',s):
        t=re.sub(r'(이외의|말고)(?: 더)? 주변(?:의)? ?친척들?(?:부터|으로부터|한테서) (?:우리들이|우리가)',r'말고 다른 친척들이, 우리가',t)
        t=t.replace('말고 다른 친척들이, 우리가','외에 다른 친척들 사이에서 우리가')
    if re.search('当然(?:結婚|就職|入学|卒業)',s):
        t=re.sub(r'거야 당연히 (.+)으니까[. ]*$',r'거지. \1으니까.',t)
    if re.fullmatch(r'(?:で)?(?:うち|家|我が家)が丸ごと',s):t='우리 집 식구가 다…'
    if re.search('(?:から|ば)(?:その)?(?:うち|家|私)の子に$',s):
        t=t.replace('들어가 버리면','들어가면').replace('우리 아이에게','우리 아이한테')
    if re.search('言ってくれた$|と言っていた$',s) and not src.endswith(('?','？')):
        if re.search('(?:交換|修理|対応|変更|返金|届け|取り替え)',s):
            t=re.sub(r'(교환|환불|수리|변경)해 ?드리겠다고 해 ?주셨다[.?!]?$',r'\1해 주겠다고 하셨어요.',t)
            t=t.replace('대상외','대상 외').replace('이번만큼 특별히','이번만 특별히')
            t=re.sub(r'(교환|환불|수리|변경)해 ?주신다고 해 ?주셨어([요]?)[.?!]?$',r'\1해 주신다고 했어\2.',t)
            t=re.sub(r'(교환|환불|수리|변경)해 ?준다고 해 ?줬어([요]?)[.?!]?$',r'\1해 준다고 했어\2.',t)
            if t.endswith('?'):t=t[:-1]+'.'
    if re.search('期限|保証期間|早かったら|早ければ',s) and '기한' in t:
        m=re.match(r'^([一二三四五六七八九十0-9]+[ヶかカ]月).+けど\1$',s)
        if m:
            t=re.sub(r'는데 (한 달|두 달|세 달|[0-9]+개월)[. ]*$',r'는데, \1…',t)
    if 'とも' not in s and re.fullmatch('(?:私|僕|俺)が使って(?:い)?るのは(?:何か|なんか|あの)?(?:翻訳|メール|検索|勉強|仕事|練習|料理|運動)',s):
        t=re.sub(r'(내가 쓰는 건|제가 쓰는 건|내가 사용하는 건) (?:뭔가 |그 |좀 )?',r'\1 ',t)
        t=re.sub(r'(번역|메일|검색|공부|일|연습|요리|운동)[. ]*$',r'\1…',t)
    if re.search(r'(?:を|のを)(?:ただ|その|なんか|こう)?$',s):
        t=re.sub(r'(거|것|부분|말|사람)(?:을|를)?(?: 그냥)?[. …]*$',r'\1을…',t) if re.search('(?:검색|기록|주문|예약|이야기|저장|사용|조회|신청|확인|번역)',t) else t
        t=t.replace('거을…','걸…').replace('것을…','걸…')
        t=re.sub(r'((?:영어|한국어|일본어|중국어|외국어|독일어|스페인어|프랑스어)를?)[. ]*$',r'\1…',t)
        if re.search('(?:英語|日本語|韓国語|外国語|中国語|フランス語|ドイツ語|スペイン語)を$',s):
            t=t.replace('꽤 그 ','꽤 ')
    if '検索してたのを' in s or '検索していたのを' in s:
        t=t.replace('정말 그런 실용적인 방식으로','실용적인 용도로 말이야.')
        t=t.replace('지금까지 검색하던','예전엔 검색하던')
    if re.search('(?:ている|てる)けど[、,]?(?:たまに|時々)',s):
        t=t.replace('하고 있지만 가끔','하긴 하는데, 가끔')
    if re.search('^(?:やっぱり?|やっぱね)?まだ(?:その)?(?:言語|言葉)でも人間に$',s):
        t='아직은 언어 면에서도 사람한테는…'
    if re.fullmatch('(?:が)?(?:分かる|わかる)から一応(?:で)?',s):
        if re.search('日本語|韓国語|英語|中国語|ドイツ語|フランス語|外国語|スペイン語',prior):
            t='일단 알아듣긴 하니까…'
    if re.search('なんていう|何て言う',s) and not re.search('[?？]$',s):
        t=t.replace('뭐라고 해야할까','뭐라고 해야 할까')
    if 'ちょ' in s and re.search('えっ?[、]?ちょ(?:っと)?待って$',s):
        t=re.sub(r'(?:어|에|뭐|아)[, ]*잠(?:깐|시)(?:만)? ?(?:기다려|기다려요|기다리|기다리세요)(?:줘)?[. !]*$','어, 잠깐만.',t)
        t=t.replace('자기 주변 사람들','내 주변 사람들') if re.search('今.{0,6}(?:関東|関西|九州|北海道|東北).{0,10}いるんだけど自分の周り',s) else t
    if '人たち' in s and '環境じゃなかったから' in s:
        t=t.replace('사립으로 가는 환경','사립학교에 가는 환경').replace('환경이 아니어서 이 근처 사람들.','분위기는 아니었거든. 이 근처 사람들은…')
    if domain=='university' and re.search('有名私立|有名な私立',s):
        t=t.replace('유명한 사립을','유명 사립대를').replace('유명한 사립 대학을','유명 사립대를').replace('유명 사립을','유명 사립대를')
        t=t.replace('사립대를 지향하는','사립대를 목표로 하는')
    if '家族' in s and re.search(r'(家族|友達|知人|親戚|友人|仲間|両親)に$',s):
        t=re.sub(r'((?:친척|친구|지인|가족|부모님)(?:들)?(?:에게|한테|께))[. ]*$',r'\1…',t)
    t=re.sub(r'\.{3,}[\s.]*$','…',t)
    return t

def guided(src,fn,terms):
    if not src or any(k in src for k,_ in terms) or len(src)>100:return ''
    t=src.strip(' 。…')
    from ja_clauses import group
    result=group(src,fn,terms)
    if result:return result
    result=direct(t)
    if result and usable(t,result,terms):return result
    # Japanese can put the actual speaker after the quotation. Translate
    # the quote first, never conflate its first person with the narrator.
    m=re.fullmatch(r'(?:なんか|何か)?[「『]?(.{3,36}?)[」』]?(?:とかって|とかと|って|と)('+PRODUCT+r')(が|は)(言ったりとか|言ったりして|言うんだよ|言ったんだ|言ってた|言ってました|言いました|言った|言ってるの)',t)
    if m and not re.search('[「『」』]',m[1]):
        quote=direct(m[1]) or fn(m[1])
        if usable(m[1],quote,terms) and '\n' not in quote:
            who=KNOWN[m[2]]
            handle=particle(who) if m[3]=='が' else particle(who,'은','는')
            quote=quote.rstrip('.… ')
            tail={'言ったりとか':' 같은 말도 하고…','言ったりして':' 같은 말도 해서…',
                '言うんだよ':'라고 하는 거야.','言ったんだ':'라고 했어.','言ってた':'라고 하더라.',
                '言ってました':'라고 하더라고요.','言いました':'라고 했어요.',
                '言った':'라고 했어.','言ってるの':'라고 하는 거야.'}[m[4]]
            result=who+handle+' “'+quote+'”'+tail
            if usable(t,result,terms):return result
    # Postposed 私 is a topic afterthought, not a final quotation.
    m=re.fullmatch(r'(.{4,28}?人もいて)[、。]?(?:やっぱり?)?(そんな|その|この)(?:域|水準|レベル|段階)に(?:まだ)?達して(?:い)?ないんだけど[、 ]?(私|僕|俺)(?:は)?と思って',t)
    if m:
        first=fn(polish(m[1])+'、')
        if usable(m[1],first,terms):
            prefix='그' if m[2]!='この' else '이'
            result=first.rstrip(' .…')+',\n나는 '+prefix+' 정도까진 못 갔다 싶었어.'
            if usable(t,result,terms):return result
    # A trailing genitive often receives its noun in the next cue. Keep
    # it open instead of turning it into a destination or an invitation.
    m=re.fullmatch(r'(.{3,42}(?:人は|学生は|人なら|なら|人とかは|ときは|学生なら|場合は))(?:(?:あの|まあ|なんか|こう|その|何か|やっぱり?)[、]?)*(都内|市内|県内|駅前|近所|郊外|大阪|東京)(?:とかの|などの|とかにある|などにある)(?:こう|その)?',t)
    if m and '？' not in src and '?' not in src:
        loc={'都内':'도쿄 시내','東京':'도쿄','大阪':'오사카','県内':'현 내','市内':'시내','郊外':'교외','駅前':'역 앞','近所':'근처'}[m[2]]
        stem=fn(m[1]+'、')
        stem=re.sub(r'[, .…?]+$','',stem)
        if usable(m[1],stem,terms) and stem.endswith(('은','는','면','때','경우')):
            result=stem+' '+loc+' 같은 곳에 있는…'
            if usable(t,result,terms):return result
    m=re.fullmatch(r'(.{0,24}?(?:有名|難関|地元の|人気の)?(?:国立|私立|国公立|公立)(?:学校|大学|高校)?を目指す)(?:みたいな|ような)(?:ところ|とこ|こと)はあるんだろうけど(?:あんまり|あまり)?(?:だから)?',t)
    if m and not re.search('なかった|ない|違う|というより',m[1]):
        head=m[1].replace('有名私立','有名な私立')+'人もいるだろうけど。'
        text=fn(head)
        if usable(t,text,terms) and '있' in text:return text.rstrip(' .…')+'…'
    # Keep both linked clauses. Do not join the next question to a
    # declarative sentence or translate the hesitation as its predicate.
    m=re.fullmatch(r'(.{4,45}?気はして(?:い)?る)[。、]?(?:何か|なんか)?(?:何て|なんて)(?:言|い)う(?:ん)?だろう',t)
    if m:
        part=fn(polish(m[1])+'。')
        if usable(m[1],part,terms) and not part.endswith('?'):
            result=part.rstrip(' .…')+'. 뭐라고 해야 할까?'
            if usable(t,result,terms):return result
    m=re.fullmatch(r'(.{7,38}?と思うけどね)[。、]?(?:なんか)?(.{5,38}?(?:って感じだし|気がするし))',polish(t))
    if m:
        first=fn(m[1]+'。')
        second=fn(m[2]+'。')
        if usable(m[1],first,terms) and usable(m[2],second,terms):
            result=first.rstrip(' .…')+'. '+second.rstrip(' .…')+'…'
            if usable(t,result,terms):return result
    # Split a long activity from a placement instruction. The trailing
    # clause still goes through the same number and negation checks.
    m=re.fullmatch(r'(?:なんか|何か)?(?:('+PRODUCT+r')(?:みたいなの|のようなもの|みたいなもの)を)?(スマホ|スマートフォン|タブレット|携帯電話|アイフォン|iPhone)(?:を|で)(?:こう)?立てかけて[、。]?(.{5,47}ながら)',t)
    if (m and m[1] not in ('携帯電話','スマホ','スマートフォン','タブレット','アイフォン','iPhone')
            and not re.search('って言|として|ながらも|なのに|並べ|使って',m[3])):
        app=KNOWN.get(m[1])
        device=KNOWN[m[2]]
        end=fn(polish(m[3]))
        if usable(m[3],end,terms) and re.search('면서[. …]*$',end):
            head=(app+' 같은 걸 ' if app else '')+device+particle(device,'을','를')+' 세워 놓고'
            if app:head=app+' 같은 걸 띄운 '+device+particle(device,'을','를')+' 세워 놓고'
            result=head+', '+end.rstrip('… .')+'…'
            if usable(t,result,terms):return result
    return ''
