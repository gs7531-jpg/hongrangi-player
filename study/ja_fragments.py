"""Find a complete, directly attested clause inside a mixed speech window.
The output is never a vote on individual characters: the chosen clause must
already have been spoken in order according to one of the recognizers.
Surrounding material is marked as unresolved, not silently corrected."""
import re
from difflib import SequenceMatcher
from ja_alignment import valid,grammatical,compact
from ja_dialog import counts
from ja_attest import plain,signatures,amounts

_PRIVATE=re.compile(r'[<>{}\[\]／【】\r\n\\]|[가-힣A-Za-z]|[ァ-ヶー]{3,}|先生|さん|氏名|ちゃん|様|くん|先輩|住所|番号|電話|薬品|医師|命令|約束|暗証|口座|診断|パスワード')
_FIXED=re.compile(r'ない|なく|なかっ|なきゃ|なければ|ずに|せん|じゃない|不明|不可|可能|禁止|無理|必要|断っ|やめ|ダメ|駄目|反対|違う|以外|以前|以上|以内|辺り|ほど|以下|まで|以降|すぐ|いつか|だけ(?!ど)|しか|以後|全部|誰|何人|私|僕|俺|彼|彼女|あなた|君|子供|主人|親|兄|弟|姉|妹|母|父|友達|貸|借|払|もら|てくれ|させ|てあげ|ほしい|欲し|たら|なら|れば|くても|ければ')
_END=re.compile(r'なんだけど|なんですけど|だからね|からね|だったのよ|だったんです|たんだよね|だったんだよね|ですよね|ですから|たと思う|ことがあって|だったよね|てくれて|てたんだけど|ないよね|んだよね|だったんだけど|したんですけど|たんですけど|てたんだよね|っていうこと|じゃないですか|ことなんです|と思ってた|と思った|んだろうね')
_TOPIC=re.compile(r'(?:で|でも|それで|だから|けど|あの|もう|ところが|あと|しかも)?(?:その時|そこ|ここ|あれ|これ|それ|あそこ|あの時|この時|そういう|こういう|そうすると|そうしたら|そしたら|つまり|実は|今度|結局|次は|今回|最近|今は|今日は|昨日は|今年|今日の|この間|前は|元々|もともと|要するに)')
_TAIL=r'(?:(?:うん|はい|ええ|あの|そうそう|なんか|でね|そうですね|なるほど|そうなの){1,4})?'

def clean(t):
    return plain(t).replace('色々','いろいろ').replace('元々','もともと')

def aligned(x,y):
    """Only tiny local divergences; no missing names, digits, polarity
    or quantity limits. Require strong continuous support on each end."""
    if len(x)<13 or len(y)<len(x)-2 or len(y)>len(x)+10:return
    if _FIXED.findall(x)!=_FIXED.findall(y) or signatures(x)!=signatures(y):return
    if x[-5:]!=y[-5:]:return
    if x[:4]!=y[:4]:
        if x[0]!=y[0] or sum(a!=b for a,b in zip(x[:5],y[:5]))!=1:return
    mask=[False]*len(x)
    edits=0
    for op,a,b,c,d in SequenceMatcher(None,x,y,autojunk=False).get_opcodes():
        if op=='equal':
            mask[a:b]=[True]*(b-a)
            continue
        if max(b-a,d-c)>2 or _FIXED.search(x[a:b]+y[c:d]):return
        # A transposition or an inserted verb can change what happened.
        if op!='replace' and not re.fullmatch(r'ま|まあ|あの|ね|さ|うん|そう|なん|で|も|思い|えっ|あっ|やっ',x[a:b]+y[c:d]):return
        edits+=max(b-a,d-c)
    if edits>min(3,.15*len(x)):return
    return mask

def lead_and_tail(line,sense,w,prob,turn):
    """A subject can be missing from one reading. Keep the exact order
    and mark a clip at the start only if three others contain that subject."""
    if not turn or not w or not sense or not .80<=prob<=1. or not -.09<=turn.score<=0:return
    if not -.26<=line.score<=0 or not 2.9<=line.end-line.start<11.2:return
    if any(_PRIVATE.search(t) or '…' in t for t in (line.text,sense,w,turn.text)):return
    k,s,h,d=map(clean,(line.text,sense,w,turn.text))
    if (not 14<=len(k)<=56 or len(d)<len(k)+3 or not _END.search(k) or not _END.search(d)
        or not valid(d,line.end-line.start) or not grammatical(d) or any(amounts(z) or counts(z) for z in (k,s,h,d))):return
    if not re.search(r'(?:'+_END.pattern+r')$',k):return
    k=re.sub(r'^(?:それで|で|そして)(?=[一-龥ぁ-ん]{2,})','',k)
    if not d.endswith(k):return
    lead=d[:-len(k)]
    if not (5<=len(lead)<=17 and lead.endswith(('から','ので','だけど','ですが','にいて','がいて','があって','時に','時は','だから','なんで'))):return
    if re.search('先生|そうじゃ|でも|違う|逆に|嘘|うそ|いや|じゃなく|しかも|だけども|なら|もしか|だろう|たぶん',lead):return
    masks=[];missing=False
    for z in (s,h):
        if z.count(lead)!=1:return
        prefix,y=z.split(lead)
        if len(prefix)>8 or _FIXED.search(prefix) or _PRIVATE.search(prefix) or re.search('逆|けど|本当|から|なら|言っ|うそ|違|まだ|ずっと',prefix):return
        if prefix:missing=True
        mask=aligned(k,y)
        if not mask:return
        masks.append(mask)
    if any(not p and not q for p,q in zip(*masks)):return
    if not any(all(mask[:5]) for mask in masks):return
    # The original string, not the comparison spelling, goes on screen.
    t=turn.text.strip(' 、。')
    if not t or re.search(r'[?!？！「」]',t):return
    return ('…' if missing else '')+t,('일부 청취 불명' if missing else '')

def terminal(line,sense,w,prob,turn):
    if not turn or not sense or not -.14<=turn.score<=0 or not -.31<=line.score<=0:return
    if not 2.4<=line.end-line.start<11.6 or not line.text or '…' in line.text:return
    k,s,h,d=map(clean,(line.text,sense,w if prob>=.75 else '',turn.text))
    if not d or not s or not h or len(k)<13 or not re.search(r'(?:'+_END.pattern+r')$',k):return
    if not grammatical(k) or not grammatical(d):return
    for start in _TOPIC.finditer(k):
        i=start.start()
        if i<5:continue
        core=k[i:]
        if not 8<=len(core)<=37 or not valid(core,line.end-line.start) or _PRIVATE.search(core) or amounts(core):continue
        if not d.endswith(core) or d.count(core)!=1:continue
        before=k[:i]
        if before.endswith(('という','っていう','ない','まさか','もし','例えば','たぶん','思う','あまり','いう','って','なら','聞いた','だからじゃ')):continue
        # A clipped leading connector can be removed, never added.
        val=core[1:] if core.startswith('で') and not core.startswith('でも') else core
        if len(val)<8 or not re.search(r'[一-龥]',val) or not grammatical(val):continue
        if any(z.count(val)!=1 or not re.fullmatch(_TAIL,z.split(val)[-1]) for z in (s,h)):continue
        if _FIXED.search(val) or re.search('らしい|かも|だろう|はず|みたい|っていう|なのか|って言',val):continue
        if any(z in line.text for z in ('「','」','?','？','！','!')):continue
        return '…'+val,'일부 청취 불명'

def quick_reply(line,sense,w,prob):
    """The last response in a mixed span. Keep the leading gap even
    when the words after the gap are independently recognizable."""
    if not w or not sense or not -.58<=line.score<=0 or not .75<=prob<=1.:return
    if not .56<=line.end-line.start<=6 or '…' in line.text or _PRIVATE.search(line.text):return
    if re.search('[?？「」『』]',line.text+sense+w):return
    k,s,h=map(clean,(line.text,sense,w))
    if (re.fullmatch('(?:分かる|分かった|分かりました|そうだね|そうですよね|そうなの|そうなんだ|確かに|なるほど|本当だ|なるほどね|分かります|本当ですね)',k)
        and all(z.count(k)==1 for z in (s,h))):
        pre=r'(?:(?:なんか|そう|それ|でも|うん|ああ|ええ|あの|まあ|えっと|いや|ちょっと|あっ|すごく){1,4})?'
        post=r'(?:(?:なんか|その|あの|うん|そうそう|ああ|えっと|ええ|まあ){1,4})?'
        if any(not re.fullmatch(pre+re.escape(k)+post,z) or 'いや' in z or 'ううん' in z for z in (s,h)):return
        if (s,h)==(k,k) and line.score>=-.35 and prob>=.88:return line.text,''
        if min(len(s)-len(k),len(h)-len(k))<1 or not all(z.endswith(k) or z.endswith(('その','あの','うん','ええ','まあ','なんか')) for z in (s,h)):return
        return '…'+line.text+'…','일부 청취 불명'
    match=re.fullmatch(r'(そうなの|そうだね|そうよね|そうですよね|そうなんだ|なるほど|分かる|確かに)\1',k)
    if (match and line.score>=-.38 and prob>=.88 and s.endswith(k) and h.endswith(k)
        and min(len(s),len(h))>len(k)+6 and all(z.count(k)==1 for z in (s,h))
        and not any(re.search('じゃない|じゃなくて|違う|そうじゃ|ううん|逆に',z[-len(k)-8:]) for z in (s,h))):
        return '…'+line.text,'일부 청취 불명'


# A relative clause may cross a VAD boundary. Never infer its noun from a
# neighbouring utterance. It has to occur again, with its own verb and
# evidential ending, in three independent readings of the *next* window.
_REPORTED=re.compile(r'(?:みたいなんで|みたいなので|みたいなんです|らしいので|らしいんです|みたいでした|らしいです|とのことです|って言われて|って言ってて|と言われました|そうなんです|そうなので|ということです)$')
_HEAD=re.compile(r'(?:部分|箇所|ところ|場所|もの|部品|装置|機械|仕組み|予定|時間|曜日|計画|内容|荷物|商品|予定表|部屋|窓|机|箱|道|店|席|扉|鞄|鍵|部屋の中|建物|資料|本|空気|水)(?:は|の|で|が|に|を)')

def dependent(line,sense,w,prob,turn):
    """Keep a quoted clause when the main reading captured only its end.
    A leading cut may contain one or two kana from a previous verb.
    Restrict the incomplete edge to a positive verb ending, never a name,
    a unit, a negation or a question."""
    if not turn or not w or not sense or not .90<=prob<=1 or not -.076<=turn.score<=0:return
    if not -.34<=line.score<=0 or not 2.0<=line.end-line.start<9.8:return
    if any(re.search(r'[?!？！「」『』…<>{}\[\]／\n\\]',z) for z in (line.text,w,sense,turn.text)):return
    k,s,h,d=map(clean,(line.text,sense,w,turn.text))
    if not _REPORTED.fullmatch(k) or not 11<=len(h)<=37 or not h.endswith(k):return
    if not _HEAD.match(h) or not valid(h,line.end-line.start) or not grammatical(h):return
    if (not all(z.endswith(h) and z.count(h)==1 for z in (s,d)) or
        any(_FIXED.search(z) or _PRIVATE.search(z) or counts(z) or amounts(z)
            or re.search('別|使わ|たぶん|はず|違っ|間違|なさ|駄目|じゃな|なく|取り消|もう少し|たら|かも|いいえ|あまり|まさか',z)
            for z in (s,h,d))):return
    if not re.search(r'(?:[一-龥][ぁ-ん]{1,5}|しています|してます|でした|です|ました|てます|すぎる|ている|てる|かった)$',h[:-len(k)]):return
    if any(pref not in ('','する','つる','した','った','てる','いる','れる','くる','る','でる') for pref in (s[:-len(h)],d[:-len(h)])):return
    if any('\n' in z for z in (w,sense,turn.text)):return
    return '…'+w.strip(' 、。'),'일부 청취 불명'

# An object followed by a verbal noun. The final する may be at the
# beginning of the next window. Do not rebuild an unattested completion.
_ACTIVITY=re.compile(r'([一-龥]{1,5})を(交換|調整|修理|点検|管理|確認|変更|移動|保存|選択|設定|開閉|運転|回収|整理|記録|配送|印刷|送信|冷却|加熱|掃除|循環|排出|補充|注文|予約|保管|調節)する')

def outgoing(anchor,s,d,h,prob,turn):
    if not h or not .89<=prob<=1 or not -.105<=turn.score<=0:return ''
    if not anchor.endswith(('呼んだら','聞いたら','確認したら','見たら','言ったら','調べたら')):return ''
    pivot=anchor[-4:]
    values=[]
    for z in (s,d,h):
        if z.count(pivot)!=1 or re.search(r'[「」【】／…!?？！]',z):return ''
        values.append(re.sub('^(あの|えっと|まあ|そのう)','',z.split(pivot)[-1]))
    t,u,v=values
    if u!=v or t not in (u,u[:-2]) or not _ACTIVITY.fullmatch(u):return ''
    if _FIXED.search(u) or _PRIVATE.search(u) or amounts(u) or counts(u):return ''
    from ja_links import phrase
    if not phrase(u):return ''
    return u
