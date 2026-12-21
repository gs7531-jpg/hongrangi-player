"""Short turns, inflection, and anchored nouns for Japanese subtitles.
Match grammatical slots, not substrings. Never infer a speaker from a name.
Always allow an explicit user glossary to take priority."""
import re
from ja_dialog import audit,wrap

# Substitute a single noun with a less ambiguous noun with the same
# grammatical role. Restore the Korean particle at a unique lexical match.
# These are count-neutral categories, not substitutions between names.
TERMS=(
    ('パングラム','例文','예문','팬그램'),
    ('アナグラム','例文','예문','애너그램'),
    ('回文','例文','예문','회문'),
    ('同音異義語','単語','단어','동음이의어'),
    ('同義語','単語','단어','동의어'),
    ('反意語','単語','단어','반의어'),
    ('擬音語','単語','단어','의성어'),
    ('擬態語','単語','단어','의태어'),
    ('ピータン|皮蛋','食材','식재료','피단'),
    ('小籠包|ショウロンポウ','料理','요리','샤오룽바오'),
    ('油揚げ','豆腐','두부','유부'),
    ('生姜焼き|しょうが焼き','料理','요리','생강구이'),
    ('茶碗蒸し|ちゃわん蒸し','食品','식품','일본식 달걀찜'),
    ('どら焼き|どらやき','お菓子','과자','도라야키'),
    ('人[喰食]い鬼','怪物','괴물','식인귀'),
    ('雪女','妖怪','요괴','설녀'),
)
def plan(src):
    found=[]
    for name,proxy,anchor,target in TERMS:
        for m in re.finditer(name,src):
            before,after=src[:m.start()],src[m.end():]
            if re.match('[ァ-ヺー]',m[0]) and re.search('[ァ-ヺー]$',before):return
            if not re.match(r'(?:は|が|を|の|も|で|に|と|や|なら|しか|だ|って|です|[、。…!?？！]|$)',after):return
            if proxy in before+after or re.search('同じ|別名|と読む|と書く|とは違|意味は',src):return
            found.append((before+proxy+after,anchor,target))
    if len(found)==1:return found[0]

def restore(text,anchor,target):
    if not text or text.startswith('['):return ''
    lookup={'식재료':'식재료|재료','예문':'예문|예시 문장|예시','단어':'단어|낱말'}.get(anchor,re.escape(anchor))
    matches=list(re.finditer(r'(?<![가-힣])('+lookup+r')(으로|로|은|는|이|가|을|를|와|과|이랑|랑|이야|야|이라고|라고|이라고요|이라서|라서|이라니|라니)?(?=도|까지|에서|에|처럼|만|의|하고|인|입|은|는|이|가|을|를|였|었|[.?,!…\s]|$)',text))
    if len(matches)!=1 or target in text:return ''
    m=matches[0]
    a=(ord(m[1][-1])-44032)%28
    b=(ord(target[-1])-44032)%28
    part=m[2] or ''
    if bool(a)!=bool(b) or (a==8)!=(b==8):
        pairs=(('은','는'),('이','가'),('을','를'),('과','와'),('이랑','랑'),('이야','야'),('이라고','라고'),('이라서','라서'),('이라니','라니'),('으로','로'))
        if part:
            change=next((q for q in pairs if part in q),None)
            if not change:return ''
            part=change[0 if b and (b!=8 or '로' not in change) else 1]
        elif not re.match(r'에서|에|도|까지|만|처럼|하고|의|인|입|[.?,!…\s]|$',text[m.end():]):return ''
    return text[:m.start()]+target+part+text[m.end():]

_SHOP={'コンビニ':'편의점','薬局':'약국','本屋':'서점','スーパー':'마트','駅':'역','売店':'매점','市場':'시장','パン屋':'빵집','花屋':'꽃집','ドラッグストア':'드러그스토어','百貨店':'백화점'}
_FOOD={'卵':'달걀','玉子':'달걀','たまご':'달걀','牛乳':'우유','パン':'빵','食パン':'식빵','水':'물','お茶':'차','砂糖':'설탕','塩':'소금','バター':'버터','醤油':'간장','コーヒー':'커피','お米':'쌀','米':'쌀','お弁当':'도시락','弁当':'도시락','豆腐':'두부','歯ブラシ':'칫솔','マスク':'마스크','薬':'약','切手':'우표','切符':'표','傘':'우산','新聞':'신문','花':'꽃','ビール':'맥주','お酒':'술','野菜':'채소','お菓子':'과자','おにぎり':'주먹밥','ジュース':'주스','ケーキ':'케이크','りんご':'사과','バナナ':'바나나'}
def errands(t):
    m=re.fullmatch(r'((?:(?:仕事|会社|学校|部活|バイト)の?)?帰りに|来る途中で?)[、 ]*(?:([ァ-ンー一-龥]{1,9})で[、 ]*)?([ぁ-んァ-ヶー一-龥]{1,9}?)を?買って(?:き|来)(て|てね|てよ|てくれる|てもらえる|てくれない|てください|て下さい|ていただけますか|てもらえますか|ます|た|ました|たよ)([？?!！。…]*)',t)
    if not m or (m[2] and m[2] not in _SHOP) or m[3] not in _FOOD:return ''
    head=m[1]
    start=next((ko for jp,ko in [('会社','퇴근하는'),('仕事','일 마치고 오는'),('学校','학교 끝나고 오는'),('部活','동아리 활동 끝나고 오는'),('バイト','아르바이트 끝나고 오는')] if head.startswith(jp)),'오는')
    where=(_SHOP[m[2]]+'에서 ') if m[2] else ''
    answer={'て':'좀 사 와.','てね':'좀 사 와 줘.','てよ':'좀 사 와 줘.','てくれる':'좀 사다 줄래?','てもらえる':'좀 사다 줄래?',
            'てくれない':'좀 사다 줄래?','てください':'좀 사 오세요.','て下さい':'좀 사 오세요.','ていただけますか':'좀 사다 주시겠어요?',
            'てもらえますか':'좀 사다 주시겠어요?','た':'사 왔어.','ました':'사 왔어요.','ます':'사 올게요.','たよ':'사 왔어.'}
    tail=m[4]
    if tail in ('てくれる','てもらえる','てくれない') and '?' not in m[5] and '？' not in m[5]:return ''
    k=answer[tail]
    if ('?' in m[5] or '？' in m[5]) and not k.endswith('?'):return ''
    return start+' 길에 '+where+_FOOD[m[3]]+' '+k

def calls(t):
    m=re.fullmatch(r'(電話|メール|メッセージ|手紙|連絡|プレゼント|荷物)[、 ]?(?:は)?誰(?:から|の)(だったの|でしたか|だった|ですか|なの|なんですか)[?？]',t)
    if m:
        thing={'電話':'전화','メール':'메일','メッセージ':'메시지','手紙':'편지','連絡':'연락','プレゼント':'선물','荷物':'택배'}[m[1]]
        polite=m[2] in ('でしたか','ですか','なんですか')
        past=m[2].startswith(('だった','でした'))
        return thing+' 누구한테서 '+(('왔어요?' if polite else '왔어?') if past else ('온 거예요?' if polite else '온 거야?'))
    return ''

def rhetoric(t):
    if not t.endswith(('!','！')):return ''
    m=re.fullmatch(r'(泣|笑|怒|困|寝|起き|震え|濡れ|待|走|座|立|動|倒れ|止ま|聞|見)(いて|って|んで|て)(?:い)?るじゃない(?:か|の)?[！!]',t)
    if not m:return ''
    lookup={'泣いて':'울고 있잖아','笑って':'웃고 있잖아','怒って':'화났잖아','困って':'곤란해하잖아',
         '寝て':'자고 있잖아','起きて':'깨어 있잖아','震えて':'떨고 있잖아','濡れて':'젖었잖아',
         '待って':'기다리고 있잖아','走って':'뛰고 있잖아','座って':'앉아 있잖아','立って':'서 있잖아',
         '動いて':'움직이잖아','倒れて':'쓰러져 있잖아','止まって':'멈춰 있잖아','聞いて':'듣고 있잖아','見て':'보고 있잖아'}
    s=lookup.get(m[1]+m[2])
    return s+'!' if s else ''

def short(t):
    if not isinstance(t,str):return ''
    p=t.strip(' 。…')
    from ja_scenes import daily
    a=errands(p) or calls(p) or rhetoric(p) or daily(p)
    if a:return a
    k=p.rstrip('!！')
    loud=k!=p
    if re.fullmatch(r'間違(?:い|え)電話(?:だった|でした|だ|だよ|です|だったよ)?',k):
        if k.endswith('でした'):return '잘못 걸려 왔어요.'
        if k.endswith(('だった','だったよ')):return '잘못 걸려 왔어.'
        return '잘못 걸려 온 전화예요.' if k.endswith('です') else '잘못 걸려 온 전화야.'
    m=re.fullmatch(r'(大丈夫|平気|元気|無事)(?:じゃ|では)ない(です|ですよ|よ|ぞ)?',k)
    if m:
        val={'大丈夫':'괜찮지 않','平気':'아무렇지도 않은 게 아니','元気':'기운이 없','無事':'무사하지 않'}[m[1]]
        polite=m[2] in ('です','ですよ')
        if m[1]=='平気':v='아무렇지도 않은 게 아니에요' if polite else '아무렇지도 않은 게 아니야'
        else:v=val+('어' if val.endswith('없') else '아')+('요' if polite else '')
        return v+('!' if loud else '.')
    m=re.fullmatch(r'(?:あの|この|その)?(顔|表情|目|手|髪|服|足|時計|写真|空|外|ここ|これ|それ|あれ)(?:を)?(?:ごらん|ご覧|見てごらん|見てみて)(?:よ|な)?',k)
    if m:
        thing={'顔':'얼굴','表情':'표정','目':'눈','手':'손','髪':'머리','服':'옷','足':'발','時計':'시계','写真':'사진','空':'하늘','外':'밖','ここ':'여기','これ':'이것','それ':'그것','あれ':'저것'}[m[1]]
        pref={'あの':'저 ','この':'이 ','その':'그 '}.get(k[:2],'')
        return pref+thing+' 좀 봐'+('!' if loud else '.')
    return ''

def group(src,fn,terms):
    """Only split complete turns or explicit stops. Never infer a turn
    from a line wrap. Each clause gets a separate polarity and role audit."""
    if (not src or len(src)>84 or re.search(r'[【】<>『』()\[\]（）\n]',src) or
            any(k in src for k,_ in terms)):return ''
    pair=re.fullmatch('「([^「」]{1,37})」[　 ]*「([^「」]{1,37})」',src)
    if pair:parts=list(pair.groups())
    elif not re.search('「|」|“|”|"',src):
        parts=[p.strip() for p in re.split(r'(?<=[。！？!?])(?=[ぁ-んァ-ヶ一-龥々])',src)]
        if len(parts)==1:
            t=short(src)
            return t if t and (rhetoric(src) or not audit(src,t,terms)) else ''
        # Never split a direct quotation, a listed number or a clause
        # connected to an unspoken predicate.
        if (not 2<=len(parts)<=3 or any(len(p)<2 or re.match('って|とか|とい|という|から|には|のに|だから',p) for p in parts[1:])
                 or not re.search(r'じゃない|ではない|ません|なかった|[!！?？].+[!！?？]|ください|いけない',src)):return ''
    else:return ''
    out=[]
    for p in parts:
        direct=short(p)
        t=direct or fn(p)
        if not t or t.startswith('[') or len(t)>39 or '\n' in t:return ''
        # 〜てるじゃない！ is an emphatic assertion. It must not cancel
        # the negative marking on another, unrelated clause.
        if not rhetoric(p) and audit(p,t,terms):return ''
        out.append(t)
    if sum(map(len,out))>58:return ''
    if pair:return '\n'.join('– '+t for t in out)
    return wrap(' '.join(out))

def cleanup(src,ko):
    ko=re.sub(r'[,，](?:\s*[,，])+',',',ko)
    ko=re.sub(r'[,，]\s*([.!?…])',r'\1',ko)
    ko=re.sub(r'[.]{3,}','…',ko)
    if re.search('おじさん|叔父さん|伯父さん',src):ko=ko.replace('아저 씨','아저씨')
    if 'おばさん' in src:ko=ko.replace('아주 머니','아주머니').replace('아줌 마','아줌마')
    if re.search(r'(?:どなた|誰)か(?:分か|わか|知って)',src):
        ko=re.sub(r'(?:누군지|누구인지) (아세요|알아요|알고 계세요|아십니까|아시나요)\?',r'아시는 분 계세요?',ko)
    if re.search('支援者',src) and not re.search('志願者|応募者|受験者|希望者|申込者|候補者',src):
        ko=re.sub(r'(?<![가-힣])지원자(?=들|를|는|가|의|[ .,!]|$)','후원자',ko)
    if '巣' in src and re.search(r'(悪党|犯罪者|奇人|怪物|山賊|盗賊|泥棒)の巣',src):
        ko=re.sub(r'보금자리(다|야|는|가|를|예요|[.…! ]|$)',lambda m:'소굴'+{'다':'이다','야':'이야','는':'은','가':'이','를':'을','예요':'이에요'}.get(m[1],m[1]),ko)
    if re.search(r'(?:パン|アナ)グラムって|回文って',src):
        ko=re.sub('(팬그램|애너그램|회문)이라니(?= (?:재미|재밌))',r'\1은',ko)
    if '歯に' in src and re.search('はさま|挟ま',src):
        ko=ko.replace('이빨에','이에').replace('박혀','끼어')
    if re.search('だれ|誰',src):ko=ko.replace('누구한테서 였','누구한테서였')
    if re.fullmatch(r'(?:たまには|時々は|たまに)?(?:実家|家|うち)に帰って(?:い)?らっしゃい[。！!…]*',src):
        place='본가' if '実家' in src else '집'
        ko=('가끔은 ' if src.startswith(('時々','たま')) else '')+place+'에 돌아와.'
    return ko
