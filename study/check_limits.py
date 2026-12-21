"""Tail polarity, open objects, tense and cues that receive late results."""
def run(ok):
    from ja_scenes import context
    from ja_open_clause import render
    from ja_everyday_limits import resolve as limits
    from ja_supposition import resolve as mood,distrust
    from ja_dialog import number_ok,counts,audit
    from ja_voice import Line
    from ja_pipeline import Dialogue
    from pathlib import Path
    state=Dialogue(Path('.'),(),False)
    def match(x,expect):
        k=context(x,x,'','','',())
        ok(k and expect in k,'intent '+x+' '+str(k))
        ok(k and not distrust(x,k) and not audit(x,k,()),'veto '+x+' '+str(k))
    for x,y in [
        ('もともと私若い時から運動を','난 원래 젊을 때부터 운동을…'),
        ('小さい時からずっとピアノを','어릴 때부터 쭉 피아노를…'),
        ('俺が財布を？','내가 지갑을?'),
        ('昨日の夜にこの写真を','어젯밤 이 사진을…'),('子どものころから日本語の勉強を','어릴 때부터 일본어 공부를…'),
        ('結婚する前は毎日料理を','결혼 전에는 매일 요리를…'),
        ('先週から家で勉強を','지난주부터 집에서 공부를…'),
        ('昔はよく友達と映画を','예전에는 친구와 자주 영화를…'),
        ('友達があのチケットを','친구가 그 표를…'),
        ('それは私がやったことにしといて。','그건 내가 한 걸로 해 줘.'),
        ('とりあえずなかったことにしよう。','일단 없었던 걸로 하자.'),
        ('聞かなかったことにしてください。','못 들은 걸로 해 주세요.'),
        ('次に同じことがあったらって思うと','다음에 같은 일이 생긴다고 생각하면…'),
        ('もしまた失敗したらと思うと怖くて。','혹시 또 실패한다고 생각하면 무서워서…'),
        ('まるで私が悪いみたいな言い方しないでよ。','마치 내가 잘못한 것처럼 말하지 마.'),
        ('彼だけが頼んだような言い方をしないでください。','그 사람만 부탁한 것처럼 말하지 마세요.'),
        ('写真を撮らないでほしかった。','사진을 찍지 않았으면 했어.'),
        ('本当は写真を撮ってほしくなかったんです。','사실 사진을 찍지 않았으면 했어요.'),
        ('先に帰らないで欲しかったのに。','먼저 돌아가지 않았으면 했는데…'),
        ('たまに歩くだけでもう精一杯。','걷는 것만으로도 힘에 부쳐.'),
        ('歩くだけでも精いっぱいなんですけど','걷는 것만으로도 힘에 부치는데요…'),
        ('私にとってはジョギングはもう無理','나한테 조깅은 무리야.'),
        ('駅の近くでジョギングしてる人もいるけど','역 근처에서 조깅하는 사람도 있는데…'),
        ('これからもっとどんどん老化していった時に筋肉なさすぎて立てないとか','서지도 못할 수 있잖아.'),
        ('年を取ったら体力がなくて走れないかもしれません','뛰지도 못할지도 몰라요.'),
        ('なんか情けなさすぎてもう悲しいなって思って','너무 한심해서 슬프다는 생각이 들어서…'),
        ('こんなんじゃ寝たきりまっしぐらだよね。','누워서만 지내게 생겼지.'),
        ('テレビなんかもう何十年もつのって感じだよ','대체 몇십 년이나 쓰나 싶어.'),
        ('この冷蔵庫あと何年もつかな。','앞으로 몇 년 쓸 수 있을까?'),
        ('バッテリーはどのぐらい持ちますか？','배터리는 얼마나 가나요?'),
        ('20年ぐらいいけるよね、下手したら。','어쩌면 20년 정도는 거뜬하겠지?'),
        ('電池はどのくらいもつの？','배터리는 얼마나 가?'),
        ('新しいのに買い替えたばかりなのに。','바꾼 지 얼마 안 됐는데…'),
        ('こんな前時代的なテレビ見たことないって言われた。','구식 TV는 본 적이 없다는 말을 들었어.'),
        ('ブラウン管の次に液晶が主流になった時に','브라운관 다음으로 LCD가 대세가 됐을 무렵에…'),
        ('買い替えたテレビに白い横線が出てきた。','새로 산 TV에 흰 가로줄이 생겼어.')]:
        match(x,y)
    for mark in ['もともと私若い時から運動をしてたんだ。','私は昨日財布をなくした。','私は新聞を読んだ。','お茶を二つ。',
            '道を','この道をまっすぐ行ってください。','私は明日ここに来る。','「昔はよく映画を」','仕事をしない。','ケーキを！',
            'この本を売ったのを','私が昨日あの写真を撮ったと思う？']:
        ok(not render(mark),'not an object ending '+mark)
    for source in ('良い旅を。','よいお年を。','素敵な一日を。'):
        ok(bool(render(source)) and '…' not in render(source),'salutation')
    ok(not render('私が映画を',(('映画','영화'),)),'glossary before cut')
    for src in ('写真を撮ってほしかった。','写真を撮らないでほしい。','写真を撮ってほしくなかったって言った？',
         'みんなと一緒に行きたい。','また会えたらいいなって思うと','そうなったらいいのに。','いつも会えたらと思うと',
         'まるで私が悪いみたいな言い方だ。','後で会おうね。','給料を払ったことにしてない。','傘を買ったらどう？',
         '会わなければ良かった。','見たことにしなかった。','見たことにしたくない。','来たことにしないでください。'):
        ok(not mood(src),'do not translate a different act '+src)
    for src in ('精一杯頑張るから。','水を一杯飲んだ。','歩くことにした。','ご飯を一杯食べるので精一杯。','電池は長持ちしない。',
          'テレビを持ってもらった。','テレビを買ってもいいですか。','買い替えたやつが、ついに黒い線が出なかった。',
          '買い替えたやつが黒い線が出るようになったとは思わなかった。','新品に買い替えなかった。','そう思わない。',
          '電池はあと20分しかもちません。','ブラウン管がまだ現役。','あの時運動をしてなかったら。'):
        ok(not limits(src),'avoid novel quantity or polarity '+src)
    ok(not limits('買い替えたテレビに黒い線が出た',(('テレビ','수상기'),)),'terms protected')
    ok(counts('精一杯')==[] and counts('ビール一杯')==['1'] and counts('十年')==['10'],'counter vs idiom')
    ok(not number_ok('何十年もつの？','10년 가?') and number_ok('何十年もつの？','몇십 년 가?'),'open duration')
    ok(not number_ok('十分でいい。電池は30分。','전지는 몇십 분 가요.'),'measured duration protected')
    for j,k in [('筋力がなくて歩けないとか','걸어야겠다.'),('次に同じことがあったらって思うと','그런 일이 또 생겼으면 좋겠다.'),
                ('写真を撮らないでほしかった。','사진을 찍었으면 했어.'),('立てないとか','세워야겠다.')]:
        ok(distrust(j,k),'reject reversal '+k)
    ok(not distrust('話せないことはない。','말할 수는 있어.'),'double negation')
    pic='写真を撮らないでほしかった。'
    ok(distrust(pic,'사진을 찍지 않았으면 좋겠어.'),'the wish was in the past')
    ok(not distrust(pic,'사진 찍지 말아 달라고 했어.'),'preserved past wish')
    for term,expect in [('사진','사진을 찍지 않았으면 했어.'),('스냅 사진',''),('사진첩','')]:
        ok(context(pic,pic,'','','',(('写真',term),))==expect,'literal glossary before mood '+term)
    with_term=Dialogue(Path('.'),(('写真','사진'),),False)
    ok(with_term.translate(Line(0.,2.,pic),0)=='사진을 찍지 않았으면 했어.','glossary with a past wish')
    ok(not context('「写真を撮らないでほしかった」',pic,'','','',(('写真','사진'),)),'no quoted claim takeover')
    ok(not context(pic,pic,'','','',(('写真','사진'),('撮ら','찍지'))),'second preference remains authoritative')
    # No inferred university where no explicit near anchor has been seen.
    generic='二つくらい受けてもいいよって言ってたはずだけど'
    z=Line(8.,11.,generic)
    ok('군데' not in state.translate(z,0),'no assumption from generic count')
    state.academic_at=4.
    ok('두 군데 정도는 지원해도' in state.translate(z,0),'recent explicit university')
    z.start=32.;z.end=35.
    ok('군데' not in state.translate(z,0),'scope expires')
    from ja_recheck import checkpoint
    from concurrent.futures import Future
    from types import SimpleNamespace as NS
    p,c=Future(),Future()
    calls=[]
    l=NS(turn=c)
    session=NS(visible_through=None,refresh=lambda:calls.append(1),revisit=NS(held=[(l,p,'',None)]))
    checkpoint(session)
    session.visible_through=2.
    checkpoint(session)
    ok(not calls,'wait for state transition')
    p.set_result({})
    checkpoint(session);checkpoint(session)
    ok(len(calls)==1,'one refresh for a completed preview')
    c.set_result('yes');checkpoint(session)
    ok(len(calls)==2,'new evidence wakes second opportunity')

    from ja_bridge import adjust
    def change(l,r,p,k,wait=160):
        x=[0,2000,l,p];y=[2000+wait,4300,r,k]
        adjust(x,y,())
        return (x[3],y[3])
    l='若い時から運動を'
    u='젊을 때부터 운동을…'
    ok(change(l,'俺が財布を？',u,'내가 지갑을?')[0]==u,'different subject and object')
    ok(change(l,'毎日しています。',u,'매일 하고 있어요.')==('젊을 때부터 운동을','매일 하고 있어요.'),'open exercise and predicate')
    ok(change(l,'してなかったんです。',u,'안 했어요.')[0]=='젊을 때부터 운동을','negative continuation')
    ok(change(l,'してなかったんです。',u,'안 했어요.',910)[0]==u,'separate interval')
    ok(change('昔はよく本を','読んでたんだ。','예전에는 자주 책을…','읽었어.')[0]=='예전에는 자주 책을','verbal completion')
    ok(change('昨日財布を','作ってみたらどう？','어제 지갑을…','만들어 보는 건 어때?')[0]=='어제 지갑을…','open object next question')
    l='次に同じことがあったらって思うと'
    t='다음에 같은 일이 생긴다고 생각하면…'
    ok(change(l,'まるで私が悪いみたいな言い方しないでよ。',t,'그런 식으로 말하지 마.')[0]==t,'next accusation')
    ok(change(l,'怖い。',t,'무서워.')[0]==t[:-1],'explicit outcome')
