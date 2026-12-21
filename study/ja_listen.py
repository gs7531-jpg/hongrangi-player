"""Optional offline Japanese cross-check. The CPU decoder has one owner.
No download or external requests. Its transcript is never an answer alone."""
import os,hashlib,json,re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from ja_accel import mark

MANIFEST="ba3318793eef2bfb7bdd7e2ffd4f3a910f1f1159c573adbfad4000a9a6f09f72"
FOLDER="qwen-asr-b9d04ea"
LIGHT="qwen-asr-393f8a1"
LIGHT_HASH="9a8460ea9e5f148f9cd1a4d9753d0d9542f55722d93905844431e592bc97c93f"
def mb():
    from ja_pipeline import available
    return available()//1048576

def checked(root,light=False):
    d=Path(root)/'models'/(LIGHT if light else FOLDER)
    p=d/'checksums.json'
    if d.is_symlink() or not p.is_file() or p.is_symlink() or p.stat().st_size>8192:return
    raw=p.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=(LIGHT_HASH if light else MANIFEST):return
    read_block=bytearray(1024**2)
    for name,(size,expected) in json.loads(raw)['files'].items():
        if name in {'README.md','LICENSE','NOTICE'}:continue
        f=d/name
        if not f.is_file() or f.is_symlink() or f.stat().st_size!=size:return
        if f.resolve()!=f or not f.resolve().is_relative_to(d.resolve()):return
        digest=hashlib.sha256()
        with f.open('rb',buffering=0) as h:
            while n:=h.readinto(read_block):
                digest.update(memoryview(read_block)[:n])
        if digest.hexdigest()!=expected:return
    return d

def load_model(d,threads):
    import sherpa_onnx
    if sherpa_onnx.__version__!='2.0.4' or str(sherpa_onnx.onnxruntime_version)!='1.28.2':return
    return sherpa_onnx.OfflineRecognizer.from_qwen3_asr(
        conv_frontend=str(d/'conv_frontend.onnx'),encoder=str(d/'encoder.int8.onnx'),
        decoder=str(d/'decoder.int8.onnx'),tokenizer=str(d/'tokenizer'),
        num_threads=threads,max_total_len=512,max_new_tokens=112,
        temperature=1e-6,seed=42,provider='cpu')

class Compare:
    def __init__(self,root,precise):
        self.root=root
        self.precise=precise
        self.queue=[]
        self.pool=None
        self.model=None
        self.off=not root or os.environ.get('TEUREUM_EXTRA_ASR')=='0'
        self.total=0
        self.good=0
        self.verified=None
        self.light=False
        self.released=False
        self.problem='engine' if self.off else ''
    def unavailable(self,reason):
        self.problem=reason
        return ''
    def run(self,sound):
        if self.off:return self.unavailable(self.problem or 'engine')
        self.problem=''
        try:
            if self.model is None:
                free=mb()
                if free<2850:return self.unavailable('memory')
                # Use one engine at a time. Select under actual pressure,
                # never count two sizes of the same family as two witnesses.
                self.light=free<(4950 if self.precise else 6000) or self.released
                self.verified=checked(self.root,self.light)
                if not self.light and (not self.verified or mb()<4500):
                    if mb()<2750:return self.unavailable('memory')
                    self.light=True
                    self.verified=checked(self.root,True)
                if not self.verified:
                    self.off=True
                    return self.unavailable('model')
                if mb()<(2500 if self.light else 4350):return self.unavailable('memory')
                self.model=load_model(self.verified,4 if self.precise or not self.light else 3)
                if not self.model:
                    self.off=True
                    return self.unavailable('engine')
            if mb()<1200:
                self.model=None
                self.released=True
                return self.unavailable('memory')
            stream=self.model.create_stream()
            stream.accept_waveform(16000,sound)
            self.model.decode_stream(stream)
            self.total+=1
            mark('extra',self.total)
            mark('reader','0.6B' if self.light else '1.7B')
            out=stream.result.text.strip()
            # The multilingual model sometimes switches languages on
            # abrupt cuts. Do not label those outputs as Japanese.
            if len(out)>154 or not re.search('[ぁ-ゖァ-ヶ]',out):return ''
            if re.search(r'[\x00-\x1f<>\\{}]|[가-힣]|(.{4,})\1\1',out):return ''
            return out
        except (RuntimeError,ValueError,OSError,ImportError,TypeError,AttributeError,MemoryError,KeyError):
            self.off=True
            self.model=None
            return self.unavailable('engine')
    def ask(self,sound,*,priority=False):
        if self.off or not 9200<=len(sound)<=16000*11:return None
        if self.precise:
            return self.run(sound)
        self.queue=[x for x in self.queue if not x.done()]
        if len(self.queue)>=(5 if priority else 3) or mb()<(1480 if self.model else 3380):return None
        if self.pool is None:self.pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix='speech-check')
        self.queue.append(self.pool.submit(self.run,sound.copy()))
        return self.queue[-1]
    def close(self):
        if self.pool is not None:self.pool.shutdown(wait=True)
        self.queue.clear()
        self.model=None
        self.pool=None
        self.off=True

def examine(rec,line,pcm,pending,origin=None):
    from ja_voice import Line
    from ja_evidence import ask_again,select,omission
    sense=rec.last_witness
    if not sense:return line
    wh,prob=rec.last_context
    from ja_ordinals import conflict,ranks
    if conflict(line.text,sense,wh if prob>=.74 else '') or (line.reason=='수치 확인 필요' and ranks(line.text)):
        line.reason='수치 확인 필요'
        return line
    from ja_islands import narrow
    localized=narrow(rec,line,pcm,origin)
    if localized:return localized
    if any(ch in line.text for ch in '百千万,、0123456789'):
        from ja_ranges import clash,continuation
        if clash(line.text,sense,wh if prob>=.76 else ''):
            suffix=continuation(line,sense,wh,prob)
            if suffix:return Line(line.start,line.end,*suffix,wh,line.score)
            line.reason='수치 확인 필요'
            if not rec.whisper and pending:
                line.later=(pending,sense)
                line.supplement=(None,wh,prob,'')
            return line
    if not line.reason or line.reason=='청취 불명':
        open_clause=omission(line.text,sense)
        if open_clause and len(open_clause)<len(line.text):
            return Line(line.start,line.end,open_clause,'일부 청취 불명',wh,line.score)
    case=ask_again(line,sense)
    if case:
        # Do not release a disputed proper name while the last two
        # listeners may still be processing this same interval.
        if line.reason not in ('청취 불명',''):return line
        line.reason='청취 불명'
        if case=='loan_party':
            from ja_evidence import hear_party
            line,sense=hear_party(rec,line,pcm,sense)
    if line.reason not in ('청취 불명','일부 청취 불명','수치 확인 필요'):return line
    if line.reason!='수치 확인 필요':
        chosen=select(line,sense,wh,prob,case=case)
        if chosen and (not chosen[1] or line.reason=='청취 불명'):
            return Line(line.start,line.end,chosen[0],chosen[1],wh,line.score)
    from ja_edges import short_case
    if not case and line.reason=='청취 불명':
        from ja_tape import attach
        attach(rec,line,pcm,sense)
    future=turn=None
    if (line.reason!='수치 확인 필요' and (len(line.text)>=4 or short_case(line,sense) or
            len(sense)>=6 and line.end-line.start>=1.15)
            and not line.text.startswith('[') and ' ／ ' not in line.text):
        # The small conversational reader uses its own session. A pending
        # reading is attached only to this exact cue, never a later one.
        reader=getattr(rec,'turns',None)
        if reader and (case or len(line.text)>=4 or len(sense)>=7):
            if not rec.whisper and hasattr(reader,'consult'):
                turn=reader.consult(pcm,line.text,case,sense)
                # No delay on the first cue or when behind the playhead.
                # A small slice of existing headroom can allow publication
                # before a long subsequent utterance takes the foreground.
                if getattr(turn,'hint','') and not turn.done() and getattr(rec,'budget',None):
                    spare=rec.budget(line.start)-.48
                    if spare>.02:
                        from concurrent.futures import wait
                        wait((turn,),timeout=min(.66,spare*.83))
            else:turn=reader.schedule(pcm,line.text,case) if hasattr(reader,'schedule') else reader.ask(pcm)
            if rec.whisper and turn:
                if conflict(line.text,sense,wh if prob>=.74 else '',turn.text):
                    line.reason='수치 확인 필요'
                    return line
                from ja_conversation import decide
                answer=decide(line,sense,wh,prob,turn,case)
                if answer and not answer[1]:
                    reader.resolved+=1
                    mark('conversation_used',reader.resolved)
                    return Line(line.start,line.end,*answer,wh,line.score)
                if not case and (not answer or answer[1]):
                    from ja_attest import focus
                    focused=focus(rec,pcm,line,sense,wh,prob,turn)
                    if focused:answer=focused
                    line.spoken=turn
                fragile=case in ('temperature_quote','reported_claim')
                if fragile:line.spoken=turn
                if answer and answer[1] and (not case or fragile):
                    line.dialogue_partial=answer
            elif turn:
                line.turn=turn
        if rec.whisper and not case and getattr(line,'traces',None) and prob<.67:
            from ja_rehear import fresh
            fresh(rec,line,pcm,origin,wh,prob,sense)
        if getattr(rec,'staged',False):
            from ja_final import note_check
            note_check(line,pcm,origin,sense,wh,prob,case)
            if not case and 'としては' in sense:
                from ja_turn_scope import words
                words(line,getattr(rec,'wh_words',{}))
            return line
        # Keep live work bounded. If the faster model already has this
        # request, only add a third, larger listener with genuine headroom.
        slack=rec.budget(line.start) if not rec.whisper and getattr(rec,'budget',None) else 0.
        from ja_pending import priority
        rich=not case and ((slack>8.5 and len(line.text)>=7) or (slack>5.5 and priority(line.text)>=3))
        if case in ('temperature_quote','reported_claim') and slack>6.2:rich=True
        question=None
        if not rec.whisper and not case and slack>=14 and getattr(line,'traces',None) and mb()>=(3420 if getattr(rec.second,'model',None) else 4790):
            # The same reader has at most two spare queue positions for
            # time-supported passages far enough ahead of playback.
            from ja_live_clause import likely
            if likely(line.text,sense) or re.search(r'(?:待って|やめて|見て|ちょっと){2,4}みたいな',sense):
                question=rec.second.ask(pcm,priority=True)
        if not question and (rec.whisper or not turn or rich and mb()>=7300):question=rec.second.ask(pcm)
        if rec.whisper:
            if question:
                if conflict(line.text,sense,wh if prob>=.74 else '',getattr(turn,'text',''),question):
                    line.reason='수치 확인 필요'
                    return line
                chosen=None
                if case in ('temperature_quote','reported_claim') and turn:
                    from ja_variants import heard
                    chosen=heard(case,line,sense,wh,prob,turn,question)
                if not chosen:chosen=select(line,sense,wh,prob,question,case)
                if chosen and (not chosen[1] or line.reason=='청취 불명'):
                    rec.second.good+=1
                    mark('confirmed',rec.second.good)
                    return Line(line.start,line.end,chosen[0],chosen[1],wh,line.score)
            if turn and not case:
                if origin is not None and getattr(line,'traces',None):
                    from ja_final import note_check
                    from ja_shared_span import find,restore as place
                    note_check(line,pcm,origin,sense,wh,prob,case)
                    fresh=find(line,turn,wh,prob,question or '',getattr(rec,'source_terms',()))
                    if fresh and not getattr(line,'dialogue_partial',None):return place(fresh,line)
                from ja_overlap import compare
                from ja_rescore import restore
                part=compare(line,sense,wh,prob,turn,question or '') or restore(line,sense,wh,prob,turn,question or '')
                if part:return Line(line.start,line.end,*part,wh,line.score)
            if getattr(line,'dialogue_partial',None):
                return Line(line.start,line.end,*line.dialogue_partial,wh,line.score)
            if not case and question and origin is not None and line.reason=='청취 불명':
                from ja_live_clause import accurate
                piece=accurate(rec,line,pcm,origin,sense,wh,prob,question,turn)
                if piece:return piece
        else:future=question
    if not rec.whisper and (future or pending or turn):
        if not case and line.reason=='청취 불명' and line.end-line.start>=3.65 and len(line.text)>=9:
            from ja_final import note_check
            note_check(line,pcm,origin,sense,wh,prob,case)
        line.later=(pending,sense)
        line.supplement=(future,wh,prob,case)
        if future and not case and getattr(line,'traces',None) and getattr(line,'replay',None):
            from ja_live_clause import arm
            arm(rec,line,pcm,rec.budget(line.start) if getattr(rec,'budget',None) else 0.)
    return line
