"""Check short adjacent fragments against continuous speech.
Used on ASR audio only, before trusting a split through a verb ending.
"""
import re
from ja_tape import key
from ja_dialog import counts
from ja_alignment import neg

_PARTICLES=re.compile(r'(?:ね|よ|さ|かな|です|ました|だね|から|の|る|で|て|と|た|な|ら|だ|し|だけ|だけど|い|って|ます|けど|だよ)')
_SOFT=re.compile(r'^(?:あの|その|えっと|それで|なんか|まあ|だから|ちょっと|で|ああ|あー){0,3}')
def flat(s):
    t=key(s)
    t=re.sub(r'(?<=[年月日週時分秒間])(?:たっ|経っ)た(?=後|あと|ら|とき|時|から|ん)',r'経った',t)
    return t.replace('経ったあと','経った後').replace('過ぎたあと','過ぎた後').replace('すぎたあと','過ぎた後')
def plausible(k,s,old,score,duration):
    from ja_alignment import grammatical,valid
    if not k or not s or score<-.395 or not valid(k,duration) or not grammatical(k):return
    if re.search(r'[\[【】「」／…]|さん|先生|ちゃん|くん|昨日|契約|料金|可能性|薬|億|万|[0-9]|がない|なくて|ずに|かも|いけな|もらって|わけじゃ|じゃなく',k+s):return
    if neg(k) or neg(s) or counts(k) or counts(s):return
    x,y=map(flat,(k,s))
    a,b=[_SOFT.sub('',u) for u in (x,y)]
    if not 6<=len(a)<=35 or a!=b:return
    if not re.search(r'(?:年|時間|週間|ヶ月|か月|日|月|分|間|秒|時|過ぎ|経っ|始め|終わっ|気づい|言っ|思っ|考え|寝|起き|もらっ|出かけ|決まっ|行っ|向かっ|帰っ|入っ|着い|持っ|使っ|会っ|取っ|買っ|売っ|見|聞い|調べ|食べ|飲ん|読ん|忘れ|話し|会え|会い|し|なっ|あっ)た(?:ら|後|あと|から|時|とき|んだけど|のに|けど|り|こと|い|かった)|(?:経って|たって|起きて|やって|出て|立って|戻って|して|なって|言って|買って|終わって)から',a):return
    usable=bad=stem=0
    for word,certainty in old:
        z=key(word)
        if counts(word) or neg(word) or re.search('違う|全然|いや|はいはい|だめ|やめ|ちがう|嫌だ|何で',z):return
        if not z:bad+=1;continue
        if z in ('はい','いい','うん','そう','そうそう','ええ','いいえ','ああ') and certainty>-.55:return
        f=flat(word)
        if _PARTICLES.fullmatch(f):
            if len(f)>1 and f not in x and certainty>=-.4:return
            bad+=1;continue
        if len(f)>=2 and f in x:
            usable+=len(f)
        elif len(z)>=2 and z in key(k):
            usable+=len(z)
        elif certainty>-.54 and len(z)>=2 and f not in y and z not in key(s):return
        elif len(z)<=1 or certainty<-.54:bad+=1
        if len(z)>=3 and z.endswith(('っ','い','ん','始め','あと','後','が','で','の','た','て','まし','経っ','んだ','なっ')) and (z in key(k) or f in y or z in key(s)):stem+=1
    if not bad or not stem or usable<3 or len(x)>2.9*usable+3:return
    return k
def cluster(rec,pieces,i,audio,offset):
    """No wait for the first cue and no reading ahead across a silence."""
    if i+1>=len(pieces) or not getattr(rec,'root',None):return
    first=pieces[i]
    if not .36<=first[1]-first[0]<=1.76 or not hasattr(first,'origin'):return
    if not rec.whisper:
        if not rec.calls or not rec.budget or rec.budget(first[0])<3.1:return
    end=i+1
    while end<min(len(pieces),i+4):
        a,b,_=pieces[end]
        if (not -.005<=a-pieces[end-1][1]<=.087 or b-first[0]>5.65 or
                b-a<.23 or b-a>1.85):break
        end+=1
    if end-i<3:return
    parts=pieces[i:end]
    if not any(x[1]-x[0]<.91 for x in parts):return
    a,b=parts[0][0],parts[-1][1]
    if b-a<2.25:return
    low=max(0,round((a-offset-.27)*16000))
    high=min(len(audio),round((b-offset+.14)*16000))
    if high-low<32000:return
    chunk=audio[low:high]
    k,score=rec.hear(chunk)
    if not k or score<-.395 or counts(k) or neg(k) or len(k)<6:return
    s=rec.witness(chunk)
    if not s or _SOFT.sub('',flat(k))!=_SOFT.sub('',flat(s)):return
    old=[rec.hear(x[2]) for x in parts]
    if not plausible(k,s,old,score,b-a):return
    from ja_voice import Span
    return len(parts),Span(a,b,chunk,offset+low/16000.),(k,score)
