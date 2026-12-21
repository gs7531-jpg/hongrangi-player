"""Keep speaker turns local. A grammatical cue is never a speaker identity."""
import re
from ja_dialog import neg_ko,has_past

def retrospective(src,prepared):
    # Require both the previous narrated event (checked in prepare) and
    # a back-reference with an unfinished たら. Don't treat ところ as a place.
    if not re.search('たら(?:さ|ね)?[。…、]*$',src) or not prepared.endswith('たところ、'):return ''
    past={'引っ越した':'이사했더니','引越した':'이사했더니','帰った':'돌아갔더니',
          '戻った':'돌아갔더니','着いた':'도착했더니','行った':'가 보니',
          '来た':'와 보니','入った':'들어가 보니','出た':'나가 봤더니',
          '開けた':'열어 보니','起きた':'일어나 보니','見た':'보니까',
          '調べた':'알아보니','食べた':'먹어 보니','買った':'사 보니',
          '乗った':'타 보니','降りた':'내렸더니'}
    m=re.fullmatch(r'((?:それ)?で[、 ]?)?(.{2,8}た)ところ、',prepared)
    if m and m[2] in past:return ('그래서 ' if m[1] else '')+past[m[2]]+'…'
    return ''
def contextual_ellipsis(src):
    # An acknowledgement is allowed between a past event and its dependent
    # clause. The next non-acknowledgement is a new boundary.
    return bool(re.fullmatch(r'(?:そうか|そうなんだ|そうだね|はい|うん|へえ|ええ|ねえ|ね|なるほど|そうですか|えっ|そうなの|ほんとに|本当に|ああ|そうそう|で){1,5}[。!?！？]*',src))

def candidate_safe(src,t,prev=''):
    if re.search(r'何時から何時',src) and not re.search(r'몇 시|몇시|언제부터|시간대',t):return False
    if len(re.findall(r'何時から何時',src))>=2 and len(re.findall(r'몇 시|언제부터',t))<3:return False
    if re.search(r'(?:出かける|行く|旅行する)にしても',src) and re.search('가봐야지|가 봐야지|가야겠|가자|가고 싶|가려고',t):return False
    if 'までに' in src and not re.search(r'까지|이내|전에|늦어도|안에',t):return False
    if re.search('(?:して|て|で)もらってもいい|てくれる[?？]|でくれる[?？]',src):
        if re.search('해도 돼|아도 돼|어도 돼|어도 될까|아도 될까|나도 돼|해도 될까|셔도 돼',t):return False
    if re.search('どうして|なんで|なぜ',src) and re.search(r'どうして[も]|なんで[も]|なんで[すし]|なぜか',src) is None:
        if re.search('왜|무슨|어째|어쩌|어떡|웬일|어떻게|뭘로|뭐로|이유|어찌',t) is None:return False
    if re.search(r'(?:[一-龥]{1,8}したら|ったら|来たら).{2,35}(?:ちゃった|ちまった|たんだ|てたよ|ました|だった|なかった)(?:よ|のよ|んです|ね)?[。!！]*$',src) and not has_past(t):
        if re.search('하면|가면|오면|나면|라면|있으면|진다면|게 돼',t):return False
    if re.search('どうしよう|どうすれば',src) and not re.search('어떻|어떡|어쩌|어찌|뭘|뭐|어떻게',t):return False
    if prev and re.search('^(あれ|それ|そう|前の|こっち)',src) and len(src)<=11 and len(t)>max(22,len(src)*2.5):return False
    if re.search('はずがない|わけがない|言ったわけではない',src) and not neg_ko(t):return False
    return True

def harmonize_tone(src,t,plain=False):
    # Only contract verb endings that do not introduce an addressee.
    if plain and not re.search('さん|先生|様|部長|上司|お客|館長|社長|敬語',src):
        t=re.sub(r'(거든|잖아|더라|했어|없어|있어|같아|했지|맞아|다니까|는데|인데|예정인데|더니)요([.!?…]*)$',r'\1\2',t)
        t=re.sub(r'([가-힣]) 거예요([.!?…]*)$',r'\1 거야\2',t)
        t=re.sub(r'(그랬|했|봤|갔|말했|있었|없었|귀찮았|좋았)어요([.!?…]*)$',r'\1어\2',t)
    if re.search('それが|それで|だったら|なら',src):
        t=t.replace('그럼, 이번엔','그럼 이번엔')
    if re.search('安くて|安い|高くて|高い',src) and re.search('料金|値段|費用|価格|混んで|混雑',src):
        t=t.replace('높고','비싸고').replace('높아.','비싸.').replace('비싸다.','비싸.')
    if re.search('混んでる|混んでいる',src):
        t=t.replace('혼잡하기도 하고','붐비기도 하고').replace('비싸기도 하고 붐비기도 하고','비싸고 붐비기도 하고')
    if '夜は' in src and '安く' in src:
        t=t.replace('저녁은 싸고','밤에는 싸고').replace('저녁엔 싸고','밤에는 싸고').replace('밤은 저렴하고','밤에는 싸고').replace('밤은 싸고','밤에는 싸고')
    t=t.replace('들어주세요','들어 주세요').replace('알려주세요','알려 주세요')
    return t
