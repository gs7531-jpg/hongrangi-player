"""Hedging, impossibility and spoken explanations. Keep double negatives,
the time horizon, question force and level of address in separate slots."""
import re
ACTIONS={
 'し':'하','使わ':'쓰','食べ':'먹','飲ま':'마시','買わ':'사','売ら':'팔','帰ら':'돌아가','行か':'가','来':'오',
 'やら':'하','走ら':'달리','乗ら':'타','歩か':'걷','会わ':'만나','乗り換え':'갈아타','変え':'바꾸','寝':'자',
 '忘れ':'잊','見':'보','言わ':'말하','話さ':'이야기하','聞か':'듣','読ま':'읽','書か':'쓰','知ら':'모르',
 '働か':'일하','参加し':'참여하','受け':'받','相談し':'상의하','出':'나가','起き':'일어나',
 '連絡し':'연락하','電話し':'전화하','通わ':'다니','通じ':'통하','気にし':'신경 쓰','認め':'인정하',
 '勉強し':'공부하','持た':'갖','触ら':'건드리','登録し':'등록하','頼ま':'부탁하','考え':'생각하','払わ':'내',
 '返さ':'돌려주','頼ら':'의지하','見に行か':'보러 가','外に出':'밖에 나가','寝かせ':'재우','見せ':'보여 주',
 '運転し':'운전하','休ま':'쉬','待た':'기다리','使え':'쓸 수 있','選ば':'선택하','片付け':'정리하','守ら':'지키',
 '決め':'정하','取ら':'받','借り':'빌리','教え':'알려 주','理解し':'이해하','説明し':'설명하'}
# Some verbs require an explicit object to pick the sense.
for k in ('取ら','受け','返さ','使え','通じ','出','借り','聞か','知ら'):ACTIONS.pop(k,None)
PREFIX={'でも':'근데 ','だって':'왜냐면 ','だから':'그러니까 ','やっぱり':'역시 ','やっぱ':'역시 ',
        'ただ':'다만 ','まあ':'뭐, ','だけど':'근데 ','そう':'응, ','でもね':'근데 ','そうだね':'그러게. '}
ENV={'これから':'앞으로는 ','今後は':'앞으로는 ','今後':'앞으로는 ','これからは':'앞으로는 ',
     'この世の中的に':'세상이 이렇다 보니 ','今の世の中的に':'요즘 세상에 ','今の時代':'요즘 같은 때에 ',
     '今の時代に':'요즘 같은 때에 ','今の時代は':'요즘엔 ','今は':'지금은 ','今更':'이제 와서 ',
     '社会的に':'사회적으로 ','世の中的に':'세상 돌아가는 걸 보면 ','もう':'이젠 ','今の世の中':'요즘 세상에 '}
def pat(d):return '|'.join(sorted(map(re.escape,d),key=len,reverse=True))
_NEED=re.compile(r'('+pat(PREFIX)+r')?(?:さ|ね)?(たぶん|多分|おそらく)?(?:さ|ね)?('+pat(ENV)+r')?'
    r'(?:さ|ね)?(全然|全く|まったく|一切|絶対に)?('+pat(ACTIONS)+r')ない(ってことは|っていうのは|というのは|っていうことは|ということは|なんて|ってこと|ことは|のは|わけには)'
    r'(多分|たぶん|おそらく)?(?:もう)?(無理|難しい|むずかしい|不可能|できない|出来ない|いかない|行かない)'
    r'(な?時代(?:が|に)|な?時(?:が|に)|な?日が)?(来る|くる|来た|きた|来ちゃった|来ました|来ます|なった|なってきた|なる|なります|なりました|なってきました|来ちゃいました)?'
    r'(かな|よ|よね|ね|よな|かも|かもね|かもしれない|と思う|と思います|気がする|だ|だね|だよ|だよね|だと思う|だと思います|でしょう|でしょうね|です|ですよ|ですよね|でしょうか|ですか|だろうね|だろう)?')
def impossible(t,q):
    m=_NEED.fullmatch(t)
    if not m:return ''
    head,h1,ctx,adv,act,frame,h2,pred,epoch,verb,end=m.groups()
    if bool(verb)!=bool(epoch):return ''
    if (frame=='わけには')!=(pred in ('いかない','行かない')):return ''
    if pred in ('いかない','行かない','できない','出来ない'):return ''
    if epoch and pred in ('難しい','むずかしい') and epoch.startswith('な'):return ''
    if epoch and verb.startswith('な') and not epoch.endswith('に'):return ''
    if q and end not in ('かな','よね','だよね','ですよね','でしょうか','ですか'):return ''
    if adv=='絶対に' or head=='だって' and not end:return ''
    if verb and end and end.startswith(('です','だよ','だね','だと思')):return ''
    pre=PREFIX.get(head,'')+ENV.get(ctx,'')
    if adv:pre+='아예 '
    if h1 or h2:pre+='아마 '
    subj=ACTIONS[act]+'지 않기'
    hard=pred in ('難しい','むずかしい')
    if epoch:
        unit='시대' if '時代' in epoch else '날' if '日' in epoch else '때'
        when=unit+('이 ' if unit=='날' else '가 ')
        before=verb in ('来た','きた','来ちゃった','なった','来ました','なってきた','なりました','なってきました','来ちゃいました')
        voiced=verb.endswith(('ます','ました'))
        root='되' if verb.startswith('な') else '오'
        if before:root='됐' if verb.startswith('な') else '왔'
        if verb in ('来ちゃった','来ちゃいました'):root='와 버렸'
        if end in ('よね','よな','ね','だろう','だろうね','でしょう','でしょうね'):
            polite=voiced or end.startswith('で')
            tail=root+('죠' if before and polite else '지' if before else '겠죠' if polite else '겠지')+('?' if q else '.')
        elif end in ('かな','でしょうか'):
            if before:tail=root+('을까요?' if end=='でしょうか' else '을까?')
            else:tail=('될' if root=='되' else '올')+('까요?' if end=='でしょうか' else '까?')
        elif end in ('かも','かもね','かもしれない','と思う','と思います','気がする'):
            tail=(root+'을' if before else '될' if root=='되' else '올')+('지도 몰라.' if end.startswith('か') else ' 것 같아요.' if end=='と思います' else ' 것 같아.')
        elif end in (None,'よ'):
            tail=root+('어요.' if voiced else '어.') if before else ('될' if root=='되' else '올')+(' 거예요.' if voiced else ' 거야.')
        else:return ''
        if not adv and act in ('使わ','行か','来','見','食べ','寝','し','買わ','やら','話さ','会わ'):
            subj={'使わ':'안 쓰기','行か':'안 가기','来':'안 오기','見':'안 보기','食べ':'안 먹기','寝':'안 자기','し':'안 하기','買わ':'안 사기','やら':'안 하기','話さ':'말 안 하기','会わ':'안 만나기'}.get(act,subj)
        return pre+subj+(' 어려운 ' if hard else '가 불가능한 ' if pred=='不可能' else ' 힘든 ')+when+tail
    if head=='だって' or end=='気がする':return ''
    plain='어려' if hard else '무리'
    if pred=='不可能':
        if end=='ですか':return pre+subj+'는 불가능해요?'
        if end in ('でしょうか','かな'):tail='불가능할'+('까?' if end=='かな' else '까요?')
        elif end in ('だね','だよね','ですよね','ね','よね'):tail='불가능하'+('죠' if 'です' in end else '지')+('?' if q else '.')
        elif end in ('です','ですよ',None,'だ','だよ','よ'):tail='불가능해'+('요.' if (end or '').startswith('です') else '.')
        else:return ''
        return pre+subj+'는 '+tail
    if end=='ですか':return pre+subj+'는 '+('어려워요?' if hard else '무리예요?')
    if end in ('でしょうか','かな'):
        return pre+subj+'는 '+('어려울' if hard else plain+'일')+('까?' if end=='かな' else '까요?')
    polite=bool(end and ('です' in end or 'ます' in end or 'でしょう' in end))
    tag=bool(end and end.endswith(('ね','な')))
    if tag:tail=('어렵' if hard else plain)+('죠' if polite else '지')+('?' if q else '.')
    elif end and ('思' in end or 'だろう' in end or 'でしょう' in end):
        tail=('어려울' if hard else plain+'일')+(' 것 같아요.' if polite else ' 것 같아.')
    elif end and 'かも' in end:
        tail=('어려울' if hard else plain+'일')+'지도 몰라.'
    else:tail=('어려워' if hard else plain+('예' if polite else '야'))+('요.' if polite else '.')
    return pre+subj+'는 '+tail

_TERMS={'健康にいい':'건강에 좋다','健康に良い':'건강에 좋다','体にいい':'몸에 좋다','身体にいい':'몸에 좋다',
    '体に良い':'몸에 좋다','肌にいい':'피부에 좋다','美容にいい':'미용에 좋다','環境にいい':'환경에 좋다',
    '運動になる':'운동이 된다','ご褒美':'보상이다','毎日':'매일이다','完璧':'완벽하다','天才':'천재다',
    '絶対':'무조건이다','好き':'좋아한다','大好き':'정말 좋아한다','嫌い':'싫어한다','大嫌い':'정말 싫어한다',
    '特別':'특별하다','最高':'최고다','きれい':'예쁘다','綺麗':'예쁘다','便利':'편하다','安全':'안전하다',
    '絶対安全':'절대 안전하다','必要':'필요하다','絶対必要':'꼭 필요하다','趣味':'취미다',
    '上手':'잘한다','得意':'잘한다','友達':'친구다','親友':'절친이다','恋人':'연인이다','家族':'가족이다',
    '幸せ':'행복하다','楽しい':'재밌다','嬉しい':'기쁘다','うれしい':'기쁘다','面白い':'재미있다',
    '安い':'싸다','高い':'비싸다','おいしい':'맛있다','美味しい':'맛있다','無理':'무리다','無駄':'헛수고다'}
_HEDGE={'何だろう':'뭐랄까, ','なんだろう':'뭐랄까, ','何ていうか':'뭐랄까, ','なんていうか':'뭐랄까, ',
        'なんて言うんだろう':'뭐랄까, ','何て言うんだろう':'뭐랄까, ','何ていうんだろう':'뭐랄까, ',
        'なんていうんだろう':'뭐랄까, ','何というか':'뭐랄까, ','なんというか':'뭐랄까, ','なんか':'왠지 ','何か':'왠지 '}
_LOOK={'よさそう':'좋아 보이','良さそう':'좋아 보이','よさそうな':'좋아 보이','良さそうな':'좋아 보이',
       '美味しそう':'맛있어 보이','おいしそう':'맛있어 보이','楽しそう':'재미있어 보이',
       '難しそう':'어려워 보이','面白そう':'재미있어 보이','嬉しそう':'기뻐 보이','きれい':'예뻐 보이',
       '楽そう':'편해 보이','使いやすそう':'쓰기가 편해 보이','高そう':'비싸 보이','安そう':'싸 보이',
       '早そう':'빨라 보이','涼しそう':'시원해 보이','幸せそう':'행복해 보이','優しそう':'상냥해 보이',
       'あったかそう':'따뜻해 보이','暖かそう':'따뜻해 보이','寒そう':'추워 보이','暑そう':'더워 보이'}
_REPORT=re.compile(r'(?:なんか|何か|あの)?('+pat(_HEDGE)+r')?(?:('+pat(_TERMS)+r')'
    r'(とまでは言わないけど|とまではいかないけど|っていうわけじゃないけど|というわけじゃないけど|ってわけじゃないけど|っていうんじゃないけど|じゃないけど|ってほどじゃないけど|とまではいかなくても)(?:さ|ね)?)?'
    r'(?:何か|なんか)?(すごい|凄い|すごく|凄く|すごくすごく|めっちゃ|とても|かなり|結構|ちょっと)?('+pat(_LOOK)+r')'
    r'(な感じがする|感じする|な感じする|感じがする|って感じがする|って感じする|な気がする|な感じがします|な気がします|だ|です|だった|でした|って感じ)?(よね|だよね|よ|ね|な|けど|かな)?')
def feeling(t,q):
    m=_REPORT.fullmatch(t)
    if not m:return ''
    how,word,qualification,emphasis,looks,form,tag=m.groups()
    if not form and not tag and not word and not how:return ''
    if q and tag not in ('かな','よね','ね'):return ''
    if looks.endswith('な') and (not form or form.startswith('な')):return ''
    if looks=='きれい' and (not form or not form.startswith('な')):return ''
    if word and not form and not tag:return ''
    if form=='って感じ' and not tag and not how:return ''
    if tag=='だよね' and form:return ''
    if tag=='かな' and form and form.endswith('ます'):return ''
    # Don't misread an ordinary じゃない ('not a friend') as a hedge.
    if qualification=='じゃないけど' and not word.endswith(('いい','良い','しい','い','なる')):return ''
    if qualification=='じゃないけど' and not how:return ''
    if word in ('絶対','毎日','きれい','綺麗','高い','安い','上手','無理','安全','絶対安全','環境にいい'):return ''
    if looks in ('早そう','高そう','安そう'):return ''
    pre=_HEDGE.get(how,'')
    if word:
        if qualification in ('っていうわけじゃないけど','というわけじゃないけど','ってわけじゃないけど','っていうんじゃないけど'):
            pre+=_TERMS[word]+'는 건 아니지만 '
        elif qualification=='とまではいかなくても':pre+=_TERMS[word]+'고까지는 못 해도 '
        else:pre+=_TERMS[word]+'고까지는 못 하겠지만 '
    pre+=({'ちょっと':'좀 ','結構':'꽤 ','かなり':'꽤 ','とても':'아주 '}.get(emphasis,'정말 ') if emphasis else '')
    if not how and not word and t.startswith(('なんか','何か')):pre='왠지 '+pre
    if len(pre)>40:return ''
    stem=_LOOK[looks]
    past=form in ('だった','でした')
    polite=form in ('でした','です') or bool(form and form.endswith('ます'))
    if past:stem=stem[:-1]+'였'
    if tag=='かな':tail=('을까?' if past else '나?')
    elif tag=='けど':tail='는데요…' if polite else '는데…'
    elif tag=='ね' and not q:tail='네요.' if polite else '네.'
    elif tag in ('よね','だよね','ね'):tail=('죠' if polite else '지')+('?' if q else '.')
    elif tag=='な' and not polite:tail='네.'
    else:
        if not past:stem=stem[:-1]+'여'
        tail=('어요.' if polite else '어.') if past else ('요.' if polite else '.')
    return pre+stem+tail

def resolve(src):
    from ja_dialog import number_ok
    if not src or len(src)>77 or re.search(r'[A-Za-z\d「」『』<>【】／/\n]',src):return ''
    t=re.sub(r'[、, \t]','',src.strip(' …'))
    q=t.endswith(('？','?'))
    t=t.rstrip('。？?！!.')
    if re.search('[…？?。！!]',t) or not t:return ''
    value=impossible(t,q) or feeling(t,q)
    return value if value and number_ok(t,value) else ''
