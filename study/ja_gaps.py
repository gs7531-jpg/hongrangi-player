"""Recover only directly attested speech, not a model's guessed context.
Small rereads of the original PCM are probes, never independent votes."""
import re
from ja_alignment import compact,valid,grammatical,sensitive,neg
from ja_dialog import counts,numeric

def onset(stamps,length):
    # Transducer occasionally assigns the FIRST token at position zero,
    # jumps over an entire clause, then continues with token two.
    if len(stamps)<3 or not 0<=stamps[0]<=.16:return
    if not 1.07<=stamps[1]<=min(length-.65,10.35):return
    if stamps[1]-stamps[0]<1.03 or stamps[2]<stamps[1]:return
    return stamps[1]

def norm(t):
    from ja_evidence import base
    t=base(t)
    t=re.sub('ふだん','普段',t)
    t=re.sub('(?<=歩)いかない','行かない',t)
    t=t.replace('わたし','私').replace('子ども','子供')
    return t

def cut_probe(rec,pcm,k,s,w,confidence,rawscore):
    gap=getattr(rec,'onset',None)
    if not gap or gap>4.75 or rawscore<-.33 or not s:return
    a,b=norm(k),norm(s)
    if len(a)<4 or len(b)-len(a)<4 or not b.endswith(a):return
    if any(t.startswith('[') or '／' in t for t in (k,s)):return
    prefix=b[:-len(a)]
    if not 4<=len(prefix)<=min(30,11*gap) or not re.search('[一-龥]',prefix):return
    if not re.search('(?:よ|ね|て|で|から|ので|けど|だし|るし|んだ|ます|でした|からさ|んです|たら|のに|いて|しない|ない|よね|のよ|だよね|でしょう)$',prefix):return
    if sensitive(prefix) or re.search('さん|様|名前|先生|電話|金額|代金|薬|住所|[A-Za-zァ-ヶ0-9]{2,}',re.sub(r'\d+歩','',prefix)):return
    # A value can be restored only when an independent timestamped
    # decoder, the complete second decoder AND the isolated cut agree
    # about that exact measurement and all surrounding words.
    d=norm(w)
    needs_third=False
    if counts(prefix):
        if not w:needs_third=True
        elif d!=b or confidence<.83:return
        if not re.fullmatch(r'(?:\d{2,6}歩)(?:も|まで)?(?:届|行|い)かない(?:んだ)?(?:よ|ね|よね)?',prefix):return
    if w and confidence>=.72 and d!=b and not d.endswith(prefix[-5:]+a):return
    if len(pcm)<int((gap+.50)*16000):return
    # The second token is late enough to anchor the preceding boundary.
    # All timings remain within the existing cue.
    import numpy as np
    clip=np.pad(pcm[:round((gap-.05)*16000)],(720,1280))
    lead,score=rec.hear(clip)
    if score<-.38:return
    if norm(lead)!=prefix:return
    if needs_third:
        # Save the supporting text only. No PCM or path is retained.
        if getattr(rec,'review',None) and not getattr(rec,'whisper',None):
            candidate=lead+'、'+k
            if valid(candidate,len(pcm)/16000) and grammatical(candidate):rec.onset_candidate=candidate
        return
    if (not w or d!=b or confidence<.78) and (neg(prefix) or len(a)<6 or len(prefix)<6):return
    if not w and getattr(rec,'whisper',None):return
    result=lead+'、'+k
    if valid(result,len(pcm)/16000) and grammatical(result):return result

def independently_supported(k,s,w,x,prob,score):
    """Restoration across a cut requires a common region on all readers.
    Only return what one of the full readings actually contains."""
    from ja_evidence import risk,known_intent
    if not x or not s or not w or score<-.32 or prob<.76:return
    if min(map(len,(s,w,x)))<5 or any(not grammatical(t) for t in (k,s,w,x)):return
    # A delayed response ("I see", "exactly") is not an argument
    # of the sentence before it. Preserve only the endorsed lexical core.
    if (k in ('分かる','なるほど','そうだね','本当だね','そうなんだ','そうですよね') and
            all(re.fullmatch(r'(?:ちょっと|そう|まあ|すごく|それ|本当|本当に|うん)?'+k+'(?:その|まあ|あの|うん|で)?',v)
            for v in (s,w,x)) and not any(re.search('本当|すごく|ちょっと',v) for v in (s,w,x))):
        return k,''
    if min(len(s),len(x),len(w))<11:return
    if any(risk(z) or counts(z) for z in (k,s,w,x)):return
    # Two full independent decoders recovered an identical missing
    # predicate before an exact K2 reply. Preserve the clause break.
    if (x==w and x.endswith(k) and s.endswith(k) and
            re.fullmatch(r'(?:そうなの|そうそう|そうだね|分かる|なるほど|うんうん){1,3}',k)
            and len(k)>=4 and prob>=.85 and score>=-.28):
        first=x[:-len(k)]
        tail=s[:-len(k)]
        if (11<=len(first)<=27 and len(tail)>=len(first)-3 and
                re.search('から|ので|けど|でした|だよね|だよ|んだよ|だった|んです|ですよね|のよ$',first) and
                first[-9:]==tail[-9:] and known_intent(first,tail)
                and not re.search('私|僕|俺|わたし|あなた|君|彼|彼女|人|お前|[ァ-ヶA-Za-z]',first)):
            # The left edge is the only possible dispute. Allow a
            # different discourse particle before the same verb.
            if re.sub('^(?:そうそう|うん|まあ|こう|何も|何にも|ただ|その|もう)','',first)==re.sub('^(?:そうそう|うん|まあ|こう|何も|何にも|ただ|その|もう)','',tail):
                return first+' ／ '+k,''
    # One missing leading syllable on W and one orthographic difference
    # on S. Reject if any of the actual negative, tense or role markers move.
    if (x.endswith(k) and w.endswith(k) and s.endswith(k) and
            5<=len(k)<=17 and 8<=len(x)-len(k)<=30 and prob>=.84 and
            x[1:]==w and len(s)==len(x) and s[0]==x[0] and
            x[-len(k)-3:]==s[-len(k)-3:] and
            sum(a!=b for a,b in zip(x,s))<=1 and known_intent(s,x) and
            not re.search('私|僕|わたし|俺|君|彼|さん|先生|[A-Za-zァ-ヶ]|だめ|ダメ|ないで',x)):
        front=x[:-len(k)]
        if (re.search('(?:ですよね|だよね|ないよ|ですよ|でしょ|だね|ですよね|ました|です)$',front)
                and re.search(r'([一-龥]{2,}.{1,6})[^。]{0,6}\1',front)):
            return front+'。'+k,''
    return

def same_content(raw,sense,timed,extra,prob,score):
    """Permit conversion of script only with corroboration from the
    beginning to the end, preserving every non-filler word."""
    if not extra or not timed or score<-.31 or prob<.79:return
    from ja_evidence import risk
    def key(t):
        t=norm(t)
        t=re.sub(r'アイフォン|アイフォーン','iPhone',t)
        t=re.sub(r'アンドロイド|Android','Android',t)
        t=re.sub(r'^(?:(?:で|その|あの|なんか|まあ|えっと)){1,3}(?=たまに|時々|自分|こう|実際|今まで|普段)', '',t)
        return re.sub(r'(?:その|あの)(?=携帯|スマホ|アプリ|iPhone|タブレット|Android)','',t)
    k,s,w,x=map(key,(raw,sense,timed,extra))
    if not (15<=len(k)<=74 and k==x==w==s):return
    if counts(k) or risk(k) or not grammatical(k):return
    return raw,''

def device_boundary(raw,sense,timed,extra,prob,score):
    """The main clause has two lexical matches plus independent
    support for both its context and a following brief interjection."""
    if prob<.81 or score<-.29 or not extra:return
    k,s,w,x=map(norm,(raw,sense,timed,extra))
    if len(k)<13 or not x.startswith(k):return
    if any(counts(z) or neg(z) or not grammatical(z) for z in (k,s,w,x)):return
    reply=r'(あるよね|そうだよね|そうだね|なるほど|わかる|分かる|ありますね|そうですね)'
    m=(re.fullmatch(reply+'(?:うん|はい)?',x[len(k):]) if x!=k
        else re.search(reply+'$',w) if prob>=.82 and score>=-.25 else None)
    if not m or not s.endswith(m[1]) or not w.endswith(m[1]):return
    # Two alternative homophone readings alone never substitute a
    # proper name. Here the noun must be a generic application category.
    n=re.fullmatch(r'((?:スマホ|パソコン|タブレット|携帯|携帯電話|スマートフォン)に(?:ね|は|あの)?)(歩数計|家計簿|万歩計|辞書|乗換案内)(.{7,20}アプリで)',k)
    if not n or not re.search('入れて|入れた|使って',n[3]):return
    pat=re.compile(re.escape(n[1])+'([一-龥]{'+str(len(n[2]))+'})'+re.escape(n[3]+m[1]))
    if not pat.fullmatch(s) or not pat.fullmatch(w):return
    # Keep turn boundaries explicit. Caller translates the reaction
    # separately, never joining it to the dependent Japanese clause.
    return raw+' ／ '+m[1],''

def two_lines(spoken,response,terms,fn):
    """Short listener replies should not become the first speaker's verb."""
    targets={'あるよね':'그런 거 있지.','そうだよね':'그렇지.','そうだね':'그러게.','なるほど':'그렇구나.',
             'わかる':'무슨 말인지 알아.','分かる':'무슨 말인지 알아.','ありますね':'그런 게 있죠.',
             'そうですね':'그러네요.','そうなのそうなの':'맞아, 맞아.','そうそう':'맞아, 맞아.','うんうん':'응, 응.'}
    if response not in targets or any(a in spoken+response for a,_ in terms):return
    from ja_fluent import direct,usable
    t=direct(spoken) or fn(spoken)
    if not usable(spoken,t,terms) or len(t)>46 or '\n' in t:return
    return '– '+t+'\n– '+targets[response]


_DIGITS=str.maketrans('一二三四五六七八九','123456789')
def rhythm(main,sense,trail,duration):
    if not trail or not 1.75<=duration<=9.25:return
    tokens,times=trail
    if len(tokens)!=len(times) or len(tokens)>80:return
    s=compact(sense).translate(_DIGITS)
    # Exclude dates, amounts, medication, people and physical dimensions.
    m=re.fullmatch(r'(1[2-9]{2,7})([1-9])((?:種類|個|枚|冊|杯|台)(?:ある|あります|だ|です)(?:のよ|よ|ね|の|んです|んだ)?)',s)
    if not m:return
    seq,last,tail=m.groups()
    if seq!='12345678'[:len(seq)]:return
    if compact(numeric(main)).translate(_DIGITS) not in (s,last+tail):return
    wanted=seq+last
    words=[(compact(t).translate(_DIGITS),at) for t,at in zip(tokens,times) if compact(t)]
    if len(words)<=len(wanted):return
    if any(c!=words[i][0] for i,c in enumerate(wanted)):return
    times=[at for _,at in words[:len(wanted)]]
    if not 0<=times[0]<.62 or not times[-1]<=duration-.40:return
    gaps=[b-a for a,b in zip(times,times[1:])]
    if not all(.235<=v<=.975 for v in gaps) or max(gaps)>1.95*min(gaps):return
    if not .09<=words[len(wanted)][1]-times[-1]<=.49:return
    return times,seq,last+tail

def beats(main,sense,trail,duration):
    """Regular beats plus the same final count and classifier."""
    check=rhythm(main,sense,trail,duration)
    if not check:return
    times,seq,total=check
    if seq[-1]!=total[0]:return
    return (times[-2]+times[-1])*.5,seq,total

def pauses(pcm,times):
    """A recognizer can expand an ordinary number into a digit per token.
    Look for actual breaks around the later onsets of the spoken digits."""
    import numpy as np
    n=len(pcm)//160
    if n<60 or len(times)<4:return False
    frames=pcm[:n*160].reshape(-1,160)
    rms=np.sqrt(np.mean(frames**2,axis=1))
    active=float(np.quantile(rms,.86))
    if not .004<active<=1.1:return False
    quiet=rms<min(.016,active*.1)
    yes=0
    for i,at in enumerate(times[1:],1):
        # Search before and slightly after an estimated CTC onset.
        a=round(100*max(at-.21,(at+times[i-1])/2-.035))
        b=round(100*(at+.115))
        if b-a<7:continue
        span=quiet[a:b]
        rest=np.convolve(span.astype(int),np.ones(7,dtype=int),mode='valid')
        hit=bool(np.any(rest==7))
        if i==len(times)-1 and not hit:return False
        yes+=hit
    return yes*3>=2*(len(times)-1)

def acoustic_count(rec,main,sense,pcm,score,other,confidence):
    """None for ordinary quantities, False to hold a likely count-list,
    or the list itself if the independently cut part and whole agree."""
    if not getattr(rec,'ctc_trace',None):return
    found=rhythm(main,sense,rec.ctc_trace,len(pcm)/16000)
    if not found:return
    times,seq,total=found
    if not pauses(pcm,times):return
    if score<-.79 or seq[-1]!=total[0]:return False
    if other and confidence>=.69:
        if compact(other).translate(_DIGITS) not in (seq+total,total):return False
        if re.search(r'\d,\d{3}',other):return False
    cut=round((times[-2]+times[-1])*8000)
    tail,prob=rec.hear(pcm[cut:])
    def digits(v):return compact(v).translate(_DIGITS)
    if prob<-.39 or digits(tail)!=total:return False
    if digits(rec.witness(pcm[cut:]))!=total or digits(rec.witness(pcm[:cut]))!=seq:return False
    return '、'.join(seq)+'、'+total

def ambiguous_unit(main,sense,other,confidence):
    """戸 and 個 sound alike. A house count is not a thing count."""
    if '戸' not in main+sense+other:return False
    def values(t):
        z=compact(t)
        from ja_dialog import integer
        return [(integer(m[1]),m[2]) for m in re.finditer(r'([0-9〇零一二三四五六七八九十百千万億]+)(戸|個|棟|軒)(?!建|村|町)',z)]
    k,s,w=map(values,(main,sense,other))
    if not k:return False
    if k==w and confidence>=.86:return False
    if k==s:return False
    if s and k!=s:return True
    return bool(w and k!=w and confidence>=.72)

def cadence(pieces):
    """The detector sometimes gives a count a short span per digit.
    This only identifies a candidate, not permission to merge words."""
    if len(pieces)<4:return 0
    jumps=[]
    for i,(a,b,_) in enumerate(pieces[:9]):
        if i:
            prev,stop,_=pieces[i-1]
            if not -.006<=a-stop<=.31 or not .34<=a-prev<=1.13:return 0
            jumps.append(a-prev)
            if max(jumps)>1.54*min(jumps):return 0
        if b-a>=1.04:
            return i+1 if 3<=i<=8 and b-a<=2.7 and b-pieces[0][0]<=8.5 else 0
        if b-a<.22:return 0
    return 0

def count_group(rec,pieces,audio,offset):
    n=cadence(pieces)
    if not n:return
    from ja_voice import Span
    first,last=pieces[0],pieces[n-1]
    if not hasattr(first,'origin') or not hasattr(last,'origin'):return
    start=max(0,round((max(first.origin,first[0]-.09)-offset)*16000))
    stop=min(len(audio),round((last[1]+.08-offset)*16000),round((last.origin-offset)*16000)+len(last[2]))
    if start>=stop or stop-start<1.75*16000:return
    pcm=audio[start:stop]
    raw,p=rec.hear(pcm)
    if not re.search('種類|個|枚|冊|杯|台',raw) or p<-.79:return
    sense=rec.witness(pcm)
    trace=getattr(rec,'ctc_trace',None)
    matches=rhythm(raw,sense,trace,len(pcm)/16000)
    if not matches or len(matches[0])!=n:return
    origin=offset+start/16000
    if any(not a-.055<=origin+t<=b+.06 for t,(a,b,_) in zip(matches[0],pieces[:n])):return
    value=acoustic_count(rec,raw,sense,pcm,p,'',0.)
    if not value:return
    return n,Span(first[0],last[1],pcm,origin),(value,sense,p)

def read_group(item,a,b,wh,conf):
    from ja_voice import Line
    value,sense,p=item
    reason=''
    if wh and conf>=.75 and (re.search(r'\d,\d{3}',wh) or
            compact(wh).translate(_DIGITS) not in (compact(value),value.split('、')[-1])):
        reason='수치 확인 필요'
    return Line(a,b,value,reason,sense,p)

def ending(rec,line,segment,audio,offset):
    """A hard VAD cut after an open subject can spuriously acquire
    ない/なかった. Require exact independent support for the part kept
    and evidence from additional PCM before removing any such suffix."""
    if line.reason or line.score<-.4 or not hasattr(segment,'origin'):return line
    from ja_voice import Line
    k=compact(line.text)
    m=re.fullmatch('(.{8,75}(?:こと|事|場合|機会|経験|時間|理由|予定|可能性|人|もの|物)(?:が|は))(なかった|なかったんです|ない|ないんです|ありません|ありませんでした|あった|ある|あります|ありました)',k)
    if not m or not m[1].endswith(('が','は')):return line
    sense=compact(rec.last_witness)
    if sense!=m[1] or not grammatical(sense):return line
    w,prob=rec.last_context
    wh=compact(w) if prob>=.76 else ''
    if wh and wh!=sense:return line
    # Require an actual end-of-clip boundary and an adjacent continuation.
    start=round((segment.origin-offset)*16000)
    stop=start+len(segment[2])
    if start<0 or stop+8480>len(audio):return line
    if abs(offset+stop/16000-line.end)>.165:return line
    long,score=rec.hear(audio[start:stop+8480])
    extra=compact(long)
    if score<-.39 or not extra.startswith(sense) or extra.startswith(k):return line
    if not re.fullmatch(r'(?:まず|そもそも|まあ|ほとんど|とても|あまり|すごく|非常に|めったに|やっぱり?|多い|少ない|ずいぶん|かなり|だいぶ|全然|あんまり|ものすごく){1,2}',extra[len(sense):]):return line
    return Line(line.start,line.end,sense,'',w,line.score)
