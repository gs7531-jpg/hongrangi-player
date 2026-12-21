"""Local counterfactuals for overlapping acoustic windows and saved cues."""
from types import SimpleNamespace as Box

def run(ok):
    import numpy as np
    from ja_voice import Line
    from ja_stitch import original,slots,whisper_trace,suggest,confirm,promote,Relief,lexical_dissent
    from ja_final import note_check
    from ja_tape import tape
    from dataclasses import replace
    s='今日はちゃんと帰ってきたよね'
    a,b=51.,54.5
    def source(kind,x=s,t=a,shift=0.,p=-.02):
        return tape(kind,t,b-a,x,list(x),[.27+.18*i+shift for i in range(len(x))],[p]*len(x))
    data=[source(t) for t in 'ksd']
    same=suggest(data,a,b,s)
    ok(same and same.text==s and same.whole and not same.reason,'acoustic agreement')
    for vals in ([],data[:1],data[:2],data[1:]*4,data+[source('w','今日はちゃんと帰ってきたよねじゃなくて')]):
        ok(not suggest(vals,a,b,s),'no other timed family or contradiction')
    for word in ('違った','じゃなくて','ダメ','薬','花子さん','18時','四万円','【不明】','行かない限り'):
        ok(not suggest(data,a,b,word+s),'no guessing '+word)
    ok(not suggest(data,a,b,s,terms=[('帰って','돌아와')]),'user term')
    ok(not suggest(data,a,b,s,nex=s),'duplicate at next cue')
    ok(not suggest(data,a,b,s,previous=s),'duplicate at last cue')
    ok(not suggest([source('d'),source('s',t=7.),source('k',t=8.)],a,b,s),'far from current time')
    ok(not suggest([source('d',p=-.7)]+data[:2],a,b,s),'low probability')
    samples=np.zeros(round((b-a)*16000),dtype='f')
    row=Line(a,b,s,'청취 불명')
    note_check(row,samples,a,s,s,.96,'')
    row.traces=(row.replay[2],source('k',t=0),source('s',t=0))
    row.spoken=Box(trace=(row.replay[2],source('d',t=0)))
    w={(a,b):[(a+.27+.18*i,a+.32+.18*i,ch,.93,1) for i,ch in enumerate(s)]}
    z=original(row,a,samples,w)
    ok([t.model for t in z]==list('ksdw') and all(abs(t.pts[0]-a-.27)<.01 for t in z),'anchor original')
    broken=samples.copy();broken[20]=.125
    for tm,buf in ((a,broken),(a+.15,samples),(a,samples[3:]),(a-1.,samples)):
        ok(original(row,tm,buf,w) is None,'changed samples')
    for wrong in [[(a-1.,a,'丸',.8,1)],[(a,a+.5,'丸',0.,0)],[(a,a-1.,'丸',1.,0)],[(a,a+.5,'丸',2.,0)]]:
        ok(whisper_trace(row,{(a,b):wrong}) is None,'bad word')
    ok(whisper_trace(row,{(a-1.,b):w[a,b]}) is None,'parent only')
    row.traces=(b'not this clip',*row.traces[1:])
    ok(len(original(row,a,samples,w))==2,'wrong direct proof')
    row.spoken.trace=(b'not this clip',row.spoken.trace[1])
    ok(len(original(row,a,samples,w))==1,'wrong third proof')
    ok(all(0<=l<h<=270001 and h-l<=176000 for l,h in slots(a,b,42.,270001)),'grid bounds')
    held=Relief(s,a+.5,b-.65,6.,len(s),False,True,True)
    ok(held.text=='…'+s+'…' and held.reason=='일부 청취 불명','partial both sides')
    row.clue=held
    ok(confirm(held,row,'',()),'admit a timed excerpt')
    for word in ('いや違う',s+'じゃなくて',s+'じゃない',s+'とは限らない','違うって'+s):
        row.additional=word
        ok(not confirm(held,row,'',()),'extra veto')
    row.additional=s
    row.dialogue_partial=('まだ分からない','일부 청취 불명')
    ok(not confirm(held,row,'',()),'different evidence')
    del row.dialogue_partial
    ok(not confirm(held,row,s,()) and not confirm(held,row,'',[('ちゃんと','제대로')]),'adjacent and terms')
    row.reason='수치 확인 필요'
    ok(not confirm(held,row,'',()),'never change reason for numbers')
    row.reason='청취 불명'
    lines=[row]
    rows=[[51000,54500,s,None]]
    ok(promote(lines,rows,())==1 and rows[0][:2]==[51500,53850] and lines[0].text==held.text,'restrict to attested time')
    ok(promote(lines,rows,())==0,'no second use')
    hit=[set('ksw')]*24
    for one,two in (('兄','弟'),('左','右'),('受','払'),('無料','有料'),('来','行'),('三','四'),('ない','ある')):
        ok(not lexical_dissent('今'+one+'のほうが近いね','今'+two+'のほうが近いね',hit),'lexical exclusion '+one)
