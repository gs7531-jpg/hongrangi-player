"""Recover a *continuous* part of an unresolved turn on the absolute audio clock.
Use timestamps for all lexical material. A verifier with no timestamps may veto
or corroborate an already grounded excerpt but must not supply any wording.
"""
import math,re,statistics
from dataclasses import dataclass,replace
from difflib import SequenceMatcher
from ja_stitch import (Relief,_UNSAFE,_ALERT,_UNCLEAR,_FOLLOW,_NO_HEAD,_NO_TAIL,
    terminal,safe_end,word_risk,near)
from ja_alignment import grammatical,valid
from ja_tape import key,aligned
from ja_rescore import clean_risk,digits

_NUMBER='一二三四五六七八九'
_EN=re.compile(r'(?<![〇零一二三四五六七八九十百千万億兆0-9第])([1-9一二三四五六七八九])(?=つ|個|回(?!り|転|線|戦))')
_RISK=re.compile(r'(?:(?:て|で)?(?:ないわけ|なかった|いなかった|いたわけ)|のではな|もらえな|くれな|といっても|実は違|違うんだ|と違い|けど違|けどだめ|ないことも|ないものの|断定|でき(?:ず|な)|誤解|怪我|契約|確率|返済|要注意|年齢|相談|儲|死亡|亡く|命令|といっても|なけれ|ずには|べきでは|とはいえ|はずがな|だなんて|というのは嘘)')
_SWITCH=re.compile(r'^(?:ない|なく|なかった|んじゃ|わけ|というか|って|と(?:思|は|言|聞|いう)|かも|ですか|んですか|はず|られ|なら|けど違|じゃな|ではな|としたら|なんて|かどうか|ような|ように|つもり|つまり|なんか違|なんだけど違|とも思|とはいえ|ってわけ|ものの|だなんて|ようだ|でも違|どころ|どっち|ことは|なきゃ|らしい|たくな|かと|ことに|ために|をやめ|いや違|それは違|なんちゃって|じゃん|てない|てなかっ|ないし|ずに|んだけど本当)')
_PRE=re.compile(r'(?:ないと|ない限り|がなければ|だったら|じゃなきゃ|じゃなければ|なけりゃ|にしろ|としても|たら|なら|た場合|ならば|てないと|なきゃ|でないと|なくて|しないと|ちゃだめ|って|なんて|べき|ければ|だけが|としか|まさか|たく|なんじゃ|てほしく|ではなく|出来な|できな|もし|だと|特に|まさに|言い直すと)$')
_EDGES=re.compile(r'(?:よね|だね|んだけど|んですけど|だから|ていうか|っていうか|けれども|と言って|と思って|ですね|あとさ|ましたよ|だったよ|ですよね|なんだよ|したよ|でしたね|たよね|になって|からね|そうそう|うんうん|あのね|だよ|もんね|よな|ですよ|ですか|だっけ|だけど|でしょ|それで|かもね)')
_START=re.compile(r'(?:私(?:は|なんか|が)|うち(?:は|の|が)|今年の|その[一二三四五六七八九1-9]つの|でも|いやそれ|結局|確かに|(?:この|あの)(?:会社|部屋|番組|お店|映画|学校|子)|それにしても|だから|それでね|あとは|これは|まさかの|そうなの|あれは|なんか|あのね|本当に|一応|多分|[ァ-ヺー]{3,}(?:って|とか|なんか|は))')
_LAST=re.compile(r'(?:意味分からん|信じられん|っぽい|してきた|たはずなんですけど|してない|くない|すぎて|なさすぎる|になった|かもしれません|って感じで|なんですよね|まっしぐら|って感じだよ|ですけど|んですけど|いけるよね|たんやけど|れるよね|になってきた|ものよね|だったかな|ですもんね|ましたよ|られなかった|かったよ|ことでした|そうなんだよね|たことない|ませんでした|になったときに)$')
_IMP=re.compile(r'(?:して|って|てて|でて|ないで|ないと|とく|とき|ちゃ|てよ|たら|だとか|する前|ため|とか|ながら|どうか|だから|でさ|したら|というか|てないと|っていうか|を|に|が|は|も|でし|でしょうかね|したほう|しても|のに|のが|など|てたら)$')
_NEG=re.compile('なかっ|(?:じゃ|では|し|て|で|い|く|き|れ)?ない|なく|なさ|ません|んといて|出来な|できな|違う|難しい|厳しい|しなきゃ|だめ|あかん|なけれ|じゃなく|なかった|なくて|無理|お願い|だろう|思って|言われ|もら|くれ|くる|あげ|貸す|借り|はず|らしい|多分|たぶん')
def norm(t):
    s=key(t or '').replace('まじで','マジで')
    s=re.sub('ぐらい','くらい',s)
    s=re.sub('(?<![ァ-ヶー])(?:ましぐら|マシグラ|マッシグラ)(?![ァ-ヶー])','まっしぐら',s)
    return _EN.sub(lambda m:str(_NUMBER.index(m[1])+1) if m[1] in _NUMBER else m[1],s)
def counts(t):
    return tuple(t[m.start():m.start()+2] for m in _EN.finditer(t))
def enumerate_ok(s):
    return not digits(_EN.sub('',s))
def checkable(t):
    s=norm(t)
    return bool(s and not (_ALERT.search(s) or _UNSAFE.search(t) or _RISK.search(s)) and
       (not word_risk(s) or enumerate_ok(s) and bool(counts(s))))
def blocked(s):
    return _UNSAFE.search(s) or _ALERT.search(s) or _RISK.search(s) or _UNCLEAR.search(s)
def projected(t):
    """Identical indexing into the original tape, including every counter."""
    z=norm(t.flat)
    if len(z)!=len(t.flat):return t
    return replace(t,flat=z)
def limits(t,a,b):
    lo,hi=t.part(a-.33,b+.08)
    if hi-lo<8:return
    first,last=set(),set()
    def split(i):
        if lo<=i<hi:first.add(i)
        if lo<i<=hi:last.add(i)
    if lo==0:first.add(lo)
    if hi==len(t.flat):last.add(hi)
    for i in range(max(lo,1),min(hi+1,len(t.flat))):
        pause=t.pts[i]-t.pts[i-1]
        join=t.text[t.pos[i-1]+1:t.pos[i]]
        if pause>=.54 or re.search('[。！？?!]',join):split(i)
        elif '、' in join and pause>=.24:split(i)
    for m in _EDGES.finditer(t.flat):split(m.end())
    for m in re.finditer(r'(?:すぎて|からね|だったんだけど|なさすぎて|なんですけど)(?=.)',t.flat):
        if '、' in t.text[t.pos[m.end()-1]+1:t.pos[m.end()]]:split(m.end())
    for m in _START.finditer(t.flat):
        if lo<=m.start()<hi:first.add(m.start())
    for i in sorted(first):
        for j in sorted(last,reverse=True):
            if (8<=j-i<=59 and 1.02<=t.pts[j-1]-t.pts[i]<=9.36
                    and not any(t.pts[z]-t.pts[z-1]>1.32 for z in range(i+1,j))):
                yield i,j

def guard(part,other):
    """If the source continues, check the omitted words before the cut.
    A second recording of the same recognizer is not a second opinion."""
    if not other:return True
    if re.search(r'[−±%+\-]\s*\d|マイナス[0-9一二三四五六七八九]',other):return False
    if _ALERT.search(other) or _UNSAFE.search(other) or _RISK.search(other):return False
    y=norm(other)
    if part in y:
        i=y.index(part)
        lead,tail=y[:i],y[i+len(part):]
        if (_PRE.search(lead) or _SWITCH.match(tail) or _FOLLOW.match(tail)):return False
        if part[-1:] in 'いなるたす' and tail.startswith(('かい','でしょ','なの','なんて','ですか','かも','のか','んですか','なのか','のでしょう')):return False
        return True
    m=SequenceMatcher(None,part,y,autojunk=False)
    spans=m.get_matching_blocks()
    length=sum(n for a,b,n in spans if n>1)
    if length<max(4,.52*min(len(part),len(y))):return True
    start,end=spans[0][1],spans[-2][1]+spans[-2][2]
    aligned_text=y[start:end]
    if counts(part) and (counts(aligned_text)!=counts(part) or not enumerate_ok(aligned_text)):return False
    if re.search(r'(?:いけない|いけなかっ|だめ|ならない|ならなかっ|ダメ|あかん|禁止|だめだった)',aligned_text) and not re.search(r'いけない|いけなかっ|だめ|ならない|ならなかっ|ダメ|あかん|禁止',part):return False
    if (clean_risk(aligned_text)-clean_risk(part)) or (clean_risk(part)-clean_risk(aligned_text) and length>=len(part)*.75):return False
    for i,j,n in spans:
        if n<2:continue
        if i+n==len(part) and (_FOLLOW.match(y[j+n:]) or _SWITCH.match(y[j+n:])):return False
        if i==0 and _PRE.search(y[:j]):return False
    for tag,i,j,u,v in m.get_opcodes():
        if tag=='equal':continue
        deleted,added=part[i:j],y[u:v]
        if (i==0 or j==len(part)) and not deleted:continue
        if re.search('ではな|ない|なかっ|なく|ずに|ません|じゃな|違っ|なきゃ|だめ|くれ|もら|貸|借|払|わけ|しな|べき|はずが|出来な|できな|じゃなく|だったら|あかん|思わ|られな|いけな|約束|待て|行く|来る|もういい|まだ|既に|必ず|多分|かもしれ|らしい',added):return False
        if (deleted and added and (re.search(r'[0-9]',deleted) or re.search(r'[0-9]',added))
            and i>0 and j<len(part)):return False
        if (tag=='replace' and 0<i and j<len(part)
                and re.search('私|僕|俺|父|母|彼|上|下|前|後|東|西|君|姉|妹|兄|弟|買|売|女|男|左|右|来|先|昨|高|低|減|増|早|遅|長|短|大|小|不|否|禁|無|入|出|外|内|貸|借|別',deleted+added)
                and (re.search('[一-龥]',deleted) and re.search('[一-龥]',added))):
            return False
    return True
@dataclass(frozen=True)
class Match:
    start:float
    end:float
    raw:str
    pick:Relief
    needs:str
    prompt:str
    def ok(self,q='',wh='',prob=0.,previous='',following='',terms=(),prior=None):
        if any(k in self.raw or k in self.pick.src or k in self.prompt for k,v in terms if k):return False
        s=norm(self.pick.src)
        if not s or any(not guard(s,z) for z in (q,wh if prob>=.74 else '',following[:14])):return False
        if following and self.pick.stop>=self.end-.52 and (_SWITCH.match(norm(following)) or _FOLLOW.match(norm(following))):return False
        if previous and self.pick.start<=self.start+.25 and _PRE.search(norm(previous)):return False
        if prior and (prior[1]!='일부 청취 불명' or not norm(prior[0]) or
                norm(prior[0]) not in s or len(s)<=len(norm(prior[0]))):return False
        need=re.sub('^(?:もう)?なんか(?=.{8})','',self.needs)
        if self.needs and not (need in norm(q) or prob>=.74 and need in norm(wh)):return False
        if counts(s):
            if any(t and near(norm(t),s) and counts(norm(t)) and not ''.join(counts(s)) in ''.join(counts(norm(t))) for t in (q,wh if prob>=.78 else '')):return False
        for z,right in ((previous,False),(following,True)):
            n=norm(z)
            if not n:continue
            if s in n or len(n)>=6 and (s[-6:] in n[:12] if right else s[:6] in n[-12:]):return False
        return True
def acoustic(t,group):
    # One vote per family. All contributors have an absolute audio clock.
    grid=[]
    for u in group:
        if t is u or u.model==t.model:continue
        pairs=dict(aligned(t,u))
        if pairs:grid.append((u,pairs))
    return grid
def supports(t,i,j,grid):
    s=t.flat[i:j]
    numbers=counts(s)
    exact=set()
    available=set()
    hits=[set() for _ in s]
    critical=[(m.start(),m.end()) for m in _NEG.finditer(s)]
    critical.extend((m.start(),m.start()+2) for m in _EN.finditer(s))
    for u,pairs in grid:
        seen=[k for k in range(i,j) if k in pairs]
        if len(seen)<2:continue
        lo,hi=u.part(t.pts[i]-.54,t.pts[j-1]+.58)
        r=u.flat[lo:hi]
        if len(seen)>=max(4,.52*len(s)):
            if not guard(s,r):return
            if numbers and counts(r) and ''.join(numbers) not in ''.join(counts(r)) and len(seen)>=len(s)*.75:return
        if len(seen)<4:continue
        if len(seen)>=.61*len(s):available.add(u.model)
        if (s.endswith('なんだけど') and len(seen)>=len(s)-3 and i in pairs and
              u.flat[pairs[i]:].startswith(s[:-3]+'ですけど') and
              all(pairs.get(h)==pairs[i]+h-i for h in range(i,j-3))):exact.add(u.model)
        for k in seen:hits[k-i].add(u.model)
        if len(seen)<len(s)*.8:continue
        # The first token may inherit the start of the VAD interval.
        # Never borrow its timestamp to change the D timestamp.
        left=max(0,pairs[seen[0]]-(seen[0]-i))
        if u.flat[left:left+len(s)]==s and all(pairs[m]==left+m-i for m in seen):
            if (seen[-1]==j-2 and len(seen)==len(s)-1 and s.endswith(('よね','ですね','だね'))
                    and abs(u.pts[left+len(s)-1]-t.pts[j-1])<=1.08):hits[-1].add(u.model)
            if not guard(s,u.flat[max(left-8,0):left+len(s)+13]):return
            exact.add(u.model)
    if not exact or not exact.intersection({'k','s'}):return
    # A clipped decoder occasionally puts a final particle on the end
    # of its window. It has no vote. Permit only sentence-final ね
    # in a question with an independent matching transcript hereafter.
    ending=False
    if (not hits[-1] and s.endswith('よね') and len(s)>=11 and exact and
          t.excerpt(i,j).endswith(('?','？')) and len(hits[-2])>=2 and t.score[j-1]>-.12):
        ending=True
    if (not all(hits[:-1] if ending else hits) or any(len(z)<2 for k,z in enumerate(hits) if '0'<=s[k]<='9')
        or sum(len(z)>=2 for z in hits)<max(4,len(s)*.42)):return
    if numbers and len(exact)<2 and not all(len(set.intersection(*hits[l:l+2]))>=2 for l,r in critical if s[l].isdigit()):return
    for l,r in critical:
        if not set.intersection(*hits[l:r]):return
        if not any(len(n)>1 for n in hits[l:r]) and not numbers:return
    return ('' if not ending and (len(exact)>=2 or len(available)>=2 and not numbers and min(len(z) for z in hits)>=2) else s),sum(len(w)>=2 for w in hits)

def extract(t,i,j,a,b,raw,grid,terms):
    src=t.excerpt(i,j)
    s=t.flat[i:j]
    if (not src or s.startswith(('だからとか','ねこれは','ねそれ','さこれは','もし','けどさ','あっ違う')) or not checkable(s) or blocked(src) or _NO_HEAD.match(s)
        or blocked(s) or not grammatical(s) or not valid(s,b-a) or _IMP.search(s)
        or _NO_TAIL.search(s) and not _LAST.search(s)
        or not (terminal(s,src) or _LAST.search(s)) or re.search('[?!？。！]',src[:-1])):return
    if any(k in src for k,v in terms):return
    x,y=t.pts[i],t.pts[j-1]
    if (y-x<max(1.06,len(s)/12.55) or t.mean(i,j)<-.126 or
            x<a-.33 or y>b+.085 or not guard(s,t.flat[max(0,i-10):j+12]) or not guard(s,raw)):return
    before,after=t.flat[max(0,i-14):i],t.flat[j:j+16]
    if blocked(before) or blocked(after) or after.startswith('ね'):return
    if i and x-t.pts[i-1]<.29 and (not _EDGES.search(before) and not _START.match(s)
            and ('、' not in t.text[t.pos[i-1]:t.pos[i]]) and not re.search('[。?!？！]',t.text[t.pos[i-1]:t.pos[i]])):return
    if after and j<len(t.pts) and t.pts[j]-y<.28 and s.endswith(('から','て','で','と思って')) and not s.endswith('すぎて'):return
    left=x-a>.74 or (i>0 and t.pts[i-1]>a+.10)
    right=b-y>1.06 or j<len(t.flat) and t.pts[j]<b-.19
    if not (left or right):return
    lo=max(a,x-.105) if left else a
    hi=min(b,y+.39) if right else b
    if (lo-a<.41 and left or b-hi<.41 and right or hi-lo<1.19 or lo<a or hi>b):return
    if (not (src.endswith(('？','?')) and s[:5] in norm(raw) and s.endswith('よね')) and not near(norm(raw),s) and not near(s,norm(raw)) and not any(z in s for z in (norm(raw)[:6],norm(raw)[-6:]) if len(z)>=6)):return
    vote=supports(t,i,j,grid)
    if not vote:return
    needs,degree=vote
    excerpt=src.strip('、。， ')
    if 'ai' in excerpt and ('AI' in raw or 'ＡＩ' in raw):excerpt=excerpt.replace('ai','AI')
    value=len(s)+degree*.24+t.mean(i,j)*15-(1 if needs else 0)
    return Match(a,b,raw,Relief(excerpt,lo,hi,value,len(s),False,left,right),needs,s)

def survey(a,b,raw,tapes,terms=()):
    if not 2.48<=b-a<=11. or not raw or len(raw)<5 or blocked(raw) or ' ／ ' in raw or any(k in raw for k,v in terms):return ()
    group=[projected(t) for t in tapes if t and t.offset<b-.4 and t.offset+t.seconds>a+.44]
    if not {'k','s','d'}<={t.model for t in group}:return ()
    options=[]
    for t in group:
        if t.model!='d':continue
        grid=None
        for i,j in limits(t,a,b):
            if grid is None:grid=acoustic(t,group)
            pick=extract(t,i,j,a,b,raw,grid,terms)
            if pick:options.append(pick)
    return tuple(sorted(options,key=lambda z:-z.pick.value)[:8])
def decide(choices,a,b,raw,q='',wh='',prob=0.,previous='',following='',terms=(),prior=None):
    keep=[]
    for z in choices:
        if (z.start,z.end,z.raw)!=(a,b,raw) or not z.ok(q,wh,prob,previous,following,terms,prior):continue
        if keep:
            best=keep[0]
            if (z.pick.value>=best.pick.value*.81 and abs(best.pick.start-z.pick.start)<.48 and
                z.prompt not in best.prompt and best.prompt not in z.prompt):return
        keep.append(z)
    if keep:return keep[0].pick

def prepare(obj,local,terms):
    try:
        if not getattr(obj,'replay',None) or obj.replay[-1] or obj.reason!='청취 불명':return
        choices=survey(obj.start,obj.end,obj.text,local,terms)
        if choices:obj.bands=(obj.replay[:3],choices)
    except (OSError,RuntimeError,MemoryError,ArithmeticError,ValueError,TypeError,AttributeError,IndexError,ImportError):pass

def promote_one(x,row,prev,nex,terms):
    if x.reason!='청취 불명' or not getattr(x,'replay',None) or x.replay[-1]:return
    if (len(row)<4 or row[2]!=x.text or row[3] is not None or row[0]!=round(x.start*1000)
         or abs(row[1]-round(x.end*1000))>1):return
    proof,choices=getattr(x,'bands',(None,()))
    if not choices or proof!=x.replay[:3]:return
    _,n,digest,sense,wh,p,_=x.replay
    if n<9200 or len(digest)!=32:return
    left=prev.text if prev and x.start-prev.end<.85 else ''
    right=nex.text if nex and nex.start-x.end<.85 else ''
    z=decide(choices,x.start,x.end,x.text,getattr(x,'additional',''),wh,p,left,right,terms,getattr(x,'dialogue_partial',None))
    if not z or z.whole or not (z.mask_left or z.mask_right):return
    a,b=round(z.start*1000),round(z.stop*1000)
    if (not row[0]<=a<b<=row[1] or b-a<1100 or prev and round(prev.end*1000)>a or nex and round(nex.start*1000)<b):return
    return a,b,z

def apply(lines,rows,terms):
    from ja_voice import Line
    from ja_accel import mark
    count=0
    for i,(x,row) in enumerate(zip(lines,rows,strict=True)):
        if not getattr(x,'bands',None):continue
        try:
            result=promote_one(x,row,lines[i-1] if i else None,lines[i+1] if i+1<len(lines) else None,terms)
            if not result:continue
            a,b,z=result
            if i and rows[i-1][1]>a or i+1<len(rows) and rows[i+1][0]<b:continue
            lines[i]=Line(a/1000,b/1000,z.text,z.reason,x.other,x.score)
            row[:2]=[a,b]
            count+=1
        except (OSError,RuntimeError,MemoryError,ArithmeticError,ValueError,TypeError,AttributeError,IndexError,ImportError):continue
    if count:mark('passages',count)
    return count
