"""Optional local graph cache for the Japanese subtitle translator.
The tokenizer, decoder loop and beam search are identical to jako.py.
Do not mix a new projection with an old tokenizer, encoder or runtime.
"""
import sys,os
from pathlib import Path
import onnxruntime as ort
from jako import Translator as Original
from ja_ready import checked

# ORT_ENABLE_BASIC only. Runtime-specific graph transforms beyond that
# changed tokens on real examples. Do not generate a model during playback.
CACHE={"encoder_model.ort":[112011216,"d68b9e111a60fbe163e60a2199a9763ea8d07ebad84bf9ee3ff8bd57d6e74c9b"],"decoder_model_merged.ort":[238240328,"48e49c5dc44be43dbdcfd3dc4a3039fdd6dc2b046a3e0a7fa882292363ff4d6f"]}
TEXT={'tokenizer.json':(2245821,'f59aec8f149f6c8265b7fa147b7297e97e9bcbf45a7c90d95d69876fa4cba6b1'),
      'vocab.txt':(236001,'e21d5c1dbce89cc21bf82a9940656214d5313035f7d567f9654aefa320cf64d5')}
FOLDER='study4-mt-132'

def files(root):
    data=root/'models'/'ja-ko-68c1'
    compiled=root/FOLDER
    if (os.name!='nt' or ort.__version__!='1.32.0' or
        os.environ.get('TEUREUM_MT_CACHE')=='0' or not compiled.is_dir()):return
    if not all(checked(data/k,*v) for k,v in TEXT.items()):return
    if not all(checked(compiled/k,*v) for k,v in CACHE.items()):return
    return compiled

def load_session(path,pack):
    o=ort.SessionOptions()
    o.inter_op_num_threads=1
    o.intra_op_num_threads=4
    o.graph_optimization_level=ort.GraphOptimizationLevel.ORT_DISABLE_ALL
    o.add_session_config_entry('session.intra_op.allow_spinning','0')
    o.add_session_config_entry('session.disable_prepacking','0' if pack else '1')
    o.add_session_config_entry('session.load_model_format','ORT')
    o.add_session_config_entry('session.use_memory_mapped_ort_model','1')
    o.add_session_config_entry('session.use_ort_model_bytes_for_initializers','1')
    return ort.InferenceSession(str(path),o,providers=['CPUExecutionProvider'])

class Compiled(Original):
    def __init__(self,root,path,pack):
        from tokenizers import Tokenizer,models
        # Same MeCab dictionary and WordPiece IDs as the original class.
        extra=str(root/'study2-lib')
        if extra not in sys.path:sys.path.insert(0,extra)
        from fugashi import GenericTagger
        d=root/'models'/'ja-ko-68c1'
        self.tag=GenericTagger(f'-r "{d}/dic/mecabrc" -d "{d}/dic"')
        self.wp=Tokenizer(models.WordPiece.from_file(str(d/'vocab.txt'),unk_token='[UNK]'))
        self.ko=Tokenizer.from_file(str(d/'tokenizer.json'))
        self.enc=load_session(path/'encoder_model.ort',pack)
        self.dec=load_session(path/'decoder_model_merged.ort',pack)
        self.keys=[x.name for x in self.dec.get_inputs() if x.name.startswith('past_key_values.')]
        if (len(self.enc.get_inputs())!=2 or len(self.enc.get_outputs())!=1
            or len(self.keys)!=24 or len(self.dec.get_outputs())!=25):
            raise ValueError('incompatible graph signature')

def load(root):
    from ja_accel import mark
    from ja_pipeline import available
    try:
        path=files(root)
        if path:
            pack=available()>5160*1048576
            tr=Compiled(root,path,pack)
            mark('mt_graph','basic' if pack else 'mapped')
            return tr
    except Exception:
        # The execution provider also raises native exceptions that are
        # not subclasses of RuntimeError. Restore both original sessions.
        pass
    mark('mt_graph','default')
    return Original(root)
