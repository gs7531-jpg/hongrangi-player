"""Complete quoted wishes, requests for discretion, and retorts.
Keep scope markers with the predicates that license them. In particular,
ないで after a repeated condition is not an order to stop doing something.
"""
import re
from ja_embedded_modal import full
from ja_daily import keys
from ja_verbs import BASIC,past
from ja_review_motion import _PEOPLE,_SELF,role

# あの子にだけは 私が 泣いた ってことは 黙っててほしい.
# In a nominalized clause this たって is not concessive ("even if").
_PEER={k:v[0] for k,v in _PEOPLE.items()}
_PEER.update({'あの子':'그 애','あいつ':'걔','みんな':'다들','あの人':'그 사람',
    '彼女':'그 사람','あの子たち':'그 애들','子供':'아이','子ども':'아이',
    'こいつ':'얘','この子':'이 애','その子':'그 애','その人':'그 사람','彼':'그 사람'})
_PAST={'泣いた':'울었다','来た':'왔다','行った':'갔다','帰った':'돌아갔다','いた':'있었다',
       '怒った':'화냈다','頼んだ':'부탁했다','手伝った':'도와줬다','連絡した':'연락했다','電話した':'전화했다',
       '忘れた':'잊었다','見た':'봤다','聞いた':'들었다','言った':'말했다','話した':'얘기했다',
       '笑った':'웃었다','失敗した':'실수했다','買った':'샀다','送った':'보냈다','書いた':'썼다',
       '読んだ':'읽었다','謝った':'사과했다','知っていた':'알고 있었다','知ってた':'알고 있었다',
       '嘘をついた':'거짓말했다','嘘ついた':'거짓말했다','うそをついた':'거짓말했다',
       'まだいる':'아직 있다','いる':'있다','いない':'없다','行かなかった':'안 갔다','来なかった':'안 왔다',
       '泣いてた':'울고 있었다','泣いていた':'울고 있었다','見てた':'보고 있었다','休んだ':'쉬었다'}
_SECRET={'黙っててほしい':'말하지 않았으면 좋겠어.','黙っててほしいんだ':'말하지 않았으면 좋겠어.',
   '黙っていてほしい':'말하지 않았으면 좋겠어.','黙ってて欲しい':'말하지 않았으면 좋겠어.',
   '黙っててくれ':'말하지 말아 줘.','黙ってて':'말하지 마.','黙っててね':'말하지 마.',
   '内緒にして':'비밀로 해 줘.','内緒にしといて':'비밀로 해 줘.','内緒にしてね':'비밀로 해 줘.',
   '言わないで':'말하지 마.','言わないでね':'말하지 마.','言うなよ':'말하지 마.',
   '言わないでほしい':'말하지 않았으면 좋겠어.','言わないでください':'말하지 마세요.',
   '内緒にしてください':'비밀로 해 주세요.','言わないでくれる':'말하지 말아 줄래?',
   '内緒にしてくれる':'비밀로 해 줄래?','言わないでくれない':'말하지 말아 줄래?'}
def silence(t,p):
    m=re.fullmatch('('+keys(_PEER)+r')に(だけは|は|だけ)(?:さ)?('+keys(_SELF)+r')が('+keys(_PAST)+r')(?:って|という)?(?:こと|事)(?:は|を)?('+keys(_SECRET)+')',t)
    if m:
        person,focus,I,action,end=m.groups()
        if person=='みんな' and focus!='は':return ''
        k=_SECRET[end]
        if k.endswith('?')!=(p=='?'):return ''
        form=end.endswith('ください')
        if form and I=='俺':return ''
        target=('다들한테는 ' if person=='みんな' else _PEER[person]+'한테'+('만은 ' if 'だけ' in focus else '는 '))
        return target+role(I,form)+_PAST[action]+'는 '+('건 ' if 'を' not in t[t.index(action)+len(action):] else '걸 ')+k
    m=re.fullmatch(r'(これは|それは|このことは|この話は)?(ここだけの話|内緒|秘密)に(しといて|しておいて|して)(もらえると|いただけると|頂けると|くれると)(助かる|助かります|ありがたいです|ありがたいんだけど|うれしいです|嬉しいです)',t)
    if not m or p=='?':return ''
    if m[1]=='それは':lead='그건 '
    else:lead='이 얘긴 ' if m[1]=='この話は' else '이건 '
    if m[2]=='ここだけの話':
        if m[5].endswith('す'):return lead+'우리끼리만 알고 계시면 감사하겠어요.'
        return lead+'우리끼리만 알고 있으면 '+('고맙겠는데…' if m[5].endswith('けど') else '고맙겠어.')
    return lead+'비밀로 해 '+('주시면 감사하겠어요.' if m[5].endswith('す') else '주면 고맙겠는데…' if m[5].endswith('けど') else '주면 고맙겠어.')

_CAN_REPEAT=('行く','来る','戻る','帰る','連絡する','手伝う','参加する','待つ','予約する','電話する','言う','やる','使う','謝る','買う','頼む')
_NEG={BASIC[x][1]:BASIC[x] for x in _CAN_REPEAT}
def retort(t,p):
    m=re.fullmatch('(?:('+keys((*_SELF,*_PEER))+')が)?('+keys(_NEG)+r')ない(?:なら|ならば)(?:\2)ないで(こちら|こっち|私|僕|俺)?(?:は)?(別に|全然|特に)?(構わない|構わないよ|構わないけど|かまわないけど|いいよ|いいけど|困る|困るんだけど|問題ない|問題ないよ|大丈夫)(けどね|けどさ)?',t)
    if m and p!='?':
        who,neg,observer,filler,end,tail=m.groups()
        if who in _SELF or who=='みんな':return ''
        stem=_NEG[neg][4]
        cond=stem+'지 않는다면 '
        lead=role(who) if who in _PEOPLE else ''
        if who and not lead:return ''
        after=('난 ' if observer in _SELF else '이쪽은 ' if observer else '')
        adv={'全然':'전혀 ','特に':'별로 ','別に':'딱히 ',None:''}[filler]
        if end.startswith('困る'):
            if filler:return ''
            return lead+cond+after+('곤란한데…' if tail or end.endswith('けど') else '곤란해.')
        if end.startswith(('いい','大丈夫')):adv='';base='괜찮'
        else:base='문제없' if end.startswith('問題') else '상관없'
        finish='은데…' if base=='괜찮' else '는데…'
        return lead+cond+after+adv+base+(finish if end.endswith('けど') or tail else '아.' if base=='괜찮' else '어.')
    m=re.fullmatch(r'(?:いや|でも)?(私|僕|俺|こっち|こちら)?(?:だって|も)?(今(?:さら|更)|いまさら|今頃)?(そんなこと|そんな事|そう|そんな風に|そんなふうに|そんな|そんなん)(?:を)?(?:言われたって|言われても|言われたかて)(こっち|こちら|私|俺|僕)?(だって|も|は)?(困る|こまる)(よ|わ|じゃん|でしょ|んだけど|って|んだよ|んです|んですよ|だろ)?',t)
    if m and p!='?':
        front,late,words,back,also,_,end=m.groups()
        if front and back:return ''
        if not back and also:return ''
        if front and (front+'だって' in t or front+'も' in t):also='も'
        formal=end in ('んです','んですよ')
        if formal and ('俺' in t or '僕' in t):return ''
        who=front or back
        if who in ('こっち','こちら'):who='이쪽'
        elif who in _SELF:who='저' if formal else '나'
        topic=((who+'도 ' if also in ('も','だって') else who+'은 ' if who=='이쪽' else ('전 ' if formal else '난 ')) if who else '')
        intro='이제 와서 ' if late else ''
        speech='그런 말을 해도 ' if words.startswith('そんな') and words.endswith(('と','事')) else '그렇게 말해도 '
        finish={'わ':'난감해.','じゃん':'곤란하잖아.','でしょ':'곤란하지.','だろ':'곤란하지.','んだけど':'곤란한데…','って':'곤란하다니까.'}
        return intro+speech+topic+finish.get(end,'곤란해요.' if formal else '곤란해.')
    return ''

def unchanged(t,p):
    m=re.fullmatch(r'(そういう|そうゆう|そんな|ああいう|こういう)(とこ|ところ|所)(?:は|だけは|が|も)?(昔|前|あの頃|あのころ|あの時)(?:っ)?から(全然|ちっとも|全く|まるで|何も)?変わっ(てない|ていない|てないね|てないよね|てないな|てないよな|てないんだね|てないんだな|ていませんね|てませんね|てないねえ|てないですね)',t)
    if not m:return ''
    a,_,since,degree,end=m.groups()
    what='이런' if a=='こういう' else '그런'
    when={'昔':'예전','前':'예전','あの頃':'그때','あのころ':'그때','あの時':'그때'}[since]
    if 'だけは' in t:what+=' 점만은 '
    else:what+=(' 점도 ' if re.search('(?:所|とこ|ところ)も',t) else ' 점은 ')
    verb='하나도 안 변했' if degree else '안 변했'
    return what+when+('이랑 ' if when=='예전' else '랑 ')+verb+('네요' if end.endswith(('ませんね','ですね')) else '네' if end.endswith(('ね','な','ねえ')) else '어')+('?' if p=='?' else '.')

# A negative imperative (verb + な) may be embedded in a reported
# sentence. Its scope is the quoted verb, not the matrix predicate.
_BAN={'気にする':'신경 쓰','心配する':'걱정하','無理する':'무리하','緊張する':'긴장하','我慢する':'참','期待する':'기대하','遠慮する':'사양하',
      '焦る':'조급해하','怒る':'화내','泣く':'울','笑う':'웃','動く':'움직이','慌てる':'당황하','行く':'가','帰る':'돌아가','来る':'오',
      '話す':'말하','考える':'생각하','叫ぶ':'소리치','触る':'만지','やめる':'그만두','諦める':'포기하','言う':'말하','見る':'보','聞く':'듣'}
_TAUTO={
    '気にする':('気になる','신경 쓰이','신경 쓰여','신경 쓰이는 건 어쩔 수 없잖아.'),
    '心配する':('心配する','걱정하','걱정해','걱정되는 건 어쩔 수 없잖아.'),
    '緊張する':('緊張する','긴장하','긴장해','긴장되는 건 어쩔 수 없잖아.'),
    '期待する':('期待する','기대하','기대해','기대하게 되는 건 어쩔 수 없잖아.'),
    '考える':('考える','생각하','생각해','생각나는 건 어쩔 수 없잖아.')}
def reported_ban(t,p):
    m=re.fullmatch(r'(?:いくら)?('+keys(_BAN)+r')な(?:んて|って|と)(言われても|言ったって|言われたって|言っても)(?:やっぱり|やはり|どうしても|結局)?(.+)',t)
    if not m or p=='?':return ''
    kind,verb,answer=m.groups()
    said=_BAN[kind]+'지 말라고 '
    if t.startswith('いくら'):said='아무리 '+said
    said+='해도 '
    if kind=='心配する' and re.fullmatch(r'心配になる(?:もの|もん)は心配になる(?:よ|んだよ|でしょ)?',answer):
        return said+'걱정되는 건 걱정되는 거지.'
    if kind not in _TAUTO:return ''
    lex,stem,inf,retort_=_TAUTO[kind]
    if re.fullmatch(lex+r'(?:もの|もん)は'+lex+r'(?:よ|よね|んだよ|ってば|でしょ|じゃん|んだから)?',answer):
        return said+(stem+'는 건 '+stem+'는 거지.' if kind=='気にする' else retort_)
    if re.fullmatch(lex+r'(?:よ|よね|んだよ|でしょ|じゃん|んだから|ってば)?',answer):
        return said+('역시 ' if 'やっぱり' in t else '결국 ' if '結局' in t else '')+inf+'.'
    return ''

# Separate a requested state, a reference to it, and a counterfactual
# follow-up. Do not collapse double negatives outside this construction.
_WISH={'来る','行く','見る','言う','食べる','買う','話す','電話する','帰る','手伝う',
       '頼む','謝る','泣く','笑う','怒る','続ける','やめる','辞める','待つ','連絡する',
       '参加する','教える','聞く','伝える','諦める','戻る','読む','飲む','書く','返す','貸す','借りる','休む','使う'}
_WANTS={BASIC[x][3]:BASIC[x] for x in _WISH}
def wishes(t,p):
    m=re.fullmatch('('+keys(_WANTS)+r')(ほしくなかった|欲しくなかった|ほしかった|欲しかった)(?:って|と)(?:言ったら|言ってたら|言っていたら)(.+)',t)
    if not m or p!='?':return ''
    link,feeling,end=m.groups()
    base=_WANTS[link];stem,inf=base[-3:-1]
    neg=feeling.endswith('なかった')
    if neg and end not in (base[1]+'なかった',base[1]+'なかったの',base[1]+'なかったかな',base[1]+'ないでくれた'):return ''
    if not neg and end not in (link+'くれた',link+'くれたの',link+'くれたかな'):return ''
    wish=stem+'지 않았으면 ' if neg else past(inf)+'으면 '
    if not neg and not past(inf):return ''
    result=stem+'지 않았을까?' if neg else inf+' 줬을까?'
    if neg and end.endswith('くれた'):result=stem+'지 말아 줬을까?'
    return wish+'좋겠다고 했다면 '+result

def protect(src,ko):
    """Flag a missing negative quote or detached particle. No inference
    about role, politeness or tense is made from Korean morphology alone."""
    if not ko or ko.startswith('['):return ''
    if re.match(r'^(?:한테|에게|께서|한테만|로부터|에게는|한테만은|에게만|한테서|한테는|한테도|에게도|에게서)(?:[\s,.?!…]|$)',ko):
        return '문맥 확인 필요'
    if not src or len(src)>124 or re.search('[「」『』／\\n<>]',src):return ''
    t=re.sub(r'[、 ，,]','',src)
    if re.match(r'^(?:いくら|もう|あまり|そんなに|何度も|絶対に|彼に|母に|友達に|先生に|私に|僕に|俺に|人に){0,2}'+keys(_BAN)+r'な(?:って|なんて|と)言(?:わ|う|った|って|い|え)',t):
        head=re.split(r'[.…!?]',ko,1)[0]
        if not re.search(r'(?:지|진) ?(?:말|마|않)|안 ?(?:해도|가도|봐도|와도|들어도|하라고|해)|필요 ?없|하지 ?말|금지|면 ?안 ?(?:된|돼|되)|말라는|말랬|말라|마라|신경 ?끄|걱정 ?마|하지 ?마',head):return '부정 표현 확인 필요'
    if re.fullmatch(r'.{0,18}(?:潰れ|つぶれ|壊れ|こわれ|故障し)(?:へん|ひん)(?:やん|やんか|ねん|ねんな|で|けど|わ|よ)?[。?!！？]*',t):
        if not re.search(r'안|않|아니|못|없|멀쩡|잘 (?:돼|돌아가|작동)|끄떡|튼튼',ko):return '부정 표현 확인 필요'
    if re.search(r'(?:変わって(?:い)?な(?:い|かった)|変わって(?:い)?ません)',t) and re.search(r'(?:예전|옛날|그전|그때)(?:이랑|하고|이랑은|과|와)? ?(?:같지 않|많이 달라|변했|많이 변했)',ko):
        return '부정 표현 확인 필요'
    if re.search(r'(?:泣いた|言った|見た|帰った|行った|来た)って(?:事|こと)',t) and re.search(r'(?:울어도|말해도|봐도|돌아가도|가도|와도)\s',ko) and not re.search('ても|でも|けど|のに',t):
        return '문맥 확인 필요'
    return ''

def resolve(src):
    if not src or not re.search('だけは|内緒|秘密|黙|ないなら|ないで|だけの話|ないって|言われ|変わっ|って言|と言|なんて言|ってこと|という事|って事|ほしかった|ほしくなかった|言わ|言うな',src):return ''
    value=full(src)
    if not value:return ''
    t,p=value
    return silence(t,p) or retort(t,p) or unchanged(t,p) or reported_ban(t,p) or wishes(t,p)
