"""Time-bounded recovery of a short cue from adjacent speech.

Both decoders must locate the *same words*, in order, within the VAD
boundaries. Padding may disambiguate the sound but cannot add arguments.
A second crop of the same recognizer never counts as another vote.
"""
import math,re
from dataclasses import dataclass
from ja_alignment import compact,valid,grammatical
from ja_dialog import counts

_BAD=re.compile(r'[\d一二三四五六七八九十百千万億〇零第円％%＄$℃／…〈〉《》【】<>「」『』！？!?A-Za-z가-힣\[\]→\x00-\x1f]|先生|さん|ちゃん|君|くん|社長|名前|住所|電話番号|人目|時半')
_REPORTED=re.compile('って(?:は|も)?言|と(?:は|も)?言|(?:って|と)(?:聞|思(?!うと))|わけでは|わけじゃ|ことはない|こともない|じゃない|なくない|ないこと|ならない|なくても|ないといけ|んじゃ|かもしれ|ければ|してほし|のであれば|限らな|けど|はず|てほしい')
_JA=re.compile(r'[ぁ-ゖァ-ヶ一-龥々ー]+')
def phrase(t):
    if not t or not isinstance(t,str) or len(t)>100 or _BAD.search(t):return ''
    z=compact(t)
    return z if _JA.fullmatch(z) and not counts(z) else ''

@dataclass(frozen=True)
class Trace:
    value:str
    times:tuple
    scores:tuple

def trace(raw,start,duration,scored):
    tokens,stamps,scores=raw.tokens,raw.timestamps,raw.ys_log_probs
    if (not stamps or len(stamps)!=len(tokens) or len(stamps)>250 or
        len(scores)!=(len(stamps) if scored else 0) or
        not math.isfinite(start) or not 0<duration<=12):return
    text='';times=[];ps=[]
    last=0.
    for i,(token,tm) in enumerate(zip(tokens,stamps,strict=True)):
        if (not isinstance(token,str) or len(token)>24 or not last<=tm<=duration+.12 or
          not math.isfinite(tm)):return
        last=tm
        val=compact(token.replace('▁',''))
        if not val:continue
        score=float(scores[i]) if scored else 0.
        if not math.isfinite(score) or score>1e-5:return
        # Reject foreign and control markers on the target in pair(). An
        # unrelated amount in a neighbouring sentence is never translated.
        text+=val
        times.extend([tm+start]*len(val))
        ps.extend([score]*len(val))
    if not text or len(text)>210 or compact(raw.text.replace('▁',''))!=text:return
    return Trace(text,tuple(times),tuple(ps))

def at(t,target,width,ctc):
    if not t or not target or len(target)>32:return
    lo=-.18 if not ctc else -.065
    hi=width+(.145 if ctc else .045)
    matches=[]
    for m in re.finditer('(?='+re.escape(target)+')',t.value):
        i=m.start();j=i+len(target)
        ts=t.times[i:j]
        if not ts or not lo<=ts[0]<=.67 or not width-.85<ts[-1]<=hi:continue
        if ts[-1]-ts[0]<.17 or max(b-a for a,b in zip(ts,ts[1:]))>.71:continue
        if j<len(t.times) and t.times[j]<width-(.015 if ctc else .12):continue
        if i and t.times[i-1]>(.31 if ctc else .035):continue
        if any(_BAD.search(w) and lo+.16<=q<=width-.12 for w,q in zip(t.value,t.times)):continue
        if not ctc:
            ps=t.scores[i:j]
            if min(ps)<-1.42 or sum(ps)/len(ps)<-.33:continue
        matches.append(ts)
    if len(matches)==1:return matches[0]

def pair(k,s,t,width):
    if (not 1.0<=width<=4.65 or not phrase(t) or not 4<=len(t)<=28 or
           _REPORTED.search(t) or not grammatical(t) or not valid(t,width)):return False
    a=at(k,t,width,False)
    b=at(s,t,width,True)
    if not a or not b:return False
    skews=[y-x for x,y in zip(a,b,strict=True)]
    return min(skews)>=-.22 and max(skews)<=.54 and abs(sum(skews))/len(t)<=.38

# The isolated recognition and the focused recognition must agree on
# the noun and tense. Losing the negative is more costly than a hold.
_NOUN=r'(?:感覚|意識|気持ち|記憶|自信|考え|印象|実感|経験|予定|必要|習慣|時間|意味|理由|余裕|勇気|興味|つもり|可能性|用事|問題|覚え|違和感|資格|お金|余地|気力|元気|やる気|不安|心配|連絡|返事|返答|反応|覚悟|準備|後悔|気配|約束|気|音|声|姿|顔|目印|証拠|用意|説明)'
_PRED=r'(?:が|は|なんて|も)(なかった|なかったんだ|ありませんでした|ない|ないよ|ありません|ありました|あった|あったよ|あったんだ|あります|ある|あるよ)'
def logical(raw,sense,wh,prob,k,s,width):
    t=phrase(raw)
    if (not t or not 0<=prob<=1. or not phrase(sense) or wh and not phrase(wh)
        or any(_REPORTED.search(x) for x in (t,sense,wh))):return
    m=re.fullmatch(_NOUN+_PRED,t)
    if m:
        if not pair(k,s,t,width):return
        z=phrase(sense)
        # At least part of the noun and predicate must already have been
        # heard on the unpadded crop. The original time is never shifted.
        if len(z)<4 or not (z in (t,t[:-1]) or (len(z)>=len(t)-1 and z[1:] in (t[1:],t[1:-1]) and z[0]!=t[0])):return
        neg='な' in m[1] or 'ません' in m[1]
        past='た' in m[1]
        if wh and prob>.67:
            w=phrase(wh)
            if not w.endswith(m[1]):return
            # Two reliable but contradictory lexical readings require a
            # hold. A weak auxiliary may abstain on the noun.
            if t in w and not re.fullmatch(r'(?:ああ|まあ|あの|その|えっと|って|うん|でも|ただ|なんか)?'+re.escape(t),w):return
            if prob>=.88 and t not in w:return
            if w!=t and (w.count('なかった')>1 or w.count('ない')>1 or w.count('ません')>1):return
        if any(bool(re.search(r'ない|なかった|なかっ|ません',u))!=neg or
               (past and re.search('ない|あります|ある|ありません',u[-7:]) and not u.endswith(('た','った','っ','んだ','よ'))) for u in [z] if u):
            return
        return t,''
    m=re.fullmatch(r'(?:そう|こう|ああ)?(?:思う|考える|思い出す)と(?:さ|ね)?(?:待って|ちょっと待って)?',t)
    if m and t.endswith('待って'):
        stem=t[:-len('待って')].rstrip('さね')
        for link in ('さ','ね',''):
            rebuilt=stem+link+'待って'
            if not pair(k,s,rebuilt,width):continue
            # A clipped response cannot invent 待って from its neighbour.
            if wh and prob>.7:
                if not re.fullmatch(r'(?:って|と|そう|こう|ああ)?'+re.escape(stem)+r'(?:さ|ね)?(?:待って)?',phrase(wh)):return
            return stem+link+'、待って',''
    return

def retry(rec,line,piece,audio,offset):
    if (not line or line.reason!='청취 불명' or not getattr(rec,'sense',None) or not rec.last_witness or
            not -.52<=line.score<-.11 or not hasattr(piece,'origin')):return
    z=phrase(line.text)
    if not z or not (re.fullmatch(_NOUN+_PRED,z) or re.fullmatch(r'(?:そう|こう|ああ)?(?:思う|考える|思い出す)と(?:さ|ね)?待って',z)):return
    a,b,p=piece
    width=b-a
    if ((line.start,line.end)!=(a,b) or not 1.0<=width<=4.65 or
            not 0<=a-piece.origin<=.36 or offset>a or a-offset<1.22 or
            offset+len(audio)/16000-b<.85):return
    from ja_evidence import ask_again
    from ja_pipeline import available
    if (ask_again(line,rec.last_witness) or
       (not rec.whisper and (rec.calls<=1 or not rec.budget or rec.budget(a)<4.2))
        or available()<1750*1048576):return
    # The raw clip must still correspond to the time stamps on the exact
    # current block. A split or seek must not reuse the other side's audio.
    import numpy as np
    base=round((piece.origin-offset)*16000)
    if base<0 or len(p)<6400 or base+len(p)>len(audio) or not np.array_equal(p,audio[base:base+len(p)]):return
    i=max(0,round((a-offset-1.72)*16000))
    j=min(len(audio),round((b-offset+1.72)*16000))
    def hear(engine,scored):
        s=engine.create_stream()
        s.accept_waveform(16000,audio[i:j])
        engine.decode_stream(s)
        return trace(s.result,i/16000+offset-a,(j-i)/16000,scored)
    try:
        k=hear(rec.k2,True)
        if not k:return
        if (z not in k.value and '待って' not in z):return
        if not rec.whisper and rec.budget(a)<2.75:return
        if available()<1100*1048576:return
        s=hear(rec.sense,False)
        if not s:return
        wh,prob=rec.last_context
        res=logical(line.text,rec.last_witness,wh,prob,k,s,width)
        if not res:return
        from ja_voice import Line
        from ja_accel import mark
        rec.surround_used=getattr(rec,'surround_used',0)+1
        mark('surround',rec.surround_used)
        return Line(a,b,*res,wh,line.score)
    except (AttributeError,TypeError,ValueError,KeyError,IndexError,RuntimeError,OverflowError,MemoryError,OSError):return

def reading(t,q):
    if q:return ''
    m=re.fullmatch(r'(そう|ああ|こう)?(考える|思う|思い出す)と(ね|さ)?(待って|ちょっと待って)',t)
    if m:
        start='이렇게 ' if m[1]=='こう' else '그렇게 '
        return ('떠올려 보니' if m[2]=='思い出す' else start+'생각하니까')+', 잠깐만…'
    m=re.fullmatch(r'(?:(?:そういう|あの|まあ|なんか|何か)?こう|そういう|あの|まあ|なんか|何か)?(私立|公立|国立|県立|市立|国公立|地元|近所|都内|東京|海外|外国|地方|遠く|都会|他県|県外|私立大学|国立大学|大学院|大学|専門学校|学校)(?:の)?(学校|小学校|中学校|高校|高等学校|大学|大学院|専門学校|会社)?(?:に|へ)(行く|通う|入る|進む|就職する|進学する)(?:っていう|という|って言う|と言う)(感覚|考え|発想|意識|つもり|気|予定)(?:が|は|も)?(なかった|ない|なかったんだ|なかったんだよ|なかったんです|ありませんでした|なかったのよ|ありません|ないよ|なかったです)',t)
    if m:
        prefix={'私立':'사립','公立':'공립','国立':'국립','県立':'현립','市立':'시립','国公立':'국공립','地元':'동네','近所':'근처','都内':'도쿄 시내','東京':'도쿄','海外':'해외',
                '外国':'외국','地方':'지방','遠く':'먼 곳','都会':'도시','他県':'다른 현','県外':'다른 지역','私立大学':'사립대','国立大学':'국립대','大学院':'대학원','大学':'대학','専門学校':'전문학교','学校':'학교'}
        place=prefix[m[1]]
        if m[2]:
            if m[1] in ('私立大学','国立大学','大学院','大学','専門学校','学校'):return ''
            noun={'学校':'학교','小学校':'초등학교','中学校':'중학교','高校':'고등학교','高等学校':'고등학교','大学':'대학','大学院':'대학원','専門学校':'전문학교','会社':'회사'}[m[2]]
            place+=('' if m[1] in ('国立','私立','公立','市立','県立','国公立') else ' ')+noun
        if m[1] in ('県立','市立','私立','国立','公立','国公立') and not m[2]:return ''
        if m[3]=='就職する' and (m[2] or m[1]).endswith(('校','院','学')):return ''
        through=m[3] in ('進む','進学する')
        if m[3]=='進む' and not (m[2] or m[1]).endswith(('校','院','学')):return ''
        particle=('으로 ' if (ord(place[-1])-44032)%28 not in (0,8) else '로 ') if through else '에 '
        word={'行く':'간다','通う':'다닌다','入る':'들어간다','進む':'진학한다','進学する':'진학한다','就職する':'취직한다'}[m[3]]
        idea='계획은 ' if m[4]=='予定' else '생각은 ' if m[4] in ('つもり','気') else '생각 자체가 '
        negative='없어' if m[5] in ('ない','ないよ','ありません') else '없었어'
        return place+particle+word+'는 '+idea+negative+('요.' if 'ません' in m[5] or 'です' in m[5] else '.')
    return ''
