"""ておく / とく, てある and quoted instructions in short speech.
Parse the full turn. Preserve which side of a request spoke, whether
the action is ready, intended later, or regretted in retrospect.
"""
import re
from ja_verbs import LINK,root_and_prefix
from ja_polarity import root

_READY={'する','やる','行く','帰る','謝る','伝える','言う','聞く','話す','書く','読む','払う','渡す','返す','用意する','買う','頼む',
        '決める','送る','電話する','連絡する','確認する','予約する','準備する','約束する','借りる','捨てる','教える','撮る','入れる',
        '調べる','変える','見る','食べる','貸す','呼ぶ','手伝う','整理する','説明する','相談する','勉強する'}
_ACTION={'片付けて':'치워','片づけて':'치워','洗って':'씻어','開けて':'열어','閉めて':'닫아','置いて':'놓아',
    'しまって':'넣어','出して':'꺼내','まとめて':'정리해','取って':'잡아','隠して':'숨겨','見せて':'보여 줘',
    '調べて':'알아봐','作って':'만들어','買ってきて':'사 와','買って来て':'사 와','保存して':'저장해',
    '準備して':'준비해','片付けをして':'정리해','確認して':'확인해','伝えて':'전해','届けて':'전해',
    'メモして':'메모해','直して':'고쳐','連絡して':'연락해','決めて':'정해','掃除して':'청소해',
    '片づけをして':'정리해','払って':'내','予約して':'예약해','切って':'끊어','済ませて':'끝내',
    '空けて':'비워','並べて':'늘어놔','書いて':'써','読んで':'읽어','考えて':'생각해'}
_COMMIT={'言って':'말해','話して':'얘기해','聞いて':'물어봐','持って':'들고 있어'}
_THING={'窓':'창문','ドア':'문','戸':'문','鍵':'열쇠','机':'책상','部屋':'방','お皿':'접시','食器':'그릇','ご飯':'밥','夕飯':'저녁',
 '朝ご飯':'아침','お弁当':'도시락','チケット':'표','切符':'표','予定':'일정','時間':'시간','日程':'일정','場所':'장소',
 '名前':'이름','資料':'자료','メール':'메일','電話':'전화','荷物':'짐','写真':'사진','画像':'이미지','データ':'데이터',
 '返事':'답장','座席':'자리','席':'자리','お金':'돈','代金':'대금','お店':'가게','店':'가게','ホテル':'호텔','予定表':'일정표'}
_OBJECTS={
 '開けて':'窓ドア戸','閉めて':'窓ドア戸','洗って':'お皿食器','払って':'お金代金','送って':'返事写真画像メール資料データ荷物予定表',
 '取って':'席座席チケット切符','切って':'電話','買って':'チケット切符','作って':'ご飯朝ご飯夕飯お弁当資料予定表','済ませて':'返事',
 '調べて':'時間日程予定場所名前店お店ホテル','決めて':'場所時間日程予定店お店','保存して':'写真画像データメール資料',
 '片付けて':'机部屋食器お皿荷物','書いて':'名前メール返事','空けて':'時間席座席','予約して':'席座席お店店ホテル部屋チケット',
 '置いて':'荷物鍵資料','確認して':'日程時間資料場所予定名前メール予定表','準備して':'荷物資料ご飯お弁当朝ご飯夕飯',
 '用意して':'チケット切符資料お金ご飯夕飯荷物','読んで':'メール資料','まとめて':'荷物資料','撮って':'写真'}
_START={'先に':'먼저','今':'지금','今のうちに':'지금 미리','今から':'지금부터','あとで':'나중에','後で':'나중에','ここに':'여기',
    'そこに':'거기','ちゃんと':'제대로','これを':'이걸','それを':'그걸','あれを':'그걸','もう':'이미','もう一度':'한 번 더',
    'さっき':'아까','とりあえず':'일단','念のため':'혹시 모르니까','一応':'일단','一旦':'일단',
    '前もって':'미리','あらかじめ':'미리','代わりに':'대신','明日':'내일','昨日':'어제','今日':'오늘','私が':'내가','僕が':'내가','俺が':'내가','自分で':'직접'}
_ENDINGS=r'(く|くよ|くね|くから|くからね|くよね|きます|きますね|きますよ|きますから|いた|いたよ|いたんだ|いたから|いたからね|きました|きましたよ|いて|いてね|いてよ|いてくれる|いてもらえる|いてください|いてくださいね|けばよかった|けばよかったな|けばよかったかな|けばよかったです|かなきゃ|かなきゃね|かないと|かないとね)'
_QUOTE=r'(って言った|って言ってた|って言ってたよ|と言っていた|と言っていました|って言ってました|って言って|って伝えて|って伝えといて|って伝えておいて|と伝えてください|って言われた|って言われたんだ|と言われた|って言われました|と言われました)?'
_SHORT=re.compile(r'(.{0,36}?)(と|ど|てお|でお)'+_ENDINGS+_QUOTE)
_HAD=re.compile(r'(.{0,36}?)(て|で)(ある|あるよ|あるから|あるって|あります|ありますよ|ありますから)')
def read(link):
    if link in _ACTION:return _ACTION[link]
    if link in _COMMIT:return _COMMIT[link]
    row=LINK.get(link)
    return row[5] if row and row[0].replace('をする','する') in _READY else ''
def segments(t):
    prefix=[]
    for _ in range(3):
        if read(t):return prefix,'',t
        key=next((k for k in sorted(_START,key=len,reverse=True) if t.startswith(k)),None)
        if not key:break
        prefix.append(key)
        t=t[len(key):]
    for obj in sorted(_THING,key=len,reverse=True):
        if not t.startswith(obj):continue
        rest=t[len(obj):]
        if rest.startswith('を'):rest=rest[1:]
        if obj in _OBJECTS.get(rest,'') and read(rest):return prefix,obj,rest
    return None
def reported(word,kind,formal):
    if kind in ('って言って','って伝えて','って伝えといて','って伝えておいて','と伝えてください'):
        return word+'라고 '+('전해 주세요.' if formal else '전해 줘.')
    if '言われ' in kind:
        return word+'라는 말을 들었'+('어요.' if formal else '어.')
    return word+'라고 했'+('어요.' if formal else '어.')

def quoted(t,q):
    m=re.fullmatch(r'(.{1,29}?)(ないで|て|で)(って言われた|って言われたんだ|と言われた|って言われました|と言われました|って伝えて|って伝えといて|って伝えておいて|と伝えてください|って言ってるの聞こえないの|って言ってるのが聞こえないの|って言ってるの聞こえませんか)',t)
    if not m:return ''
    who=m[3]
    hear='聞こえ' in who
    if q and not hear:return ''
    polite=who.endswith(('ました','ください','ませんか'))
    if m[2]=='ないで':
        r=root(m[1])
        if not r or not r[1]:return ''
        word=r[0]+r[1]+'지 말'
    else:
        a=m[1]+m[2]
        x={'やめて':'그만하','止めて':'멈추','手伝って':'도와주','助けて':'도와주','待ってて':'기다리',
           '待っていて':'기다리','そっちで待ってて':'거기서 기다리','そっちで待っていて':'거기서 기다리',
           'ここで待ってて':'여기서 기다리','ここで待っていて':'여기서 기다리','そこにいて':'거기 있으',
           '電話して':'전화하','連絡して':'연락하','静かにして':'조용히 하','黙って':'가만히 있으','黙ってて':'말하지 말','黙っていて':'말하지 말',
           '置いていって':'두고 가','放っておいて':'내버려 두','ほっといて':'내버려 두','もう帰って':'이제 돌아가'}
        word=x.get(a,'')
        if not word:
            r=root_and_prefix(a,LINK)
            if not r:return ''
            lead,(_,_,_,_,stem,*_)=r
            if stem in ('듣','돕','눕','걷','낫','짓','긋','잇'):return ''
            word=lead+stem+('으' if (ord(stem[-1])-44032)%28 not in (0,8) else '')
    if polite:word=word.replace('나한테 ','저한테 ').replace('나를 ','저를 ')
    if hear:return word+'라는 말 '+('안 들리세요?' if polite else '안 들려?')
    return reported(word,who,polite)

def resolve(src):
    if not src or len(src)>65 or re.search(r'[「」『』／【】<>\[\]{}\r\n…A-Za-z0-9]',src):return ''
    q=bool(re.search(r'[?？][。！!…\s]*$',src))
    t=re.sub('[、, \t]','',src).rstrip('。．.!！?？')
    if re.search('[。．.!！?？]',t):return ''
    if '言われ' in t or 'って言ってる' in t or 'って伝え' in t or 'と伝えて' in t:
        speech=quoted(t,q)
        if speech:return speech
    if not re.search(r'[とどてで][おくきいけかあ]',t):return ''
    lead=''
    if t.startswith(('いいよ','大丈夫だよ','大丈夫','うん','分かった','わかった')):
        x=next(u for u in ('いいよ','大丈夫だよ','大丈夫','うん','分かった','わかった') if t.startswith(u))
        t=t[len(x):]
        lead=('응, ' if x=='うん' else '알았어, ' if x in ('分かった','わかった') else '괜찮아, ')
    done=_HAD.fullmatch(t)
    m=done or _SHORT.fullmatch(t)
    if not m:return ''
    link=m[1]+('て' if m[2] in ('て','と','てお') else 'で')
    h=segments(link)
    if not h:return ''
    keys,obj,form=h
    if len(set(_START[w] for w in keys))<len(keys) or len(keys)>2:return ''
    if 'もう一度' in keys:return ''
    receiving=not done and m[4]
    phase=m[3]
    order=phase.startswith('いて')
    ready=phase.startswith(('いた','きまし','ある','ありま'))
    unsure=phase.startswith('けば')
    promise=phase.startswith(('く','きます'))
    modal=phase.startswith('か')
    polite=bool(re.search(r'ます|ました|です|ください',t))
    if 'ど' in m[2] and form not in LINK and form not in _ACTION:return ''
    if form in _COMMIT and (ready and done or receiving or modal or form=='持って'):return ''
    if 'もう' in keys and not ready:return ''
    if ('昨日' in keys or 'さっき' in keys) and not (ready or unsure):return ''
    if '明日' in keys and ready:return ''
    named=any(w in ('私が','僕が','俺が') for w in keys)
    if (order or receiving) and named:return ''
    if lead and (receiving or not promise or polite):return ''
    if receiving and not promise and not order:return ''
    if q and (receiving or phase=='あるって' or modal):return ''
    if phase=='くよね' and not q:return ''
    if not q and phase in ('いてくれる','いてもらえる'):return ''
    if receiving and order and phase!='いて':return ''
    if form in ('行って','帰って','頼んで','来て','置いて','出して','切って','取って','しまって','直して') and not obj:return ''
    if done and form in ('行って','帰って','助けて','言って','食べて','払って','待って'):return ''
    prefix=''.join(_START[w]+' ' for w in keys)
    if polite:prefix=prefix.replace('내가 ','제가 ')
    if obj:prefix+=_THING[obj]+' '
    if form=='置いて':return ''
    plain=read(form)
    if form=='取って' and obj in ('チケット','切符'):plain='예매해'
    if form=='払って':plain='지불해' if obj=='代金' else '내'
    if form=='切って':return ''
    if form=='聞いて' and not obj:return ''
    if not plain:return ''
    base=lead+prefix+plain
    if receiving:
        if order:return reported(base+' 두',receiving,polite)
        if '言われ' in receiving or '伝え' in receiving or receiving.endswith('言って'):return ''
        return base+' 두겠다고 했'+('어요.' if polite else '어.')
    if ready:
        if q:return base+' '+('두셨어요?' if polite else '뒀어?')
        if phase=='あるって':return base+' 놨다니까.'
        if phase.endswith(('から','からね')):return base+' 놨'+('으니까요.' if polite else '으니까…')
        return base+' '+('뒀어요.' if polite else '놨어.' if form in ('やって','して','開けて','閉めて','作って','隠して','決めて') else '뒀어.')
    if unsure:
        if phase.endswith('かな'):return base+' 둘 걸 그랬나?'
        if q:return ''
        return base+' 둘 걸 그랬'+('어요.' if polite else '는데…' if phase.endswith('な') else '어.')
    if modal:return base+' 둬야'+('지.' if phase.endswith('ね') else ' 해.')
    if order:
        if form in ('調べて','見せて','話して','教えて','払って') and not polite:
            return base+(' 줄래?' if q else ' 줘.')
        if q:return base+' '+('두시겠어요?' if polite else '둬 줄래?')
        return base+' '+('두세요.' if polite else '둬.')
    if promise:
        if q:return base+' '+('두실 거죠?' if polite else '둘 거지?' if phase=='くよね' else '둘래?')
        if phase.endswith(('から','からね')) and not (lead or named):return base+' 둘'+(' 테니까요.' if polite else ' 테니까…')
        return base+' 둘게'+('요.' if polite else '.')
    return ''
