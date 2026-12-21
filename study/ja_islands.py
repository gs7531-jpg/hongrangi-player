"""Re-listen to brief, time-anchored pieces within a single disputed span.
Never use a second crop as a second independent vote for new information.
Only local PCM; an uncertain number stays masked even after agreement."""
import re,math,hashlib
from ja_alignment import compact
from ja_accel import mark
RATE=16000
_REPLY=r'(?:そうなの|そうですね|そうなんです|そうですよね|そうだね|なるほど|わかる|分かる|その通り|そうなんだ|たしかに|確かに)'
_REPEATED=re.compile('('+_REPLY+r')\1')
_CAPTURE=re.compile(r'歩(?:ぐらい|くらい|ほど|程度)で|年目|'+_REPLY)
_UNSAFE=re.compile(r'[/／<>\[\]{}【】「」『』\n]|と言って|って言った|じゃなく|思ってない|違う|そうじゃ|とは言|てないわけ|とは限|やっぱり違|実は|本当は違|間違|冗談|訂正|嘘|かもね|撤回|たとえば|例え|もしも')
_ERRORS=(ValueError,TypeError,IndexError,RuntimeError,MemoryError,OverflowError,AttributeError,OSError,KeyError,ImportError)

def snapshot(pcm,result):
    try:
        if 20000<=len(pcm)<=176000 and _CAPTURE.search(result.text):
            words,marks=tuple(result.tokens),tuple(float(x) for x in result.timestamps)
            if 0<len(words)==len(marks)<=165:
                return (hashlib.sha256(memoryview(pcm)).digest(),words,marks)
    except _ERRORS:pass

def alignment(pcm,trace,sense):
    if not trace or not sense or _UNSAFE.search(sense):return
    sig,words,marks=trace
    if (not words or len(words)!=len(marks) or len(words)>165 or
        sig!=hashlib.sha256(memoryview(pcm)).digest()):return
    chars=[];timing=[]
    last=-1.
    for tok,t in zip(words,marks):
        if not isinstance(tok,str) or not math.isfinite(t) or t<last or not 0<=t<=len(pcm)/RATE+.06:return
        w=compact(tok)
        chars.extend(w)
        timing.extend([t]*len(w))
        last=t
    value=''.join(chars)
    if compact(sense)==value and value:return value,timing

def crop(rec,pcm,a,b):
    if not 0<=a<b<=len(pcm)/RATE+.0001 or not .67<=b-a<=4.9:return
    from ja_listen import mb
    if mb()<1540:return
    out=[]
    audio=pcm[round(a*RATE):round(b*RATE)]
    if abs(len(audio)-(b-a)*RATE)>1.01:return
    for i,m in enumerate((rec.k2,rec.sense)):
        s=m.create_stream()
        s.accept_waveform(RATE,audio)
        m.decode_stream(s)
        row=s.result
        if not row.text or _UNSAFE.search(row.text):return
        times=row.timestamps
        if not times or not all(math.isfinite(v) and 0<=v<=b-a+.09 for v in times):return
        if any(x>y for x,y in zip(times,times[1:])):return
        if not i:
            scores=row.ys_log_probs
            if not scores or not -.35<=sum(scores)/len(scores)<=0:return
        out.append(compact(row.text))
    return tuple(out)

def measured(line,ctc,times,wh,prob,audio,rec):
    from ja_ranges import clash,places,_END,DIGITS
    from ja_voice import Line
    if (not -.30<=line.score<=0 or not 3.4<=line.end-line.start<=10.65
        or _UNSAFE.search(line.text+ctc) or len(times)!=len(ctc)):return
    raw=line.text
    k=compact(raw).replace('1日','一日')
    if k.count('歩')!=1 or ctc.count('歩')!=1 or not clash(raw,ctc):return
    a=_END.search(k)
    if not a or a.end()!=len(k) or not a[0].endswith(('ことがあって','こともあって','ことがあった','ことがある')):return
    # The two full readings must agree on the exact concrete list and
    # counter. Keep neither the disputed total nor a disputed "only".
    head=places(k,ctc,k)
    if not head or head not in k or head not in ctc:return
    if any(w.count(head)!=1 or w.index(head)>6 for w in (k,ctc)):return
    if wh and prob>=.78:
        timed=compact(wh).replace('1日','一日')
        if head not in timed or a[0] not in timed or _UNSAFE.search(wh):return
    ix=ctc.index('歩')
    end=ctc[ix:]
    if not end.startswith(a[0][:5]) or re.search(r'ない|なく|多すぎ|少な|なかった|以上|未満|前後|だけ|以下',end):return
    p=times[ix]
    if p<2.9 or p>len(audio)/RATE-2.6:return
    earlier=times[ctc.index(head)+len(head)-1]
    if p-earlier<1.6:return
    heard=crop(rec,audio,p-1.4,p+1.60)
    if not heard:return
    middle=a[0].split('こと')[0]+'こと'
    for frag in heard:
        if frag.count('歩')!=1 or middle not in frag.replace('1日','一日'):return
        if not re.search(r'['+DIGITS+r']{2,9}歩',frag) or re.search(r'ない|なかった|だけ|超え|未満|以上|以下|違う',frag):return
        if not re.fullmatch('(?:が|も)?',frag.replace('1日','一日').split(middle)[1]):return
    # Do not use the amount even if the two crops *agree*. Require
    # evidence that these are the very same disputed magnitudes.
    if clash(*heard)!=clash(raw,ctc):return
    return Line(line.start,line.end,'…'+head+'…'+a[0]+'…','일부 청취 불명',wh,line.score)

def year_anchor(line,k,s,times,audio,rec):
    if not re.search(r'(?:立て続けに|続けて|次々に|相次いで)$',k) or not -.27<=line.score<=0:return
    if not re.search(r'^((?:ってことは|ということは)?同じ(?:タイミング|時期|頃|年|日にち))',k):return
    m=re.search(r'([1-9]\d?年目(?:ね|だね|ですね|か|だよ|です)?)$',s)
    if not m or re.search(r'[\d一二三四五六七八九十百千万零〇]',s[:m.start()]):return
    t=times[m.start()]
    if t<3 or not .6<=len(audio)/RATE-t<=2.2:return
    if m.start()<2 or t-times[m.start()-1]<.56:return
    x=crop(rec,audio,max(t-1.02,0.),len(audio)/RATE)
    if not x:return
    from ja_attest import reduce_spelling
    for text in x:
        t0=reduce_spelling(text)
        if not t0 or t0 not in (m[1],'そう'+m[1],'うん'+m[1],'はい'+m[1]):return
    return m[1]

def split_reply(line,k,s,times,wh,prob,audio,origin,rec):
    from ja_voice import Line
    if not _REPEATED.fullmatch(k) or line.reason!='청취 불명' or line.score<-.48:return
    if not s.endswith(k) or s.count(k)!=1 or not 5<=len(s)-len(k)<=40:return
    if re.search('[0-9一二三四五六七八九十百千万億零〇]|さん|先生|貸し|借り|費用|君|代金|命令',s):return
    if wh and prob>=.77 and (not compact(wh).endswith(k) or _UNSAFE.search(wh)):return
    point=len(s)-len(k)
    a=times[point];b=times[-1];limit=len(audio)/RATE
    if not (.16<=a-times[point-1] and .55<=b-a<=2.6 and
            .08<=limit-b<=.87 and 1.0<=origin+a-line.start and line.end-origin-a>=.68):return
    repeated=crop(rec,audio,a-.24,limit)
    if not repeated or tuple(repeated)!=(k,k):return
    # Keep the earlier unverified span visible as a separate review item.
    # It must never share the time range of the confirmed reply.
    left=max(line.start,origin+a-.07)
    if not line.start+.85<=left<=line.end-.65:return
    prev=Line(line.start,left,'[청취 불명]','청취 불명','',line.score)
    final=Line(left,line.end,k,'',wh,line.score)
    final.earlier=prev
    return final

def narrow(rec,line,pcm,origin):
    if not line or line.reason not in ('수치 확인 필요','청취 불명') or origin is None:return
    if (getattr(rec,'calls',0)<=1 or not getattr(rec,'witness_cut',None)
        or not line.text or not rec.last_witness or _UNSAFE.search(line.text)):return
    try:
        if not all(map(math.isfinite,(origin,line.start,line.end,line.score))) or not 0<=origin<=line.start:return
        duration=len(pcm)/RATE
        if not 0<=origin+duration-line.end<=.78 or not 1.35<=line.end-line.start<=10.95:return
        if not rec.whisper and (not rec.budget or rec.budget(line.start)<2.6):return
        a=alignment(pcm,rec.witness_cut,rec.last_witness)
        if not a:return
        s,times=a
        k=compact(line.text)
        wh,prob=rec.last_context
        if not math.isfinite(prob) or not 0<=prob<=1 or not -.55<=line.score<=0:return
        if '歩' in k and '歩' in s:
            result=measured(line,s,times,wh,prob,pcm,rec)
        elif '年目' in s and '年目' not in k:
            value=year_anchor(line,k,s,times,pcm,rec)
            if value:
                line.year_cut=value
                rec.confirmed_years=getattr(rec,'confirmed_years',0)+1
                mark('year_crop',rec.confirmed_years)
            return
        elif _REPEATED.fullmatch(k):result=split_reply(line,k,s,times,wh,prob,pcm,origin,rec)
        else:return
        if result:
            rec.localized=getattr(rec,'localized',0)+1
            mark('time_crop',rec.localized)
            return result
    except _ERRORS:pass
