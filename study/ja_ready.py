"""Load the independent CTC reader while the main models start up.
Failure only drops the optional preload. The original checked-in path
is still usable for live playback and for the full-file comparison."""
from pathlib import Path
import hashlib,os
BAD=(RuntimeError,ValueError,OSError,ImportError,MemoryError)

def acquire(rec,factory):
    task=getattr(rec,'ctc_warm',None)
    if task is not None:
        rec.ctc_warm=None
        if not task.cancelled():
            try:
                result=task.result()
                if result is not None:return result
            except BAD:pass
    return factory(rec.root)

def prepare(pool,root,free,accelerated):
    # No extra memory commitment on a busy machine. Both readers may
    # briefly keep their original weights during model initialization.
    if free<(6272 if accelerated else 3620)*1048576 or (os.cpu_count() or 1)<6:return
    if os.environ.get("TEUREUM_PRELOAD_CTC")=="0":return
    return pool.submit(local,root)

SIZE=239039224
SHA='f2fdcc5b04e3c315cf9262a38bad2f312402bab75a4eafee5ce783f90114159c'
TAGS='f449eb28dc567533d7fa59be34e2abca8784f771850c78a47fb731a31429a1dc'
CACHE='sense-c71f0ce-v132.ort'

def checked(path,size,digest):
    try:
        if not path.is_absolute() or path.resolve()!=path or path.stat().st_size!=size:return False
        with path.open('rb') as f:
            return hashlib.file_digest(f,'sha256').hexdigest()==digest
    except (OSError,ValueError,RuntimeError,AttributeError):return False

def local(root):
    import sherpa_onnx
    d=root/'models'/'sense'
    asset=d/CACHE
    try:
        if (sherpa_onnx.__version__=='2.0.4' and str(sherpa_onnx.onnxruntime_version)=='1.28.2'
            and checked(d/'tokens.txt',315894,TAGS) and checked(asset,SIZE,SHA)):
            return sherpa_onnx.OfflineRecognizer.from_sense_voice(model=str(asset),
                   tokens=str(d/'tokens.txt'),language='ja',num_threads=3,use_itn=True)
    except BAD:pass
    from ja_voice import make_sense
    return make_sense(root)