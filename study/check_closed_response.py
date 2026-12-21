"""Conflicting turn boundaries, conditional statements and provisional
shortening while one acoustic reader is still working."""
def run(ok):
    from ja_tape import Tape,key
    from ja_voice import Line
    from ja_conversation import Reading
    from ja_closed_response import extract,query,render,apply
    from ja_shared_span import early
    from ja_preview import stage
    from dataclasses import replace
    from concurrent.futures import Future
    def clock(net,s,dur=2.5,step=.134,shift=0.):
        t=key(s)
        v=tuple(i for i,w in enumerate(s) if w not in '。、. ?!')
        return Tape(net,0.,dur,s,t,v,tuple(round(.17+i*step+shift,3) for i in range(len(t))),(-.032,)*len(t))
    def line(a,s,d,w,q):
        proof=b'r'*32
        x=Line(7.,7.+a.seconds,a.text,'청취 불명',s.text,-.16)
        x.replay=(112000,round(a.seconds*16000),proof,s.text,w,.842,'')
        x.traces=(proof,a,s)
        y=Reading(d.text,-.04,trace=(proof,d))
        x.spoken=y
        x.additional=q
        return x,y,w,.842,q
    def tri(k,s,d,w,q):
        return line(clock('k',k),clock('s',s,shift=.11),clock('d',d),w,q)
    for p in ['そうだろうね','それはそうですね','そうだと思います','どういたしまして','おめでとうございます','ありがとう','すごいですね','なるほどね','よかったですね','失礼しました']:
        args=tri('うん',p,p+'。','',p)
        selected=extract(*args,())
        ok(selected and p in selected.text and render(selected,()),'closed '+p)
        if selected:
            selected.start+=.001
            ok(not render(selected,()),'timestamp changed')
        for tail in ('じゃない','なかった','とは限らない','って言った','？','ですか','って聞いた','じゃないかな','だけど','そのあと','だったら'):
            ok(not query(*tri('そう',p,p+'。','',p+tail),()),'tail '+p+tail)
        ok(not query(*tri('違う',p,p,'',p),()),'contradiction')
        ok(not query(*tri('うん',p,p,'',p),((p,'고정'),)),'term')
        ok(not query(*tri('そう',p,p,'別の返事',p),()),'unrelated long reading')
        ok(not query(*tri('そう',p,p,'',''),()),'insufficient')
    a=tri('うん','そうだろうね','そうだろうね。','','そうだろうね')
    a[0].traces=(b'z'*32,*a[0].traces[1:])
    ok(not query(*a,()),'wrong samples')
    a=tri('うん','そうだろうね','そうだろうね。','','そうだろうね')
    turn=a[1]
    other=replace(turn,trace=(turn.trace[0],clock('d',turn.text,shift=.92)))
    ok(not query(a[0],other,*a[2:],()),'different clock')
    def final(v='AI'):
        k='その後ろには'+v+'がいて'
        s='その後ろは'+v+'がいて'
        a,b,c=[clock(i,x,3.24,.176) for i,x in zip('ksd',[k,s,k],strict=True)]
        return line(a,b,c,k,s)
    for obj in ('犬','猫','AI','店員','家族','先生'):
        args=final(obj)
        y=query(*args,())
        ok(y and y.reason and '일부 청취 불명' in render(y,()),'locative '+obj)
        u=(*args[:4],args[-1].replace(obj,'弟'))
        ok(not query(*u,()),'changed person')
        ok(not query(*args[:4],args[-1]+'ほしい',()),'request instead of statement')
    a=final()
    s=a[0]; rows=[[7000,10240,s.text,None]]
    aa=[s]
    ok(apply(aa,rows,())==1 and rows[0][1]<10240,'retimed within original')
    ok(apply(aa,rows,())==0,'already applied')
    aa=[s]; rows=[[7001,10240,s.text,None]]
    ok(apply(aa,rows,())==0,'one millisecond')
    phrase='冷蔵庫なんかもう何十年もつのって感じで'
    a,b,c=[clock(i,phrase,4.88,.145) for i in 'ksd']
    parent,y,w,prob,q=line(a,b,c,phrase,phrase)
    parent.turn=Future();parent.turn.set_result(y)
    f=Future();f.set_result({(parent.start,parent.end):(w,prob)})
    more=Future();parent.supplement=(more,w,prob,'')
    waiting=early(parent,f,())
    ok(waiting and waiting[0].mask_right,'early timebound clause')
    if waiting:
        obj,ko=waiting
        old=[7000,11880,parent.text,'[청취 불명]']
        rows=[old[:],[12000,13000,'え','어']]
        ok(stage(parent,rows,ko,obj)==1 and rows[0][1]<11880,'preview time')
        more.set_result('実は十年じゃなかった')
        ok(not early(parent,f,()),'finished contradicting vote')
        ok(stage(parent,rows,None,None)==1 and rows[0]==old,'old interval restored')
