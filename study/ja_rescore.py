"""Recover clipped speech using time-matched K2, CTC and TDT words.
Do not infer unheard words from scene, speaker, frequency or language model.
A disputed argument, polarity, name or value cancels the rescue."""
import re
from difflib import SequenceMatcher
from ja_tape import votes,key
from ja_alignment import grammatical,valid
from ja_dialog import counts

# Only skip non-lexical pauses at the edge. A connector, correction,
# contrast or responder in the middle must be accounted for.
_STOP=re.compile(r'[\[\]［］<>＜＞「」【】／〒\\]|[\x00-\x1f]|[가-힣]|(?:[ァ-ヶー]{2,}|[一-龥]{1,4})(?:くん|君|ちゃん|さん|氏|様|先生)(?!が行)|名字|住所|名前は|[A-Za-z]{4,}|[a-z]{2,}://|暗証|電話番号')
_RISK=re.compile(r'違うって|間違い|間違え|ちがうって|嘘|うそだ|冗談|取り消|訂正|聞き間違|本当は|本来は|違います|てません|じゃなく|ではなく|ことはない|いやいやそれ|だめ|禁止|いけない|貸し|借り|くれな|もらわ|キロ|時半|番線|パーセント|百分率|百分の|[％%￥$€]')
_POL=re.compile(r'てない|でない|てもない|ない|ではない|じゃない|ません|なかった|なきゃ|ちゃう|ならず|んといて|なくて|違っ|いけな|ダメ|できず|ずに|不可|不要|無償|有償|無料|有料|できる|という意味|たりする|あかん|言ってるの')
_HEAD=re.compile(r'^(?:いやー?|うん|ええ|あの|ああ|そう|まあ|なんか|えーと|えっと|うーん){1,4}')
_TAIL=re.compile(r'(?:そうそう|うん|うんうん|ね|ああ|あの|はい|なんか|いや|ええ|その|とか|まあ|なんだけど|はいはい|そうだね){1,4}$')
_BREAK=re.compile('んだけど|から|けど|ってさ|じゃん|じゃない|ので|よね|んだね|のね|でしょ|でしょね|だよ|のか|だから|みたいな|っていうか|ところ|てる|になる|気がする|と思う|なの|のよ|だね')
def clean_risk(t):return set(_POL.findall(t))
def close(t):return bool(re.search(r'(?:から|けど|ので|よね|だね|そうね|んだね|のね|るね|かな|んだよ|ので|いた|した|だった|なる|だから|みたいな|っていうか|気がする|と思う|よね|というか|のよ|でしょう|じゃない|うん|ありえない|でしょ|はず|だよ|なの|たい|たよ|のかな|たね|ないね|あります|でした|ません|なりました|いんだ|るの|ませんか|なんだ|のか|だろう|よね|だって|がある|できる|大丈夫|ほしい|でしたね|ないの|だな|どういうこと|だと思う|もんね|しかった|かった|しそう|だったら|ないから|んです|です|ですか|ます|ますか|ないと|っていう話|もある|ことがある|ってこと|しかない|あるよ|だもん|でしょうね|って言うけど|っていうけど|ませんよ|かも|だよな|って感じ|つもり|だけだ|だけど)$',t))
def normal(t):
    return re.sub('^(?:いやー|いやあ|うーん|そうそう|うんうん|えっと|あの|えーと|うん)','',key(t),count=1)
def digits(t):
    # 一番 is not automatically a ranking without a counter or context.
    return bool(re.search(r'[\d〇零一二三四五六七八九十百千万億兆]',t.replace('一番','').replace('一緒','').replace('一致','').replace('一般','')))
def compatible(base,other):
    # A separate speech reader may omit either edge. It must not
    # negate or redirect the part it *did* hear.
    if not other or other in base:return True
    if _RISK.search(other):return False
    if digits(other) and not digits(base):return False
    if clean_risk(other)-clean_risk(base):return False
    m=SequenceMatcher(None,base,other,autojunk=False)
    for op,a,b,c,d in m.get_opcodes():
        if op=='equal':continue
        left,right=base[a:b],other[c:d]
        if a==0 or b==len(base):
            if right and re.search(r'なかっ|なく|ません|言わ|しな|できな|違う|わけでは|じゃな|とは限|実は|もしも|だからと',right):return False
            continue
        if re.search('ない|なかっ|なく|ません|ずに|だめ|あかん|もら|くれ|禁止|ないで|ダメ|なきゃ|まい|からず|来な|しな|言わ|いけな',left+' '+right):return False
        if (len(left)<=4 and len(right)<=4 and re.search('[一-龥]',left) and re.search('[一-龥]',right)
             and left!=right and m.ratio()>=.78):return False
    return True
def agreed(anchor,others,l,h,substitute=False):
    hit=votes(anchor,others)
    test=anchor.flat[l:h]
    if len(test)<7 or len(test)>88:return False
    if anchor.mean(l,h)<-.135:return False
    missed=[i for i in range(l,h) if not hit[i]]
    # At least one reader must support substantially all of the main
    # clause. Do not assemble a sentence out of unrelated short votes.
    density={k:sum(k in hit[i] for i in range(l,h)) for k in ('k','s','w')}
    if max(density.values())/len(test)<.64:return False
    if sum(len(w)>1 for w in hit[l:h])<max(2,len(test)*.14):return False
    # At most two light particles or filler lengthenings. No pronoun,
    # name, verb or negation may be supplied by a single recognizer.
    limit=2 if len(test)>=24 else 1
    if len(missed)>limit:return False
    for j in missed:
        if anchor.flat[j]=='ー' and j>l and anchor.flat[j-1] in 'やうえ':continue
        if (anchor.flat[j] not in 'さねは' or anchor.score[j]<-.26 or j==l or j==h-1 or
                not hit[j-1] or not hit[j+1] or _POL.search(anchor.flat[max(l,j-2):j+3])):return False
    for m in _POL.finditer(test):
        if not any(all(name in hit[j] for j in range(m.start()+l,m.end()+l)) for name in density):return False
    if digits(test) or counts(test):return False
    return all(not (i>l and anchor.pts[i]-anchor.pts[i-1]>1.2) for i in range(l,h))

def restore(line,sense,w,prob,turn,extra='',case=''):
    if case or line.reason!='청취 불명' or not turn or not -.32<=line.score<=0:return
    bindings=getattr(line,'traces',None)
    token=getattr(turn,'trace',None)
    if not bindings or not token or token[0]!=bindings[0]:return
    k,s=bindings[1:]
    d=token[1]
    if not (k.flat==key(line.text) and d.flat==key(turn.text) and s.flat==key(sense)
       and k.offset==d.offset==s.offset==0 and k.seconds==d.seconds==s.seconds
       and 1.3<=line.end-line.start<=d.seconds+.04):return
    wh=w if .82<=prob<=1 else ''
    return local_vote(k,s,d,wh,extra) or preserve(k,s,d,wh,extra)
def local_vote(k,s,d,wh='',extra=''):
    if not (k and s and d and k.model=='k' and s.model=='s' and d.model=='d'):return
    if not (2.0<=d.seconds<=11.01 and valid(d.flat,d.seconds) and grammatical(d.flat)):return
    if len(d.flat)<7 or len(d.flat)>80 or not close(d.flat):return
    reads=[k.flat,s.flat,*[key(v) for v in (wh,extra) if v]]
    if any(_STOP.search(r) or _RISK.search(r) or digits(r) for r in [d.flat,*reads]):return
    if not all(compatible(d.flat,r) for r in reads):return
    if not agreed(d,(k,s),0,len(d.flat)):return
    # Unheard material at a boundary cannot be suppressed as certain.
    body=d.flat
    if d.pts[0]-d.offset>.84 or d.offset+d.seconds-d.pts[-1]>1.3:return
    if any(len(t)>len(body)+6 and body not in t for t in reads):return
    if not any(SequenceMatcher(None,body,t,autojunk=False).ratio()>=.83 for t in reads):return
    return d.text.strip(' 、。'),''

def valid_fragment(src):
    if not src or len(src)<7 or len(src)>68 or _STOP.search(src) or _RISK.search(src) or digits(src) or counts(src):return False
    return not re.search(r'^(?:ない|ずに|ぬ|とか|ので|のに|が|てよ|って|みたい|だけ|しない|でしょ|ます|する|けれど|ですよ|んです|です|けどさ|から|られる|たり|するとき|させて|それを|れる|なく|のか|のが|にして|かも|つもり|せず)',src)

def exact(clean,raw):
    q=re.sub('ていた','てた',raw).replace('ている','てる')
    p=clean.replace('ていた','てた').replace('ている','てる')
    return p==q or p in q

def sameclause(anchor,text,edge,reader):
    # Keep a negative tail, reported speech and changes in speech act
    # attached. A pause marker in the middle of a sentence does not
    # make it safe to drop the following correction.
    if text not in reader.flat:return False
    if reader.flat.count(text)!=1:return False
    at=reader.flat.index(text)
    following=reader.flat[at+len(text):]
    if following and re.match(r'とは|って|と言|かと|とはい|わけ|じゃない|ない|だなん|という|のみ|では|のに|なかった|しない|たく|つもり|んじゃ|ならない|なけれ|とすれ|のか|にして|でもない|なんて',following):return False
    first=reader.pts[at]
    end=reader.pts[at+len(text)-1]
    if abs(anchor.pts[edge+len(text)-1]-end)>.62:return False
    if abs(anchor.pts[edge]-first)>.63:
        # Some K2 transducers emit a leading ideogram at frame one.
        # Never use its time. Require the next three characters and
        # a second reader to corroborate any missing content word.
        if not (reader.model=='k' and not at and len(text)>12 and first-reader.offset<.08
                and reader.pts[1]-first>1. and anchor.pts[edge+1]-anchor.pts[edge]<=.38
                and all(abs(anchor.pts[edge+j]-reader.pts[j])<.34 for j in (1,2,3))
                and first<anchor.pts[edge]):return False
    return True

def pieces(anchor):
    # Full stops and questions are useful only when both the text
    # and the cut have acoustic support. Do not invent punctuation.
    import bisect
    limits=[0]
    for m in re.finditer(r'[。？！!?]',anchor.text):
        p=bisect.bisect_right(anchor.pos,m.start())
        if p>limits[-1]:limits.append(p)
    if limits[-1]!=len(anchor.flat):limits.append(len(anchor.flat))
    for i,(l,h) in enumerate(zip(limits,limits[1:])):
        if l or h<len(anchor.flat):yield l,h
    if len(limits)>2 and limits[-2]<len(anchor.flat):yield 0,limits[-2]

def preserve(k,s,d,w='',extra='',*additional):
    """Only a portion can be claimed. Keep the rest explicitly unresolved."""
    if not k or not s or not d or len(d.flat)>96 or d.seconds<2.1 or d.seconds>13.6:return
    if not valid(d.flat,d.seconds) or not grammatical(d.flat) or d.mean(0,len(d.flat))<-.165:return
    others=(k,s)+tuple(z for z in additional if z)
    full=[x.flat for x in (k,s,d)]+[key(v) for v in (w,extra) if v]
    if any(_STOP.search(x) or _RISK.search(x) or digits(x) or counts(x) for x in full):return
    best=None
    for l,h in [(0,len(d.flat)),*pieces(d)]:
        part=d.flat[l:h]
        if not (valid_fragment(part) and close(part) and h-l>=9 and d.pts[h-1]-d.pts[l]>=1.3):continue
        if not (d.offset-.02<=d.pts[l]<d.pts[h-1]<=d.offset+d.seconds+.12):continue
        before=d.flat[:l]; after=d.flat[h:]
        if before and not re.search(r'です|ます|してた|だよ|もある|よね|だね|でした|ません|よ|だった|ですか|だよね|だよな|でしょ|がある|言った|いいよ|うん|そうだね|ごめん|はい|そう|ああ|なるほど$',before[-4:]):continue
        if after and re.match('とは|って|けど|なら|たく|うそ|なく|のに|しない|じゃない|でもない|いえ|けれど|けど|って|かと|かも|こと|だけど|そうじゃ|いや違|なんて|という|んじゃない|とか|なんか違う|から|はず|のが|だろ|のは|ません|なかっ|ない',after):continue
        if not agreed(d,others,l,h):continue
        covers=[x for x in others if sameclause(d,part,l,x)]
        if not covers and len(part)>19:
            for pos in range(l+6,h-8):
                if not d.excerpt(l,pos).endswith(('。','？','?')) and not re.search(r'(?:なんていうんだろう|なんて言ったらいいの|なんだっけ|そうなんですけど|ちょっと待って|いくらなんでも|わけじゃないけど|だけどさ|ねえねえ|けどね)$',d.flat[l:pos]):continue
                if (any(sameclause(d,d.flat[l:pos],l,o) for o in others) and
                    any(sameclause(d,d.flat[pos:h],pos,o) for o in others)):
                    covers=['parts'];break
        if not covers:
            # Permit one medial emphasis or topic particle only if BOTH
            # readers have the same surrounding predicate and ending.
            v=votes(d,others)
            skipped=[z for z in range(l+1,h-1) if not v[z]]
            if len(skipped)!=1 or d.flat[skipped[0]] not in 'さはね':continue
            mid=skipped[0]-l
            smaller=part[:mid]+part[mid+1:]
            if len(smaller)<16 or not all(smaller in x.flat for x in (k,s)):continue
            covers=['particle']
        if not all(compatible(d.flat,r) for r in full):continue
        r=d.excerpt(l,h)
        if not r:continue
        ltrim=l>0 or d.pts[l]-d.offset>.80
        rtrim=h<len(d.flat) or d.offset+d.seconds-d.pts[h-1]>1.10
        if not ltrim and not rtrim:continue
        if ltrim and not l and d.pts[0]-d.offset>2.1:continue
        if rtrim and d.offset+d.seconds-d.pts[h-1]>4.85:continue
        if any(_POL.search(t) for t in (before,after)):continue
        if before and d.pts[l]-d.pts[l-1]<.16:continue
        if after and d.pts[h]-d.pts[h-1]<.15:continue
        if (before and not any(x.flat.endswith(part) for x in (k,s))) or (
            after and not covers):continue
        r=r.strip(' 、。')
        if not r:continue
        answer=('…' if ltrim else '')+r+('…' if rtrim else '')
        if not best or len(answer)>len(best):best=answer
    if best:return best,'일부 청취 불명'
