"""Grounding of partial captions: joint timing, dissent and stale renders."""
from types import SimpleNamespace as NS

def run(ok):
    from ja_passages import survey,decide,guard,norm,prepare,apply,counts
    from ja_tape import tape
    from ja_voice import Line
    from dataclasses import replace
    from ja_final import note_check
    from ja_scan import review,Scan,adjust
    import numpy as np
    a,b=8.,16.
    body='先月から英語の教室に通い始めたんだけど'
    def t(f,x=body,shift=0.,offset=a,delay=.42,p=-.025):
        return tape(f,offset,b-a,x,list(x),[delay+.176*j+shift for j in range(len(x))],[p]*len(x))
    def pick(raw,inputs,q='',w='',p=0.,left='',right='',terms=(),old=None):
        z=survey(a,b,raw,inputs,terms)
        return decide(z,a,b,raw,q,w,p,left,right,terms,old)
    base=[t(f) for f in 'ksd']
    r=pick(body,base)
    ok(r and r.mask_right and not r.mask_left and r.text==body+'…' and r.reason=='일부 청취 불명','partial interval')
    ok(r and a==r.start and b-2>r.stop>a+2,'cut stops at words')
    ok(pick(body,base*3)==r,'duplicate windows are not different recognizers')
    ok(not pick(body,[t('k'),t('d'),t('d')]),'distinct recognizers')
    ok(not pick(body,[t('k',shift=1.8),t('s',shift=1.9),t('d')]),'off-clock')
    ok(not pick(body,[t('k'),t('s'),t('d',p=-.35)]),'bad score')
    ok(not pick(body,base,terms=[('教室','교실')]),'respect terms')
    ok(not pick(body,base,left=body),'already on screen')
    ok(not pick(body,base,old=(body+'…','일부 청취 불명')),'respect earlier partial')
    ok(not pick(body,base,old=('誰かが…','일부 청취 불명')),'cannot replace different fragment')
    for extra in ('誰かの話','今日は寒い'):
        ok(bool(pick(body,base,q=extra)),'unrelated does not affect verified words')
    for x in ('じゃない','なんて冗談','って言われた','ことはない','と聞いた','いや違う','わけじゃない','なんて言ってない','なんて嘘','としたら'):
        ok(not pick(body,base,q=body+x),'later dissent '+x)
        ok(not pick(body,base,w=body+x,p=.88),'late whisper '+x)
    for pre in ('それがないと','そうじゃないと','例えばそうだったら','いやそれは違うって','まだ行けない限り','もし'):
        ok(not guard(norm(body),pre+body),'condition '+pre)
    for p in ('この前の話は分からないよね','その薬は何回飲んだんだっけ','パスワードは何だったっけ','電話番号が違うんだよね','山田さんはあの人だよね'):
        if p.startswith('この'):continue
        ok(not pick(p,[t(k,p) for k in 'ksd']),'risky '+p)
    count='私なんか三つくらい受けていいよって言ってたはずなんだけど'
    kana=count.replace('だけど','ですけど')
    digit=count.replace('三','3')
    pair=[t('d',count),t('k',kana),t('s',digit)]
    ok(bool(pick(kana,pair)),'spoken count and register')
    ok(counts(norm('十七回'))==() and counts(norm('第2回'))==() and counts(norm('1回り'))==(),'counter boundary')
    for other in (digit.replace('3','4'),digit.replace('3','13'),digit.replace('3','第3'),digit.replace('3つ','3回')):
        ok(not pick(kana,[t('d',count),t('k',kana),t('s',other)]),'different value or unit '+other)
        ok(not pick(kana,pair,q=other),'conflicting verifier '+other)
    ok(not pick(kana,pair,q=count+'じゃない'),'not a permission')
    ok(not pick(kana,pair,q=count.replace('いいよ','いけないよ')),'permission reversed')
    x=Line(a,b,body,'청취 불명')
    note_check(x,np.zeros(128000,np.float32),a,body,'',0.,'')
    prepare(x,base,())
    grid=[[8000,16000,body,None]]
    lines=[x]
    for row in ([8000,16000,body,'[청취 불명]'],[8000,16000,'other',None],[8000,10000,body,None]):
        ok(not apply(lines,[row],()) and lines[0] is x,'never overwrite changed rows')
    tag=x.replay
    x.replay=(*tag[:2],b'1'*32,*tag[3:])
    ok(not apply(lines,grid,()),'different PCM')
    x.replay=tag
    x.additional=body+'って言われた'
    ok(not apply(lines,grid,()),'veto at export')
    x.additional=''
    ok(apply(lines,grid,())==1 and lines[0].text==body+'…' and grid[0][1]==round(r.stop*1000),'exact saved times')
    ok(not apply(lines,grid,()),'idempotent')
    x.scan=Scan(a,b,body,'',tag[2],tag[1],tag[0],tuple(base[:2]),None,(),())
    d=NS(trace=(tag[2],t('d',offset=0.)))
    y,wait=review(x,d,'',0.,'')
    ok(y and hasattr(y,'aligned') and not wait and y.reason=='일부 청취 불명','ready on live review')
    old=[8000,16000,body,'[청취 불명]']
    if y and hasattr(y,'aligned'):
        ok(adjust(y.aligned,x,old,[old]) and old[1]==round(y.end*1000),'retime in place')
    ok(not review(x,NS(trace=(b'_',d.trace[1])),'',0.,'')[0],'stale live reader')
    ok(not review(x,d,'',0.,body+'って言われた')[0],'late live veto')
