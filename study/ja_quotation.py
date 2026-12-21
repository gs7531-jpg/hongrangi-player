"""Distinguish imperatives inside reported speech from requests to the viewer.
Entire-utterance patterns with opt-out for unknown names, addressees, numbers,
negation, time, politeness, attribution, quoted questions and interruptions."""
import re

_PERSON={
    'お母さん':('엄마','어머니'),'お父さん':('아빠','아버지'),
    'おじいちゃん':('할아버지','할아버지'),'おばあちゃん':('할머니','할머니'),
    'おじいさん':('할아버지','할아버지'),'おばあさん':('할머니','할머니'),
    '母':('어머니','어머니'),'父':('아버지','아버지'),'祖母':('할머니','할머니'),
    '祖父':('할아버지','할아버지'),'父親':('아버지','아버지'),'母親':('어머니','어머니'),
    '両親':('부모님','부모님'),'親':('부모님','부모님'),'先生':('선생님','선생님'),
    '監督':('감독님','감독님'),'部長':('부장님','부장님'),'社長':('사장님','사장님'),
    '先輩':('선배','선배'),'上司':('상사','상사')
}
_LIMIT={
    '死ぬまで':'돌아가실 때까지','亡くなるまで':'돌아가실 때까지',
    '亡くなる直前まで':'돌아가시기 직전까지','最後まで':'마지막까지',
    '卒業するまで':'졸업할 때까지','大人になるまで':'어른이 될 때까지',
    '辞めるまで':'그만둘 때까지','引退するまで':'은퇴할 때까지',
    '帰るまで':'돌아갈 때까지','帰ってくるまで':'돌아올 때까지','夕方まで':'저녁까지',
    '夜まで':'밤까지','昨日まで':'어제까지','朝まで':'아침까지','今まで':'지금까지',
    '小さい頃から':'어릴 때부터','子供の頃から':'어릴 때부터','昔から':'예전부터',
    '朝から':'아침부터','あの日から':'그날부터','毎日':'날마다','いつも':'늘',
    '何度も':'몇 번이고','しょっちゅう':'수시로'
}
_SAY={
    '結婚しろ':'결혼해','勉強しろ':'공부해','仕事しろ':'일해','仕事をしろ':'일해',
    '運動しろ':'운동해','練習しろ':'연습해','練習しなさい':'연습해','勉強しなさい':'공부해','ご飯を食べろ':'밥 먹어','ご飯を食べなさい':'밥 먹어','宿題をしなさい':'숙제해','宿題しろ':'숙제해','宿題をしろ':'숙제해','資料を確認しろ':'자료 확인해','資料を見ろ':'자료 봐','確認しなさい':'확인해','準備しろ':'준비해','連絡しろ':'연락해',
    '掃除しろ':'청소해','確認しろ':'확인해','相談しろ':'상의해','謝れ':'사과해',
    '電話しろ':'전화해','電話をしろ':'전화해','起きろ':'일어나','起きなさい':'일어나',
    '寝ろ':'자','寝なさい':'자','食べろ':'먹어','食べなさい':'먹어','帰れ':'돌아가',
    '帰りなさい':'돌아가','戻れ':'돌아와','座れ':'앉아','座りなさい':'앉아',
    '読め':'읽어','急げ':'서둘러','頑張れ':'힘내','気をつけろ':'조심해',
    '行け':'가','行きなさい':'가','来い':'와','来なさい':'와','休め':'쉬어',
    '休みなさい':'쉬어','片付けなさい':'치워',
    '行くな':'가지 마','動くな':'움직이지 마','来るな':'오지 마','入るな':'들어가지 마',
    '走るな':'뛰지 마','泣くな':'울지 마','遅れるな':'늦지 마','忘れるな':'잊지 마',
    '諦めるな':'포기하지 마','あきらめるな':'포기하지 마','無理するな':'무리하지 마',
    '触るな':'만지지 마','言うな':'말하지 마','笑うな':'웃지 마','怒るな':'화내지 마',
    '食べるな':'먹지 마','寝るな':'자지 마','読むな':'읽지 마','見るな':'보지 마',
    '帰るな':'돌아가지 마','心配するな':'걱정하지 마','話すな':'말하지 마',
    '待て':'기다려','やめろ':'그만해','落ち着け':'진정해','起きて':'일어나',
    '早くしろ':'서둘러','見ろ':'봐','聞け':'들어','手伝え':'도와','食え':'먹어'
}
_ADVERB={'早く':'빨리 ','はやく':'빨리 ','ちゃんと':'제대로 ','もっと':'더 ','今すぐ':'당장 ','すぐに':'바로 ','すぐ':'바로 ','しっかり':'제대로 ','そろそろ':'이제 슬슬 ','早めに':'미리 '}

def reported(t):
    if not t or len(t)>67 or not re.search('(?:って|と)(?:言|い)',t):return ''
    # Do not merge a conditional or a quoted alternative into a command.
    m=re.fullmatch(r'([一-龥ぁ-ん]{1,8}?)(は|が|も)(?:さ|ね)?(ずっと|もうずっと)?(?:もう)?([一-龥ぁ-ん]{1,10}?(?:まで|から)|毎日|いつも|何度も|しょっちゅう)?(?:さ|ね)?(ずっと)?(早く|はやく|今すぐ|すぐに|すぐ|早めに|ちゃんと|もっと|しっかり|そろそろ)?(.{1,19}?)(?:って|と)(?:言|い)(い続けてた|い続けていた|い続けていて|い続けてる|い続けている|い続けて|い続けた|い続けました|い続けていました|い続けています|っている|ってる|っています|っていた|っていました|ってた|ってきた|った|いました)(んだ|んです|んだよ|のよ|んだけど|んですけど|よね|よ)?(だから|それで|でも|から|ので|けど|んだから|んですから|のに)?',t)
    if not m:return ''
    who,part,always,period,also,adv,what,speech,tail,link=m.groups()
    if who not in _PERSON or (period and period not in _LIMIT):return ''
    continuation=link in ('だから','それで','でも')
    if tail and link or continuation and not speech.endswith('て'):return ''
    if link and not continuation and speech.endswith('て'):return ''
    if speech=='ってきた':return ''
    if period=='今まで' and speech=='い続けて':return ''
    polite=speech.endswith(('ました','ます')) or (tail or '').startswith('んです')
    person=_PERSON[who][int(polite)]
    consonant=(ord(person[-1])-44032)%28
    subject=person+{'は':'은' if consonant else '는','が':'이' if consonant else '가','も':'도'}[part]
    limit=_LIMIT.get(period,'')
    now=speech in ('い続けてる','い続けている','い続けています','っている','ってる','っています')
    ongoing=speech in ('い続けて','い続けていて')
    repeated=speech.startswith('い続け') or always or also
    if now and period in ('死ぬまで','亡くなるまで','亡くなる直前まで'):return ''
    one=what
    count=1
    for q in range(2,4):
        if len(what)%q==0 and what[:len(what)//q]*q==what:
            one=what[:len(what)//q]
            count=q
            break
    if one not in _SAY or adv and one in ('早くしろ','急げ') or adv=='もっと' and one in ('結婚しろ','急げ','戻れ'):return ''
    if adv and one.endswith('な'):return ''
    words=_ADVERB.get(adv,'')+', '.join([_SAY[one]]*count)
    head=' '.join(w for w in (subject,limit) if w)
    often='계속 ' if repeated and period not in ('毎日','しょっちゅう','何度も','いつも') else ''
    if link and not continuation:
        if link in ('から','んだから','んですから'):ending='하시니까…' if now else '하셨으니까…'
        elif link=='ので':ending='하셔서…' if now else '하셨기 때문에…'
        elif link=='のに':ending='하시는데도…' if now else '하셨는데도…'
        else:ending='하시는데…' if now else '하셨는데…'
    elif ongoing and not link:
        if period in ('死ぬまで','亡くなるまで','亡くなる直前まで','昨日まで','引退するまで'):
            ending='하셨는데…'
        else:ending='하시는데…'
    elif tail=='よね':ending=('하시죠?' if polite else '하시지?') if now else ('하셨죠?' if polite else '하셨지?')
    elif tail in ('んだけど','んですけど'):ending='하시는데…' if now else '하셨는데…'
    elif now:ending='하세요.' if polite else '하셔.'
    elif link and not (period in ('死ぬまで','亡くなるまで','亡くなる直前まで','昨日まで','引退するまで')):return ''
    else:ending='하셨어요.' if polite else '하셨어.'
    if continuation:ending+=' '+{'だから':'그래서…','それで':'그래서…','でも':'그런데…'}[link]
    end='“'+words+'” '+ending
    if len(end)>28:return ''
    if len(often+end)>27:head+=(' '+often.strip()) if often else ''
    else:end=often+end
    return head+('\n' if len(head)+len(end)>=27 else ' ')+end