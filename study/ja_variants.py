"""Resolve only corroborated speech fragments around a disputed claim.
Punctuation, titles and claims from a supplied subtitle are never rewritten
here. Each argument is an independent decode of the very same PCM window."""
import re
from ja_alignment import compact,valid,grammatical
from ja_dialog import counts

def norm(t):
    z=compact(t)
    z=re.sub(r'ほんと(?:う)?(?=[はに])','本当',z)
    z=re.sub(r'(?<=させて)頂(?=[きいけく])','いただ',z)
    return z.replace('嘘','うそ').replace('ウソ','うそ').replace('何か','なんか')

_CLAIM=re.compile(r'(本当|実際|通常|本来|原則|実際のところ)(?:は)(.{1,10}?)(?:なんですけど|なんだけど|ですけど|なのですが|なんですが|だけど|ですが|だが|けれども)(.{8,58})$')
_REPORTED=re.compile(r'(?:って|と)(?:言って|いって|答えて|伝えて|教えて|話して|連絡して)(?:くれた|くれました|もらいました|もらった)(?:んです|んだ|のが|よ|の|ね)?$')
_VETO=re.compile(r'無料|無償|有料|有償|不可|不可能|ダメ|駄目|違う|やめ|ない|なく|なかっ|ずに|できず|禁止|ません|無理|以上|以内|以外|未満|以前|以後|以降|しか|だけ|できる|しちゃ|てもいい|必要|いらな|要らな|断っ|拒否|拒ん|キャンセル')
_BAD=re.compile(r'[<>\\\r\n{}\[\]／【】]|[가-힣]|[A-Za-z]|先生|様|ちゃん|さん|くん|電話番号|住所|番地|暗証')
_TEMPERATURE=re.compile(r'(?:えっ|え|あれ|あれっ)(?:ちょっと)?(?:なんか)?(暑|熱|厚|あつ)くない(?:みたいな|って)(?:こと)?(?:を)?(?:思っ|もあっ|言っ|いっ|なっ)')

def limits(t):
    # いただけます is the potential form of いただく. The adjacent
    # morae だけ do not carry a second "only" restriction there.
    t=re.sub(r'(?<=[てで])いただけ(?=ま[すせし]|ない|なかっ|る|れば|そう)','頂け',t)
    return _VETO.findall(t)

def conflict(text,sense):
    if not text or not sense or '…' in text or ' ／ ' in text:return ''
    k,s=map(norm,(text,sense))
    a=_CLAIM.search(k)
    if a and _REPORTED.search(k):
        b=_CLAIM.search(s)
        if (b and a[1]==b[1] and a[2]!=b[2]) or a[2]=='うそ' and 'うそ' not in s:
            return 'reported_claim'
    a=_TEMPERATURE.search(k)
    if a and a[1]!='暑' and '暑くない' in s:return 'temperature_quote'
    return ''

def aligned_service(term,tail,origin,region,ctc,core,q,score,acoustic):
    """A single disagreement on the service noun can be outvoted only
    by all four other readers. A disagreement on cost or whether the task
    happened must survive. No names, pronouns or counts are substituted."""
    terms=('修理','交換','返金','配達','対応','再送','返品','予約','中止','登録','再発行')
    key=[v for v in terms if v in tail]
    if len(key)!=1 or key[0]!=term or term in region:return False
    if score<-.22 or acoustic<-.075 or not q or core not in q:return False
    if not all(s.count(term)==1 for s in (tail,ctc,q)):return False
    if any(t in region for t in terms):return False
    # Only a close sound-alike in the independent word alignment can
    # lose this vote. Other lexical, voice or role changes still veto.
    m=re.search(r'(?:(?:無償|有償|無料|有料)で(?:も)?)(保管|交感|高官)(?=させていただきます)',region)
    if not m or term!='交換' or m[1] not in ('保管','交感','高官'):return False
    fixed=region[:m.start(1)]+term+region[m.end(1):]
    return fixed.replace('でも交換','で交換')==tail.replace('でも交換','で交換') and term in origin

def heard(case,line,sense,wh,prob,turn,extra=''):
    if not (case in ('reported_claim','temperature_quote') and turn and sense and line.text
        and -.33<=line.score<=0 and -.16<=turn.score<=0
        and 1.5<=line.end-line.start<=11.5 and line.reason=='청취 불명'):return
    texts=(line.text,sense,turn.text,wh if prob>=.79 else '',extra)
    if any(_BAD.search(z) or len(z)>144 for z in texts):return
    if not valid(turn.text,line.end-line.start) or not grammatical(turn.text):return
    k,s,d,w,r=map(norm,texts)
    if conflict(line.text,sense)!=case:return
    if not d or not s or any(counts(z) for z in (k,s,d,w,r)):return
    if case=='temperature_quote':
        # A written question and two independent readings describing the
        # weather, not a guess about the heat of an object or its thickness.
        if (not re.search(r'暑くない[?？]',turn.text) or not all('暑くない' in z for z in (s,d))
            or any(re.search(r'厚く|冷た|寒く|高く|あつくは|暑くな[かく]|暑すぎ|火傷|やけど',z) for z in (s,d,r,w))
            or any(z and re.search(r'(?:熱|厚)くない',z) for z in (w,r))):return
        m=re.search(r'((?:えっ|え|あれ|あれっ)(?:ちょっと)?(?:なんか)?暑くない)[?？](?:みたいな|って)',re.sub(r'[、, ]','',turn.text))
        if not m or not _TEMPERATURE.search(k) or not _TEMPERATURE.search(d):return
        if not all('暑くないみたいな' in z or '暑くないって' in z for z in (s,d)):return
        if not (r and '暑くない' in r or w and '暑くない' in w or turn.score>=-.12 and 'なんか暑くない' in s):return
        from ja_ahead import quote_prefix
        head=quote_prefix(k,s,d,w,r)
        return head+'…'+m[1]+'？…','일부 청취 불명'
    a,b=_CLAIM.search(k),_CLAIM.search(d)
    if not a or not b or a[1]!=b[1] or not _REPORTED.search(a[3]) or not _REPORTED.search(b[3]):return
    tail=a[3]
    if not 14<=len(tail)<=52 or turn.score<-.12 or tail!=b[3]:return
    target=_REPORTED.search(tail)
    trunk=tail[:target.start()]
    if len(trunk)<8 or len(trunk)>38 or not grammatical(tail):return
    # The subject, price, modality and service are carried inside this
    # span. No other reader may disagree on negation or an exclusion.
    for source in (s,w,r):
        if not source:continue
        p=source.find(tail[:4])
        if p<0:
            if source==s or _VETO.search(source):return
            continue
        region=source[p:]
        if limits(region)!=limits(tail):return
        for term in ('修理','交換','返金','配達','対応','再送','返品','予約','中止','登録','再発行'):
            if term in tail and term not in region:
                if source!=w or not aligned_service(term,tail,k,region,s,trunk,r,line.score,turn.score):return
    if not (trunk in s or (trunk in r or trunk in w) and tail[:9] in s and '言ってくれ' in s):
        # A smaller crop may preserve the service supplied, but cannot
        # establish a date or reason for that exception.
        from ja_attest import parts
        saved=parts(line,sense,wh,prob,turn)
        if saved and saved[1] and saved[0].startswith('…') and saved[0][1:]==tail:return saved
        return
    # A preceding cause can be used only if explicitly present in three
    # readings. Never supply a missing subject or a missing quantity.
    prefix=d[:b.start()]
    if (not re.fullmatch(r'(?:過ぎて|超えて|切れて|終わって|遅れて|済んで|変わって|間に合って)(?:い)?る(?:から|ので)',prefix)
            or not s.startswith(prefix) or not any(z.startswith(prefix) for z in (w,r))):
        prefix=''
    return prefix+'…'+tail,'일부 청취 불명'

def unresolved(t):
    """Speech-only guard when the other recognizers were unavailable."""
    k=norm(t)
    a=_CLAIM.search(k)
    if a and a[2]=='うそ' and _REPORTED.search(k) and re.search('特別|例外|無料|無償|有償|有料',k):return True
    m=_TEMPERATURE.search(k)
    return bool(m and not re.search(r'(?:暑|熱|厚)くない[？?]',t))

# A long VAD interval may also contain the beginning of a new reply.
# Require the entire first utterance in the same order, including role,
# polarity, ordinal and ending. Do not treat a denial as just a filler.
_CLOSED=re.compile(r'(?:なきゃいけない|なくちゃいけない|なければいけない|なければならない|ないといけない|してくれた|してもらった|ということだ|ってことだ|って言った|っていった|だった|思った|思ってた|思っていた|そうなんだ|言いました|言ってました)(?:でしょ|でしょう|よね|だよね|よな|ですよね|ね)$')
_RETRACT=re.compile('訂正|違う|ちがう|いや|違った|じゃなくて|じゃないんだ|意味|言ってない|というわけ|てわけ|はず|わけ|意味|んじゃない|ことじゃない|のでは|勘違い|ということ|じゃなく|っていうか|とは言|嘘|ウソ|うそ|たぶん|ほんと')
def edge_form(t):
    from ja_attest import plain
    z=plain(t)
    z=re.sub(r'(?<=それも)でも(?=保険|念のため|一応)','',z)
    z=re.sub(r'(?<=として)さ(?=[一-龥])','',z)
    z=re.sub(r'(?<=で)ょ(?=([一-龥]{1,5}じゃない|そう|うん|はい)|$)','しょ',z)
    z=re.sub(r'^あの(?=第[一二三四五六七八九1-9])','',z)
    return z

def second_reply(a,b):
    if not a and not b:return False
    # Remove complete backchannels only for the veto scan. Both the
    # original strings still have to match the response grammar below.
    # そうそう contains うそ across the two repetitions.
    if any(_RETRACT.search(t.replace('そうそう','')) or counts(t) for t in (a,b)):return False
    answer=r'(?:(?:そうそう|確かに|そうだね|そうですね|その通り|うん|はい|なるほど|ええ|ああ){1,5})?'
    if all(re.fullmatch(answer,v) for v in (a,b)):
        return not any(re.search('ううん|そうじゃ',z) for z in (a,b))
    # A separate noun phrase at the right boundary. Require a common
    # head noun; never excise any material inside the predicate above.
    noun=r'(?:お)?([一-龥ぁ-ん]{0,5}(?:金|代|料金|費用|手数料|費|切符|書類|手紙|電話|仕事|学校|会社|時間|話|予定|約束))じゃない(?:けど|けれど|んですけど)?'+answer
    x,y=[re.fullmatch(noun,z) for z in (a,b)]
    return bool(x and y and (x[1].endswith(y[1]) or y[1].endswith(x[1])))

def timed_edge(line,sense,wh,prob):
    if (not line or line.reason!='청취 불명' or not sense or not wh or
        not .84<=prob<=1. or not -.27<=line.score<=0 or not 2.2<=line.end-line.start<11.6):return
    if any(not z or _BAD.search(z) or '…' in z or len(z)>134 for z in (line.text,sense,wh)):return
    k,s,h=map(edge_form,(line.text,sense,wh))
    if not 16<=len(k)<=68 or not _CLOSED.search(k) or not grammatical(k) or not valid(k,line.end-line.start):return
    if not h.startswith(k) or not s or not second_reply(s[len(k):],h[len(k):]):return
    # A CTC homophone must have the same rank in an attested choice
    # construction. Both better-spelled readings must already contain
    # the exact original surface term. Do not change an input spelling.
    if not s.startswith(k):
        m=re.match(r'第([一二三四五六七八九1-9])志望(?=校|の|とか|に|は|を|が)',k)
        if not m:return
        old=re.match(r'第([一二三四五六七八九1-9])(?:脂亡|死亡|志亡|志望|脂肪)(?=校|の|とか|に|は|を|が)',s)
        if not old or old[1]!=m[1] or m[0]+s[old.end():len(k)]!=k:return
    if not k or k.count('第')>1 or re.search('億|万|[0-9]{3,}|(?:申込|電話|受付|部屋|社員|診察)番号',k):return
    return line.text+'…','일부 청취 불명'
