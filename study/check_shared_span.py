"""Shared intervals, clock/memory defenses and cross-speaker counterexamples."""
def run(ok):
    from ja_tape import Tape,key
    from ja_shared_span import find,translate,apply,live
    from ja_voice import Line
    from ja_conversation import Reading
    from ja_pipeline import Dialogue
    from pathlib import Path
    from dataclasses import replace
    from concurrent.futures import Future

    def tape(f,s,ti=0.,dur=9.):
        t=key(s)
        step=7.68/(len(t)-1) if len(t)>36 else .124
        return Tape(f,0.,dur,s,t,tuple(range(len(t))),tuple(round(.94+ti+i*step,4) for i in range(len(t))),(-.04,)*len(t))
    def turn(k,s,d,w,q='',p=.91):
        a,b,c=tape('k',k),tape('s',s,.10),tape('d',d)
        sig=b'a'*32
        line=Line(6.,15.,k,'청취 불명',s,-.177)
        line.traces=sig,a,b
        line.replay=(96000,144000,sig,s,w,p,'')
        proposal=Reading(d,-.06,trace=(sig,c))
        line.spoken=proposal;line.additional=q
        return line,proposal,w,p,q
    def examine(v,terms=()):
        return find(*v,terms)
    devices=['冷蔵庫','エアコン','パソコン','タブレット','スマホ','洗濯機','扇風機']
    for name in devices:
        for period,ko in [('何年','몇 년'),('何十年','몇십 년'),('何時間','몇 시간')]:
            first=name+'とかもう'+period
            s=first+'持つのって感じ'
            src=s+'で三年くらい'
            v=turn(src,s+'で10年は',s+'だよ六年',s+'で二十年くらい')
            clip=examine(v)
            ok(clip and clip.mask_right and clip.mask_left and ko in translate(clip.text,()),'indefinite only '+s)
            if clip:
                ok(not any(m in clip.text for m in ('六年','三年','10','二十年')),'no inferred numeral')
                ok(6.2<clip.start<7 and clip.stop<10.6 and clip.src==s,'trim to matched span')
            ok(not examine(v,((name,'사용자 용어'),)) and (not clip or not translate(clip.text,((name,'용어'),))),'device preference')
    tk='テレビなんかもう何十年もつのって感じだよ'
    k=turn(tk,tk,tk,tk)
    base,d,w,p,q=k
    sig,a,b=base.traces
    def mutate(**kwargs):
        entry,*rest=turn(tk,tk,tk,tk)
        for name,value in kwargs.items():setattr(entry,name,value)
        return examine((entry,*rest))
    ok(examine(k),'coincident passage')
    ok(not mutate(reason='') and not mutate(reason='수치 확인 필요'),'freeze adjudicated rows')
    ok(not mutate(replay=(base.replay[0]+19000,*base.replay[1:])),'media timing moved')
    ok(not mutate(traces=(b'z'*32,a,b)) and not mutate(traces=(sig,a,replace(b,model='k'))),'trace provenance')
    ok(not mutate(traces=(sig,replace(a,pts=tuple(t+.81 for t in a.pts)),b)),'timestamp mismatch')
    ok(not mutate(traces=(sig,a,replace(b,score=(float("nan"),)+b.score[1:]))),'nonfinite')
    ok(not mutate(traces=(sig,replace(a,pts=a.pts[1:]),b)),'length mismatch')
    ok(not mutate(traces=(sig,replace(a,text='変わった'),b)),'word replacement')
    ok(not mutate(traces=(sig,replace(a,seconds=8.98),b)),'different crop')
    ok(not mutate(traces=(sig,a,replace(b,offset=.001))),'absolute clock')
    ok(not mutate(replay=(*base.replay[:-1],'loan_party')),'uncertain speaker')
    ok(not mutate(replay=(*base.replay[:2],sig+b'0',*base.replay[3:])),'hash width')
    ok(not mutate(replay=(*base.replay[:3],tk,tk.replace('何十年','二十年'),.93,'')),'earlier contrary witness')
    ok(not examine((base,replace(d,trace=(b'w'*32,d.trace[1])),w,p,q)),'turn hash')
    for t in [tk.replace('年','日'),tk.replace('何十年','二十年'),tk+'じゃない',tk+'というのは嘘',tk+'けど違う',tk.replace('テレビ','掃除機'),tk+tk]:
        ok(not examine(turn(tk,tk,tk,t)) and not examine(turn(tk,tk,tk,tk,t)),'late dispute '+t)
    ok(not examine(turn(tk,tk,tk,tk,p=.7)),'poor lexical support')
    f=Future();extra=Future();reader=Future()
    base.supplement=(extra,w,p,'');base.turn=reader
    f.set_result({(6.,15.):(w,p)});reader.set_result(d)
    ok(not live(base,f,None,()),'wait for dissent')
    extra.set_result(tk+'じゃない')
    ok(not live(base,f,None,()),'respect dissent')
    for j in [0,1,2,3]:
        line,*_=turn(tk,tk,tk,tk)
        row=[6000,15000,tk,None]
        row[j]=[6002,14997,'違う','이미 번역한 문장'][j]
        prior=row.copy()
        ok(not apply([line],[row],()) and row==prior,'immutable before review '+str(j))
    x=turn(tk,tk,tk,tk)[0]
    rows=[[6000,15000,tk,None]]
    values=[x]
    ok(apply(values,rows,())==1 and not apply(values,rows,()),'apply once')
    ok('몇십 년' in Dialogue(Path('.'),()).translate(values[0],0),'translated excerpt')
    a='パソコンとかはさちゃんと最新モデルとかにして'
    k=examine(turn(a,a,a,a))
    ok(k and '최신형' in translate(k.text,()) and 'して' not in k.text,'open noun group')
    ok(not examine(turn(a,a,a,a+'ほしい')) and not examine(turn(a,a,a,a.replace('最新','最古'))),'unconfirmed request')
    a='同じだよねブラウン管の次に液晶が主流になった'
    k=examine(turn(a,a,a,a))
    ok(k and '액정' in translate(k.text,()) and '대세' in translate(k.text,()),'sequence')
    ok(not examine(turn(a,a,a,a.replace('液晶','プラズマ'))),'different technology')
    a='予備校に入ってから多分あの大学を受けるんだったら英語の方がいいよって言われて教えてもらって'
    k=examine(turn(a,a,a,a))
    ok(k and k.whole and k.src==a,'same advice')
    v=turn(a,a,a,a)
    v=(v[0],replace(v[1],trace=(v[1].trace[0],replace(v[1].trace[1],pts=tuple(t*.72 for t in v[1].trace[1].pts)))),*v[2:])
    ok(not examine(v),'unsupported ending')
    ok(not examine(turn(a,a,a,a.replace('英語','日本語'))) and not examine(turn(a,a,a,a,a.replace('英語','数学'))),'different class')
    ok(not examine(turn(a,a,a,a.replace('大学','高校'))) and not examine(turn(a,a,a,a.replace('多分',''))),'changed school or certainty')
    v=turn(a,a,a,a)
    v[0].traces=(v[0].traces[0],v[0].traces[1],replace(v[0].traces[2],pts=tuple(p+1.0 for p in v[0].traces[2].pts)))
    ok(not examine(v),'course alignment')
    a='買い替えたやつがついに白い点が出て'
    k=examine(turn(a,a,a,a))
    ok(k and '흰 점이' in translate(k.text,()),'visible defect')
    ok(not examine(turn(a,a,a,a.replace('白','赤'))) and not examine(turn(a,a,a,a+'こない')),'color or polarity mismatch')
