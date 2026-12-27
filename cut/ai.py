# 자르기 창의 AI 일: 번역, 요약·챕터·명장면·퀴즈, 화자 구분. 이 PC 안에서만 돈다. 한 줄에 JSON 하나씩 쓴다.
#   ai.py translate <모델.gguf> <입력.json> <언어 이름>
#   ai.py digest    <모델.gguf> <입력.json> <언어 이름>
#   ai.py speakers  <목소리 모델 폴더> <16k.wav> <사람 수, 0이면 스스로> <입력.json>
import sys,json,os,re
def out(**k): print(json.dumps(k,ensure_ascii=False),flush=True)
class LM:
    def __init__(s,path,ctx=8192):
        # 어학 연습이 따로 둔 새 실행기가 있으면 그것을 쓴다
        extra=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(path))),'study3-llama-036')
        extra=extra if os.path.isdir(extra) else os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(path)))),'study3-llama-036')
        if os.path.isfile(os.path.join(extra,'llama_cpp','__init__.py')): sys.path.insert(0,extra)
        from llama_cpp import Llama
        n=max(2,min((os.cpu_count() or 4)//2,10)); s.m=Llama(path,n_ctx=ctx,n_threads=n,n_threads_batch=n,n_gpu_layers=0,seed=7,verbose=False)
    def say(s,prompt,limit): return s.m.create_completion(prompt,temperature=0,max_tokens=limit,stop=['<|im_end|>'])['choices'][0]['text'].strip()
    def ask(s,system,user,schema,limit):
        for heat in (0,.3,.6):
            r=s.m.create_chat_completion([dict(role='system',content=system),dict(role='user',content=user)],temperature=heat,max_tokens=limit,repeat_penalty=1.05,response_format=dict(type='json_object',schema=schema))
            try: return json.loads(r['choices'][0]['message']['content'])
            except ValueError: pass
        return None
STR=dict(type='string')
INT=dict(type='integer')
def obj(**p): return dict(type='object',properties=p,required=list(p),additionalProperties=False)
def arr(x,a,b): return dict(type='array',items=x,minItems=a,maxItems=b)
ZH={'Korean':'韩语','English':'英语','Japanese':'日语','Simplified Chinese':'简体中文','Traditional Chinese':'繁体中文','Spanish':'西班牙语','French':'法语','German':'德语','Portuguese':'葡萄牙语','Russian':'俄语','Vietnamese':'越南语','Thai':'泰语','Indonesian':'印尼语'}
def mt(lm,t,lang):
    r=lm.say(f'<|im_start|>user\n请将以下文本翻译为{ZH[lang]}，直接输出翻译结果，不要进行任何解释。\n\n{t}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n',min(700,80+4*len(t)))
    return ' '.join(r.split()) or t
def script(t):   # 대사에 쓰인 글자로 어느 말인지 어림한다
    n=dict(Korean=len(re.findall('[가-힣]',t)),Japanese=3*len(re.findall('[ぁ-ヺ]',t)),Chinese=len(re.findall('[一-鿿]',t)),Thai=len(re.findall('[ก-๙]',t)),Russian=len(re.findall('[а-яА-Я]',t)),Latin=len(re.findall('[A-Za-z]',t))/2)
    return max(n,key=n.get)
def translate(model,cues,lang):
    lm=LM(model,2048); seen={}
    for i,c in enumerate(cues):
        t=c['t'].replace('\n',' ').strip()
        if t not in seen:
            seen[t]=mt(lm,t,lang)
        out(i=i,t=seen[t]); out(p=(i+1)/len(cues))
def spots(part,ch):   # 챕터가 앞쪽에 몰리지 않게, 저마다 제 몫의 자리에서 시작 줄을 고른다
    n=len(part); w=[]
    for k in range(ch):
        a,b=(0,0) if k==0 else (round((k-.4)*n/ch),round((k+.4)*n/ch))
        w.append(obj(line=dict(enum=[part[i][0] for i in range(a,min(b,n-1)+1)]),title=STR))
    return dict(type='array',prefixItems=w,minItems=ch,maxItems=ch)
def digest(model,cues,lang):
    # 영상과 다른 말로 정리할 때는 영어로 정리한 뒤 번역 전용 모델로 옮긴다
    src=script(' '.join(c['t'] for c in cues)); own=lang.split()[-1] if lang.split()[-1] in ('Korean','Japanese','Chinese','Thai','Russian') else 'Latin'
    tr=os.path.join(os.path.dirname(os.path.abspath(model)),'index-3a0eca6','Index-Translate-2B.Q5_K_M.gguf'); two=own!='Latin' and src!=own and os.path.isfile(tr)
    lm=LM(model); mt2=LM(tr,2048) if two else None; to=lang; lang='English' if two else lang
    def conv(x):
        if not two: return x
        if isinstance(x,str): return mt(mt2,x,to) if re.search('[A-Za-z]',x) else x
        if isinstance(x,list): return [conv(v) for v in x]
        if isinstance(x,dict): return {k:conv(v) for k,v in x.items()}
        return x
    parts=[]; cur=[]; size=0
    for i,c in enumerate(cues):
        s=f"[{i}] {c['t']}".replace('\n',' ')
        if cur and size+len(s)>3200: parts.append(cur); cur=[]; size=0
        cur.append((i,s)); size+=len(s)
    if cur: parts.append(cur)
    sums=[]; total=len(parts)+1
    for n,part in enumerate(parts):
        few=max(1,min(4,len(part)//12+1)); ch=max(1,min(6,len(part)//6)); quiz=max(1,min(3,len(part)//15+1))
        r=lm.ask(f'You read a video transcript whose lines start with [number]. Write everything in natural {lang}. Use only facts stated in the transcript and copy names and numbers exactly. "summary": four to six sentences with the concrete facts, in order. "chapters": {ch} parts that cover the whole transcript from the first line to the last; "line" is where that part starts, and the short concrete title names what happens from there on. "highlights": the moments a viewer would replay or tell a friend about, such as something emotional, funny, surprising, tense or decisive; prefer personal stories and turning points over plain instructions; give first and last line numbers, 2 to 6 lines long, and one sentence saying what happens. "quiz": questions a viewer can answer from the transcript, four short different choices of which exactly one is right, "answer" is the index 0-3 of the right choice, "line" is the line that proves it.',
            '\n'.join(s for _,s in part),obj(summary=STR,chapters=spots(part,ch),highlights=arr(obj(first=INT,last=INT,why=STR),1,few),quiz=arr(obj(question=STR,choices=arr(STR,4,4),answer=INT,line=INT),1,quiz)),1800)
        if r:
            lo,hi=part[0][0],part[-1][0]; sums.append(r['summary'])
            for k,f in (('chapters',('line',)),('highlights',('first','last')),('quiz',('line',))): r[k]=[x for x in r[k] if all(lo<=x[y]<=hi for y in f)]
            out(part=conv({k:r[k] for k in ('chapters','highlights','quiz')}))
        out(p=(n+1)/total)
    while len('\n'.join(sums))>9000: sums=sums[::2]
    if sums:
        r=lm.ask(f'Combine these notes about one video, in order, into a clear overview in natural {lang}. Use only what the notes say. "title": short. "summary": three to five sentences. "points": the key takeaways as separate facts that do not repeat the summary.','\n'.join('- '+x for x in sums),obj(title=STR,summary=STR,points=arr(STR,2,6)),1200)
        if r: out(all=conv(r))
    out(p=1)
def speakers(folder,wav,count,cues):
    import sherpa_onnx as so,numpy as np,wave
    with wave.open(wav) as f: x=np.frombuffer(f.readframes(f.getnframes()),dtype=np.int16).astype(np.float32)/32768
    emb=so.SpeakerEmbeddingExtractorConfig(model=os.path.join(folder,'embedding.onnx'),num_threads=4)
    c=so.OfflineSpeakerDiarizationConfig(segmentation=so.OfflineSpeakerSegmentationModelConfig(pyannote=so.OfflineSpeakerSegmentationPyannoteModelConfig(model=os.path.join(folder,'segmentation.onnx')),num_threads=4),
        embedding=emb,clustering=so.FastClusteringConfig(num_clusters=count if count>0 else -1,threshold=.5),min_duration_on=.25,min_duration_off=.4)
    if not c.validate(): raise RuntimeError('speaker model')
    def tick(a,b): out(p=.7*a/max(b,1)); return 0
    seg=[[s.start,s.end,s.speaker] for s in so.OfflineSpeakerDiarization(c).process(x,callback=tick).sort_by_start_time()]
    if not seg: return
    ex=so.SpeakerEmbeddingExtractor(emb)
    def voice(a,b):
        s=ex.create_stream(); s.accept_waveform(16000,x[int(a*16000):int(min(b,a+20)*16000)]); s.input_finished()
        v=np.array(ex.compute(s)); return v/(np.linalg.norm(v)+1e-9)
    # 처음 나눈 결과를 실마리로, 조각마다 목소리를 다시 대조해 바로잡는다
    long=[i for i,s in enumerate(seg) if s[1]-s[0]>=.9] or list(range(len(seg))); V={}
    for n,i in enumerate(long): V[i]=voice(*seg[i][:2]); out(p=.7+.2*n/len(long))
    def centers():
        r={}
        for k in {seg[i][2] for i in long}: v=sum(V[i]*min(seg[i][1]-seg[i][0],8) for i in long if seg[i][2]==k); r[k]=v/(np.linalg.norm(v)+1e-9)
        return r
    for _ in range(8):
        C=centers(); moved=False
        for i in long:
            k=max(C,key=lambda q:float(V[i]@C[q])); moved|=k!=seg[i][2]; seg[i][2]=k
        if count<=0:
            C=centers(); q=sorted(((float(C[a]@C[b]),a,b) for a in C for b in C if a<b),reverse=True)
            if q and q[0][0]>.68:
                for s in seg: s[2]=q[0][1] if s[2]==q[0][2] else s[2]
                moved=True
        if not moved: break
    C=centers(); res=[]
    for n,q in enumerate(cues):
        a,b=q['a'],q['b']; part={}
        for s in seg:
            o=min(b,s[1])-max(a,s[0])
            if o>0 and s[2] in C: part[s[2]]=part.get(s[2],0)+o
        if not part: continue
        k=max(part,key=part.get)
        if b-a>=1.2 and part[k]<.9*sum(part.values()): v=voice(a,b); k=max(C,key=lambda z:float(v@C[z]))
        res.append((n,k)); out(p=.9+.1*n/len(cues))
    order={}
    for n,k in res: out(i=n,s=order.setdefault(k,len(order)))
def main():
    m,model,src,arg=sys.argv[1:5]
    if m=='speakers': speakers(model,src,int(arg),json.load(open(sys.argv[5],encoding='utf8')))
    else:
        cues=json.load(open(src,encoding='utf8')); {'translate':translate,'digest':digest}[m](model,cues,arg)
    out(done=1)
if __name__=='__main__':
    try: sys.stdout.reconfigure(encoding='utf8'); main()
    except Exception as e: out(error=type(e).__name__+': '+str(e)[:300]); sys.exit(1)
