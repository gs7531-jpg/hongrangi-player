"""Read conversational particles at their actual scope.
Only complete constructions are handled here. A trailing question mark,
an intervening clause, and a quoted prohibition are different evidence."""
import re,unicodedata
from ja_dialog import audit,wrap
def flat(src):
    return re.sub('[ 、,　\t]','',unicodedata.normalize('NFKC',src).replace('...','…'))
def explain(src,prior='',following='',terms=()):
    if not src or len(src)>96 or any(k in src for k,_ in terms):return ''
    if re.search(r'[<>\r\n【】\[\]『』「」／♪\u202a-\u202e]',src):return ''
    v=flat(src)
    segment=v.strip('…')
    if re.search('…|。.+|!.+',segment) and not re.fullmatch('そうかも。えー?でも(?:すごい|凄い)[。!]?',segment):return ''
    t=segment.rstrip('。!？?')
    q=segment.endswith(('?','？'))
    if '?' in t or not t or '…' in v and q:return ''
    post=flat(following) if isinstance(following,str) else ''
    prev=flat(prior) if isinstance(prior,str) else ''
    ans=intent(t,q,post) or stance(t,q,prev,post) or expression(t,q,prev,post)
    if not ans or audit(segment,ans,terms):return ''
    return ans

_ADVICE={
 '入れば':'들어가면','行けば':'가면','帰れば':'돌아가면','戻れば':'돌아오면','住めば':'살면',
 '引っ越せば':'이사하면','泊まれば':'묵으면','働けば':'일하면','来れば':'오면','やれば':'하면',
 '引き受ければ':'맡으면','買えば':'사면','待てば':'기다리면','手伝えば':'도와주면'}
_WHO={'親戚':'친척들','両親':'부모님','母':'엄마','父':'아빠','親':'부모님','友達':'친구',
 'お母さん':'어머니','お父さん':'아버지','先生':'선생님','家族':'가족','みんな':'다들','うちの親':'우리 부모님'}
# Render するな as a quoted imperative, never as the speaker's
# proposal to mutually refrain from doing something.
_CMD={
 '来るな':'오지 말라는','行くな':'가지 말라는','やるな':'하지 말라는','するな':'하지 말라는',
 '帰るな':'돌아가지 말라는','話すな':'말하지 말라는','言うな':'말하지 말라는','見るな':'보지 말라는',
 '待つな':'기다리지 말라는','触るな':'만지지 말라는','動くな':'움직이지 말라는','泣くな':'울지 말라는',
 '笑うな':'웃지 말라는','開けるな':'열지 말라는','飲むな':'마시지 말라는','食べるな':'먹지 말라는',
 '使うな':'쓰지 말라는',
 '寝るな':'자지 말라는','走るな':'뛰지 말라는','書くな':'쓰지 말라는','読むな':'읽지 말라는',
 '近づくな':'가까이 오지 말라는','出るな':'나가지 말라는','来ないで':'오지 말라는','行かないで':'가지 말라는',
 '待たないで':'기다리지 말라는','逃げるな':'도망치지 말라는',
 '帰らないで':'돌아가지 말라는','触らないで':'만지지 말라는',
 '言わないで':'말하지 말라는','食べないで':'먹지 말라는','飲まないで':'마시지 말라는',
 '泣かないで':'울지 말라는','見ないで':'보지 말라는','動かないで':'움직이지 말라는',
 '買うな':'사지 말라는','呼ぶな':'부르지 말라는','渡すな':'건네지 말라는','置くな':'놓지 말라는',
 '座るな':'앉지 말라는','起きるな':'일어나지 말라는','立つな':'일어서지 말라는','捨てるな':'버리지 말라는',
 '教えるな':'알려 주지 말라는','答えるな':'대답하지 말라는','閉めるな':'닫지 말라는','渡せ':'건네라는','忘れるな':'잊지 말라는','入るな':'들어가지 말라는',
 'しろ':'하라는','やれ':'하라는','来い':'오라는','行け':'가라는','帰れ':'돌아가라는','出ていけ':'나가라는',
 '寝ろ':'자라는','起きろ':'일어나라는','食べろ':'먹으라는','見ろ':'보라는','教えろ':'알려 달라는',
 '黙れ':'입 다물라는','待て':'기다리라는','急げ':'서두르라는','止まれ':'멈추라는','やめろ':'그만두라는',
 '座れ':'앉으라는','立て':'일어서라는','読め':'읽으라는','話せ':'말하라는','働け':'일하라는',
 '同居しろ':'같이 살라는','一緒に住め':'같이 살라는','引っ越せ':'이사하라는','出て行け':'나가라는',
 '結婚しろ':'결혼하라는','辞めろ':'그만두라는','手伝え':'도와주라는','別れろ':'헤어지라는',
 '起こせ':'깨우라는','買え':'사라는','返せ':'돌려주라는','謝れ':'사과하라는','連絡しろ':'연락하라는'}
_PREFIX={'':'','もう':'이제 ','早く':'빨리 ','さっさと':'얼른 ','二度と':'다시는 ','絶対に':'절대로 ',
         '勝手に':'마음대로 ','今すぐ':'지금 당장 ','すぐ':'당장 ','今は':'지금은 ','もっと':'더 '}
def alt(d):return '(?:'+'|'.join(sorted(map(re.escape,d),key=len,reverse=True))+')'
def make_command(m):
    pre,cmd=m
    if pre=='二度と' and '말라는' not in _CMD[cmd] or pre in ('早く','さっさと','もっと') and '말라는' in _CMD[cmd]:return ''
    if pre=='もっと' and cmd not in ('寝ろ','働け','食べろ','飲め','読め','話せ','見ろ'):return ''
    return _PREFIX[pre]+_CMD[cmd]
_ACTION=r'('+alt(_PREFIX)+r')('+alt(_CMD)+r')(?:って(?:いう|言う)?|という)意味'
def intent(t,q,post):
    if '意味' not in t:return ''
    m=re.fullmatch(_ACTION+r'(で(?:言ったの|言ったんですか|言いましたか|言った|言ったのかな|言ったんじゃない|言ったわけじゃない)|なの|なんですか|ですか|じゃないよ|じゃない|ではない|じゃないです|じゃないんだよ)',t)
    if m:
        cmd=make_command(m.group(1,2))
        if not cmd:return ''
        end=m[3]
        if end in ('で言ったのかな',):return cmd+' 뜻으로 한 말일까?'
        if end in ('で言ったんですか','で言いましたか'):return cmd+' 뜻으로 하신 말씀이에요?'
        if end in ('ですか','なんですか'):return cmd+' 뜻이에요?'
        if end in ('で言ったの','なの','で言った') and q:return cmd+' 뜻으로 한 말이야?' if '言' in end else cmd+' 뜻이야?'
        if not q and end in ('で言ったんじゃない','で言ったわけじゃない'):return cmd+' 뜻으로 한 말은 아니야.'
        if not q and end in ('じゃないよ','じゃないんだよ','ではない','じゃないです'):return cmd+(' 뜻은 아니에요.' if end.endswith('です') else ' 뜻은 아니야.')
    question=q or bool(re.match(r'それとも(?:[^。？！!?]){1,74}',post))
    # The reported suggestion and command have separate agents. Never
    # extend this rule to an indirect quotation of a negative suggestion.
    actors={'あなた方家族が':'너희 가족이','あなたたちが':'너희가','あなたが':'네가','自分が':'직접',
            '家族が':'가족이','みんなで':'다 같이','家族で':'온 가족이','みんなが':'다들'}
    p=r'('+alt(actors)+r')('+alt(_ADVICE)+r')いいんじゃない(?:とか)?(?:って|と)(?:言う|いう)('+alt(_WHO)+r')の(?:イメージ|考え)としては'+_ACTION+r'で言った(?:の|のかな)?'
    m=re.fullmatch(p,t)
    if not m or m[3]=='みんな':return ''
    cmd=make_command(m.group(4,5))
    if not cmd:return ''
    topic=_WHO[m[3]]
    p='은' if (ord(topic[-1])-0xac00)%28 else '는'
    return (actors[m[1]]+' '+_ADVICE[m[2]]+' 되지 않겠냐던 '+topic+p+' '+cmd+(' 뜻으로 그런 거야?' if question else ' 뜻으로 말한 거야.'))
_HESITATE={
 'もう使わない':'이제 안 쓰게 되지 않을까','使わない':'안 쓰지 않을까',
 'もう行かない':'이제 안 가지 않을까','行かない':'안 가지 않을까','来ない':'안 오지 않을까',
 'もう来ない':'이제 안 오지 않을까','行けない':'못 가지 않을까','間に合わない':'시간 안에 못 맞추지 않을까',
 '間に合う':'시간 안에 맞출 수 있지 않을까','終わらない':'안 끝나지 않을까','忘れた':'잊어버린 게 아닐까',
 '違う':'뭔가 다른 게 아닐까','無理':'무리 아닐까','それはない':'그건 아닐 것 같다는',
 '間違ってる':'틀린 게 아닐까','雨が降る':'비가 오지 않을까','雨が降らない':'비가 안 오지 않을까'}
def stance(t,q,prev,post):
    if q:return ''
    m=re.fullmatch(r'(?:いやー?)?(でも)?一周回(って|ったら)(?:なんか|何か)?(?:もう)?(?:逆に|かえって)(.*)',t)
    if m:
        end=m[3]
        endings={'':'오히려…','面白いよね':'오히려 재밌지 않아?','面白い':'오히려 재밌어.',
            '面白くなってきた':'오히려 재밌어지기 시작했어.','好きになった':'오히려 좋아졌어.',
            '好きになっちゃった':'오히려 좋아져 버렸어.','嫌いになった':'오히려 싫어졌어.',
            '気になってきた':'오히려 신경 쓰이기 시작했어.','いいよね':'오히려 괜찮지.',
            'ありだよね':'오히려 괜찮지.','いいかも':'오히려 괜찮을지도 몰라.','いい':'오히려 괜찮아.'}
        if end not in endings or re.search('公園|コース|運動場|駅前|周回|トラック|走っ|道順',prev+post):return ''
        return ('아니, ' if t.startswith('いや') else '')+('근데 ' if m[1] else '')+'돌고 돌아 '+endings[end]
    m=re.fullmatch(r'(何だろう|なんだろう|何ていうか|なんていうか|なんか|何か)?('+alt(_HESITATE)+r')(?:のではないか|んじゃないか)(?:って|と)(?:いう)?気が(するんだけどね|するんだけど|するね|する|します|するんだよね)(なんとなくね|何となくね)?',t)
    if m:
        a=('뭐랄까, ' if m[1] not in (None,'なんか','何か') else '')
        b='왠지 ' if m[4] or m[1] in ('なんか','何か') else ''
        bit=_HESITATE[m[2]]
        if m[2]=='それはない':
            return a+b+'그건 아닐 것 같'+('은데.' if 'けど' in m[3] else '아요.' if m[3]=='します' else '아.')
        finish={'する':'싶어.','するね':'싶네.','するんだよね':'싶거든.','します':'싶어요.',
                'するんだけど':'싶은데…','するんだけどね':'싶은데 말이야.'}
        return a+b+bit+' '+finish[m[3]]
    if m:=re.fullmatch(r'(?:でも|いやでも)?(使わない|行かない|来ない|会わない|見ない|食べない|やめる|終わり|無理|帰る|できない|いらない)ってどういう',t):
        obj={'使わない':'안 쓴다니','行かない':'안 간다니','来ない':'안 온다니','会わない':'안 만난다니','見ない':'안 본다니',
             '食べない':'안 먹는다니','やめる':'그만둔다니','終わり':'끝이라니','無理':'무리라니','帰る':'돌아간다니',
             'できない':'못 한다니','いらない':'필요 없다니'}
        return ('근데 ' if t.startswith(('でも','いや')) else '')+obj[m[1]]+', 그게 무슨…'
    if m:=re.fullmatch(r'(?:まあ)?(言いたいことは|言ってることは|言っていることは|どういうことかは)?イメージとしては(?:わかる|分かる)(んですが|んだけど|けど実際には違うよ|けど|んだよね|よ)?',t):
        front='무슨 말인지는 ' if m[1] else '어떤 느낌인지는 '
        tail={None:'알겠어.','けど実際には違うよ':'알겠는데 실제로는 달라.','けど':'알겠는데…','んだよね':'알겠거든.',
              'んですが':'알겠는데요…','んだけど':'알겠는데…','よ':'알겠어.'}
        return front+'대충 '+tail[m[2]]
    if m:=re.fullmatch(r'(いっぱい|たくさん|沢山|色々|いろいろ)(受ける|見る|行く|買う|参加する|試す|選ぶ|作る|使う)(?:っていう|という)(?:のは|のも)イメージとしては(?:わかる|分かる)(んですが|んだけど|けど|よ)?',t):
        sub={'見る':'많이 본다는','行く':'여러 곳에 간다는','買う':'많이 산다는','参加する':'여러 번 참여한다는',
            '試す':'이것저것 해 본다는','選ぶ':'여러 개 고른다는','作る':'많이 만든다는','使う':'많이 쓴다는'}
        if m[2]=='受ける':
            if re.search('診察|治療|検査|手術|授業|講義|注文|依頼|相談|被害',prev+post):return ''
            if re.search('大学|受験|入試|高校|学校|学部',prev+post):
                bit='여러 번 지원한다는' if re.search('同じ|[数何一二三四五六七八九0-9]回',post) else '여러 군데 지원한다는'
            elif re.search('試験|受験|テスト',prev+post):bit='시험을 여러 번 본다는'
            else:return ''
        else:bit=sub[m[2]]
        return bit+' 건 대충 감이 '+('오는데요…' if m[3]=='んですが' else '오는데…' if m[3] in ('んだけど','けど') else '와.')
    return ''
_ABOUT={
 'そういう感じ':'그런 느낌','そんな感じ':'그런 느낌','そういうこと':'그런 뜻','少し違う':'조금 다른 것',
 'ちょっと違う':'조금 다른 것','ちょっと怖い':'조금 무서운 것','ちょっと変':'조금 이상한 것',
 '落ち着く':'마음이 편해지는 느낌','何か落ち着く':'뭔가 마음이 편해지는 느낌','なんか落ち着く':'뭔가 마음이 편해지는 느낌',
 '緊張する':'긴장되는 느낌','懐かしい':'어딘가 그리운 느낌','嬉しい':'기쁜 마음',
 '不安':'불안한 느낌','ちょっと不安':'조금 불안한 느낌'}
_PLACES={'そこ':'거기','ここ':'여기','あそこ':'저기','この店':'이 가게','あの店':'저 가게','この場所':'이곳',
 'この辺':'이 근처','この辺り':'이 근처','この公園':'이 공원','この駅':'이 역','あの駅':'저 역'}
def expression(t,q,prev,post):
    if q:
        if t=='あれはあれでよかったんじゃない':return '그건 그것대로 괜찮지 않았어?'
        if t=='それはそれでよかったんじゃない':return '그건 그것대로 괜찮지 않았어?'
        return ''
    if re.fullmatch('いやー?でもそれにしても(?:さ|ね)?',t):return '아니, 그래도 그렇지…' if t.endswith(('さ','ね')) else '아니, 그래도 그렇지.'
    if t in ('まあねまあそうだね','まあまあそうだね','まあねそうだね','まあそうだね'):return '뭐, 그렇긴 하지.'
    if t in ('そうだろうねそう','そうだろうねうん'):return '그렇겠지. 응.'
    if t in ('そうかも。えーでもすごい','そうかも。えでもすごい','そうかも。えーでも凄い'):return '그럴지도 모르지. 와, 그래도 대단하다.'
    if t in ('えーでもすごい','えでもすごい','えーでも凄い'):return '와, 그래도 대단하다.'
    if m:=re.fullmatch(r'(?:まあ)?(そう|それ|あれ|これ)は(?:それ|あれ|これ)で(大変|いい|良い|楽しい|困る|あり|よかった|良かった)(だよね|よね|だね|ね)?',t):
        if not t.removeprefix('まあ').startswith(m[1]+'は'+m[1]+'で'):return ''
        what={'それ':'그건','あれ':'그건','これ':'이건'}.get(m[1])
        if not what:return ''
        item={'大変':'힘들','いい':'괜찮','良い':'괜찮','楽しい':'재밌','困る':'곤란하','あり':'괜찮','よかった':'괜찮았','良かった':'괜찮았'}[m[2]]
        stay='이것대로' if m[1]=='これ' else '그것대로'
        return what+' '+stay+' '+(item+('지.' if m[3] in ('だよね','よね',None) else '네.'))
    if m:=re.fullmatch(r'('+alt(_PLACES)+r')(?:って|は|に)?(?:何か|なんか)?前(?:に|にも)(?:一度)?来た(?:ような)?気が(する|します|するね|するんだけど)',t):
        article={'する':'같아.','するね':'같네.','します':'같아요.','するんだけど':'같은데…'}[m[2]]
        return _PLACES[m[1]]+' 전에도 '+('한 번 ' if '一度' in t else '')+'와 본 것 '+article
    if m:=re.fullmatch(r'(?:やっぱり)?(?:何か|なんか)?(?:うまく|上手く)(?:言えない|いえない|説明できない)(?:っていうか|というか)(?:さ|ね|な)?',t):
        return ('뭔가 ' if 'か' in t[:4] else '')+('잘 설명이 안 된달까.' if '説明' in t else '말로 잘 표현이 안 된달까.')
    if m:=re.fullmatch(r'('+alt(_ABOUT)+r')(?:っていうか|というか)(?:さ|ね|な)?',t):
        noun=_ABOUT[m[1]]
        return noun+('이랄까.' if (ord(noun[-1])-0xac00)%28 else '랄까.')
    if m:=re.fullmatch(r'(自然|季節|旅行|休み|休暇|音楽|食事|景色|生活|人生|仕事|毎日|時間|休日|時間|夏|春|冬|秋)を(?:結構|ちゃんと|十分|充分|すごく)?(楽しめて|楽しんで)い?る(?:っていうか|というか)(?:さ|ね|な)?',t):
        obj={'自然':'자연을','季節':'계절을','旅行':'여행을','休み':'쉬는 시간을','休暇':'휴가를','音楽':'음악을','食事':'식사를',
             '景色':'경치를','生活':'일상을','人生':'인생을','仕事':'일을','毎日':'하루하루를','時間':'시간을','休日':'휴일을',
             '夏':'여름을','春':'봄을','冬':'겨울을','秋':'가을을'}
        manner='제대로 ' if 'ちゃんと' in t else '충분히 ' if '分' in t else '꽤 ' if '結構' in t else '정말 ' if 'すごく' in t else ''
        return obj[m[1]]+' '+manner+('즐길 수 있달까.' if m[2]=='楽しめて' else '즐기고 있달까.')
    if m:=re.fullmatch(r'(?:まあ|うん)?(?:そう)?言われてみれば(?:そうか|そうだね|そうかも|確かに)',t):
        return '듣고 보니 '+('그럴 수도 있겠네.' if t.endswith('そうかも') else '그러네.')
    if m:=re.fullmatch(r'(?:これは|それは|あれは)?(偶然|たまたま)にしては(?:出来|でき)(?:過ぎ|すぎ)(てる|ている|だ|てます|じゃない)(?:よ|よね|ね)?',t):
        if 'じゃない' in t:return ''
        return '우연치고는 너무 절묘'+('하네요.' if 'ます' in t else '하네.')
    if m:=re.fullmatch(r'(?:ちゃんと|もう|すっかり)?(分かった|わかった|理解した|知ってる|知っている|伝えた|教えた|送った|返した|言った|話した|聞いた)つもりで(いた|いました|いたんだけど|いたけど|いたのに)',t):
        words={'分かった':'이해한','わかった':'이해한','理解した':'이해한','知ってる':'알고 있는','知っている':'알고 있는','伝えた':'전한','教えた':'알려 준',
              '送った':'보낸','返した':'돌려준','言った':'말한','話した':'얘기한','聞いた':'들은'}
        s=words[m[1]]
        return ('제대로 ' if t.startswith('ちゃんと') else '이미 ' if t.startswith('もう') else '다 ' if t.startswith('すっかり') else '')+s+' 줄 '+('알았어요.' if m[2]=='いました' else '알았어.' if m[2]=='いた' else '알았는데…')
    return ''

def tail(rows,terms):
    """Correct a reported question when its explicit alternative arrives.
    A college/exam noun may also settle 受ける a little later. Preserve all
    existing partial flags. No edits to the source text or media clock."""
    if len(rows)<2 or any(not isinstance(r,list) or len(r)!=4 or not r[2] or not r[3] for r in rows[-3:]):return False
    more=rows[-1];earlier=rows[-2]
    if any(not isinstance(x,(tuple,list)) or len(x)!=4 or not x[2] or not x[3] or
           '\n' in x[2] or len(x[2])>100 or '／' in x[2] or '【' in x[2] or
           '– ' in x[3] or any(k in x[2] for k,_ in terms) for x in (more,earlier)):return False
    if not 0<=more[0]-earlier[1]<=820:return False
    r=flat(more[2]).strip('。…')
    if re.match(r'それとも.{2,60}',r) and '[' not in earlier[3]+more[3]:
        s=earlier[2]
        if '意味で言った' in s and '…' not in s and not s.endswith(('。','!','！')):
            candidate=explain(s,'',more[2],terms)
            if candidate and candidate.endswith('거야?') and candidate.count('뜻으로')==1:
                revised=wrap(candidate)
                if earlier[3]!=revised:earlier[3]=revised;return True
    if not re.search(r'(?:大学|高校|専門学校|入試|受験|学校|学部)(?:を|に)?(?:[一二三四五六七八九何0-9]+回|受け|受験|出願)',r):return False
    if re.search('卒業|授業|講義|検査|講座|手術|契約',r) or '청취 불명]' in more[3] and '일부' not in more[3]:return False
    if re.fullmatch(r'(?:(?:ええ?|あー?|いや|でも|まあ|それにしても|それにしてもさ|そう|そうだね|うん|そうだよね|はい|そうね)){1,4}',flat(earlier[2]).strip('。…!?')):
        if len(rows)<3 or '[' in earlier[3] or earlier[1]-earlier[0]>2840:return False
        gap=earlier[0]-rows[-3][1]
        # A late cut can imply silence on screen within a continuous
        # utterance. Allow one short reply before an explicit exam count.
        cut=rows[-3][2].endswith('…') and rows[-3][3].endswith('[일부 청취 불명]')
        explicit=bool(re.search(r'(?:大学|高校|専門学校|入試|受験|学校|学部)(?:を|に)?[一二三四五六七八九何0-9]+回',r))
        if not 0<=gap<=(1900 if cut and explicit and more[0]-earlier[1]<=380 else 550):return False
        earlier=rows[-3]
    if more[0]-earlier[0]>9600:return False
    if not re.fullmatch(r'(?:いっぱい|たくさん|沢山|色々|いろいろ)受ける(?:っていう|という)(?:のは|のも)イメージとしては(?:わかる|分かる)(?:んですが|んだけど|けど|よ)?[。…]?',flat(earlier[2])):return False
    if any(k in earlier[2] for k,_ in terms):return False
    candidate=explain(earlier[2],'',more[2],terms)
    if not candidate or '지원' not in candidate:return False
    if '[' in earlier[3]:
        if not earlier[2].endswith('…') or not earlier[3].endswith('[일부 청취 불명]'):return False
        candidate=candidate.rstrip('… .')+'… [일부 청취 불명]'
    revised=wrap(candidate)
    if earlier[3]!=revised:earlier[3]=revised;return True
    return False
