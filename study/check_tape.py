"""Contrast tests for same-sample, time-aligned recovery after a dispute."""
from types import SimpleNamespace as NS
def run(ok):
    from ja_tape import tape,bound,attach,aligned,votes,key
    from ja_rescore import restore,preserve,local_vote,compatible
    from ja_voice import Line
    from ja_conversation import Reading,reading
    from dataclasses import replace
    import numpy as np
    x='今日はちゃんと帰ってきたよね'
    s='今日は、ちゃんと帰ってきたよね。'
    t=3.1
    audio=np.linspace(.08,.18,round(t*16000),dtype=np.float32)
    def obj(v=x,delay=0.,p=-.04):
        tm=[];at=.12
        for ch in v:
            tm.append(at+delay)
            if ch not in '、。':at+=.18
        return NS(text=v,tokens=list(v),timestamps=tm,ys_log_probs=[p]*len(v))
    def make(family,v=x,delay=0.,p=-.04,sec=t,base=0.):
        u=obj(v,delay,p)
        return tape(family,base,sec,v,u.tokens,u.timestamps,[] if family=='s' else u.ys_log_probs)
    k=make('k')
    c=make('s',s,.085)
    d=make('d',x,.08)
    ok(c.flat==d.flat==k.flat and c.excerpt(0,len(c.flat))==s,'retained punctuation')
    ok(len(aligned(d,c))==len(x) and len(aligned(k,c))==len(x),'timed characters')
    ok(not aligned(k,k) and all(v=={'k','s'} for v in votes(d,[c,k,c])),'a model can vote once')
    ok(not aligned(d,make('k',base=10.)),'different clock')
    ok(not aligned(d,make('k',delay=1.,sec=5.)),'same content shifted to a different place')
    ok(local_vote(k,c,d)==(x,''),'joint complete turn')
    ok(preserve(*(make(f,sec=5.4) for f in 'ksd'))==(x+'…','일부 청취 불명'),'no completion through a pause')
    ok(not local_vote(k,c,replace(d,score=tuple([-2.]*len(x)))),'bad active scores')
    ok(not local_vote(k,c,d,extra='今日はちゃんと帰ってきてないよね'),'negative contrary')
    ok(not local_vote(k,c,d,wh='今日はちゃんと帰ってこなかったよね'),'opposite tense')
    for v in ('今日は11時に帰ってきたよね','今日は十万円を返したよね','お金を貸してもらったよね',
              'その人の名前は山下だよね','今日は帰らなきゃいけないよね','明日こそ絶対ダメだよね',
              'それは弟が違うって言ったよね','今すぐに訂正したよね','番号はこれで合ってるよね？訂正します'):
        ok(not local_vote(*(make(f,v,sec=5.) for f in 'ksd')),'do not relax '+v)
    for v in ('子供','子ども'):
        ok(key('その'+v+'は多分大丈夫')==key('その子どもはたぶん大丈夫'),'ordinary script variants')
    for a,b in [('言った','行った'),('くれました','あげました'),('自分','他人'),('一番','二番'),
                ('なくてもいい','なくてはいけない'),('くれた','くれなかった'),('そんなことない','そんなことある')]:
        ok(key(a)!=key(b),'content distinct '+a)
    rec=NS(k_words=bound('k',audio,obj()),s_words=bound('s',audio,obj(s,.085)))
    turn=reading(obj(x,.08),t,audio)
    line=Line(0.,t,x,'청취 불명','',-.09)
    attach(rec,line,audio,s)
    ok(bool(turn and turn.trace and getattr(line,'traces',None)),'same block retained')
    ok(restore(line,s,'',0.,turn)==(x,''),'late answer verified')
    ok(not restore(line,s,'',0.,turn,case='loan_party'),'different type')
    ok(not restore(line,s,'',0.,replace(turn,text='ほとんど違う')),'changed text')
    modified=audio.copy()
    modified[120]*=-1
    other=Line(0.,t,x,'청취 불명','',-.09)
    attach(rec,other,modified,s)
    ok(not getattr(other,'traces',None),'different signal not attached')
    ok(not restore(line,s,'',0.,reading(obj(x,.08),t,modified)),'stale callback')
    ok(not restore(line,s,'',0.,Reading(x,-.01,0.,2.5)),'no time evidence')
    for damage in ('nonmonotone','nan','inf','negative','beyond','token','tally','input','nontext'):
        v=obj()
        if damage=='nonmonotone':v.timestamps[3]=0.
        if damage=='nan':v.timestamps[4]=float('nan')
        if damage=='inf':v.ys_log_probs[6]=float('-inf')
        if damage=='negative':v.timestamps[0]=-.001
        if damage=='beyond':v.timestamps[-1]=70.
        if damage=='token':v.tokens[0]='変'
        if damage=='tally':v.timestamps.pop()
        if damage=='input':v.text='abc'
        if damage=='nontext':v.tokens[-1]=None
        ok(not bound('d',audio,v),'unusable '+damage)

    import gc,weakref
    from ja_voice import Recognizer
    class Fake:
        def create_stream(self):
            return NS(result=obj(self.text),accept_waveform=lambda *args:None)
        def decode_stream(self,s):pass
    engine=NS(k2=Fake(),sense=Fake(),root=True)
    original=np.copy(audio)
    b=audio*.7
    def hear(pcm,words):
        engine.k2.text=words
        Recognizer.hear(engine,pcm)
    def secondary(pcm,words):
        engine.sense.text=words
        Recognizer.witness(engine,pcm)
    def obtain(pcm,first=x,second=s):
        temp=Line(0.,t,first,'청취 불명','',-.09)
        attach(engine,temp,pcm,second)
        return bool(getattr(temp,'traces',None))
    # File export: all primary reads for one block run before the first
    # secondary read. Live playback can also take a padded or cropped read.
    success=[]
    for event in ('single','ahead','padded','both','duplicate'):
        hear(original,x)
        if event in ('ahead','both'):hear(b,'昨日はちゃんと帰ってきたよね')
        if event=='duplicate':hear(original.copy(),x)
        secondary(original,s)
        if event in ('padded','both'):secondary(np.pad(original,(400,350)),s)
        success.append(obtain(original))
    ok(all(success),'retain exact original across all five read orders')
    ok(not obtain(original.copy()),'identical PCM at another time')
    ok(not obtain(original[:]),'different slice object')
    ok(not obtain(original,'違う',s) and not obtain(original,x,'違う'),'mismatched transcript')
    original[475]+=.1
    ok(not obtain(original),'same buffer mutated')
    hear(original,x)
    ok(not obtain(original),'only primary read after mutation')
    secondary(original,s)
    ok(obtain(original),'revalidated after second read')
    stale=original.copy()
    hear(stale,x)
    ref=weakref.ref(stale)
    del stale
    gc.collect()
    ok(ref() is None,'timings do not keep audio alive')
    queue=[original.copy() for _ in range(40)]
    for part in queue:
        hear(part,x)
        secondary(part,s)
    ok(len(engine._word_views)<=64 and not obtain(original) and obtain(queue[-1]),'bounded per decoder')
    hear(queue[-1],'')
    ok(not obtain(queue[-1]),'invalid replacement removes the old trace')
