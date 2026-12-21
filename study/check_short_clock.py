"""Closed turns, explicit totals, conflicting time and neighbouring clauses."""
def run(ok):
    from ja_voice import Line
    from ja_tape import tape
    from ja_fragments_clock import investigate,apply,interval,simple,consent
    from ja_explicit_total import locate,render,corroborate
    from dataclasses import replace
    a,b=10.,12.
    phrase='お疲れ様でした'
    def make(f,raw=phrase,off=0.,late=0.,p=-.03):
        times=[.24+.16*i+late+off for i in range(len(raw))]
        return tape(f,a-off,6.,raw,list(raw),times,[p]*len(raw))
    def test(text=phrase,part=phrase,suffix='',bias=0.,prob=-.02):
        return [make(f,part+suffix if f=='d' else text,t,bias if f=='s' else 0.,prob if f=='k' else -.03)
                for t in (0.,.35) for f in 'ksd']
    def line(text=phrase,start=a,end=b):
        x=Line(start,end,text,'청취 불명')
        x.replay=(160000,int((end-start)*16000),b'x',text,'',0.,'')
        return x
    def hold(x,options):
        x.inserts=(x.start,x.end,x.text,x.replay[:3],options)
        return [int(x.start*1000),int(x.end*1000),x.text,None]
    x=line()
    base=test()
    z=investigate(x,base)
    ok(len(z)==1 and z[0].repeat==2 and simple(z[0].src)=='수고하셨습니다.','closed turn evidence')
    for group in (base[:3]*4,base[:5],base[1:3]+base[4:],test(bias=.45),test(prob=-.6),test(suffix='?'),
                  test(suffix='って聞いた。'),test('ありがとう'),test('もう終わった'),test(suffix='わけじゃない'),
                  base+[make('s','お疲れ様でしたって言った')],base+[make('k','仕事をしてなかった')]):
        ok(not investigate(x,group),'incomplete or contradicted trace')
    ok(not investigate(x,base,(('お疲れ','번역'),)),'term lock')
    ok(not investigate(line(start=4.,end=7.),base),'outside held turn')
    ok(not tape('k',0.,2.,'東京',['東','京'],[.7,.3],[0.,0.]),'monotone clock')
    ok(not simple('どれを選んだ') and not simple('もう終わった？') and not simple('「ありがとう」'),'explicit question only')
    ok(simple('どれを選んだ？')=='어느 걸 골랐어?' and not simple('何を借りた?',(('借り','빌려'),)),'explicit action')
    if z:
        row=hold(x,z)
        real=z[0]
        def cut(prev=None,nex=None,v=real):
            return interval(x,v,x,row,prev,nex,())
        ok(cut() and not cut(v=replace(real,lo=10.8)),'bound selection')
        ok(not cut([9000,10100,'そう',None]) and not cut(None,[11900,13000,'予定',None]),'no collision')
        ok(not cut([9000,10000,'そうだったら',None]) and not cut(None,[12000,13300,'って言われた',None]),'keep quotation and condition')
        ok(not cut([9000,9800,phrase,None]),'already present')
        row[3]='완료'
        ok(not cut(),'no replacement of a translated cue')
        row[3]=None
        x.additional=phrase+'というわけではない'
        ok(not cut(),'negative continuation')
        x.additional=''
        x.replay=(0,)+x.replay[1:]
        ok(not cut(),'changed replay')
        x.replay=(160000,)+x.replay[1:]
        lines,rows=[x],[row]
        ok(apply(lines,rows,[x],())==1 and lines[0].reason=='' and rows[0][2]==phrase,'restore at bounded time')
    ask='どれを選んだ'
    x=line('はい',a,a+7.)
    data=test(ask,ask,'?')
    options=investigate(x,data)
    ok(len(options)==1 and options[0].question,'distinct question')
    if options:
        row=hold(x,options)
        z=options[0]
        ok(not consent(x,z,()),'long interval needs a verifier')
        x.additional=ask+'？'
        ok(consent(x,z,()),'long interval with corroboration')
        y=Line(13.,17.,'選んだよ…','일부 청취 불명')
        rows=[[13000,17000,y.text,None]]
        lines=[y]
        ok(apply(lines,rows,[x],())==1 and len(lines)==len(rows)==2 and lines[1] is y and rows[0][1]<=13000,'second voice in available space')
    s='同じ学校に3回合計3回でしたよね'
    ok(render(s)=='같은 학교에 3번, 총 3번이었죠?','institution count repeated')
    for v in [s[:-1],s.replace('3回','4回',1),s.replace('学校','人'),s.replace('合計','最低'),
              s+'って思う',s.replace('合計','合計で'),s.replace('3回','3人'),s.replace('3回','13回'),s+'じゃない']:
        ok(not render(v),'reject competing totals')
    ok(not render(s,(('学校','교내'),)),'term overrides total')
    x=line('だよね',a,a+7.)
    z=locate(x,[make(f,s) for f in 'ksd'])
    ok(len(z)==1,'three readers matching two clocked counts')
    if z:
        v=z[0]
        ok(corroborate(v,x,s,'',0.) and not corroborate(v,x,s,s.replace('3','5'),.89),'veto changed total')
        ok(not corroborate(v,x,'',s,.6) and not corroborate(v,x,s+'じゃなくて','',0.),'weak or changed intention')
    for seq in [[make('d',s),make('d',s),make('s',s)],[make('k',s),make('d',s),make('s',s,late=.42)],
                [make('d',s),make('k',s),make('s',s.replace('3','5',1))],
                [make('d',s.replace('3','4',1)),make('s',s),make('k',s)]]:
        ok(not locate(x,seq),'total dissent')
