"""Optional local acceleration for the Windows study worker.
Only process-local library handles are used. Fail closed to the CPU path.
"""
import os,ctypes,hashlib,threading,time,atexit
from pathlib import Path

ROOT=Path(os.environ.get('LOCALAPPDATA',''))/'Teureum'
CUDA={"cublasLt64_12.dll":[674667520,"b199d1ff892a81b7fd3d57ba1781549609b41500b36008fef326038393ad46c7"],"cublas64_12.dll":[113716224,"9513540e4ec4c51ee9e7304138c2cc255c29a8c181f9e80c38efa25738becd99"]}
_loaded=[]
_lock=threading.RLock()
_blocked=False
_running={'asr':'','mt':''}
def mark(key,val):
    with _lock:
        if key in ('mt','asr') and val and val!=_running.get(key):
            # Retain only bounded device labels and counts. No subtitle,
            # input file, job number or speaker information is logged.
            old=_running.get(key,'')
            if old:
                _running.setdefault(key+'_first',old)
                _running[key+'_changes']=1+_running.get(key+'_changes',0)
        _running[key]=val
def status():
    with _lock:return dict(_running)

_api=None
_cached_time=0.
_cached_device=(0,100)
def _unload():
    global _api
    if _api is not None:
        _api.nvmlShutdown()
        _api=None
def gpu():
    """Return free MiB and utilization on a single, known NVIDIA device."""
    if os.name!='nt' or os.environ.get('TEUREUM_CPU')=='1':return (0,100)
    try:
        global _api,_cached_time,_cached_device
        with _lock:
            if _api is None:
                api=ctypes.WinDLL(str(Path(os.environ['WINDIR'])/'System32/nvml.dll'))
                if api.nvmlInit_v2():return (0,100)
                atexit.register(_unload)
                _api=api
            elif time.monotonic()-_cached_time<.25:return _cached_device
            api=_api
            if api is not None:
                count=ctypes.c_uint()
                if api.nvmlDeviceGetCount_v2(ctypes.byref(count)) or count.value!=1:return 0,100
                device=ctypes.c_void_p()
                if api.nvmlDeviceGetHandleByIndex_v2(0,ctypes.byref(device)):return 0,100
                mem=(ctypes.c_uint64*3)()
                util=(ctypes.c_uint*2)()
                if api.nvmlDeviceGetMemoryInfo(device,ctypes.byref(mem)):return 0,100
                if api.nvmlDeviceGetUtilizationRates(device,ctypes.byref(util)):return 0,100
                _cached_device=(int(mem[1]//1048576),int(util[0]))
                _cached_time=time.monotonic()
                return _cached_device
            return 0,100
    except (OSError,AttributeError,KeyError,ValueError):return (0,100)

def can_listen():
    if _blocked or not (ROOT/'study4-cu12/cublas64_12.dll').is_file():return False
    free,busy=gpu()
    return free>3480 and busy<88

def prepare_cuda():
    global _blocked
    if _loaded:return True
    if not can_listen():return False
    # No DLL search path changes, other applications or downloads. Never
    # load a mismatched driver helper. The large reads run off the UI path.
    try:
        paths=[]
        for name,(size,digest) in CUDA.items():
            p=ROOT/'study4-cu12'/name
            if p.stat().st_size!=size or p.is_symlink():raise ValueError('cuda')
            with p.open('rb') as f:
                if hashlib.file_digest(f,'sha256').hexdigest()!=digest:raise ValueError('cuda')
            paths.append(p)
        with _lock:
            if not _loaded:_loaded.extend([ctypes.WinDLL(str(p)) for p in paths])
        return True
    except (OSError,AttributeError,ValueError):
        _blocked=True
        return False

class Speech:
    """One Whisper engine per worker. Replay a failed GPU block on CPU."""
    def __init__(self,path,threads):
        self.path=path
        self.threads=threads
        self.accelerated=False
        if prepare_cuda():
            try:
                self.model=self.new(True)
                self.accelerated=True
            except (RuntimeError,OSError,MemoryError,ValueError):pass
        if not self.accelerated:self.model=self.new(False)
    def new(self,cuda):
        from faster_whisper import WhisperModel
        return WhisperModel(self.path,device='cuda' if cuda else 'cpu',
            compute_type='float16' if cuda else 'int8',cpu_threads=2 if cuda else self.threads,
            local_files_only=True)
    def transcribe(self,*a,**kw):
        if self.accelerated and gpu()[0]<590:
            self.model=None
            self.accelerated=False
            self.model=self.new(False)
        try:
            rows,info=self.model.transcribe(*a,**kw)
            results=list(rows)
            mark('asr','GPU' if self.accelerated else 'CPU')
            return results,info
        except (RuntimeError,OSError,MemoryError,ValueError):
            if not self.accelerated:raise
        self.model=None
        self.accelerated=False
        self.model=self.new(False)
        return self.transcribe(*a,**kw)


# When a GPU is busy, do not let a full Turbo decode take multiple
# playback windows to finish. A compact local model can compare the same
# audio with word timings. It is never used in place of full-file Turbo.
LIGHT=Path.home()/'.cache/huggingface/hub/models--Systran--faster-whisper-small/snapshots/536b0662742c02347bc0e980a01041f333bce120'
LIGHT_FILES={
    'config.json':(2370,'b55496ac7940a7ae47d2c01eab40edfd8701feec1229d9cce3b40014383fb828'),
    'model.bin':(483546902,'3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671'),
    'tokenizer.json':(2203239,'fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab'),
    'vocabulary.txt':(459861,'34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913'),
}
_check_lock=threading.RLock()
_seen=None
def verified(d,expected):
    global _seen
    try:
        if not d.is_absolute() or d.resolve()!=d:return False
        with _check_lock:
            stats=[]
            for name,(size,sha) in expected.items():
                p=d/name
                st=p.stat()
                if st.st_size!=size or p.resolve()!=p or not p.is_file():return False
                stats.append((str(p),st.st_ino,size,st.st_mtime_ns,sha))
            if _seen==stats:return True
            for path,ino,size,mt,sha in stats:
                with open(path,"rb") as stream:
                    if hashlib.file_digest(stream,'sha256').hexdigest()!=sha:return False
                st=Path(path).stat()
                if (st.st_ino,st.st_size,st.st_mtime_ns)!=(ino,size,mt):return False
            _seen=stats
            return bool(_seen)
    except (OSError,ValueError,RuntimeError,AttributeError):return False

def light(threads=3):
    if verified(LIGHT,LIGHT_FILES):
        from faster_whisper import WhisperModel
        return WhisperModel(str(LIGHT),device='cpu',compute_type='int8',cpu_threads=threads,local_files_only=True)

def live(cfg,free):
    if free>=3550 and can_listen():
        model=Speech(cfg['quality'],5)
        return model,False
    if free>=2220:
        try:model=light()
        except (OSError,RuntimeError,ValueError,MemoryError):model=None
        if model is not None:return model,True
    if free>=8200:return Speech(cfg['quality'],4),False
    return None,False
