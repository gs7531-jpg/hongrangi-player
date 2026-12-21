"""Local, optional second reading. Translate one cue and reject spurious outputs.
Do not place the initial subtitle on the critical path of a GPU load."""
import sys,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,TimeoutError
from ja_accel import gpu,mark,status
import re
_POLITE=re.compile(r'(?:です(?:か|ね|よ|し|けど|が)?|ます(?:か|ね|よ|し|けど|が)?|ません(?:か|ね|でした|でしたか)?|ました(?:か|よ|ね)?|でした(?:か|ね|よ)?|でしょう(?:か|ね)?|ください(?:ませんか)?|ございます|なさいませ)(?:[。?!？！、…]*)$')
_PLAIN=re.compile(r'(?:だよね|じゃん|たの|だね|ありがとうね|ごめんね|だった|だよ|だな|ちゃった|ったよ|んだ|んだろ|んじゃない|ってば|んだよ|てる|してよ|かな|かも|のよ|だろう|よ|てくれ|して|のさ|んだって|なの|だっけ|だろ|けど|よう|くれる|てもいい|んじゃないの|でしょうよ|ってこと|つもり|だぞ|んだぞ|わけじゃない|らしいね|ないで|待って|ちょっと|なんだね|たいな|みたいな|そうだね|だって|してた|だったの|よね|みたいだ|ないの|てね|だ|んだけど)(?:[。?!？！、…]*)$')
def register(src):
    if _POLITE.search(src):return 1
    if _PLAIN.search(src) and not re.search('ございます|ますが|ですが|ですから|いただ|でした|ください|くださ|でしょう|します|おっしゃ',src):return -1
    return 0
def prompt(src,prev=''):
    # One line is translated. No surrounding captions are requested as output.
    form=register(src)
    style='保留敬语，采用自然的韩语礼貌口语(해요체)。' if form>0 else '朋友之间的非敬语口语(반말)，不用요、습니다。' if form<0 else '保持原文的礼貌程度和口吻。'
    guide='忠实保留原意、否定、时态、条件、施受关系、人名和数值。用地道、简明的韩语，不补充说话人和省略的内容。'
    context=('\n3. 仅供理解，不翻译的上一句：'+prev[-66:]) if prev else ''
    return ('请将以下日语影视对白翻译成韩语，并且严格遵循所有约束要求。\n\n〖源文〗\n'+src+
            '\n\n〖约束要求〗\n1. 〖硬性要求〗'+guide+'\n2. 〖注意〗'+style+context+'\n\n只输出译文，不要有任何额外说明。')
def decode(model,request,limit,until=0.):
    # The published Qwen3.5 template with enable_thinking=False. Keep the
    # tokens here explicit since this binding's chat helper omits that flag.
    text='<|im_start|>user\n'+request+'<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'
    tokens=model.tokenize(text.encode('utf-8'),add_bos=False,special=True)
    if len(tokens)+limit>model.n_ctx():return ''
    flags={}
    if until:
        # The binding also returns 'stop' for outputs truncated by a
        # stopping callback. Discard the whole translation after timeout.
        if time.monotonic()>=until:return ''
        flags['stopping_criteria']=lambda ids,scores: time.monotonic()>=until
    r=model.create_completion(prompt=tokens,max_tokens=limit,temperature=0,repeat_penalty=1.0,
                              stop=['<|im_end|>','<|endoftext|>'],**flags)['choices'][0]
    if until and time.monotonic()>=until:return ''
    if r['finish_reason']!='stop':return ''
    return r['text'].strip()

def safe(t):
    return not re.search(r'[\n\r<>{}＜＞\\]|\|im_|〖|〗|[\x00-\x1f]',t)
def prompt_context(src,prev):
    # Restrict history to a trusted single previous utterance, and only
    # when Japanese drops a subject or begins with a reference / connective.
    if not prev or not safe(prev) or len(prev)>84 or '…' in prev:return ''
    if not re.search(r'[ぁ-ゖ]',prev):return ''
    if re.match('^(?:えっと|で、?|それ|あれ|そっち|あっち|あの人|この|その|あの|でも|やっぱ|じゃあ|だったら|もう|あと|だから|いや|そう|なら|今度|今も|そこ|だけど|どうして|どういう|なんで|それなら|そしたら|すると|別に|なに|何|だから|だからさ)',src) or re.search('言われ|してもら|ってこと|なきゃ|なかったら|そういう|助かった|お願い|のこと|もらって|てくれた|てくれない|どうした|いいんだ|知らない|聞いて|できなく',src):
        return prev
    return ''
def clean_result(t):
    from ja_spelling import foreign_script
    if not t or foreign_script(t) or not safe(t) or not t or re.search(r'한국어[:：]|(?:해석|참고|번역문|번역|답변|주석|직역)\s*[:：]|https?://|\[.*\]',t):return ''
    return t.strip()

class Local:
    def __init__(self,root,precise):
        self.root=root
        self.precise=precise
        self.export=False
        self.pool=None
        self.future=None
        self.pending=None
        self.model=None
        self.big=False
        self.wide=False
        self.started=False
        self.off=False
        self.lag=0.
        self.degraded=False
        self.cpu_queue=None
        self.cpu_job=None
    def start(self,listen=False):
        if self.started:return
        self.started=True
        from ja_pipeline import available
        free,busy=gpu()
        reserve=2600 if listen and not status()['asr'] else 0
        base=self.root/'study4-llama-036-vk'
        d=self.root/'models/index-645939f/Index-Translate-9B.Q4_K_M.gguf'
        ram=available()//1048576
        try:exists=d.is_file() and d.stat().st_size==5780090304
        except OSError:exists=False
        # Reserve host RAM for decoding and for other applications. Slow
        # CPU decoding is exclusively a file export choice, never live.
        accel=(busy<88 and free>=3700+reserve and ram>=3300 and
               (base/'llama_cpp/lib/ggml-vulkan.dll').is_file())
        self.big=bool(accel and free>6940+reserve and ram>8300 and exists)
        if self.big and ram>=10150 and free>=8550+reserve:
            from ja_window import locate
            self.wide=bool(locate(self.root))
            if self.wide:self.big=True
        if (not self.big and self.precise and self.export and exists and
                ram>(13900 if listen else 11500) and
                (self.root/'study3-llama-036/llama_cpp/__init__.py').is_file()):
            self.big=True
            return
        if not accel:return
        self.pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix='jako')
        self.future=self.pool.submit(self.load,base,self.big)
    def load(self,base,big):
        if self.off:return False
        from ja_pipeline import available
        if self.pool and (gpu()[0]<(6670 if big else 3060) or available()<(6100 if big else 2750)*1048576):
            self.big=False
            return False
        d=self.root/('models/index-645939f/Index-Translate-9B.Q4_K_M.gguf' if big else
                   'models/index-3a0eca6/Index-Translate-2B.Q5_K_M.gguf')
        acc=self.pool is not None
        if not d.is_file() or d.stat().st_size!=(5780090304 if big else 1454787072):return False
        if not (base/'llama_cpp/__init__.py').is_file():return False
        sys.path.insert(0,str(base))
        try:
            import llama_cpp
        finally:sys.path.remove(str(base))
        if llama_cpp.__version__!='0.3.36' or Path(llama_cpp.__file__).parent.parent!=base:return False
        if acc and not llama_cpp.llama_supports_gpu_offload():return False
        if self.wide and big and acc:
            from ja_window import open_local
            self.model=open_local(llama_cpp,self.root)
            if self.model is not None:return True
            self.wide=False
            if gpu()[0]<6810 or available()<6520*1048576:return False
        self.model=llama_cpp.Llama(model_path=str(d),n_gpu_layers=-1 if acc else 0,
            n_threads=3 if acc else 5,n_threads_batch=4 if acc else 5,n_ctx=768 if acc else 1024,
            n_batch=128 if acc else 256,n_ubatch=128 if acc else 256,seed=53,verbose=False)
        return True
    def ask(self,src,prev,until=0.,after=''):
        if self.model is None:return ''
        if self.big and not self.pool and self.export:
            from ja_pipeline import available
            if available()<1900*1048576:
                self.release()
                return ''
        if self.pool and not self.degraded:
            from ja_pipeline import available
            if gpu()[0]<1070 or available()<1520*1048576:
                self.release()
                return ''
        limit=min(156,32+len(src)*3)
        if self.wide and self.big and self.pool:
            from ja_window import ask
            mark('mt','12B GPU')
            return ask(self.model,src,prev,after,until)
        if self.big:
            answer=decode(self.model,prompt(src,prev),limit)
        else:
            request='请把下面的日语对话翻译成自然简洁的韩语字幕。注意保留原文的人名、指代、否定、时态和礼貌程度。只输出译文，不要解释。\n\n'+src
            answer=decode(self.model,request,limit,until) if until else decode(self.model,request,limit)
        mark('mt',('9B' if self.big else '2B')+(' GPU' if self.pool else ' CPU'))
        return clean_result(answer)
    def release(self):
        if self.model is not None:
            self.model.close()
            self.model=None
        self.off=True
        self.degraded=True
        self.wide=False
        self.big=False
        mark('mt','CPU')
    def fast_cpu(self,src,prev,until):
        # Owner thread only. Never attempt GPU selection from this path.
        from ja_pipeline import available
        try:
            if self.off or time.monotonic()>=until:return ''
            if self.model is None:
                if available()<3700*1048576:return ''
                if not self.load(self.root/'study3-llama-036',False):
                    self.off=True
                    return ''
            if time.monotonic()>=until or available()<1950*1048576:return ''
            return self.ask(src,prev,until)
        except (ImportError,RuntimeError,MemoryError,ValueError,TypeError,OSError,AttributeError,IndexError,KeyError):
            self.release()
            return ''
    def bounded(self,src,prev):
        from ja_pipeline import available
        if self.cpu_job is not None and not self.cpu_job.done():return ''
        seconds=min(1.25,max(0.,(self.lag-3.5)*.34))
        if seconds<.3 or available()<(2580 if self.model else 4350)*1048576:return ''
        if self.cpu_queue is None:
            self.cpu_queue=ThreadPoolExecutor(max_workers=1,thread_name_prefix='jako-live')
        until=time.monotonic()+seconds
        job=self.cpu_queue.submit(self.fast_cpu,src,prev,until)
        self.cpu_job=job
        try:
            output=job.result(timeout=max(0.,until-time.monotonic()))
        except TimeoutError:return ''
        return output if time.monotonic()<until else ''
    def suggest(self,src,prev='',after=''):
        if self.off or not src or len(src)>115 or not safe(src):return ''
        if not self.started:self.start()
        try:
            if self.pool is None:
                if not self.precise and not self.export:return self.bounded(src,prev)
                from ja_pipeline import available
                if self.model is None:
                    if available()<2400*1048576:return ''
                    if self.big and (not self.export or not self.precise or available()<9800*1048576):
                        self.big=False
                        prev=''
                    if not self.load(self.root/'study3-llama-036',self.big):
                        self.off=True
                        return ''
                return self.ask(src,prev)
            # The file export and compare paths always wait for completion.
            # Playing now: allow at most one request at a time, discard late
            # results. No earlier request can be used for a later cue.
            if not self.precise and (self.lag<1.45 or not self.future.done()):return ''
            if not self.future.result():
                self.off=True
                return ''
            if self.pending is not None and not self.pending.done():return ''
            timeout=min(1.15,max(.05,self.lag-1.35))
            if self.wide:
                deadline=0. if self.precise else time.monotonic()+timeout
                self.pending=self.pool.submit(self.ask,src,prev,deadline,after)
            else:self.pending=self.pool.submit(self.ask,src,prev)
            if self.precise:return self.pending.result()
            return self.pending.result(timeout=timeout)
        except TimeoutError:return ''
        except (ImportError,RuntimeError,MemoryError,ValueError,TypeError,OSError,AttributeError,IndexError,KeyError):
            self.release()
            return ''
    def close(self):
        if self.cpu_queue is not None:
            self.cpu_queue.shutdown(wait=True,cancel_futures=True)
            self.cpu_job=None
            self.cpu_queue=None
        if self.pool is not None:self.pool.shutdown(wait=True,cancel_futures=True)
        if self.model is not None:
            self.model.close()
            self.model=None
        self.pool=None
        self.off=True
