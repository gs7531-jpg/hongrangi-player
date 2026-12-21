"""Contrastive tests for rail, electrical parts and modality."""
def run(ok):
    from ja_spelling import finish
    from ja_voice import Line
    from ja_conversation import Reading
    from ja_scenes import context
    from ja_variants import heard
    from ja_ahead import paired_quote,quote_prefix
    for particle,new in [('를','을'),('가','이'),('는','은'),('와','과'),('로','로'),('도','도'),('에서','에서'),('의','의'),('입니다','입니다'),('야','이야'),('랑','이랑')]:
        s='다음 전차'+particle+' 출발.'
        t='다음 전철'+new+' 출발.'
        ok(finish('次の電車',s)==t and finish('次の電車',t)==t,'rail '+particle)
        for special in ('路面電車','戦車と電車','電車通り','チンチン電車','装甲車','自転車'):
            ok(finish(special,s)==s,'retain '+special+particle)
    for s in ('버스와 노면전차를 이용해요.','전차장에게 물어봐.','전차선부터 수리해요.','전차량이 멈췄어.'):
        ok(finish('電車',s)==s,'retain compound '+s)
    head='そういうこともあるんかって思ってたけど'
    k=head+'えっ何か熱くないみたいなこと思って'
    s=head+'、どんななんか暑くないみたいなことにあって。'
    t=head+'、どんどん、えっ、なんか暑くない?みたいなこともあって。'
    line=Line(0,6.296,k,'청취 불명','',-.194)
    check=lambda candidate,extra='':heard('temperature_quote',line,s,'',0.,Reading(candidate,-.115,.32,6.),extra)
    result=check(t)
    ok(result==(head+'…えっなんか暑くない？…','일부 청취 불명'),'head retained on consensus '+str(result))
    expected='그런 일도 있나 했는데… 어, 왠지 덥지 않아?…'
    if result:
        ok(paired_quote(result[0])==expected,'keep question as question')
        ok(context(result[0],result[0],False,'','',[])==expected,'context before MT')
        ok(not context(result[0],result[0],False,'','',[('暑','기온')]),'terms block')
    for wrong in ('あれ','そんなことない','そういうこともあるんかって思わなかったけど','勝手に思ってたけど',''):
        z=check(t.replace(head,wrong))
        ok(not z or not z[0].startswith(head),'missing prefix never added')
    for v in ('それは違う','勘違いだった','思ってない','記憶違い','そういうこともあるんかって思ってたけど'):
        ok(not quote_prefix(k,s,t,'',k+v),'no retraction '+v)
    for v in ('熱くない','厚くない','暑かった','暑くなかった','寒い'):
        ok(not check(t.replace('暑くない',v)),'condition '+v)
    for prior in ('空気を交換する…','機械を制御する','モーターを固定する','部屋を換気する…'):
        z='する部分が潰れてますみたいなんで'
        ok(context(z,z,False,'',prior,[])=='부분이 고장 난 것 같아서…','relative marker '+prior)
    for prior in ('空気を交換しない','冷たくするな','空気を交換した','職場に電話する',''):
        ok(not context(z,z,False,'',prior,[]),'no relative marker '+prior)
    ok(not context(z,z,False,'','空気を交換する…',[('空気','바람')]),'no relative over terms')
