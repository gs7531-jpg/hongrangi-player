"""Single-stream TDT for low-latency corroboration of whole lines.
An optional local optimization for the CC BY 4.0 dialogue model (Study-4.md).
It is NOT another vote for a new wording. Only the live path uses it.
A disagreement always falls back to the standard sherpa-onnx reader."""
from types import SimpleNamespace
from pathlib import Path
import numpy as np
import onnxruntime as ort
import math,sys,os,re,importlib.util
from time import perf_counter as clock
def extract(fb,sound):
    opt=fb.FbankOptions()
    opt.frame_opts.samp_freq=16000
    opt.frame_opts.snip_edges=False
    opt.frame_opts.dither=0.
    opt.frame_opts.remove_dc_offset=False
    opt.frame_opts.preemph_coeff=.97
    opt.frame_opts.window_type='povey'
    opt.mel_opts.num_bins=80
    opt.mel_opts.low_freq=0.
    opt.mel_opts.high_freq=-400.
    opt.mel_opts.is_librosa=True
    opt.use_log_floor=False
    opt.eps=2.**-24
    bank=fb.OnlineFbank(opt)
    bank.accept_waveform(16000,np.asarray(sound,dtype=np.float32))
    bank.input_finished()
    n=bank.num_frames_ready
    if n<16 or n>1190:raise ValueError('duration')
    x=np.stack([bank.get_frame(i) for i in range(n)]).astype('float32',copy=False)
    x=x-x.mean(axis=0)
    rms=np.sqrt((x*x).sum(axis=0)/len(x))
    return np.ascontiguousarray((x/(rms+1e-5)).T[None],dtype=np.float32)
def reader_session(path,workers,mapped=False):
    opt=ort.SessionOptions()
    opt.inter_op_num_threads=1
    opt.intra_op_num_threads=workers
    opt.graph_optimization_level=ort.GraphOptimizationLevel.ORT_DISABLE_ALL
    opt.add_session_config_entry('session.intra_op.allow_spinning','0')
    if mapped:
        opt.add_session_config_entry('session.disable_prepacking','1')
        opt.add_session_config_entry('session.load_model_format','ORT')
        opt.add_session_config_entry('session.use_memory_mapped_ort_model','1')
        opt.add_session_config_entry('session.use_ort_model_bytes_for_initializers','1')
    return ort.InferenceSession(str(path),opt,providers=['CPUExecutionProvider'])
class Tdt:
    def __init__(self,fb,d,cache):
        self.fb=fb
        self.encoder=reader_session(cache,3,True)
        self.decoder=reader_session(d/'decoder.int8.onnx',1)
        self.join=reader_session(d/'joiner.int8.onnx',1)
        self.labels={}
        for s in (d/'tokens.txt').read_text('utf8').splitlines():
            token,n=s.rsplit(' ',1)
            self.labels[int(n)]=token.replace('▁',' ')
        if len(self.labels)!=3073 or self.labels[3072]!='<blk>':raise ValueError('tokens')
    def recur(self,y,h,c):
        z={'targets':np.array([[y]],dtype='int32'),'target_length':np.array([1],dtype='int32'),
             'states.1':h,'onnx::Slice_3':c}
        step,_,h1,c1=self.decoder.run(None,z)
        return step,h1,c1
    def decode(self,sound):
        start=clock()
        x=extract(self.fb,sound)
        fbank_done=clock()
        out,n=self.encoder.run(None,{'audio_signal':x,'length':np.array([x.shape[2]],dtype='int64')})
        enc_done=clock()
        features=np.ascontiguousarray(out[0].T)
        if n.shape!=(1,) or not (1<=n[0]<=len(features)<=160):raise ValueError('frames')
        zero=np.zeros((2,1,640),np.float32)
        step,h,c=self.recur(3072,zero,zero)
        marks=[];prob=[];words=[]
        pos=0;count=0
        for _ in range(int(n[0])*5):
            if pos>=n[0]:break
            row=self.join.run(None,{'encoder_outputs':features[pos][None,:,None],'decoder_outputs':step})[0].reshape(-1)
            if row.size!=3078 or not np.isfinite(row).all():raise ValueError('scores')
            scores=row[:3073]
            y=int(scores.argmax())
            jump=int(row[3073:].argmax())
            if y!=3072:
                if len(words)>=144:raise ValueError('runaway')
                words.append(self.labels[y])
                marks.append(pos*.08)
                prob.append(-math.log(float(np.exp(scores-scores[y]).sum(dtype=np.float64))))
                step,h,c=self.recur(y,h,c)
                count+=1
            if jump:count=0
            elif y==3072 or count>=5:jump=1;count=0
            pos+=jump
        if pos<n[0]:raise ValueError('unfinished')
        return SimpleNamespace(text=''.join(words).strip(),tokens=words,timestamps=marks,ys_log_probs=prob,
                              cost=(fbank_done-start,enc_done-fbank_done,clock()-enc_done))

PINS={
    "kaldi_native_fbank/__init__.py": [
        3217,
        "dfd890d5dde923a4f9a75cc57c4d79dcd2a293edbf41d1e259820e1fbaabd9b4"
    ],
    "kaldi_native_fbank/lib/_kaldi_native_fbank.cp312-win_amd64.pyd": [
        879104,
        "d68c4aadf564e244b93276adf914aef52580c013e36c274db363ec0a466fba16"
    ],
    "kaldi_native_fbank-1.24.0.dist-info/licenses/LICENSE": [
        11560,
        "3ddf9be5c28fe27dad143a5dc76eea25222ad1dd68934a047064e56ed2fa40c5"
    ],
    "parakeet-d72b735-ort.ort": [
        652920000,
        "cf0247a1e002a392e1c881c138d72e21ab9d90648e04942450d91bd1d48f12f3"
    ]
}
CACHE='parakeet-d72b735-ort.ort'
MODULE='kaldi_native_fbank/lib/_kaldi_native_fbank.cp312-win_amd64.pyd'

def load(root):
    if (sys.version_info[:2]!=(3,12) or sys.platform!='win32' or
            ort.__version__!='1.32.0' or os.environ.get('TEUREUM_FAST_CONFIRM')=='0'):return
    from ja_conversation import FOLDER,FILES
    from ja_ready import checked
    from ja_listen import mb
    folder=Path(root)/'study4-turn-124'
    d=Path(root)/'models'/FOLDER
    if not folder.is_dir() or folder.resolve()!=folder or d.resolve()!=d:return
    # Do not use an unpinned extension, a redirected directory, or an
    # in-memory bytes object for mapped initializers.
    for name,pin in PINS.items():
        if not checked(folder/name,*pin):return
    for name,pin in FILES.items():
        if name!='encoder.int8.onnx' and not checked(d/name,*pin):return
    if mb()<2960:return
    from ja_acoustic_gate import frontend
    fb=frontend(root)
    return Tdt(fb,d,folder/CACHE)

def useful(text):
    if not text or len(text)>56:return False
    from ja_homophones import risk
    return risk(text) or bool(re.fullmatch(r'(?:もう|まあ|そう|本当)(?:ね|さ|に)?(?:これ|あれ|それ)(?:だよ|だね|ですよ|ですよね)',text))

def hint(raw,sense,case):
    from ja_homophones import base,proposal
    if not raw or not sense or max(len(raw),len(sense))>70:return ''
    if case=='kana_word':return proposal(raw,sense)
    if case:return ''
    k,s=base(raw),base(sense)
    if not 5<=len(k)<=42 or not s:return ''
    # Only a repeated and independently audible assertion can normalize
    # this vowel, and only if the main recognizer heard the entire ending.
    if s.endswith(k) and useful(k):
        lead=s[:-len(k)]
        if re.fullmatch(r'(?:絶対|絶対に)?間違いない(?:よ)?(?:それは|これは|本当に)?間違[いえ]ないよ',lead):
            return lead.replace('間違えない','間違いない')+k
    if (k==s and len(k)>=8 and not re.search(r'[0-9A-Za-z一二三四五六七八九十百千万億〇零人]|さん|君|ちゃん|くん|様|誰|聞か|言わ|払|借|貸|ない|なく|禁止|だめ|駄目|んで|ません|てい|なきゃ|なけれ|てくれ|もら|ほしい|ください|らしい|しか|けれど|なのに|って|私は|僕は|俺は|[「『/／…]',raw+sense)):
        return s
    return ''

def verify(candidate,expected,duration):
    from ja_homophones import base
    return bool(candidate and expected and -.10<=candidate.score<=0 and
            .7<=duration<=10.95 and 0<=candidate.first<=.52 and
            duration-.9<=candidate.stop<=duration+.15 and
            base(candidate.text)==expected)
