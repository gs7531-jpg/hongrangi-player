"""Direction checks for requests, new information and counterfactual regret.

ないで may be a connective, a question, or a prohibition. A matching
predicate, the particle after it and the edge of the turn all matter.
"""
import re
from ja_verbs import NEG,LINK,root_and_prefix,past

_EXTRA={
 'やめ':'그만두','止まら':'멈추','とまら':'멈추','やめさせ':'그만두게 하',
 '止め':'멈추','やめてしまわ':'그만둬 버리',
 'やめちゃわ':'그만둬 버리','離れ':'떠나','離さ':'놓','放さ':'놓',
 '離れていか':'떠나가','いか':'가','いわ':'말하','言わ':'말하','み':'보','なくさ':'잃어버리','失くさ':'잃어버리',
 '泣か':'울','なか':'울','みせ':'보여 주','見せ':'보여 주','見せつけ':'과시하',
 'かえら':'돌아가','かまわ':'신경 쓰','触れ':'손대','さわら':'만지',
 '行ってしまわ':'가 버리','行っちゃわ':'가 버리','帰ってしまわ':'돌아가 버리',
 '帰っちゃわ':'돌아가 버리','置いていか':'두고 가','ほっとか':'내버려 두',
 '放っておか':'내버려 두','放っとか':'내버려 두','置いて行か':'두고 가',
 '消さ':'끄','消え':'사라지','出て行か':'나가','出ていか':'나가',
 '隠さ':'숨기','逃がさ':'놓치','逃げ':'도망가','死な':'죽','動か':'움직이',
 '動かさ':'움직이','怒鳴ら':'소리 지르','起こさ':'깨우','困らせ':'곤란하게 하',
 '近づか':'가까이 오','近寄ら':'가까이 오','騒が':'떠들','言わせ':'말하게 하',
 '大きな声を出さ':'큰 소리 내','大きな声出さ':'큰 소리 내',
 '無理をし':'무리하','ふざけ':'장난치','諦め':'포기하','あきらめ':'포기하',
 '振り向か':'뒤돌아보','話しかけ':'말 걸','開け':'열','閉め':'닫',
 '思い出さ':'떠올리','心配し':'걱정하','気にし':'신경 쓰',
 'よそ見し':'한눈팔','邪魔し':'방해하','誤解し':'오해하','勘違いし':'오해하'}
_QUAL={'お願い':'제발', 'お願いだから':'제발','頼むから':'제발','どうか':'제발',
 'お願いですから':'제발','絶対に':'절대','絶対':'절대','もうこれ以上':'더는',
 '急に':'갑자기','急には':'갑자기','これ以上':'더는','こんなに':'이렇게',
 '勝手に':'마음대로','勝手なこと':'제멋대로','そんな':'그렇게',
 '私を':'나를','僕を':'나를','俺を':'나를','私から':'나한테서','僕から':'나한테서',
 '今は':'지금은','こっち':'이쪽을','こっちを':'이쪽을','ここで':'여기서',
 'どこにも':'아무 데도','どこへも':'아무 데도','他の人に':'다른 사람한테',
 '人に':'남한테','誰にも':'아무한테도','だれにも':'아무한테도',
 '他の人には':'다른 사람한테는','そんなこと':'그런 말',
 'あんなこと':'그런 말','そんなに':'그렇게','やっぱり':'역시',
 'こんなこと':'이런 말','何度も':'몇 번씩이나'}
_ALLOW={'どこにも':('行か','いか','出かけ','出ていか','出て行か'),'どこへも':('行か','いか','出かけ'),
 '誰にも':('言わ','いわ','話さ','教え','見せ','会わ','渡さ','伝え','知れ'),'だれにも':('言わ','いわ','話さ','教え','見せ','会わ','渡さ','伝え'),
 '私から':('離れ','逃げ'),'僕から':('離れ','逃げ'),'そんな':('大きな声を出さ','大きな声出さ'),
 'こっち':('見','み','向か'),'こっちを':('見','み','向か')}
_TALK=('言わ','いわ','話さ','言わせ','話しかけ','書か')
_OBJ=('忘れ','見','み','起こさ','嫌いになら','置いて行か','置いていか','触ら','呼ば','助け','笑わ','困らせ','信じ','離さ','放さ','誘わ','待た')
def root(t,depth=0):
    if not t or len(t)>29:return
    item=root_and_prefix(t,NEG)
    if item:
        intro,(v,stem,_,_,ko,*_)=item
        if stem in ('い','こ','し') and (intro and intro.endswith(('그런 말 ','나한테 '))):return
        if '아무것도' in intro and stem not in ('し','やら','言わ','話さ','聞か','食べ','買わ','持た','決め','書か','飲ま'):return
        if v=='いる' and not intro:return
        return intro,_EXTRA.get(stem,ko),stem
    if _EXTRA.get(t):return '',_EXTRA[t],t
    if depth>=2:return
    for k in sorted((z for z in _QUAL if t.startswith(z)),key=len,reverse=True):
        r=root(t[len(k):],depth+1)
        if not r:continue
        intro,pred,stem=r
        if k in _ALLOW and stem not in _ALLOW[k]:continue
        if k.endswith('こと') and stem not in _TALK+('し','やら'):continue
        if k in ('私を','僕を','俺を') and stem not in _OBJ:continue
        if k in ('他の人に','人に','他の人には') and stem not in _TALK+('見せ','渡さ','教え','頼ま','伝え'):continue
        if not pred:continue
        part=_QUAL[k]
        if k.endswith('こと') and stem in ('し','やら'):part=part.replace('그런 말','그런 짓').replace('이런 말','이런 짓')
        if part in intro or k.endswith('こと') and intro:continue
        return part+' '+intro,pred,stem

def clean(src):
    return re.sub(r'[、,\s]','',src).rstrip('。．.!！?？…')
_REGRET=re.compile(r'(.{1,30}?)(なきゃ|なけりゃ|なければ|なかったら|ないほうが|ない方が)(?:よかった|良かった)(んだ|んだよ|んだね|んだな|のに|んです|んですよ|んだろうか|のかな|のかも|よね|なあ|なぁ|な|よ|ね|かな|です|ですね|ですよ|んだけど)?')
_MORE=r'(?:もう)?(?:少し|ちょっと|すこし|ちょい)だけ(?:だよ|でいい|お願い)?'
_PLEA=re.compile(r'(.{1,32}?)ないで(よね|ね|よ|くださいね|くださいよ|ください|下さい|くれ|くれよ|ほしい|欲しい|ほしいんだ|ほしいです|くれませんか|くれない|くれる|ってば|ったら)?('+_MORE+r')?')
def regret(t,q):
    reason=re.match(r'(?:こんなことなら|こうなるなら|こうなると分かっていたら|こうなるってわかってたら|こんなことになるなら|こんなことになるんだったら|こうなるんだったら|こうなることが分かっていたら)',t)
    if reason:
        if q or t[reason.end():].startswith(('こんなことなら','こうなる')):return ''
        core=_REGRET.fullmatch(t[reason.end():])
        if not core or core[3] in ('のに','のかな','のかも','かな'):return ''
        body=regret(t[reason.end():],q)
        return '이럴 줄 알았으면 '+body if body else ''
    m=_REGRET.fullmatch(t)
    if not m:return ''
    r=root(m[1])
    if not r or not r[1] or m[2]=='なかったら':return ''
    lead,pred,stem=r
    if stem in ('い','始まら','終わら','死な','知れ','止まら','動か','消え') or '제발' in lead:return ''
    if lead.endswith('말 ') and pred=='말하':pred='하'
    base=lead+pred+'지 '
    suffix=m[3] or ''
    if suffix in ('のかな','かな','んだろうか'):return base+'말 걸 그랬나?'
    if suffix=='のかも':return base+'말 걸 그랬나 봐.'
    if q and suffix not in ('よね','ですね'):return ''
    if suffix=='のに':return base+'않는 게 나았을 텐데.'
    if suffix in ('んだけど',):return base+'말 걸 그랬는데…'
    if suffix in ('なあ','なぁ','な'):return base+'말걸…'
    if suffix in ('よね','ですね'):return base+'말 걸 그랬'+('죠?' if suffix=='ですね' else '지?')
    if suffix in ('んだね','んだな','ね'):return base+'말 걸 그랬네.'
    return base+'말 걸 그랬'+('어요.' if 'です' in suffix else '어.')

def retrospective(t,q):
    if q:return ''
    m=re.fullmatch(r'(こんなことなら|こうなるんだったら|こんなことになるなら)?(無理して|無理をして|わざわざ|あんなこと|こんなこと|そんなこと|勢いで|軽い気持ちで|あの時|つい|最初から)?(.{1,12}?)(?:んじゃ|んぢゃ)なかった(な|なあ|なぁ|よ|です|よな)?',t)
    if not m:return ''
    from ja_verbs import BASIC
    verbs=('言う','いう','話す','聞く','頼む','お願いする','買う','見る','引き受ける','信じる','約束する','送る','来る','行く','帰る','貸す','借りる','連絡する','電話する','食べる','飲む','読む','誘う','やる','待つ','開ける','触る','乗る','会う','答える','教える','見せる','あきらめる','諦める','手伝う','付き合う','受ける')
    if m[3] not in verbs:return ''
    term=BASIC.get(m[3])
    pred=term[4] if term else {'引き受ける':'맡','答える':'대답하','付き合う':'사귀','いう':'말하'}.get(m[3])
    if not pred:return ''
    if m[2] and m[2].endswith('こと'):
        if m[3] not in ('言う','いう','話す','やる','聞く'):return ''
        thing={'あ':'그런','こ':'이런','そ':'그런'}[m[2][0]]
        adv=thing+(' 말 ' if m[3] in ('言う','いう','話す') else ' 짓 ' if m[3]=='やる' else ' 걸 ')
        if adv.endswith(('말 ','짓 ')):pred='하'
    else:
        adv={'無理して':'무리해서 ','無理をして':'무리해서 ','わざわざ':'굳이 ','勢いで':'기세에 휩쓸려 ',
             '軽い気持ちで':'가벼운 마음으로 ','あの時':'그때 ','つい':'괜히 ','最初から':'처음부터 '}.get(m[2],'')
    return ('이럴 줄 알았으면 ' if m[1] else '')+adv+pred+'지 '+('말걸…' if m[4] in ('な','なあ','なぁ') else '말 걸 그랬어요.' if m[4]=='です' else '말 걸 그랬어.')

def resolve(src):
    if not src or len(src)>62 or re.search(r'[「」『』／【】<>\[\]{}\r\nA-Za-z0-9]',src):return ''
    if not re.search('ないで|なきゃ|なけりゃ|なければ|ない方が|ないほうが|んじゃなかった',src):return ''
    q=bool(re.search(r'[?？][。！!…\s]*$',src))
    t=clean(src)
    if "んじゃなかった" in t:return retrospective(t,q)
    if re.search('なきゃ|なけりゃ|なければ|ない方が|ないほうが',t):
        old=regret(t,q)
        if old:return old
    if re.search(r'(?<!ないで)[。．.!！…](?![。．.!！…]*$)',t) and not re.search(r'ないで(?:ね|よ|ください|くれ)?[。．.!！…]+(?:もう)?(?:ちょっと|少し|すこし|ちょい)だけ',t):return ''
    t=re.sub(r'(ないで(?:ね|よ|ください|くれ)?)[。．.!！…]+(?=(?:もう)?(?:ちょっと|少し|すこし|ちょい)だけ)',r'\1',t)
    m=_PLEA.fullmatch(t)
    if not m:return ''
    request=m[2] or ''
    if q and request not in ('くれない','くれる','くれませんか','ください'):return ''
    if not q and request=='くれない':return ''
    r=root(m[1])
    if not r or not r[1]:return ''
    lead,pred,stem=r
    if stem in ('止め','とめ','やめ') and lead in ('나를 ','이쪽을 '):return ''
    if stem in ('い','分から','知れ','始まら','終わら','聞こえ'):return ''
    if stem=='やめ' and m[3]:pred='멈추'
    polite=request in ('ください','下さい','くださいね','くださいよ','くれませんか','ほしいです')
    if polite:lead=lead.replace('나를 ','저를 ').replace('나한테 ','저한테 ')
    tail={'くれ':'말아 줘.', 'くれよ':'말아 줘.', 'くれない':'말아 줄래?', 'くれる':'말아 줄래?', 'くれませんか':'말아 주시겠어요?',
        'ほしい':'않았으면 좋겠어.', '欲しい':'않았으면 좋겠어.', 'ほしいです':'않았으면 좋겠어요.', 'ほしいんだ':'않았으면 좋겠어.',
        'ってば':'말라니까.', 'ったら':'말라니까.'}.get(request,'마세요.' if polite else '마.')
    more=m[3] or ''
    if more and request in ('ってば','ったら','くれませんか','ほしいです','ほしいんだ'):return ''
    if more and re.search('^(?:もう)?(?:少し|すこし|ちょっと|ちょい)だけ',more):
        if not more.startswith('もう') and not re.search('[。．!！…、,]',src):return ''
        extra='조금만 더' if more.startswith('もう') else '조금만'
        if more.endswith('お願い'):extra+=(' 부탁드려' if polite else ' 부탁해')
        if more.endswith('でいい'):extra+=' 하면 돼'
        if more.endswith('だよ'):extra+='야' if not more.startswith('もう') else ' 하면 돼'
        return lead+pred+'지 '+tail+' '+extra+('요.' if polite else '.')
    return lead+pred+'지 '+tail

def check(src,ko):
    # Audit both generated candidates and the final subtitle. Require
    # visible negation on a recognised prohibitive turn or genuine regret.
    if not src or not ko or ko.startswith('[') or len(src)>160:return ''
    if not re.search(r'ないで|なきゃ|なけりゃ|なければ|ない方が|ないほうが',src):return ''
    if re.search(r'「|」|【|】|／|『|』|[<>]',src):return ''
    word=re.sub(r'\s+',' ',ko)
    t=clean(src)
    m=_REGRET.fullmatch(t)
    if m and m[2]!='なかったら' and not re.search(r'わけ|しか|ないと|ないで|ていな|でいな|られな|ので|なきゃいけ|じゃ|では|くては',m[1]):
        if not re.search(r'지 ?말|지 ?않|안 ?[가-힣]{1,10}(?:게|걸|면|을|ㄹ)|않는 ?편|하지 ?않|괜히|[가-힣]지 ?않|[가-힣]지 ?말|안 ?[가-힣 ]{1,12}나았',word):return '부정 표현 확인 필요'
    for clause in re.split(r'[。．.！!？?…\r\n]+',src):
        z=clean(clause)
        m=_PLEA.fullmatch(z)
        if not m or m[2] in ('くれない','くれる','ほしい','ほしいんだ','ほしいです','欲しい'):continue
        base=m[1]
        if re.search('って|という|なら|なんて|せず|ないで|なくて|かもしれ|のでは|じゃ|なんでも|したら|まま|しなきゃ',base):continue
        if not (root(base) or (m[2] and m[2].startswith(('くれ','くだ','下')) and not base.endswith(('つ','繋')))):continue
        if not re.search(r'(?:지|진) ?(?:마|말|않|못)|하지 말|금지|하지 ?않|(?:하지|하면|면) ?안 ?(?:돼|되|됩)|싫어|안 ?(?:돼|된다|해도|하면|하셨|했으면)|말아|말자|하지마|않아 ?주',word):
            return '부정 표현 확인 필요'
        if base.endswith(('やめ','止め','とまら','止まら','諦め','あきらめ')) and not re.search(r'(?:지|진) ?(?:마|말|않|못)|계속(?:해|하| )|멈추면 안',word):return '부정 표현 확인 필요'
    return ''
