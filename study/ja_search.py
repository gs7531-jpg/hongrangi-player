"""Small batched beam search for the existing local Japanese->Korean decoder.
A score is a search signal, not evidence of correctness."""
import unicodedata,re
import numpy as np
def nbest(mt,src,width=3):
    wp=mt.wp
    words=[w.surface for w in mt.tag(unicodedata.normalize('NFKC',src))]
    ids=[wp.token_to_id('[CLS]')]+wp.encode(words,is_pretokenized=True,add_special_tokens=False).ids+[wp.token_to_id('[SEP]')]
    x=np.array([ids],np.int64)
    enc=mt.enc.run(None,dict(input_ids=x,attention_mask=np.ones_like(x)))[0]
    cache=[np.empty((1,12,0,64),np.float32)]*len(mt.keys)
    paths=[[]]
    cum=np.zeros((1,),dtype=np.float64)
    finished=[]
    limit=min(100,len(src)*3+12)
    def norm(score,n):return score/((4+n)**.80)
    for k in range(limit):
        seq=np.array([[p[-1] if p else 1] for p in paths],np.int64)
        data=dict(input_ids=seq,encoder_hidden_states=np.repeat(enc,len(paths),axis=0),
                  use_cache_branch=np.array([k>0]))
        data.update(zip(mt.keys,cache))
        logits,*cache=mt.dec.run(None,data)
        y=logits[:,-1,:]
        z=y-y.max(1,keepdims=True)
        score=(z-np.log(np.exp(z).sum(1,keepdims=True))+cum[:,None])
        count=min(width*2,score.size)
        keys=np.argpartition(-score.ravel(),count-1)[:count]
        keys=keys[(-score.ravel()[keys]).argsort()]
        beam=[];parents=[];total=[]
        for rank,item in enumerate(keys):
            parent,token=divmod(int(item),score.shape[-1])
            val=float(score[parent,token])
            if token==1:
                if paths[parent] and rank<width:
                    finished.append((norm(val,k+1),paths[parent]))
            elif len(beam)<width:
                beam.append(paths[parent]+[token])
                parents.append(parent);total.append(val)
            if len(beam)==width:break
        if not beam:break
        if len(finished)>=width:
            if max(len(p) for _,p in finished)+2<=k or sorted(finished,reverse=True)[width-1][0]>norm(total[0],k+4):break
        paths=beam
        cache=[np.take(v,parents,axis=0) for v in cache]
        cum=np.array(total)
    records={}
    for v,p in sorted(finished,reverse=True):
        line=mt.ko.decode(p,skip_special_tokens=True).replace('▁',' ').strip()
        if line and line not in records:records[line]=round(v,5)
    return list(records.items())[:width]

# Use an exact, uncomplicated katakana reading only to choose between
# translations already proposed by a model. This never inserts a name.
_KANA=dict(zip('アイウエオカキクケコガギグゲゴサシスセソザジズゼゾタチツテトダデドナニヌネノハヒフヘホバビブベボパピプペポマミムメモヤユヨラリルレロワヴ',
             '아이우에오카키쿠케코가기구게고사시스세소자지즈제조타치쓰테토다데도나니누네노하히후헤호바비부베보파피푸페포마미무메모야유요라리루레로와브'))
def phonetic_match(src,ko):
    for name in re.findall('[ァ-ヶー]{4,}',src):
        if all(k in _KANA for k in name) and ''.join(_KANA[k] for k in name) in ko.replace(' ',''):
            return True
    return False
