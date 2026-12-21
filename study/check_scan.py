"""Live rechecks cannot hold the first caption, cross into another row,
override user terms, or publish outside the samples of the original cue."""
from types import SimpleNamespace as NS
def run(ok):
    import numpy as np
    from hashlib import sha256
    from concurrent.futures import Future
    from dataclasses import replace
    from ja_scan import stage,interval,shifted,Scan,review,adjust
    from ja_tape import tape
    from ja_voice import Line
    from ja_final import note_check
    from ja_stitch import Relief
    from ja_recheck import Revisit
    from ja_pending import Deferred
    import ja_listen,ja_tape
    x='今日はちゃんと帰ってきたよね'
    a=19.75;b=25.
    clip=np.linspace(.01,.18,round((b-a)*16000),dtype='f')
    content=np.zeros(27*16000,dtype='f')
    content[round(a*16000):round(b*16000)]=clip
    line=Line(a,b,x,'청취 불명')
    note_check(line,clip,a,x,'',0.,'')
    digest=sha256(memoryview(clip)).digest()
    def grid(family,start=0.,length=b-a,delay=.26):
        return tape(family,start,length,x,list(x),[delay+.18*i for i in range(len(x))],[-.01]*len(x))
    line.traces=(digest,grid('k'),grid('s'))
    line.later=(None,x)
    direct=NS(trace=(digest,grid('d')))
    when=interval(a,b,0.,len(content))
    ok(when==(16*16000,27*16000),'align to 6s grid')
    ok(interval(19.7,28.28,0.,32*16000)==when,'complete clause before a cropped tail')
    ok(interval(19.7,29.4,0.,32*16000) is None,'insufficient coverage')
    ok(interval(19.7,28.28,0.,27*16000) is None,'incomplete source at seek')
    ok(interval(19.7,28.28,14.5,round(18*16000))==(24000,200000),'grid with a nonzero origin')
    ok(interval(19.7,28.28,22.,15*16000) is None,'reject changed origin')
    ok(interval(a,b,0.,18*16000) is None,'no available lookahead')
    ok(interval(a,b,24.,320000) is None,'late initial seek')
    ok(shifted(direct,digest,round(a*16000),len(clip)).offset==a,'stable offset')
    for tag,offset,count in ((b'z',0,len(clip)),(digest,-12,len(clip)),(digest,0,len(clip)-1)):
        ok(shifted(direct,tag,offset,count) is None,'parent mismatched')
    q=Deferred(NS(enabled=True))
    ok(q.queued()==0,'fresh queue')
    q.close()
    state=[]
    class Backlog:
        def __init__(self):self.work=0
        def queued(self):return self.work
        def ask(self,samples,priority):
            self.task=Future()
            state.append((priority,len(samples)))
            return self.task
    backlog=Backlog()
    ctx=NS(total=0,quality=False,dialog=NS(terms=[],prev='',stop=0),
           rec=NS(k2=True,sense=True,turns=NS(enabled=True,backlog=backlog)),lead=lambda t:12.)
    def reader(model,kind,pcm,at):raise AssertionError('foreground acoustic stage')
    mb=ja_listen.mb;decode=ja_tape.decode
    ja_listen.mb=lambda:8000;ja_tape.decode=reader
    try:
        stage(ctx,line,content,0.)
        ok(not hasattr(line,'scan') and not state,'no first cue delay')
        ctx.total=1;ctx.quality=True
        stage(ctx,line,content,0.)
        ok(not hasattr(line,'scan') and not state,'precise branch separate')
        ctx.quality=False;ctx.dialog.terms=[('今日','오늘')]
        stage(ctx,line,content,0.)
        ok(not hasattr(line,'scan') and not state,'no user term substitution')
        ctx.dialog.terms=[]
        bad=content.copy();bad[round(a*16000)+20]=1
        stage(ctx,line,bad,0.)
        ok(not hasattr(line,'scan') and not state,'changed input rejected')
        for slack,queued,ram in [(0.,0,8200),(4.,0,4200),(12.,3,8200),(8.,1,8200),(7.,0,1800)]:
            ctx.lead=lambda t:slack
            backlog.work=queued
            ja_listen.mb=lambda:ram
            stage(ctx,line,content,0.)
            ok(not line.scan.future and not state,'insufficient lead or resources')
            del line.scan
        ctx.lead=lambda t:12.
        backlog.work=0
        ja_listen.mb=lambda:8000
        stage(ctx,line,content,0.)
        stage(ctx,line,content,0.)
        ok(state==[(-1,176000)],'only one low priority job')
    finally:
        ja_tape.decode=decode
        ja_listen.mb=mb
    pending=review(line,None,'',0.,'')
    ok(pending==(None,True),'pending must not block')
    assert line.scan
    where,n,proof=line.scan.extra
    d=grid('d',0.,11.,a-where/16000+.26)
    response=NS(trace=(proof,d))
    backlog.task.set_result(response)
    item,wait=review(line,None,'',0.,'')
    ok(item is not None and item.reason=='일부 청취 불명' and item.end<b and not wait,'timed part')
    if item is None:return
    old=[round(a*1000),round(b*1000),x,'[청취 불명]']
    for row in ([*old[:3],'manual'],[old[0]+1,*old[1:]],[*old[:2],'先',old[3]]):
        prev=row.copy()
        ok(not adjust(item.aligned,line,row,[row]) and row==prev,'no changed row')
    ok(not adjust(item.aligned,line,old,[old.copy()]),'different row')
    ok(not adjust(item.aligned,line,old,[old,[26000,27400,x,'같음']]),'neighbour duplicate')
    ok(not adjust(item.aligned,line,old,[[12000,20000,'まだ','아직'],old]),'overlap')
    other=old.copy()
    ok(adjust(item.aligned,line,other,[other]) and other[1]==round(1000*item.end),'shorten only to real part')
    ok(not review(line,None,'',0.,x+'じゃなくて')[0],'last negative veto')
    line.additional=''
    bad=replace(line.scan,proof=b'mismatch')
    correct=line.scan
    line.scan=bad
    ok(not review(line,None,'',0.,'')[0],'late wrong digest')
    line.scan=correct
    class Dialog:
        names={};terms=()
        def translate(self,row,level):return '오늘은 제대로 돌아왔지… [일부 청취 불명]'
    v=Revisit()
    v.defer(line,Dialog())
    # Force the acoustic-only branch. No newer Whisper or full dialogue
    # candidate should overwrite what a user has already corrected.
    ok(v.update([old])==1 and old[3].endswith('[일부 청취 불명]') and old[1]==other[1],'revisit and source clock')
    ok(not v.held and not v.update([old]),'no repeated edits')
    c=Future();c.cancel()
    line.scan=replace(correct,future=c)
    ok(review(line,None,'',0.,'')==(None,False),'cancelled window')

    # A complete prefix can be shown before the slowest independent
    # reader responds. The preview is a time-and-text transaction.
    from ja_preview import stage as apply_mask,withdraw
    from ja_scan import peek
    from copy import copy
    line.scan=correct
    old=[round(a*1000),round(b*1000),x,'[청취 불명]']
    for intent in ('accept','revert','edit','replace','extend','similar','vanish','last','expire','narrow','badsign','past'):
        temp=copy(line)
        right=[26100,28200,x if intent=='similar' else 'では','기타']
        row=old.copy()
        rows=[row,right] if intent!='last' else [row]
        prev=right.copy()
        changing=(item.text,'제대로 돌아왔지… [일부 청취 불명]')
        if intent=='badsign':changing=(item.text,'태그 없음')
        if intent=='past':changing=('다른 원문',changing[1])
        supported=intent not in ('similar','last','badsign','past')
        altered=apply_mask(temp,rows,changing,item.aligned)
        ok(altered==int(supported),'mask install '+intent)
        if not supported:
            ok(row==old,'not eligible '+intent)
            continue
        visible=row.copy()
        ok(row[0]==old[0] and row[1]<old[1] and row[2:]==list(changing),'partial range '+intent)
        ok(not apply_mask(temp,rows,changing,item.aligned) and row==visible,'stable mask '+intent)
        if intent=='edit':row[3]='my correction'
        if intent=='extend':row[1]+=1
        if intent=='replace':rows[0]=row.copy()
        if intent=='vanish':rows.pop(0)
        if intent=='narrow':right[0]=row[1]+1;prev=right.copy()
        if intent=='expire':withdraw(temp.shown,rows)
        else:apply_mask(temp,rows,None)
        if intent in ('expire','accept','revert'):ok(row==old,'whole restore '+intent)
        elif intent=='edit':ok(row[3]=='my correction','preserve manual Korean')
        elif intent=='extend':ok(row[1]==visible[1]+1,'preserve manual clock')
        elif intent=='narrow':ok(row[1]<right[0] and row[3]=='[청취 불명]','veto unsafe overlap')
        else:ok(rows==([visible,right] if intent=='replace' else [right]),'identity '+intent)
        ok(right==prev,'preserve adjacent cue '+intent)
    def ready(v):
        f=Future();f.set_result(v);return f
    trial=copy(line)
    trial.turn=ready(direct)
    trial.supplement=(Future(),'',0.,'')
    spoken=ready({(a,b):(x,.96)})
    ok(not peek(trial,spoken,()),'short untrusted body excluded')
    phrase='明日は迎えに行かなくていいって言ったよね'
    trial=Line(a,b,phrase,'청취 불명')
    note_check(trial,clip,a,phrase,'',0.,'')
    trial.later=(None,phrase)
    trial.supplement=(Future(),'',0.,'')
    def token(family,origin=0.,dur=b-a,shift=.14):
        return tape(family,origin,dur,phrase,list(phrase),[shift+.138*i for i in range(len(phrase))],[-.012]*len(phrase))
    local=(token('s',a,b-a,.14),token('k',a,b-a,.14))
    trial.turn=ready(NS(trace=(digest,token('d')),text=phrase))
    distant=ready(NS(trace=(proof,token('d',0.,11.,a-where/16000+.14)),text=phrase))
    details=(where,n,proof)
    trial.scan=Scan(a,b,phrase,'',digest,len(clip),round(a*16000),local,distant,details,())
    first=ready({(a,b):(phrase,.97)})
    found=peek(trial,first,())
    ok(found and found[0].stop<b and '데리러 가지 않아도' in found[1][1] and '[일부 청취 불명]' in found[1][1],'live prefix before extra '+str(found))
    ok(not peek(trial,Future(),()),'waiting for timed reader')
    ok(not peek(trial,ready({(a,b):(phrase,.31)}),()),'insufficient evidence')
    ok(not peek(trial,first,[('明日','내일')]),'uncertain glossary')
    hold=copy(trial)
    hold.turn=ready(NS(trace=(b'changed',token('d')),text=phrase))
    ok(not peek(hold,first,()),'changed first signature')
    hold.turn=trial.turn
    hold.scan=replace(trial.scan,extra=(where,n,b'changed',*details[3:]))
    ok(not peek(hold,first,()),'changed second signature')
    hold.scan=replace(trial.scan,future=Future())
    ok(not peek(hold,first,()),'background window still busy')
    trial.supplement[0].set_result('明日は迎えに行かなきゃいけない')
    ok(not peek(trial,first,()),'late decision must be authoritative')

    from ja_scan import core_agreement
    msg="こんなに難しいことはできないんだよね"
    s=Relief(msg,a,a+3.18,1.,len(msg),False,False,True)
    def part(model='d',origin=a-.27,start=0.,text=msg):
        clocks=[0.,0.]+[.48+(j-2)*.15 for j in range(2,len(text))]
        return tape(model,origin,7.,text,list(text),[start+t for t in clocks],[-.01]*len(text))
    first=part()
    second=part(origin=a-1.,start=.9)
    original=(part('k'),part('s',start=.42))
    ok(core_agreement(s,first,second,original),'zero-marked first token verified on longer context')
    ok(not core_agreement(s,first,first,original),'same TDT buffer cannot give timing')
    ok(not core_agreement(s,first,second,(part('k'),part('k'))),'same family')
    ok(not core_agreement(s,first,second,(original[0],part('s'))),'no other onset in timing range')
    ok(not core_agreement(s,first,part(origin=a-1.,start=.67),original),'too early for caption')
    ok(not core_agreement(s,first,part(origin=a-1.,start=1.7),original),'disputed time')
    ok(not core_agreement(s,first,second,(part('k',text=msg.replace('難しい','易しい')),original[1])),'opposite adjective')
    ok(not core_agreement(s,first,second,(part('k',text=msg.replace('できない','できる')),original[1])),'different polarity')
    for tail in ('ない','じゃない','って言われた','っていうか','とは限らない','わけじゃない'):
        ok(not core_agreement(s,part(text=msg+tail),second,original),'adversative first '+tail)
        ok(not core_agreement(s,first,part(origin=a-1.,start=.9,text=msg+tail),original),'adversative next '+tail)
        ok(not core_agreement(s,first,second,(part('k',text=msg+tail),original[1])),'adversative original '+tail)
