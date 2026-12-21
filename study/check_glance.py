"""A partially heard passage can be revised only within its original row."""
def run(ok):
    from dataclasses import replace
    from types import SimpleNamespace as NS
    from concurrent.futures import Future
    from ja_glance import crop,identity,peek,pending,result,schedule
    from ja_tape import tape
    from ja_voice import Line
    from ja_preview import stage
    from ja_scan import Scan,review
    import numpy as np,hashlib
    def ready(v):
        f=Future();f.set_result(v);return f
    a,b=10.,18.
    s='先月から英語の教室に通い始めたんだけど'
    def read(model,off=a,sec=8.,raw=s,shift=.32):
        return tape(model,off,sec,raw,list(raw),[shift+.18*i for i in range(len(raw))],[-.021]*len(raw))
    clip=np.linspace(.012,.14,16000*22,dtype='f')
    proof=hashlib.sha256(memoryview(clip[160000:288000])).digest()
    x=Line(a,b,s,'청취 불명')
    x.replay=(160000,128000,proof,s,'',0.,'')
    x.supplement=(Future(),s,.88,'')
    x.turn=ready(NS(text=s,trace=(proof,read('d',0.))))
    x.scan=Scan(a,b,s,'',proof,128000,160000,(read('k'),read('s')),None,(),())
    first=ready({})
    k=read('k',raw='英語の教室に通い始めたんだけど',shift=3.)
    whole=read('s',raw=s+'最初は本当に')
    ok(not crop(x.scan,0,len(clip)),'no second window on complete audio')
    partial=replace(x.scan,local=(k,whole))
    coords=crop(partial,0,len(clip))
    ok(coords==(144640,249600) and not crop(partial,0,169000),'clipped time interval')
    ok(not crop(replace(partial,local=(k,)),0,len(clip)),'no independent timing')
    ok(not crop(replace(partial,a=13.),0,len(clip)),'short interval')
    y=peek(x,first,())
    ok(y and y[0].stop<15. and '[일부 청취 불명]' in y[1][1],'provisional caption')
    if y:
        rows=[[10000,18000,s,'[청취 불명]']]
        ok(not stage(x,rows,y[1],y[0]),'wait for next row')
        rows.append([18400,19200,'はい','응.'])
        ok(stage(x,rows,y[1],y[0]) and rows[0][1]<15000,'preview within row')
        x.supplement[0].set_result(s+'実は違う')
        ok(not peek(x,first,()) and stage(x,rows,None) and rows[0]==[10000,18000,s,'[청취 불명]'],'withdraw timed preview')
    x.supplement=(Future(),s,.88,'')
    ok(not peek(x,first,(('英語','영어'),)),'terms cannot change')
    x.replay=(*x.replay[:2],b'changed',*x.replay[3:])
    ok(not peek(x,first,()),'same subtitle new audio')
    x.replay=(*x.replay[:2],proof,*x.replay[3:])
    calls=[]
    class TestWorker:
        def idle(self):return True
        def start(self,key,w):
            calls.append((key,len(w),hashlib.sha256(memoryview(w)).digest()))
            return Future()
    rec=NS(root='local',focus=TestWorker())
    pipe=NS(quality=False,total=0,rec=rec,lead=lambda z:12.)
    x.scan=partial
    schedule(pipe,x,clip,0.)
    pipe.total=1
    pipe.lead=lambda z:6.
    schedule(pipe,x,clip,0.)
    ok(not calls,'no extra work for first cue or low headroom')
    import ja_listen
    saved=ja_listen.mb
    try:
        ja_listen.mb=lambda:200
        pipe.lead=lambda z:14.
        schedule(pipe,x,clip,0.)
        ok(not calls,'low memory')
        ja_listen.mb=lambda:8700
        schedule(pipe,x,clip,0.)
        schedule(pipe,x,clip,0.)
        ok(len(calls)==1 and calls[0][0][-2:]==calls[0][1:],'one bound request')
    finally:ja_listen.mb=saved
    if calls:
        f=pending(x)
        key=calls[0][0]
        direct=x.turn.result()
        ok(not result(x,partial) and review(x,direct,s,.89,'')==(None,True),'no waiting on inference')
        t=read('k',9.04,6.56,shift=1.28)
        f.set_result((key,t))
        ok(result(x,partial) is t and not result(x,replace(partial,raw=s+'よ')),'result matches audio and job')
        for uid,reader in [(key[:-1]+(b'bad',),t),(key,read('s',9.04,6.56)),(key,read('k',a,6.56)),(key,read('k',9.04,5.56))]:
            x.focus=key,ready((uid,reader))
            ok(not result(x,partial),'invalid result signature or clock')
        x.focus=key,f
        x.start=a+.1
        ok(not result(x,partial),'seek invalidation')
        x.start=a
        ok(ready(None).done() and not result(x,replace(partial,origin=160001)),'reused clip changed origin')
    from ja_gaps import onset
    from ja_voice import Recognizer
    t=onset([.04,6.24,6.58],8.3)
    ok(t==6.24 and onset([.04,7.95,8.],8.3) is None and onset([.04,.25,.31],8.3) is None,'long missed first clause')
    raw='違ってるけどみたいな感じで'
    other='薄いけど薄い体裁は保ってるけどみたいな感じで'
    rec=Recognizer(None,None,None)
    rec.onset=t
    rec.witness=lambda p:other
    rec.hear=lambda p,rate=1.:(raw,-.17)
    rec.budget=0
    try:
        item=rec.pick(a,b,clip[:128000],'',0.,(raw,-.17))
        ok(item and item.reason=='청취 불명' and rec.last_witness==other,'tail cannot represent an unheard head')
        rec.witness=lambda p:raw
        item=rec.pick(a,b,clip[:128000],'',0.,(raw,-.17))
        ok(item and not item.reason and item.text==raw,'independent agreement after a real pause')
    finally:rec.close()
