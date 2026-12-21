"""Punctual, reversible publication of attested clauses.
Never show a contested value, attributive noun or denied assertion.
Called on the publishing thread only, without starting another model."""
import re
from ja_alignment import compact,valid,grammatical
_BAD=re.compile(r'[\x00-\x1f<>{}\[\]／「」『』\\]|[가-힣A-Za-z]|違う|間違|かもしれ|わけじゃ|わけでは|はずじゃ|じゃなく|逆に|かもね|言ってない|撤回|訂正|冗談|と思ってない|本当は違|とは限|あくまで|本当にそう|絶対に|うそ|嘘|つもり')
_FEEL=re.compile(r'^((?:暑|寒|熱|冷た)すぎる(?:ような)?気がする(?:から|ので))((?:冷たい|温かい|暖かい|熱い|涼しい)風(?:が|は)出て(?:る|いる)気がするけど)$')
_CERT=re.compile(r'((?:そういう|そんな|こんな|こういう)(?:こと|事)(?:も|が)?ある(?:んか|のか|かな|のかな)(?:って|と)思ってたけど)')
_PARTIAL='[일부 청취 불명] '
def temperature(k,s,others):
    m=_FEEL.fullmatch(k)
    if not m or len(s)-len(k)<4 or len(s)-len(k)>38:return
    for v in (s,*others):
        if not v or not v.startswith(m[1]) or not v.endswith(m[2]):return
        body=v[len(m[1]):-len(m[2])]
        if (re.search('ない|なかっ|無理|ずに|しか|多分|ぬ|以[上下外内]|ません|熱[害傷]|火傷|出てな|みたいだ',body)
                or v.count(m[1])!=1 or v.count(m[2])!=1):return
    feel={'暑':'더운','寒':'추운','熱':'뜨거운','冷':'차가운'}[k[0]]
    word=next((b for a,b in [('冷たい','찬'),('暖かい','따뜻한'),('温かい','따뜻한'),('熱い','뜨거운'),('涼しい','시원한')] if m[2].startswith(a)),None)
    if not word:return
    noun=word+' 바람'+('은' if '風は' in m[2] else '이')
    return m[1]+'…'+m[2],_PARTIAL+'너무 '+feel+' 것 같아서… '+noun+' 나오는 것 같은데…'

def call_service(k,s,others):
    def spell(z):
        z=z.replace('埒が明か','らち明か').replace('埒明か','らち明か').replace('らちが明か','らち明か')
        z=re.sub(r'(?:ラチアか|ラチアカ|らちあか|らち開か|ラチあか)(?=へんから|ないから|んから)','らち明か',z)
        return re.sub('から(?:う)?(?:まあ|あの|その|えっと)?(?=メーカー|修理|業者|店員|担当|管理|会社)','から',z)
    t=spell(k)
    m=re.fullmatch(r'らち明か(?:へん|ない|ん)(?:から|ので)(メーカー|修理屋|業者|店員|担当者|管理人)(さん)?(?:を)?(呼んだら|呼んでもらったら|呼んでみたら)',t)
    if not m:return
    for a in (s,*others):
        if not a:return
        z=spell(a)
        if z.count(t)!=1:return
        left,right=z.split(t)
        if len(left)>30 or len(right)>20 or re.search('もしか|たぶん|仮に|たとえば|なかった|しない|しなく|断っ|禁止|無理|もんか|のに|せず|よかった|やめた|一度も|断られ|だめ|ダメ|じゃな|だろ',left+right):return
    noun={'メーカー':'제조사 직원','修理屋':'수리 기사','業者':'업체 직원','店員':'점원','担当者':'담당자','管理人':'관리인'}[m[1]]
    obj='을' if (ord(noun[-1])-44032)%28 else '를'
    ending=' 불러 달라고 했더니…' if m[3]=='呼んでもらったら' else ' 불러 봤더니…' if m[3]=='呼んでみたら' else ' 불렀더니…'
    return '…'+k+'…',_PARTIAL+'…도무지 해결이 안 돼서 '+noun+obj+ending

def preface(k,s,others):
    from ja_comments import resolve
    m=_CERT.match(k)
    if not m:return
    head=m[1]
    if not 7<=len(k)-len(head)<=32:return
    if not all(z.startswith(head) and z.count(head)==1 for z in (s,*others)):return
    ko=resolve(head)
    if ko:return head+'…',ko.rstrip('. …')+'… [일부 청취 불명]'

def extract(line,sense,timed,turn,extra,terms,case):
    if line.reason!='청취 불명' or not 1.6<=line.end-line.start<=11 or not -.31<=line.score<=0:return
    if case and case!='temperature_quote':return
    raw=[line.text,sense]+[t for t in (timed,getattr(turn,'text',''),extra) if t]
    if (not sense or not line.text or any(_BAD.search(t) or len(t)>132 or not grammatical(t) for t in raw)
         or any(key in text for key,_ in terms for text in raw)):return
    k,s,*other=map(compact,raw)
    if case=='temperature_quote':return preface(k,s,other)
    if turn and getattr(turn,'score',-1)<-.18:return
    if (not valid(k,line.end-line.start) or not valid(s,line.end-line.start)):return
    pair=temperature(k,s,other) or call_service(k,s,other)
    if pair:return pair
    if turn:
        from ja_repairs import support,render
        answer=support(line,sense,timed,1. if timed else 0.,turn)
        if answer and answer[1] and answer[0].startswith('…') and not extra:
            ko=render(answer[0])
            if ko:return answer[0],_PARTIAL+'…'+ko

def quote_prefix(k,s,d,w,r):
    """The head is an actual observation, even if a following clause
    has to be marked unclear. A tense change in any witness vetoes it."""
    if not k or not s or not d or not (match:=_CERT.match(k)):return ''
    head=match[0]
    values=[z for z in (k,s,d,w,r) if z]
    if any(_BAD.search(z) or not z.startswith(head) or z.count(head)!=1
           or re.search('やっぱり違|勘違|記憶違い|聞き間違|思ってない|しなかった|言わな|ないわけ|ないんじゃ|ってわけ|そんなことない|ことはない|なんて思|取り消',z)
           for z in values):return ''
    from ja_comments import resolve
    return head if resolve(head) else ''

def paired_quote(src):
    if '…' not in src or not src.endswith('…'):return ''
    m=_CERT.match(src)
    if not m:return ''
    left=m[0]
    if not src.startswith(left+'…'):return ''
    tail=src[len(left)+1:-1]
    parts=re.fullmatch(r'(?:えっ|え|あれ|あれっ)(ちょっと)?(なんか|何か)?(暑|寒|熱|厚|重|軽|遠)くない[?？]',tail)
    if not parts:return ''
    from ja_comments import resolve
    ko=resolve(left)
    if not ko:return ''
    what={'暑':'덥지','寒':'춥지','熱':'뜨겁지','厚':'두껍지','重':'무겁지','軽':'가볍지','遠':'멀지'}[parts[3]]
    return ko.rstrip(' .…')+'… 어, '+('좀 ' if parts[1] else '왠지 ' if parts[2] else '')+what+' 않아?…'
