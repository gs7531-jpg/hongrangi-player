"""Japanese speech decoding and conservative timing on the media timeline."""
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from dataclasses import dataclass
from difflib import SequenceMatcher
import re
from ja_dialog import numeric,counts,enumeration,numeric_split
import numpy as np

RATE=16000
NUMERIC=r'[0-9〇零一二三四五六七八九十百千万億]+(?=円|ドル|元|分|時|秒|階|番線|名|人|歳|月|日|年|度|個|枚|匹|本|回|台|冊|割|キロ|メートル|種類|戸|歩)'
from ja_alignment import (JAPANESE,compact,similar,spoken_compare,align_spoken,
    valid,neg,grammatical,counted_dispute,kanji_conflict,key_conflict,sensitive,pivot_dispute)

def tidy(src):
    src=re.sub(r'^\s*[「『《［\[]|[』」》］\]]\s*$','',src.strip())
    src=re.sub(r'(?<=[ぁ-ゖァ-ヶ一-龥々ー0-9])\s+(?=[ぁ-ゖァ-ヶ一-龥々ー0-9])','',src)
    return re.sub(r'\s+',' ',src.translate(str.maketrans('<>{}\\','＜＞｛｝＼'))).strip()
def punctuation(t):
    if not t or t.endswith(('?','？','！','!','。','…','、','」','』')):return t
    # なんですけど is an explanation and どうしても an adverb.
    # A substring match here used to convert reports into questions.
    test=re.sub('なんです|なんでした|なんでしょうね|どうしても|何時も|なんでも|何でも|どこにも|どこにでも|どうするか(?:は|を)|どっちも|どっちでも','',t)
    if re.search('ですか|ますか|でしょうか|ませんか|ましたか|でしたか|ないのか|なのか|どっち|何時|どうして|なぜ|何で|なんで|どこに|どうする',test) and not t.endswith(('から','けど','ですよ','ますよ')):
        if re.search(r'(?:か|だ|の|た|する|どうして|何時|どっち)$',t):return t+'？'
    return t+'。'
@dataclass
class Line:
    start:float
    end:float
    text:str
    reason:str=''
    other:str=''
    score:float=0.

class Span(tuple):
    def __new__(cls,a,b,pcm,origin):
        s=super().__new__(cls,(a,b,pcm))
        s.origin=origin
        return s

def detect(pcm,offset,until,duration,previous,full=False):
    """Only consume the first copy of each acoustic interval. The VAD has
    lookahead beyond until, so a phrase crossing it is emitted in full."""
    from faster_whisper.vad import get_speech_timestamps, VadOptions
    data=pcm.copy()
    # The VAD pads utterances too. Retain an extra margin for the first syllable.
    spans=get_speech_timestamps(data,VadOptions(min_silence_duration_ms=410,
        min_speech_duration_ms=155,speech_pad_ms=120,
        max_speech_duration_s=9,threshold=.50))
    from ja_boundaries import needs_split,balanced
    if needs_split(spans):
        precise=get_speech_timestamps(pcm.copy(),VadOptions(min_silence_duration_ms=170,
            min_speech_duration_ms=155,speech_pad_ms=120,
            max_speech_duration_s=9,threshold=.5))
        spans=balanced(spans,precise)
    result=[]
    edge=previous
    for i,s in enumerate(spans):
        lo,hi=s['start'],s['end']
        start,stop=offset+lo/RATE,offset+hi/RATE
        if start>=until and until<duration:break
        if stop<=edge+.045:continue
        duration_here=stop-start
        if duration_here<=.14:continue
        if start<edge-.18:
            # A second detection can extend a previously seen tail by some
            # frames. Never transcribe all those samples a second time.
            overlap=edge-start
            if overlap>duration_here*.80 and stop-edge<.85:continue
        floor=max(0,round((edge-offset)*RATE))
        lead=max(floor,lo-7200)
        last=min(len(pcm),hi+1900,spans[i+1]['start'] if i+1<len(spans) else len(pcm))
        if last-lead<1920:continue
        begin=max(offset+lead/RATE,start-.18,edge)
        if stop-begin<.12:continue
        result.append(Span(begin,min(stop,duration),pcm[lead:last],offset+lead/RATE))
        edge=stop
    return result

def make_k2(root,cached=True):
    import sherpa_onnx
    d=root/'models'/'reazon-291488c'
    def load(encoder):
        return sherpa_onnx.OfflineRecognizer.from_transducer(encoder=str(encoder),
            **{key:str(d/(key+'-epoch-99-avg-1.int8.onnx')) for key in ('decoder','joiner')},
            tokens=str(d/'tokens.txt'),num_threads=3,decoding_method='modified_beam_search',
            max_active_paths=4,sample_rate=RATE,feature_dim=80)
    fast=d/'encoder-291488c-v132.ort'
    # Matching runtime required.
    if (cached and fast.is_file() and fast.stat().st_size==154716440 and
        str(sherpa_onnx.onnxruntime_version)=='1.28.2' and sherpa_onnx.__version__=='2.0.4'):
        try:return load(fast)
        except (ValueError,RuntimeError,OSError):pass
    return load(d/'encoder-epoch-99-avg-1.int8.onnx')
def make_sense(root):
    import sherpa_onnx
    d=root/'models'/'sense'
    return sherpa_onnx.OfflineRecognizer.from_sense_voice(model=str(d/'model.int8.onnx'),
           tokens=str(d/'tokens.txt'),language='ja',num_threads=3,use_itn=True)

def make_whisper(cfg,threads=5):
    from ja_accel import Speech
    return Speech(cfg['quality'],threads)
def contextual(m,pieces,audio,offset,width=4):
    from ja_boundaries import review_words
    turns=review_words(m,pieces,audio,offset,width)
    return [turns.get((x,y),('',0.)) for x,y,_ in pieces]

class Recognizer:
    def __init__(self,k2,whisper,reading,root=None):
        self.root=root
        from ja_listen import Compare
        self.second=Compare(root,bool(whisper))
        from ja_conversation import DialogueReader
        self.turns=DialogueReader(root,bool(whisper))
        self.last_context=('',0.)
        self.sense=None
        self.ctc_warm=None
        self.witness_pool=None
        self.small=None
        self.budget=None
        self.config=None
        self.extra=None
        self.compact_cpu=False
        self.preload=None
        self.review=None
        self.pool=None
        self.task=None
        self.previous=None
        self.disabled=False
        self.parallel=False
        self.calls=0
        self.k2=k2
        self.whisper=whisper
        self.reading=reading
    def hear(self,pcm,rate=1):
        if rate!=1:
            pcm=np.interp(np.arange(0,len(pcm)-1,rate),np.arange(len(pcm)),pcm).astype(np.float32)
        stream=self.k2.create_stream()
        stream.accept_waveform(RATE,pcm)
        self.k2.decode_stream(stream)
        r=stream.result
        if rate==1:
            from ja_tape import remember
            remember(self,'k',pcm,r)
        self.stamps=list(r.timestamps)
        p=r.ys_log_probs
        return tidy(r.text),sum(p)/max(1,len(p)) if p else -2.
    def witness(self,pcm):
        if self.root is None:return ''
        if self.sense is None:
            from ja_ready import acquire
            self.sense=acquire(self,make_sense)
        s=self.sense.create_stream()
        s.accept_waveform(RATE,pcm)
        self.sense.decode_stream(s)
        result=s.result
        from ja_islands import snapshot
        from ja_tape import remember
        remember(self,'s',pcm,result)
        self.witness_cut=snapshot(pcm,result)
        self.ctc_trace=(result.tokens,result.timestamps) if re.search(r'種類|個|枚|冊|杯|台',result.text) and hasattr(result,'tokens') and hasattr(result,'timestamps') else None
        return tidy(result.text)
    def isolated(self,pcm):
        # An optional local second opinion. A missing model never triggers
        # a network request. Never trust an isolated reading by itself.
        if self.small is None:
            from ja_pipeline import available
            from ja_accel import light
            if available()<1450*1024**2:return '',0.
            self.small=light()
            if self.small is None:return '',0.
        parts=list(self.small.transcribe(pcm,language='ja',beam_size=3,
            condition_on_previous_text=False,temperature=0,word_timestamps=True)[0])
        if any(s.no_speech_prob>.58 or s.avg_logprob<-.68 or s.compression_ratio>2.35 for s in parts):return '',0
        p=[w.probability for seg in parts for w in (seg.words or ())]
        return tidy(''.join(seg.text for seg in parts)),sum(p)/max(len(p),1)
    def background(self,pieces,audio,offset):
        # This worker exclusively owns its own model. A busy system can
        # skip an optional comparison without blocking subsequent cues.
        from ja_pipeline import available
        if self.preload is not None:
            self.extra=self.preload.result()
            self.preload=None
        if self.extra is None:
            from ja_accel import live
            self.extra,self.compact_cpu=live(self.config,available()//1048576)
            if self.extra is None:return {}
        from ja_boundaries import review_words
        width=3 if self.compact_cpu else (4 if self.parallel else 2)
        result=review_words(self.extra,pieces,audio,offset,width=width)
        if self.compact_cpu:
            from ja_accel import mark
            mark('asr','CPU')
            mark('asr_model','small')
        return result
    def close(self):
        if getattr(self,'ctc_warm',None) is not None:
            self.ctc_warm.cancel()
            self.ctc_warm=None
        if getattr(self,'focus',None):self.focus.close()
        self.turns.close()
        self.second.close()
        if getattr(self,'clock',None):self.clock.close()
        if getattr(self,'witness_pool',None) is not None:
            self.witness_pool.shutdown(wait=True,cancel_futures=True)
            self.witness_pool=None
        if self.pool is not None:
            self.pool.shutdown(wait=True,cancel_futures=True)
            self.pool=None
            self.task=None
            self.previous=None
    def checkpoint(self):
        if getattr(self,'refresh',None):self.refresh()
    def agreement(self,x,y):
        left,right=numeric(compact(x)),numeric(compact(y))
        if not left or not right:return 0.
        if left==right:return 1.
        score=similar(left,right)
        if self.reading:
            score=max(score,similar(self.reading(left),self.reading(right)))
        return score

    def rescue(self,pcm,duration,main,sense,other,conf,avg):
        """Try an alternate boundary only on actual cross-model disputes.
        A tail must have been heard by two different decoders. Leading
        or trailing filler alone never authorizes a new sentence."""
        k,s,w=map(compact,(main,sense,other))
        if not s or not w or conf<.72:return None
        if 10<=len(k)<60 and len(s)>=len(k)+3 and len(w)>=7 and duration>2.:
            longer,_=self.hear(pcm,1.06)
            x=compact(longer)
            if x.startswith(k):
                suffix=x[len(k):]
                if 3<=len(suffix)<=14 and s.endswith(suffix) and w.endswith(suffix):
                    if not re.fullmatch('[ぁ-んー]+',suffix) and neg(k)==neg(x) and counts(k)==counts(x):
                        return x,''
        if avg<-.46 and duration>1.0 and len(k)<=6 and len(s)>2:
            padded,p=self.hear(np.pad(pcm,(3000,3200)))
            x=compact(padded)
            if re.fullmatch(r'(?:はい){2,8}|(?:うん){2,8}',s) and x==w and len(w)>2 and p>-.45 and k in s and not counts(w):
                # The same reply across two recognizers and the same main
                # line from two others can be displayed as overlapping lines.
                return w+' ／ '+('はいはい' if 'はい' in s else 'うんうん'),''
            if p>-.5 and x==w and self.agreement(w,s)>=.87:
                return w,''
            if p>-.45 and len(w)>4 and len(s)>4:
                n=0
                for c,d,e in zip(x,w,s):
                    if not c==d==e:break
                    n+=1
                tail=x[:n]
                if (n>=5 and n<max(len(w),len(s)) and n/duration>=1.12 and not counts(tail)
                    and tail.endswith(('て','けど','から','ので','だった','です','ます','した','だよ','のに'))):
                    return tail+'…','일부 청취 불명'
        return None


    def subdivide(self,segment):
        """A long jump in token times often means one clause disappeared
        in decoding. Try shorter pauses, and keep the split only if the
        original words still have support and there is additional speech."""
        a,b,p=segment
        t,avg=self.hear(p)
        whole=[(segment,(t,avg))]
        tt=self.stamps
        if hasattr(segment,'origin'):
            from ja_gaps import onset
            segment.onset=onset(tt,len(p)/RATE)
        if not hasattr(segment,'origin') or b-a<2.55 or not tt:return whole
        if max([tt[0],len(p)/RATE-tt[-1]]+[v-u for u,v in zip(tt,tt[1:])])<1.18:return whole
        from faster_whisper.vad import get_speech_timestamps,VadOptions
        spans=get_speech_timestamps(p.copy(),VadOptions(min_silence_duration_ms=240,
            min_speech_duration_ms=125,speech_pad_ms=45,max_speech_duration_s=10,threshold=.47))
        if not 2<=len(spans)<=4:return whole
        new=[]
        edge=0
        for j,x in enumerate(spans):
            lo,hi=x['start'],x['end']
            if (hi-lo)/RATE<.29:return whole
            lead=max(edge,lo-2450)
            trail=min(len(p),hi+850,spans[j+1]['start'] if j+1<len(spans) else len(p))
            cut=p[lead:trail]
            left=max(a,segment.origin+max(lead,lo-1500)/RATE)
            right=min(b,segment.origin+hi/RATE)
            if right-left<.26:return whole
            raw,score=self.hear(cut)
            if not valid(raw,right-left) or score<-.68:return whole
            part=Span(left,right,cut,segment.origin+lead/RATE)
            from ja_gaps import onset
            part.onset=onset(self.stamps,len(cut)/RATE)
            new.append((part,(raw,score)))
            edge=hi
        original=compact(t)
        combined=''.join(compact(r[1][0]) for r in new)
        covered=sum(x.size for x in SequenceMatcher(None,original,combined,autojunk=False).get_matching_blocks())
        if len(combined)<len(original)+3 or covered<.74*len(original):return whole
        witness=compact(self.witness(p))
        overlap=sum(x.size for x in SequenceMatcher(None,witness,combined,autojunk=False).get_matching_blocks())
        if overlap < .52*len(combined):return whole
        return new

    def pick(self,a,b,pcm,other,confidence,initial=None):
        best,avg=initial or self.hear(pcm)
        primary=best
        if not self.whisper and self.calls<6 and hasattr(getattr(self,'turns',None),'prime'):
            self.turns.prime(primary,pcm)
        first=not self.calls
        self.calls+=1
        if avg<-.94 and not other and b-a<.84 and len(best)<=3:
            # The left padding can include a loud click outside the actual cue.
            core=pcm[-round((b-a)*RATE):]
            if len(core) and np.max(np.abs(core))<.045 and np.mean(core**2)<.00015:
                return None
        alt=[best]
        self.ctc_trace=self.witness_cut=None
        future=None
        changed=self.whisper or avg<-.2 or len(best)>17 or re.search('[ァ-ヶ]{2,}|'+NUMERIC,best)
        from ja_variants import unresolved
        active=unresolved(best)
        certain=active or self.whisper or getattr(self,'onset',None) or avg<-.33 or counts(best) or sensitive(best) or (not first and (avg<-.27 or len(best)>21))
        if changed and certain and self.root:
            # Independent rate check and CTC.
            from ja_pipeline import available
            if self.sense is not None or self.ctc_warm is not None or available()>2480*1048576:
                if self.witness_pool is None:
                    self.witness_pool=ThreadPoolExecutor(1,thread_name_prefix='ja-ctc')
                future=self.witness_pool.submit(self.witness,pcm)
        if changed:
            slow,_=self.hear(pcm,.96)
            alt.append(slow)
            if slow!=best:
                quick,_=self.hear(pcm,1.04)
                alt.append(quick)
                if (slow and slow==quick and similar(compact(best),compact(slow))>.78
                    and counts(best)==counts(slow) and neg(best)==neg(slow)):
                    best=slow
        self.checkpoint()
        stable=all(compact(t)==compact(best) for t in alt)
        stable_score=min(self.agreement(t,best) for t in alt)
        bad=not valid(best,b-a)
        figures=counts(best)
        from ja_evidence import loan
        check=bool(active or self.whisper or '第' in best or loan(best) or getattr(self,'onset',None) or (other and self.parallel and len(best)>2) or figures or sensitive(best) or avg<-.33 or stable_score<.90 or (not first and
                   (not stable or avg<-.27 or len(best)>21 or re.search(NUMERIC,best))))
        evidence=future.result() if future is not None else None
        sense=(evidence if evidence is not None else self.witness(pcm)) if check else ''
        self.last_witness=sense
        self.checkpoint()
        sm=self.agreement(best,sense)
        dispute=bool(figures and (figures!=counts(sense) or any(len(x)>=4 for x in figures)))
        echo=bool(re.fullmatch(r'(?:うん|はい|ええ|ああ){1,4}',compact(best)))
        if not other and sense and not first and not echo and (dispute or getattr(self,'onset',None) or
                pivot_dispute(best,sense,reading=self.reading) or sm<.89 and (avg<-.25 or not stable or len(best)>18)
                or (not stable and counted_dispute(best,sense))):
            if self.review:
                other,confidence=self.review(a,b,True)
            elif self.whisper or self.budget is None:
                other,confidence=self.isolated(pcm)
        other=other if valid(other,b-a) else ''
        self.last_context=(other,confidence) if other else ('',0.)
        if '第' in primary+best+sense+other:
            from ja_ordinals import disputed,conflict
            timed=other if confidence>=.74 else ''
            if conflict(primary,best,sense,timed) or disputed(best,sense,timed):
                return Line(a,b,best,'수치 확인 필요',other or sense,avg)
        # Counted lists are easy to confuse with a single large number.
        # Accept only a segmented, sequential count supported by a separate
        # decoder and backed by the same trailing unit and final count.
        from ja_alignment import confirmed_count
        if confirmed_count(best,sense,other,confidence):
            return Line(a,b,other,'',sense,avg)
        if '戸' in best+sense+other:
            from ja_gaps import ambiguous_unit
            if ambiguous_unit(best,sense,other,confidence):
                return Line(a,b,best,'수치 확인 필요',other or sense,avg)
        if self.ctc_trace and figures and sense:
            from ja_gaps import acoustic_count
            series=acoustic_count(self,best,sense,pcm,avg,other,confidence)
            if series:return Line(a,b,series,'',sense,avg)
            if series is False:return Line(a,b,best,'수치 확인 필요',other or sense,avg)
        if getattr(self,'onset',None) and sense:
            from ja_gaps import cut_probe
            restored=cut_probe(self,pcm,best,sense,other,confidence,avg)
            if restored:return Line(a,b,restored,'',other,avg)
        recovered=self.rescue(pcm,b-a,best,sense,other,confidence,avg)
        if recovered is not None:
            return Line(a,b,recovered[0],recovered[1],other,avg)
        if other or sense:
            wh=self.agreement(best,other)
            sw=self.agreement(sense,other)
            o,k,s=map(compact,(other,best,sense))
            supported=(s==o and o and confidence>=.78) or (sw>=.98 and o and confidence>.86 and not stable and wh<.9 and sm<.9 and not counted_dispute(s,o) and neg(s)==neg(o))
            if not stable and len(k)>17 and stable_score<.88 and max(wh,sm)<.91:
                bad=True
            elif supported and (wh>=.66 or avg<-.33) and not (stable and avg>-.25 and wh<.97):
                # If a good K2 reading uses normal grammar and two models
                # repeat the same implausible homophone, prefer the former.
                if not (stable and grammatical(best) and not grammatical(other)):
                    if not (stable and counted_dispute(k,o) and avg>-.27):best=other
                    else:bad=True
            elif wh==1 and o==k:
                best=other
            elif ((other and neg(o)!=neg(k)) or (sense and neg(s)!=neg(k))) and not (
                  (other and neg(o)==neg(k) and wh>.90) or (sense and neg(s)==neg(k) and sm>.90)):
                bad=True
            elif max(wh,sm)<.76 or (not stable and max(wh,sm)<.83):
                bad=True
            elif sense and not other and not stable and stable_score<.92 and sm<.91 and len(k)>16:
                bad=True
            elif len(k)>=17 and stable_score<.89 and not stable and max(wh,sm)<.92:
                bad=True
            elif other and sense and not stable and wh<.91 and sm<.91 and sw<.94:
                bad=True
            elif not stable and len(k)>18 and kanji_conflict(k,s,alt) and (not o or kanji_conflict(k,o,alt)):
                bad=True
            elif not stable and counted_dispute(k,s) and (not o or counted_dispute(k,o)):
                bad=True
            elif other and grammatical(other) and (confidence>.9 and wh>.95 and len(o)>len(k) and not o.endswith(k)
                            and sm<.995 and sw>=sm and neg(o)==neg(k) and not counted_dispute(k,o)):
                best=other
            elif other and wh>=.94 and confidence>.88 and o==k and other.endswith(('？','?')):
                best=other
            elif avg<-.6 and max(sm,wh)<.94:bad=True
        elif self.whisper or avg<-.47 or stable_score<.69:bad=True
        if sense and len(compact(best))>=18 and best not in (other,sense):
            k,s,o=map(compact,(best,sense,other))
            if sm<.89 and (not o or wh<.90) and similar(k,s)<.86 and (not o or similar(k,o)<.91):bad=True
            if not stable and similar(k,s)<.79 and (not o or similar(k,o)<.79):bad=True
            if not stable and similar(k,s)<.86 and re.search('[ァ-ヶ]{3,}',k) and (not o or similar(k,o)<.91):bad=True
        if sense and other and not stable:
            k,s,o=map(compact,(best,sense,other))
            def inserted(target):
                return {i for op,i,j,y,z in SequenceMatcher(None,k,target,autojunk=False).get_opcodes()
                        if op=='insert' and 1<i<len(k)-1 and z-y>=2 and re.search('[ァ-ヶ一-龥]',target[y:z])}
            if inserted(s)&inserted(o):bad=True
        if other and sense and key_conflict(compact(best),compact(sense),compact(other)):bad=True
        if sense and len(compact(best))>15 and sm<.84 and not stable and (not other or wh<.88):bad=True
        # In spontaneous short endings 今 / の, もう / の and 今も /
        # のも can sound alike. Do not assert a new time if no one else
        # heard one and even the alternate speed readings are unstable.
        if (sense and not other and len(compact(best))<=11 and avg<-.33 and
                re.match('^(?:今|昨日|明日|今日|先日|来年|今年|去年)',best) and
                re.match('^(?:の|も|それ|ん|が|を|で)',compact(sense)) and
                compact(best)[2:]==compact(sense)[2:]):bad=True
        if (avg<-.44 and other and confidence<.74 and sense and
                compact(best) not in (compact(sense),compact(other)) and
                similar(compact(best),compact(sense))<.85 and sensitive(best)):
            return Line(a,b,best,'청취 불명',other,avg)
        if not grammatical(best) or not valid(best,b-a):bad=True
        if (getattr(self,'onset',None) or 0)>4.75:
            if not sense or not (sm>=.93 or other and confidence>=.81 and compact(best)==compact(other)):
                return Line(a,b,best,'청취 불명',other,avg)
        # If a witness independently supports a correction, keep that
        # correction. Otherwise do not assert a disputed name or direction.
        if sense and pivot_dispute(best,sense,other if confidence>=.74 else '',self.reading):
            return Line(a,b,best,'청취 불명',other,avg)
        if (bad and sense and valid(best,b-a) and grammatical(best) and
                (not other or confidence<.78 and neg(best)==neg(other) and not counts(other)
                 and not key_conflict(compact(best),compact(sense),compact(other)))):
            from ja_recheck import same_without_filler
            if same_without_filler(best,sense,avg,stable_score):bad=False
        if bad and other and sense:
            agreed=align_spoken(best,sense,other,confidence)
            if not agreed:
                from ja_consensus import recover_clause
                agreed=recover_clause(best,sense,other,avg,confidence)
            if agreed and valid(agreed[0],b-a) and grammatical(agreed[0]):
                return Line(a,b,agreed[0],agreed[1],other,avg)
        # Independent confirmation for measured values.
        nums=counts(best)
        if nums and not bad:
            if best==other and compact(primary)!=compact(other):
                disputed=nums not in (counts(primary),counts(sense))
            else:disputed=not (other or sense) or nums not in (counts(other),counts(sense))
            longnum=any(len(x)>=4 for x in nums)
            conflated=bool(re.search(r'(?:\d\s*[,、]\s*){2,}\d',other))
            mixed=bool(re.search(r'\d[〇一二三四五六七八九]+\d|\d{2,}[一二三四五六七八九]',sense))
            if disputed or (longnum and (conflated or mixed or not sense and not other)):
                return Line(a,b,best,'수치 확인 필요',other or sense,avg)
        return Line(a,b,best or '[청취 불명]','청취 불명' if bad else '',
                    other if other and compact(best)!=compact(other) else '',avg)

    def lines(self,pieces,audio,offset):
        decoded={}
        numbers={}
        def expand(i):
            from ja_gaps import count_group
            found=count_group(self,pieces[i:i+9],audio,offset)
            if found:
                n,item,evidence=found
                pieces[i:i+n]=[item]
                numbers[item[0]]=evidence
                decoded[item[0]]=None
                return 1
            if self.whisper or self.calls:
                from ja_clause_breaks import cluster
                bundle=cluster(self,pieces,i,audio,offset)
                if bundle:
                    n,item,hyp=bundle
                    pieces[i:i+n]=[item];decoded[item[0]]=hyp
                    return 1
                from ja_consensus import combine_stubs
                group=combine_stubs(self,pieces,i,audio,offset)
                if group:
                    item,hyp=group
                    pieces[i:i+3]=[item];decoded[item[0]]=hyp
                    return 1
            partial=self.subdivide(pieces[i])
            pieces[i:i+1]=[x for x,v in partial]
            decoded.update({x[0]:v for x,v in partial})
            return len(partial)
        if self.whisper:
            i=0
            while i<len(pieces):i+=expand(i)
            from ja_boundaries import review_words
            info=review_words(self.whisper,pieces,audio,offset)
            self.wh_words=info.words
            refs={a:info.get((a,b),('',0.)) for a,b,_ in pieces}
        else:refs={}
        self.review=None
        pending=None
        if self.config and not self.whisper and self.config.get('quality') and not self.disabled:
            pending=None
            if self.extra is None and not self.calls:
                from ja_accel import can_listen
                from ja_pipeline import available
                self.parallel=self.preload is not None or can_listen()
            elif self.extra is not None:
                self.parallel=self.parallel or getattr(self.extra,'accelerated',False)
            def review(at,stop,needed):
                from ja_pipeline import available
                nonlocal pending
                slack=self.budget(at) if self.budget else 0.
                if (pending is None and not self.disabled and (self.task is None or self.task.done() or
                        slack>6. and (self.previous is None or self.previous.done()))):
                    # Only one chunk queued behind the current one. Snapshot both edges,
                    # so a later VAD split cannot inherit its parent's text.
                    if self.parallel or slack>1.7 and (needed or (slack>7. and self.extra is not None)):
                        if self.extra is not None or available()>3750*1024**2:
                            if self.pool is None:self.pool=ThreadPoolExecutor(max_workers=1)
                            self.previous=self.task
                            pending=self.task=self.pool.submit(self.background,tuple(pieces),audio,offset)
                if pending:
                    # Keep a margin for translation and for processing
                    # the next cue. Anything later belongs to Revisit.
                    wait=min(1.35,max(0.,slack-2.35)) if needed else 0.
                    if self.parallel and needed and slack>1.4:wait=max(wait,min(.9,slack-1.35))
                    if self.compact_cpu:wait=min(wait,.55,max(0.,slack-1.85))
                    if self.parallel and not needed and self.calls and slack>2.2 and getattr(self.extra,'accelerated',False):
                        wait=min(.45,slack-2.2)
                    try:return pending.result(timeout=wait).get((at,stop),('',0.))
                    except FutureTimeout:pass
                    except (OSError,RuntimeError,ValueError,MemoryError,ImportError):
                        self.disabled=True
                return '',0.
            self.review=review
            if self.parallel and pieces:
                review(pieces[0][0],pieces[0][1],False)
        prev=None
        i=0
        while i<len(pieces):
            if pieces[i][0] not in decoded:
                expand(i)
            a,b,pcm=pieces[i]
            other,conf=refs.get(a,('',0))
            i+=1
            if self.calls and self.review and not other:
                other,conf=self.review(a,b,False)
            if prev and not prev.reason and a-prev.end<.55 and other.startswith(prev.text) and len(other)>len(prev.text):
                if not prev.other:other=other[len(prev.text):]
            if a in numbers:
                from ja_gaps import read_group
                r=read_group(numbers[a],a,b,other,conf)
                self.calls+=1
                yield r
                prev=r
                continue
            self.onset=getattr(pieces[i-1],'onset',None)
            self.onset_candidate=None
            self.checkpoint()
            r=self.pick(a,b,pcm,other,conf,decoded[a])
            ticket=None
            if r is not None and self.last_witness:
                from ja_gaps import ending
                from ja_listen import examine
                r=ending(self,r,pieces[i-1],audio,offset)
                if r.reason and self.onset_candidate:r.onset_candidate=self.onset_candidate
                if (self.calls==1 and self.review and pending is None and
                        not self.whisper and not self.disabled):
                    from concurrent.futures import Future
                    ticket=Future()
                from ja_surround import retry
                r=retry(self,r,pieces[i-1],audio,offset) or examine(
                    self,r,pcm,pending or ticket,getattr(pieces[i-1],"origin",None))
                if r.reason and self.onset_candidate:r.onset_candidate=self.onset_candidate
            if (r and prev and r.text.startswith('できなくて ／ ') and
                    prev.text.endswith('できない') and r.start-prev.end<.32):
                # At a VAD split the same predicate may be decoded once
                # in the longer sentence and once in its isolated tail.
                # The simultaneous short reply still has its own cue.
                r.text=r.text.split(' ／ ',1)[1]
            if r is not None:
                try:
                    if hasattr(r,'earlier'):yield r.earlier
                    yield r
                    if self.calls==1 and self.review and pending is None:
                        from ja_pipeline import available
                        if available()>4070*1048576:
                            self.parallel=True
                            self.review(r.start,r.end,False)
                finally:
                    if ticket is not None:
                        from ja_pending import join_first
                        join_first(ticket,pending,(r.start,r.end))
                prev=r
