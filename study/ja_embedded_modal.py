"""Preserve a modal when it is inside another person's statement.
The quote must contain a single complete, recognized predicate. Neither
a ban nor a waiver can be recovered from the character ない alone."""
import re, unicodedata
from ja_verbs import root_and_prefix,NEG,LINK,BASIC

def condition(stem):
    if stem=='돕':return '도우면'
    if stem=='듣':return '들으면'
    return stem+('면' if (ord(stem[-1])-44032)%28 in (0,8) else '으면')

def full(text):
    if not text or len(text)>78 or re.search(r'[\n<>／/\\…「」『』【】\[\]]',text):return
    t=re.sub(r'[ 、,\t]','',unicodedata.normalize("NFKC",text))
    m=re.fullmatch(r'([^!?.。]+)([?!.。]?)',t)
    if m:return m.groups()

# A terminal follow-up question can target a command or a state of affairs.
# Keep the outer reporting verb and any negation outside the quote.
_ENDS={
    '言われた':('라는 말을 들었어','들었어'),
    '言われたよ':('라는 말을 들었어','들었어'),
    '言われました':('라는 말을 들었어요','들었어요'),
    '言われたんです':('라는 말을 들었어요','들은 거예요'),
    '言われたんだ':('라는 말을 들었어','들은 거야'),
    '言った':('했어','했어'),'言ったよ':('했어','했어'),'言いました':('했어요','했어요'),
    '言ったじゃない':('했잖아','했잖아'),'言ったじゃん':('했잖아','했잖아'),
    '言ったじゃないですか':('했잖아요','했잖아요'),
    '言ったよね':('했지','했지'),'言いましたよね':('했죠','했죠'),
    '言ったでしょ':('했지','했지'),'言ったでしょう':('했지','했지'),
    '言ったの':('한 거야','한 거야'),'言ったんですか':('한 거예요','한 거예요'),
    '言ってた':('하더라','하더라'),'言ってたよ':('하더라','하더라'),
    '言っていた':('하더라','하더라'),'言ってました':('하더라고요','하더라고요'),
    '言ってくれた':('말해 줬어','말해 줬어'),'言ってくれました':('말해 줬어요','말해 줬어요'),
    '言ってない':('한 적 없어','한 적 없어'),'言っていない':('한 적 없어','한 적 없어'),
    '言ってないよ':('한 적 없어','한 적 없어'),'言ってません':('한 적 없어요','한 적 없어요'),
    '言っていません':('한 적 없어요','한 적 없어요'),
    '言ってるの':('하는 거야','하는 거야'),'言ってるんだよ':('하는 거야','하는 거야'),
    '言ってるんです':('하는 거예요','하는 거예요'),
    '言った覚えはない':('한 기억은 없어','한 기억은 없어'),
    'こと':('라는 거야','다는 거야'),'ことですか':('라는 거예요','다는 거예요'),
    'ことなの':('라는 거야','다는 거야'),'意味ですか':('라는 뜻이에요','다는 뜻이에요'),
    '意味':('라는 뜻이야','다는 뜻이야')}
_NOUN=('こと','意味','ことですか','意味ですか','ことなの')
_FRAME=re.compile(r'(.{2,38}?)(っていう|って言う|という|って|とは|と)('+'|'.join(map(re.escape,_ENDS))+r')')
_TYPES=(
    (NEG,'omit',r'なくて(?:も)?(?:いい|良い|大丈夫)'),
    (BASIC,'needless',r'必要(?:は|が)?ない'),
    (NEG,'oblige',r'(?:なきゃ|ないと|なければ|なくては)(?:いけない|ならない|だめ|ダメ|駄目)'),
    (LINK,'allow',r'も(?:いい|良い|大丈夫)'),
    (LINK,'forbid',r'は(?:いけない|ならない|だめ|ダメ|駄目)'),
    (NEG,'request',r'ないで(?:ほしい|欲しい)?'),
    (BASIC,'ban',r'な'),
    (LINK,'ask',r'(?:ほしい|欲しい)'))
# Recover only the grammatical contraction of a known linking form.
_SHORT=re.compile(r'(.*?)(ちゃ|じゃ)(いけない|だめ|駄目|ダメ)')
_WHEN={'今日':'오늘','今':'지금','明日':'내일','明後日':'모레','帰り':'돌아갈 때','今度':'다음','今夜':'오늘 밤','これから':'이제부터'}
_RISK={'知る','いる','入れる','気づく','気付く','終わる','始まる','忘れる','聞く','触る'}
def inflected(t,ride=False):
    when=''
    for jp,ko in _WHEN.items():
        if t.startswith(jp+'は') and not jp.endswith('は'):
            if not ('가'<=ko[-1]<='힣'):return
            when=ko+('은 ' if (ord(ko[-1])-44032)%28 else '는 ')
            t=t[len(jp)+1:];break
    m=_SHORT.fullmatch(t)
    if m:t=m[1]+('て' if m[2]=='ちゃ' else 'で')+'は'+m[3]
    for forms,mode,tail in _TYPES:
        m=re.fullmatch('(.+?)'+tail,t)
        if not m:continue
        root=root_and_prefix(m[1],forms)
        if not root:continue
        lead,(jp,_,_,_,stem,plain,fut)=root
        if jp in _RISK or '私に' in m[1] or '그런 말' in lead:return
        if when and lead.strip() in ('이제','오늘','내일','지금','어제'):return
        if jp=='送る':
            if not ride:return
            stem,plain,fut='데려다주','데려다줘','데려다줄'
        if lead.startswith('아무것도 ') and (mode not in ('omit','ban','request','needless') or jp not in ('する','言う','食べる','飲む','買う')):return
        if jp=='帰る' and '먼저' in lead:stem,plain,fut='가','가','갈'
        if mode=='omit':
            body=stem+'지 않아도 '+('괜찮' if t.endswith('大丈夫') else '된')
        elif mode=='needless':body=fut+' 필요 없'
        elif mode=='oblige':body=plain+'야 한'
        elif mode=='allow':body=plain+'도 '+('괜찮' if t.endswith('大丈夫') else '된')
        elif mode=='forbid':
            body=condition(stem)+' 안 된'
        elif mode=='ask':body=plain+' 달'
        else:body=stem+'지 말'
        return when+lead+body,mode in ('ask','ban','request')

def relay(t,punct,ride=False):
    m=_FRAME.fullmatch(t)
    if not m:return ''
    main,link,end=m.groups()
    noun=end in _NOUN
    if link in ('っていう','って言う','という') and not noun:return ''
    if noun and (link in ('と','とは') or not punct and end=='意味'):return ''
    if link=='とは' and not re.search('ない|ません|覚え',end):return ''
    if punct=='?' and end in ('言ってたよ','言ったよ','言ってるんです','言ってた','言っていた','言ってました'):return ''
    if end in ('言ったの','ことなの') and punct in ('。','.'):return ''
    if re.search('ないで(?:ほしい|欲しい)$',main) and end not in ('言われた','言われたよ','言われました','言った','言ったよ','言いました'):return ''
    result=inflected(main,ride)
    if not result:return ''
    core,order=result
    ending=_ENDS[end][0 if order else 1]
    question=punct=='?' or (end.endswith(('ですか','よね','でしょ','でしょう','ことなの')) and end!='言ったじゃないですか') or end=='言ったの'
    stop='?' if question else '!' if punct=='!' else '.'
    if noun:return core+ending+stop
    if end=='言ってるの' and order:return core+'라는 거야'+stop
    if order and end.startswith('言われ'):
        if core.endswith(' 달'):
            return core+'라는 부탁을 받았'+('어요' if end.endswith(('です','ました')) else '어')+stop
        return core+ending+stop
    suffix='라고' if order else '다고'
    return core+suffix+('는' if link=='とは' else '')+' '+ending+stop
