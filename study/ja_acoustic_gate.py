"""A *second view* of SenseVoice, never a new speech recognizer vote.
Bounded CPU-only acoustic alignment for both file and live playback. A valid match cannot
by itself replace a single word. Version or memory mismatch disables it.
"""
import os,sys
import numpy as np,hashlib
from ja_ready import checked,CACHE,SHA,SIZE,TAGS
from ja_quick import MODULE,PINS
from pathlib import Path
import importlib.util
import onnxruntime as ort
import threading
from functools import lru_cache
_front=threading.Lock()
def frontend(root):
    with _front:return _frontend(root)
@lru_cache(maxsize=1)
def _frontend(root):
    d=root/'study4-turn-124'
    for p,pin in PINS.items():
        if not checked(d/p,*pin):raise ValueError('feature extension')
    cached=sys.modules.get('_kaldi_native_fbank')
    if cached:
        if Path(cached.__file__).resolve()!=(d/MODULE).resolve():raise ValueError('library location')
        return cached
    spec=importlib.util.spec_from_file_location('_kaldi_native_fbank',d/MODULE)
    if not spec or not spec.loader:raise ValueError('library')
    fb=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fb)
    sys.modules.setdefault('_kaldi_native_fbank',fb)
    return fb
def graph(root,n=3):
    d=root/'models'/'sense'
    if not checked(d/CACHE,SIZE,SHA) or not checked(d/'tokens.txt',315894,TAGS):raise ValueError("digest")
    so=ort.SessionOptions()
    so.inter_op_num_threads=1
    so.intra_op_num_threads=n
    so.add_session_config_entry('session.intra_op.allow_spinning','0')
    so.add_session_config_entry('session.inter_op.allow_spinning','0')
    so.graph_optimization_level=ort.GraphOptimizationLevel.ORT_DISABLE_ALL
    so.log_severity_level=3
    return ort.InferenceSession(str(d/CACHE),sess_options=so,providers=['CPUExecutionProvider'])

def features(fb,pcm):
    opt=fb.FbankOptions()
    opt.frame_opts.samp_freq=16000
    opt.frame_opts.snip_edges=True
    opt.frame_opts.dither=0.
    opt.frame_opts.remove_dc_offset=True
    opt.frame_opts.preemph_coeff=.97
    opt.frame_opts.window_type='hamming'
    opt.mel_opts.num_bins=80
    opt.mel_opts.low_freq=20.
    opt.mel_opts.high_freq=0.
    bank=fb.OnlineFbank(opt)
    bank.accept_waveform(16000,np.ascontiguousarray(pcm,dtype=np.float32)*32768.)
    bank.input_finished()
    n=bank.num_frames_ready
    if n<12 or n>2200:raise ValueError("frame count")
    feats=np.stack([bank.get_frame(i) for i in range(n)]).astype('float32',copy=False)
    idx=np.arange(0,n,6)[:,None]+np.arange(-3,4)[None,:]
    return np.ascontiguousarray(feats[np.clip(idx,0,n-1)].reshape(-1,560))
def projection(root,workers=3):
    fb=frontend(root)
    sess=graph(root,workers)
    tags=sess.get_modelmeta().custom_metadata_map
    if (tags["lfr_window_size"],tags["lfr_window_shift"],tags["lang_ja"],tags["with_itn"],tags["normalize_samples"])!=("7","6","11","14","0"):raise ValueError("version")
    neg=np.fromstring(tags['neg_mean'],sep=',',dtype=np.float32)
    mul=np.fromstring(tags['inv_stddev'],sep=',',dtype=np.float32)
    if len(neg)!=560 or len(mul)!=560:raise ValueError('settings')
    tok={int(i):t for t,i in (s.rsplit(' ',1) for s in (root/'models/sense/tokens.txt').read_text('utf8').splitlines() if s)}
    if len(tok)!=25055:raise ValueError('vocabulary')
    def score(pcm):
        x=(features(fb,pcm)+neg)*mul
        inp={'x':x[None],'x_length':np.array([len(x)],np.int32),'language':np.array([11],np.int32),'text_norm':np.array([14],np.int32)}
        y=sess.run(None,inp)[0][0]
        return y
    return tok,score
def pick(y,k=18):
    idx=np.argpartition(-y,k,axis=1)[:,:k]
    idx=np.take_along_axis(idx,np.take_along_axis(-y,idx,axis=1).argsort(axis=1),axis=1)
    logits=np.take_along_axis(y,idx,axis=1)
    norm=y.max(1)[:,None]
    logZ=norm+np.log(np.exp(y-norm).sum(1,keepdims=True))
    return idx.astype(np.int16),np.asarray(logits-logZ,np.float32),np.asarray(y[:,0:1]-logZ,np.float32)
from dataclasses import dataclass
import math,statistics
@dataclass(frozen=True)
class PathScore:
    start:float
    end:float
    times:tuple
    penalty:float
    focus:float
    confidence:float
    lost:int

def trace(idx,logp,blank,tok,word,lo,hi,leeway=.50):
    """Viterbi on the original frame distribution, not a transcript
    similarity check. Repeated labels require a separating blank.
    The path may start or end inside a crop. Between the two boundaries
    it cannot replace a word by a silent gap or skip a transcribed word."""
    if not 3<=len(word)<=62 or not 0<=lo<hi<=12:return
    if not (idx.ndim==logp.ndim==2 and idx.shape==logp.shape and 0<len(idx)<=211
            and blank.shape==(len(idx),1) and np.isfinite(logp).all() and np.isfinite(blank).all()):return
    f=max(0,math.ceil((lo-leeway)*100/6-1e-7))
    h=min(len(idx),round((hi+leeway)*100/6)+1)
    if h-f<len(word) or h<=0:return
    ids=idx[f:h];prob=logp[f:h];width=2*len(word)+1
    blank_cost=np.maximum(-18.,blank[f:h,0])
    quality=np.full((h-f,width),-1.e6,np.float32)
    byword={}
    for n,sym in enumerate(word):byword.setdefault(sym,[]).append(1+n*2)
    nil={'','▁',' ','。','、','，',',','.','!','！'}
    for ti in range(h-f):
        for k in range(min(18,len(ids[ti]))):
            val=prob[ti,k]
            if val<prob[ti,0]-5.25:break
            s=tok.get(int(ids[ti,k]),'')
            if s in nil:
                blank_cost[ti]=max(blank_cost[ti],val)
            elif s in byword:
                quality[ti,byword[s]]=val
    quality[:,::2]=blank_cost[:,None]
    quality-=prob[:,0,None]
    quality[:,0]=0.
    # Path cost is relative to the unconstrained top emission. Whitespace
    # and punctuation can coincide with a blank but cannot score a word.
    starts=[0. if abs(.06*(f+i)-lo)<=leeway+1.e-8 else -1.e6 for i in range(h-f)]
    quality[:,0]=np.asarray(starts)
    quality[:,1]+=np.asarray(starts)
    skip=np.zeros(width,bool)
    skip[3::2]=[a!=b for a,b in zip(word,word[1:])]
    last=np.full(width,-1.e6,np.float32)
    last[0]=0.
    paths=np.zeros((h-f,width),np.int8)
    fin=[]
    for i,t in enumerate(quality):
        one=np.r_[-1.e6,last[:-1]]
        two=np.where(skip,np.r_[-1.e6,-1.e6,last[:-2]],-1.e6)
        candidates=np.stack((last,one,two))
        paths[i,:]=np.argmax(candidates,axis=0)
        last=np.maximum(np.maximum(last,one),two)+t
        if abs(.06*(i+f)-hi)<=leeway:fin.append((float(last[-2]),i))
    if not fin:return
    sc,last_frame=max(fin,key=lambda p:(p[0],-abs((p[1]+f)*.06-hi)))
    if sc<=-50:return
    positions=[[] for _ in word]
    col=width-2
    for i in range(last_frame,-1,-1):
        if not col:break
        if col%2:positions[col//2].append(i)
        col-=int(paths[i,col])
    if col or not all(positions):return
    stamps=tuple(round((f+j[-1])*.06,4) for j in positions)
    costs=[float(-max(quality[t,1+i*2] for t in path)) for i,path in enumerate(positions)]
    ll=[float(max(quality[t,1+i*2]+prob[t,0] for t in path)) for i,path in enumerate(positions)]
    return PathScore(stamps[0],stamps[-1],stamps,round(-sc,4),round(max(costs),4),round(sum(ll)/len(ll),4),sum(t>.25 for t in costs))

def acceptable(p):
    if (not p or not p.times or p.start!=p.times[0] or p.end!=p.times[-1] or
            not 0<=p.start<p.end<=12 or not 0<=p.lost<=len(p.times) or p.penalty<-.001 or p.focus<-.001):return False
    n=len(p.times)
    return (p.penalty<=max(1.,.22*n) and p.focus<=1.80 and p.confidence>=-.55
        and p.lost<=max(1,int(.17*n)) and all(0<=y-x<=.86 for x,y in zip(p.times,p.times[1:])))

def measure(pcm,reader):
    tok,model=reader
    if not 2<=len(pcm)/16000<=11 or pcm.dtype!=np.float32 or pcm.ndim!=1 or not np.isfinite(pcm).all():return
    y=model(pcm)
    if y.ndim!=2 or not 30<=len(y)<=190 or y.shape[1]!=25055:return
    tags=[tok[int(v)] for v in y[:4].argmax(1)]
    if tags[0]!='<|ja|>' or tags[2]!='<|Speech|>' or tags[3]!='<|withitn|>':return
    return tok,pick(y[4:])

def audited(frames,candidate,start,stop,marks):
    if not frames or not 6<=len(candidate)<=62 or len(marks)!=len(candidate):return
    tok,emissions=frames
    best=trace(*emissions,tok,candidate,start,stop)
    if not acceptable(best) or abs(best.start-start)>.44 or abs(best.end-stop)>.44:return
    ds=[abs(u-v) for u,v in zip(marks,best.times,strict=True) if u is not None]
    if not ds or max(ds)>.59 or statistics.median(ds)>.32:return
    return best

def verify_projection(pcm,candidate,start,stop,marks,reader):
    return audited(measure(pcm,reader),candidate,start,stop,marks)

class Review:
    def __init__(self,root,terms):
        self.root=root
        self.terms=terms
        self.engine=None
        self.blocked=(sys.version_info[:2]!=(3,12) or getattr(ort,'__version__','')!='1.32.0' or
                     os.environ.get('TEUREUM_WAVE_CHECK')=='0')
        self.scored=0
        self.ok=0
    def close(self):
        self.engine=None
    def examine(self,line,data):
        if self.blocked or line.reason!='청취 불명' or not getattr(line,'replay',None):return
        try:
            from ja_matched_clause import plan,select
            from ja_accel import mark
            from ja_listen import mb
            proof=line.replay
            if len(data)!=proof[1] or proof[-1] or hashlib.sha256(memoryview(data)).digest()!=proof[2]:return
            c=plan(line,self.terms)
            if c is None or mb()<(2240 if self.engine else 3690):return
            if self.engine is None:
                self.engine=projection(self.root)
                if mb()<2100:self.engine=None;return
            p=verify_projection(data,c.focus,c.anchor[0],c.anchor[-1],c.anchor,self.engine)
            self.scored+=1
            mark('acoustic_checks',self.scored)
            if p and plan(line,self.terms)==c:
                answer=select(line,c,p,self.terms)
                if answer:
                    line.frame_match=(line.start,line.end,line.text,proof[2],c,answer)
                    self.ok+=1
                    mark('acoustic_matches',self.ok)
        except Exception:
            # Native ONNX errors can have provider-specific base classes.
            # The original held line remains intact, even on this path.
            from ja_accel import mark
            mark('acoustic_unavailable',True)
            self.blocked=True
            self.close()
