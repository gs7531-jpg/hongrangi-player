"""Bounded, in-process rechecks of held cues when hardware is busy.
Only short slices of the selected media are held, never written to disk.
A Future is permanently tied to its own slice. The foreground never sleeps."""
from concurrent.futures import Future,ThreadPoolExecutor,InvalidStateError
from threading import RLock
import re
from ja_accel import mark

def priority(text,case=''):
    if case:return 5
    if re.search(r'借り|貸し|保証|保障|[0-9一二三四五六七八九十百千万]+[時間秒分円月日台度名枚歩歳]|[有無][料償]|第.志望',text):return 4
    if re.search('ない|無理|払|費用|時間|お金|必要|いけな|だめ|ません|なくて|もら|いただ|頂い|以[上降内下外]|だけ|しか',text):return 3
    if len(text)>=11:return 2
    if len(text)>=6:return 1
    return 0

class Deferred:
    """One decoding thread. Ordered by risk then arrival, up to eight
    pending slices (at most 8 x 11s x 16 kHz x float32 = 5.4 MiB).
    A low-memory defer is retried from the normal progress heartbeat."""
    def __init__(self,owner):
        self.owner=owner
        self.pending=[]
        self.lock=RLock()
        self.pool=None
        self.closed=False
        self.busy=False
        self.sequence=0
        self.primed=False
        self.held=0
        self.retried=0
        self.missed=0

    def queued(self):
        with self.lock:return len(self.pending)

    def free(self):
        from ja_listen import mb
        return mb()>=(1470 if self.owner.decoder is not None else 3680)

    @staticmethod
    def resolve(f,value):
        try:
            if not f.done():f.set_result(value)
        except InvalidStateError:
            pass  # caller cancelled while the optional reader was finishing

    def expire(self,task):
        self.resolve(task[3],None)
        self.missed+=1
        mark('deferred_skip',self.missed)

    def prepare(self):
        with self.lock:
            if self.closed or not self.owner.enabled or self.busy or self.pool is not None or not self.free():return
            try:
                self.pool=ThreadPoolExecutor(1,thread_name_prefix='ja-turn')
                self.pool.submit(self.owner.warm)
            except (RuntimeError,OSError,MemoryError):pass

    def prime(self,sound):
        if not 11200<=len(sound)<=175200 or getattr(sound,"nbytes",704001)>704000:return
        with self.lock:
            if self.closed or not self.owner.enabled or self.busy or self.primed or not self.free():return
            try:
                self.primed=True
                if self.pool is None:self.pool=ThreadPoolExecutor(1,thread_name_prefix='ja-turn')
                self.pool.submit(self.owner.preread,sound.copy())
            except (RuntimeError,OSError,MemoryError):pass

    def ask(self,sound,rank,hint=''):
        if not 8500<=len(sound)<=176000 or getattr(sound,'nbytes',704001)>704000:return
        with self.lock:
            if self.closed or not self.owner.enabled:return
            try:audio=sound.copy()
            except (TypeError,MemoryError):return
            if getattr(audio,'nbytes',704001)>704000:return
            self.sequence+=1
            key=(int(rank),-self.sequence)
            if len(self.pending)>=8:
                self.pending.sort(key=lambda x:x[:2],reverse=True)
                if key<=self.pending[-1][:2]:
                    self.missed+=1
                    mark('deferred_skip',self.missed)
                    return
                self.expire(self.pending.pop())
            blocked=not self.free()
            f=Future()
            f.hint=hint
            self.pending.append((*key,audio,f,blocked))
            if blocked:
                self.held+=1
                mark('deferred',self.held)
            self.tick()
            return f

    def tick(self):
        with self.lock:
            if self.closed or self.busy or not self.pending:return
            if not self.owner.enabled:
                self.discard()
                return
            if not self.free():return
            self.busy=True
            try:
                if self.pool is None:self.pool=ThreadPoolExecutor(1,thread_name_prefix='ja-turn')
                self.pool.submit(self.work)
            except (RuntimeError,OSError,MemoryError):
                self.busy=False
                self.discard()

    def work(self):
        try:
            while True:
                with self.lock:
                    if not self.pending or not self.owner.enabled or not self.free():
                        self.busy=False
                        if not self.owner.enabled:self.discard()
                        return
                    self.pending.sort(key=lambda t:t[:2])
                    task=self.pending.pop()
                rank,order,sound,f,waiting=task
                if f.cancelled():continue
                try:
                    self.owner.waiting=False
                    v=self.owner.focused(sound,f.hint) if f.hint else self.owner.once(sound)
                except Exception:
                    self.resolve(f,None)
                    raise
                if v is None and self.owner.waiting:
                    with self.lock:
                        if len(self.pending)<8 and not self.closed:
                            self.pending.append((rank,order,sound,f,True))
                            if not waiting:
                                self.held+=1
                                mark('deferred',self.held)
                        else:self.expire(task)
                        self.busy=False
                    return
                if waiting and v is not None:
                    self.retried+=1
                    mark('deferred_ok',self.retried)
                self.resolve(f,v)
        except Exception:
            # An optional recognizer failure must never leave a Future
            # unresolved or terminate the required translation workers.
            with self.lock:
                self.owner.enabled=False
                self.busy=False
                self.discard()

    def discard(self):
        for pending in self.pending:self.expire(pending)
        self.pending.clear()

    def close(self):
        with self.lock:
            if self.closed:return
            self.tick()
            self.closed=True
        if self.pool is not None:self.pool.shutdown(wait=True)
        with self.lock:
            self.discard()
            self.pool=None

def join_first(ticket,job,key):
    """Give a held first cue the same exact-interval result as its siblings.
    A CPU-only model starts after the first yield. Never start a second
    job or block that yield, including on shutdown / early cancellation.
    The ticket only retains the result, never its source PCM."""
    if ticket is None or ticket.done():return
    def finish(source):
        value=None
        try:
            if source and not source.cancelled():
                answer=source.result()
                from ja_boundaries import Review
                if isinstance(answer,Review):
                    if key in answer.words:value={key:answer.get(key)}
                elif isinstance(answer,dict) and key in answer:
                    value={key:answer[key]}
        except Exception:pass
        Deferred.resolve(ticket,value)
    if job is None:finish(None)
    else:job.add_done_callback(finish)
