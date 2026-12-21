"""Preserve a bounded, independently heard clause inside a busy VAD span.
Do not fill the other half by topic. Only the agreed surface is returned.
Only short, closed grammatical patterns are permitted; every result is
explicitly marked partial. Inputs must describe the same acoustic crop."""
import re
from ja_alignment import valid,grammatical,sensitive
from ja_dialog import counts
from ja_attest import plain,amounts

HOLD='일부 청취 불명'
_BAD=re.compile(r'[\x00-\x1f<>{}\[\]／「」『』…\\]|[가-힣A-Za-z]')
_CORRECT=re.compile(r'とは言って|はず|じゃなく|わけでは|ってわけ|そうじゃ|という意味|違っ|違う|間違|嘘|ウソ|誤解|撤回|訂正|んじゃなく|けど逆|誤り|取り消|言ってない|なくても|かもしれ|というか|っていうか')
_RANK=re.compile(r'^第([一二三四五六七八九1-9])(志望|死亡|志亡|脂亡|脂肪)(?=校|の|とか|に|は|を|が)')
_FINAL=re.compile(r'(?:なきゃいけない|なくちゃいけない|なければならない|ないといけない|なければいけない)(?:でしょ|でしょう|だよね|よね)$')
_REPLY=r'(?:(?:そうそう|うん|ええ|そうだね|はい|確かに|なるほど|その通り){1,4})?'
_NOUN=r'(?:お)?[一-龥ぁ-ん]{0,4}(?:金|代|料金|費用|手数料|切符|書類|電話|仕事|時間|予定|約束)じゃない(?:けど|けれど|んですけど)?'+_REPLY

def ordinal(t):
    # Never decide whether a word means "choice" or "death" here.
    # Only compare the readings if both isolated transducers already
    # produced the same correctly spelled choice and the same rank.
    return _RANK.sub(lambda m:'第'+str(' 一二三四五六七八九'.index(m[1]) if not m[1].isdigit() else m[1])+'志望',t)

def obligation(line,sense,h,d,q):
    from ja_variants import edge_form
    k,s,x,y,r=map(edge_form,(line.text,sense,d.text,h,q))
    if not (k==x and 16<=len(k)<=68 and _FINAL.search(k) and
             line.score>=-.26 and d.score>=-.075 and
             not amounts(k) and not sensitive(k) and not _CORRECT.search(k)):return
    ranked=_RANK.match(k)
    if ranked:
        if ranked[2]!='志望' or k.count('第')!=1 or not re.search('結果|合格|発表|出願|入学|試験',k):return
        k,s,y,r=map(ordinal,(k,s,y,r))
    elif '第' in k:return
    tails=[]
    for t in (s,y,r):
        if not t:continue
        if not t.startswith(k):return
        rest=t[len(k):]
        if (_CORRECT.search(rest) or re.search('ずに|なくて|ううん|[0-9十百千万]|払|だけど違',rest)
            or counts(rest) or not re.fullmatch(_REPLY+'|'+_NOUN,rest)):
            # Sometimes a low-confidence timed track has an additional
            # affirmative backchannel after an unrelated ambiguous tail.
            # The isolated final token must precede this interruption.
            if not (t==y and y!=s and ranked and
                    1.1<=line.end-line.start-d.stop<=4 and d.stop>=2.4 and
                    re.fullmatch(r'(?:結局|それで|まあ)?いいんじゃないけど(?:そう){2,4}',rest)
                    and re.fullmatch(_NOUN,s[len(k):])):return
        tails.append(rest)
    if not any(tails):return
    return line.text+'…',HOLD

def anchored_end(k,s,x,h,r,line,d):
    # The object before the verb may be a proper name or a misheard word.
    # Omit it unless there is role-preserving agreement. Do not invent a
    # name, recipient, pronoun, gender or speaker.
    if line.score<-.3 or d.score<-.175:return
    end=re.search(r'((?:見せ|聞かせ|教え|伝え|届け|送って|連れて行って|手伝って|買って|作って|読んで|見つけて)(?:て)?あげる(?:とか|こと)ができなかった(?:わけよ|わけです|んだよ|んだよね|んですよ|のよ|んです))$',k)
    if not end or end.start()<4:return
    part=end[1]
    if part not in ACTIONS:return
    for t in (k,s,x,h,r):
        if not t:continue
        if t==r and part.endswith('わけよ') and t.endswith(part[:-1]+'を'):
            t=t[:-1]+'よ'
        if (not t.endswith(part) or t.count(part)!=1 or _CORRECT.search(t)
             or re.search('もし|例えば|仮に|できたら|できたよ|したくな|できなくは|なくなかった|なければ|しないで',t)):return
    return '…'+k[end.start():],HOLD

def negative_return(k,s,x,h,r,line,d):
    # Japanese 返る / 帰る sound alike. Only return the original text,
    # preserving 返 (return an item) and the negative terminal assertion.
    if not (line.score>=-.28 and d.score>=-.105 and k.startswith('返') and x.startswith('返')):return
    if not re.fullmatch('返ってこない(?:んだよ|んだよね|んですよ|のよ|んです)',k):return
    def kana(t):return t.replace('帰って','返って').replace('来ない','こない')
    s,x,h,r=map(kana,(s,x,h,r))
    h=re.sub('^(?:だって|あ|うん)(?=返ってこない)', '',h)
    r=re.sub('^(?:だって|あ|うん)(?=返ってこない)', '',r)
    if not s.endswith(k) or s.count('返ってこない')!=2 or 'そういうのって' not in s:return
    prompt=r'返ってこない(?:んだっ?け|んだけど|のかな)そういうのって'
    if not re.fullmatch(prompt,x):return
    if not (h or r):return
    if h and not re.fullmatch(prompt+k,h):return
    if r and not re.fullmatch(prompt+'(?:'+k+')?',r):return
    if any(_CORRECT.search(t) or counts(t) or re.search('返ってくる|返ってきた|返ってくれ',t) for t in (s,x,h,r)):return
    return '…'+line.text,HOLD

def topic_ending(k,s,x,h,r,line,d):
    # Recover the audible subject of an interrupted sentence even if
    # another voice overlaps its first half. The two longer readings must
    # each link the same subject to the same comparative predicate.
    if line.score<-.215 or d.score<-.08:return
    m=re.search(r'((?:大学|学校|病院|高校|中学校|小学校|会社|店|本屋|お店)(?:も|は)(?:やっぱ)?(?:地方|田舎|都会|都市部|東京|地元|近所|駅前|この辺|郊外)にある(?:のって|のは)(?:公立|国公立|私立|国立|県立|市立|個人経営|チェーン店)が)多くて$',k)
    if not m:return
    stem=m[1]
    if not re.search(re.escape(stem)+'多(?:くて|いじゃないですか|いんだよね|いんですけど)$',x):return
    if not s.endswith((stem,stem+'多',stem+'多くて')):return
    for z in (s,k,h,r,x):
        if not z:continue
        if (z.count(stem)!=1 or amounts(z) or _CORRECT.search(z) or
                re.search('少な|たまに|ほとんど|以外|あまり|滅多に|多くない|多くなかった|なかった|だけ|しか|らしい|そうだよ|みたい|かもしれ|思わな',z)):return
        if z in (h,r) and not re.fullmatch(r'(?:多|多くて|多い(?:です|んです|んだけど|じゃないですか)?)?',z.split(stem)[1]):return
    return '…'+stem+'多くて',HOLD

def compare(line,sense,wh,prob,d,q=''):
    if not d or line.reason!='청취 불명' or not (0.95<=line.end-line.start<=11.6 and
            -.34<=line.score<=0 and -.20<=d.score<=0 and
            0<=d.first<=d.stop<=line.end-line.start+.19 and 0<=prob<=1):return
    if not (line.text and sense and d.text):return
    # Discard a single unmatched CTC end marker only before a repeated
    # negative question. No quoted material is removed from the output.
    if (sense.startswith('」') and sense.count('」')==1 and '「' not in sense
            and line.text.startswith('返ってこない') and sense.count('ってこない')==2):sense=sense[1:]
    h=wh if prob>=.78 else ''
    if any(_BAD.search(z) or len(z)>140 for z in (line.text,sense,d.text,h,q)):return
    k,s,x,w,r=map(plain,(line.text,sense,d.text,h,q))
    if any(not t or not grammatical(t) or not valid(t,line.end-line.start) for t in (k,x)):return
    if _FINAL.search(k):return obligation(line,sense,h,d,q)
    if '年目' in x and '年目' in s:
        pair=years(line,sense,wh,prob,d,q)
        if pair:return pair
    if any(amounts(t) for t in (k,s,x,w,r)):return
    for method in (negative_return,anchored_end,topic_ending):
        out=method(k,s,x,w,r,line,d)
        if out and valid(out[0].lstrip('…'),line.end-line.start):return out

VERBS={'見せて':'보여','聞かせて':'들려','教えて':'알려','伝えて':'전해','届けて':'가져다',
       '送って':'보내','連れて行って':'데려가','手伝って':'도와','買って':'사','作って':'만들어','読んで':'읽어','見つけて':'찾아'}
ENDS={'わけよ':'거야.','わけです':'거예요.','んだよ':'거야.','んだよね':'거지.','んですよ':'거예요.','のよ':'거야.','んです':'거예요.'}
ACTIONS={stem+'あげる'+part+'ができなかった'+end:
            ko+(' 주지도 못한 ' if part=='とか' else ' 주지 못한 ')+out
            for stem,ko in VERBS.items() for part in ('とか','こと') for end,out in ENDS.items()}

def speech(t):
    if t in ACTIONS:return ACTIONS[t].replace('도와 주','도와주')
    m=re.fullmatch(r'(大学|学校|病院|高校|中学校|小学校|会社|店|本屋|お店)(も|は)(?:やっぱ)?(地方|田舎|都会|都市部|東京|地元|近所|駅前|この辺|郊外)にある(?:のって|のは)(公立|国公立|私立|国立|県立|市立|個人経営|チェーン店)が多くて',t)
    if m:
        subject={'大学':'대학','学校':'학교','病院':'병원','高校':'고등학교','中学校':'중학교','小学校':'초등학교','会社':'회사','店':'가게','本屋':'서점','お店':'가게'}[m[1]]
        where={'地方':'지방','田舎':'시골','都会':'도시','都市部':'도심','東京':'도쿄','地元':'우리 동네','近所':'근처','駅前':'역 앞','この辺':'이 근처','郊外':'교외'}[m[3]]
        kind={'公立':'공립','国公立':'국공립','私立':'사립','国立':'국립','県立':'현립','市立':'시립','個人経営':'개인 운영','チェーン店':'체인점'}[m[4]]
        particle='도' if m[2]=='も' else '은' if (ord(subject[-1])-44032)%28 else '는'
        return subject+particle+' '+where+'에는 '+('역시 ' if 'やっぱ' in t else '')+kind+('이' if (ord(kind[-1])-44032)%28 else '가')+' 많아서…'
    return ''

def refund(left,right):
    """Use only an adjacent, recognized payment as an argument. A return
    trip, missed call, named recipient or a doubtful amount is not money."""
    l,r=left[2],right[2]
    a,b=left[-1],right[-1]
    if not l or not r or not a or not b or right[0]-left[1]>580:return False
    if re.search('人|友達|彼|私|僕|母|父|電話|連絡|返事|返信|手紙|荷物|本を|商品|実家|旅行|行っ|帰り|来た|貸|借|時間|病院|「|」|[?？]',l):return False
    if not re.search('(?:お金|入学金|授業料|申込金|契約金|敷金|手付金|代金|頭金|予約金|料金|保険料|費用).{0,5}(?:払|支払|納め|振り込|渡し)|(?:保険として|念のため)(?:さ|に)?払わな',l):return False
    if not re.search('돈|입학금|보증금|예치금|비용|예약금|요금|계약금|수업료|신청금|등록금',a):return False
    if any('[' in z.replace('[일부 청취 불명]','') for z in (a,b)):return False
    if not re.search('돌아오|돌려받|돌려 받|돌아오지|돌아오진|반환|환불|안 돌아|돌려주지|돌려주진',b):return False
    m=re.fullmatch(r'(…?)返ってこない(んだよ|んだよね|んですよ|んです|のよ|よ|よね|んだ)?[。!.！]?',r)
    if not m or bool(m[1])!=('[일부 청취 불명]' in b):return False
    ending={'んだよ':'거야.','んだよね':'거지.','んですよ':'거예요.','んです':'거예요.','のよ':'거야.','よね':'거지.','んだ':'거야.'}.get(m[2])
    ko=('그 돈은 못 돌려받는 '+ending) if ending else '그 돈은 못 돌려받아.'
    if m[1]:ko='[일부 청취 불명] …'+ko
    if b==ko:return False
    right[-1]=ko
    return True

def years(line,sense,timed,prob,turn,extra=''):
    """The response after a trailing adverb may include a year number.
    A missing clause in the optional reader cannot change units. Require
    an exact ending in CTC, the transducer and the word-timed pass.
    The fourth, when available, must repeat that ending too."""
    from ja_attest import reduce_spelling
    crop=getattr(line,'year_cut','')
    trusted=bool(timed and .836<=prob<=1)
    if not (turn and (trusted or crop) and 0<=prob<=1 and -.113<=turn.score<=0 and
            -.276<=line.score<=0 and 3.2<=line.end-line.start<=10.5 and
            line.end-line.start-2.2<=turn.stop<=line.end-line.start+.18):return
    k,s,d,h,r=map(reduce_spelling,(line.text,sense,turn.text,timed,extra))
    core=re.fullmatch(r'((?:ってことは|ということは)?同じ(?:タイミング|時期|頃|年|日にち)(?:に|で)?(?:つけ|買っ|入れ|設置し)た(?:やつ|の|もの)が)(立て続けに|続けて|次々に|相次いで)',k)
    if not core or not d.startswith(k):return
    if not trusted and prob<.74:h=''
    if h and not h.startswith(k):return
    term=d[len(k):]
    if crop and crop!=term:return
    if not re.fullmatch(r'[1-9]\d?年目(?:ね|だね|ですね|か|だよ|です)?',term):return
    if h and h[len(k):] not in (term,'そう'+term,'うん'+term,'はい'+term):return
    if not h and not crop:return
    clean_s=s
    if crop:
        clean_s=re.sub('^(ああ|ええ|うん|はい)(?=ってことは|ということは|同じ)','',s)
    if not clean_s.endswith(core[2]+term) or not clean_s.startswith(k[:7]):return
    if extra and (not r.endswith(term) or not core[1] in r):return
    for z in (s,d,h,r):
        if not z:continue
        if (z.count(term)!=1 or counts(z)!=counts(term) or amounts(z.removesuffix(term)) or
            re.search(r'[〇零一二三四五六七八九十百千0-9](?:年|週|日|か月|ヶ月|回|台|個|期|冊|代|番|歳|才)',z.removesuffix(term)) or
            _CORRECT.search(z) or re.search(r'ない|なく|せん|なかっ|まだ|以上|前後|未満|過ぎて|まで|より|半分|たぶん|何年|かもしれ|[0-9]年(?!目)|一緒じゃ',z)):return
    return line.text+' ／ '+term,''
