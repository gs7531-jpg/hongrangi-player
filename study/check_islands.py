"""Offline tests for selective replay and immediate provisional captions."""
def run(ok):
    from ja_voice import Line
    from ja_conversation import Reading
    import ja_islands as loc
    from ja_overlap import years
    from ja_ahead import extract
    from ja_preview import stage
    from ja_repairs import render,support
    from ja_ranges import caption
    from types import SimpleNamespace as NS
    from unittest.mock import patch
    import numpy as np
    start=12.
    audio=np.zeros(16000*5,np.float32)
    phrase='適当に話してたからそうなのそうなの'
    t=list(np.linspace(0.,2.38,len(phrase)-8))+list(np.linspace(2.9,4.65,8))
    row=NS(text=phrase,tokens=tuple(phrase),timestamps=t)
    trace=loc.snapshot(audio,row)
    ok(trace is not None and loc.alignment(audio,trace,phrase)[0]==phrase,'match complete trace')
    bad=audio.copy()
    bad[3]=-.08
    ok(not loc.alignment(bad,trace,phrase),'sample changed')
    for stamps in ([*t[:-1],float('nan')],[*t[:-1],-.01],[*t[:-1],5.9],t[::-1],t[1:]):
        sample=NS(text=phrase,tokens=tuple(phrase),timestamps=stamps)
        x=loc.snapshot(audio,sample)
        ok(not loc.alignment(audio,x,phrase),'invalid times')
    ok(not loc.alignment(audio,trace,phrase+'よ'),'trace cannot follow other words')
    line=Line(start,start+4.9,'そうなのそうなの','청취 불명','',-.25)
    rec=NS(last_context=('',0),whisper=False,budget=lambda t:5.,calls=4,witness_cut=trace,last_witness=phrase)
    with patch.object(loc,'crop',return_value=(line.text,line.text)),patch.object(loc,'mark'):
        turn=loc.narrow(rec,line,audio,start)
        ok(turn and abs(turn.start-14.83)<.001 and turn.earlier.end==turn.start and turn.earlier.start==start and
            turn.end==line.end and not turn.reason and turn.earlier.reason=='청취 불명','split from a real acoustic boundary')
        ok(not loc.narrow(rec,line,bad,start),'never change time for a different waveform')
        rec.last_context=('そんな話はしてません',.96)
        ok(not loc.narrow(rec,line,audio,start),'strong contradiction vetoes')
        rec.last_context=('',0)
        rec.budget=lambda t:1.1
        ok(not loc.narrow(rec,line,audio,start),'do not run late crop when behind')
        rec.budget=lambda t:4.7
        for origin in (start+1,start-.95,None,float('nan')):
            ok(not loc.narrow(rec,line,audio,origin),'no PTS drift')
    with patch.object(loc,'crop',return_value=(line.text,'そうじゃない')):
        ok(not loc.narrow(rec,line,audio,start),'never use a one-reader crop')
    head='自分の部屋と台所と居間'
    raw=head+'と往復してないみたいな日って二十万三百歩ぐらいで一日終わっちゃうことがあって'
    hear=head+'を行き来した日って二三百歩ぐらいで一日'
    item=Line(10.,18.6,raw,'수치 확인 필요','',-.17)
    a=np.zeros(16000*9,np.float32)
    positions=np.linspace(.12,7.,len(hear))
    x='二十万三百歩ぐらいで一日終わっちゃうことが'
    y='二三百歩ぐらいで一日終わっちゃうことが'
    with patch.object(loc,'crop',return_value=(x,y)):
        val=loc.measured(item,hear,positions,'',0,a,rec)
        ok(val and val.text.startswith('…'+head+'…') and val.reason=='일부 청취 불명' and
           caption(val.text,()).startswith('[수치 확인 필요]') and not any(c in val.text for c in '二三百万'),
           'preserve known places without choosing a sum')
        for variant in (hear.replace('居間','学校'),hear.replace('歩','個'),hear+'違う',hear.replace('二三百','五六百')):
            ok(not loc.measured(item,variant,positions[:len(variant)],'',0,a,rec),'mask only the same exact nouns')
        ok(not loc.measured(item,hear,positions,'自分の部屋と玄関だけで百歩だった',.93,a,rec),'different third text')
    for clip in ((x,y+'ない'),(x,x),('三百人と話した',y),None):
        with patch.object(loc,'crop',return_value=clip):
            ok(not loc.measured(item,hear,positions,'',0,a,rec),'counter and crop consistency')
    core='ということは同じ時期に買ったものが次々に'
    b=Line(1.,7.8,core,'청취 불명','',-.16)
    s='ああ'+core+'4年目ね'
    d=Reading(core+'4年目ね',-.08,.18,6.5)
    ok(not years(b,s,'',0,d),'number needs corroboration')
    b.year_cut='4年目ね'
    ok(years(b,s,'',0,d)==(core+' ／ 4年目ね',''),'year needs independent exact interval')
    for s1,h,extra in [(s.replace('4','6'),'', ''),(s,core+'5年目ね',''),(s,'',core+'4ヶ月目ね'),(s.replace('同じ','別の'),'',''),(s.replace('次々','例外'),'','')]:
        ok(not years(b,s1,h,.91 if h else 0,d,extra),'year contradictions')
    b.year_cut='4年後ね'
    ok(not years(b,s,'',0,d),'do not confuse ordinal and relative year')
    opening='まだあるのよ'
    k='去年の春に居間のテレビが次は壊れたの'
    c='まだあるのよ去年春にう居間のテレビが次は壊れたの'
    z=Line(0,6,k,'청취 불명','',-.15)
    heard=Reading(opening+'。'+k,-.041,.18,5.62)
    v=support(z,c,'',0,heard)
    ok(v and not v[1] and '작년 봄' in render(v[0]) and '거실 TV가 고장 났어.' in render(v[0]),'preserve date room and actual device')
    for c1 in (c.replace('去年','今年'),c.replace('春','冬'),c.replace('テレビ','エアコン'),c+'とは言わなかった',c.replace('う','だめ')):
        ok(not support(z,c1,'',0,heard),'room and time veto')
    ok(not support(z,c,'去年の春に違うものが故障した',.89,heard),'unrelated third vote vetoes')
    if not v:return
    report='部分が潰れてますみたいなんで'
    line=Line(4.,7.,'みたいなんで','청취 불명','',-.20)
    reading=Reading('つる'+report,-.05,.05,2.4)
    s='する'+report
    ok(support(line,s,'',0,reading)==('…'+report,'일부 청취 불명'),'only the verified end of the report')
    ok(not support(line,s,'部分が正常だそうです',.88,reading),'opposing claim')
    ok(not render('自転車を壊したのは兄だよ') and not render('部品が壊れてないみたいです'),'no transitive / negative repair')
    a='寒すぎる気がするから'
    b='暖かい風が出ている気がするけど'
    z=Line(0,7,a+b,'청취 불명','',-.20)
    w=a+'22度まで上げようって言ったけど'+b
    display=extract(z,w,'',None,'',[],'')
    ok(display and '22' not in ''.join(display) and '추운' in display[1] and '따뜻한' in display[1],'uncontested wording only')
    rows=[[0,7000,z.text,'[청취 불명]']]
    ok(stage(z,rows,display)==1 and '일부 청취 불명' in rows[0][3],'provisional pair on the correct row')
    conflict=extract(z,w,w.replace('暖かい','冷たい'),None,'',[],'')
    ok(not conflict and stage(z,rows,conflict)==1 and rows[0][2:]==[z.text,'[청취 불명]'],'withdraw on new evidence')
    for bad in (w+'違う',w.replace('暖かい','冷たい'),w.replace('22','絶対に22'),w.replace('暖かい','暖かくない')):
        ok(not extract(z,w,'',None,bad,[],'') and not extract(z,bad,'',None,'',[],''),'no conflicting partial')
    ok(not extract(z,w,'',None,'',[('暖かい','따스한')],''),'no preview over a term')
    ok(not extract(z,w,'',None,'',[],'loan_party'),'no crossing a distinct dispute')
