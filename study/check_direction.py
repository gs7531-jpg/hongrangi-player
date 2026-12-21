"""Hold inverted commands and catch dropped speakers and stale futures."""
def run(ok):
    from ja_polarity import check,resolve as plea
    from ja_preparation import resolve as pre
    from ja_scenes import context
    from ja_dialog import audit
    from ja_context import Local,decode
    from unittest.mock import patch
    from types import SimpleNamespace as NS
    from concurrent.futures import Future
    from pathlib import Path
    for prefix,base,target in [('','やら','하'),('','言わ','말하'),('','行か','가'),('','来','오'),('','書か','쓰'),
            ('','諦め','포기하'),('','読ま','읽'),('','食べ','먹'),('','待た','기다리'),('','話さ','얘기하'),
            ('','使わ','쓰'),('','決め','정하'),('','信じ','믿'),('','買わ','사'),('','見','보')]:
        for ending,ko in [('ないで','지 마.'),('ないでくださいね','지 마세요.'),('ないでよ','지 마.'),('ないでってば','지 말라니까.'),
            ('なきゃよかったんだ','지 말 걸 그랬어.'),('なければ良かったです','지 말 걸 그랬어요.'),('なけりゃよかったな','지 말걸…')]:
            text=prefix+base+ending+'。'
            out=plea(text)
            ok(out==target+ko,'tense or negation '+text+' '+out)
            ok(not check(text,out) and check(text,'지금 당장 해야 해.'),'guard '+text)
            ok(not plea('友達が'+text) and not plea(text+'って言ったんだ'),'speaker '+text)
    for text,ans in [('やめないで。もう少しだけ。','멈추지 마. 조금만 더.'),('行かないで、もうちょっとだけ。','가지 마. 조금만 더.'),
            ('絶対に諦めないでください！','절대 포기하지 마세요.'),('頼むから、もう泣かないでよ','제발 이제 울지 마.'),
            ('やらなきゃよかったんだ。','하지 말 걸 그랬어.'),('何もしなきゃよかった','아무것도 하지 말 걸 그랬어.'),
            ('私を置いて行かないでください','저를 두고 가지 마세요.'),('動かないでください','움직이지 마세요.'),
            ('まだ帰らないでね','아직 돌아가지 마.'),('待たないでくれませんか？','기다리지 말아 주시겠어요?')]:
        ok(context(text,text,False,'','',[])==ans,'request '+text)
        ok(not context(text,text,False,'','',[(text[:2],'사용자 지정')]),'glossary '+text)
    for text in ('手をつないで','いないでいい','行かないで済んだ','信じないで帰った','行ってはいけないんじゃない？',
            'そんな話は知らないです','しないでもいいんです','書かないでくれない','やめたくない','やめないでとは言ってない',
            'やめないでなんて言ってない','買わなきゃ','帰らなきゃならないよ','薬を買わないでおいて',
            '遊んでないで勉強しろ','謝らなきゃいけなかった','やらなくてよかった','食べなくてもよかった',
            '言わなければよかったんですか？','行かないほうがよかったとは思わない','やらなきゃよかったと思ってない',
            'やめて。もう少しだけ。','言わないで。もう終わったよ。'):
        ok(not plea(text),'other construction '+text)
    for src,ko in [('やめないで。もう少しだけ。','그만해, 조금만 더.'),('書かなきゃよかったんだ。','써야 했어.'),
          ('触らないで、もう少しだけ。','조금만 더 만져.'),('行かないで。','가.'),('捨てないでください','버려 주세요.')]:
        ok(check(src,ko) and audit(src,ko,()),'reject inversion '+src)
    for src,ko in [('手をつないでください。','손을 잡아 주세요.'),('帰らなきゃ。','돌아가야 해.'),('行かないでよかった。','안 가길 잘했어.'),
         ('遅刻しないで済んだ。','지각을 면했어.'),('見ないでいい。','안 봐도 돼.'),('泣かないで。','울지 마.')]:
        ok(not check(src,ko),'guard restraint '+src)
    for verb,link,ko in [('やっ','と','해'),('書い','と','써'),('読ん','ど','읽어'),('買っ','と','사'),
                    ('準備し','と','준비해'),('決め','と','정해'),('送っ','と','보내'),('予約し','と','예약해')]:
        full='てお' if link=='と' else 'でお'
        for form in (link,full):
            for tail,final in [('くよ','둘게.'),('いてください','두세요.'),('きました','뒀어요.'),('けばよかったかな','둘 걸 그랬나?'),
                       ('くって言ってたよ','두겠다고 했어.'),('かなきゃ','둬야 해.')]:
                s=verb+form+tail
                ok(pre(s)==ko+' '+final,'aspect '+s+' '+pre(s))
    for src,ko in [
       ('やっといたよ','해 놨어.'),('もうやってあるって。','이미 해 놨다니까.'),('やっとくって言ってたよ','해 두겠다고 했어.'),
       ('いいよ、私がやっとくから。','괜찮아, 내가 해 둘게.'),('ちゃんと準備しといてって言われたんだ','제대로 준비해 두라는 말을 들었어.'),
       ('部屋を片付けておいて','방 치워 둬.'),('昨日資料をまとめておきました','어제 자료 정리해 뒀어요.'),
       ('窓を開けておいたよ','창문 열어 놨어.'),('チケットを取っといてくれる？','표 예매해 둬 줄래?'),
       ('行かないでって言われた。','가지 말라는 말을 들었어.'),('そっちで待っててって伝えといて','거기서 기다리라고 전해 줘.'),
       ('誰にも言わないでって言われたんだ。','아무한테도 말하지 말라는 말을 들었어.'),
       ('もうやめてって言ってるの聞こえないの？','이제 그만두라는 말 안 들려?'),
       ('やめてって言ってるの、聞こえないの？','그만하라는 말 안 들려?'),
       ('帰らないでって言ってるの聞こえないの？','돌아가지 말라는 말 안 들려?')]:
        ok(pre(src)==ko,'spoken '+src+' '+pre(src))
    for src in ('やっと行けたね。','やっといてくれない？','読みとく','買っとくわけない','読んどいたんじゃない？',
          'そう言っとけばよかったじゃない','明日買っといた','彼がやっとく','私がやっといてね','やっとくとは言わない',
          '手伝ってもらっておいて','来てくれてありがとう','やっといたらいい','やっといたほうがいいよ','やっといたらしい',
          'やってあげる','やってあるとは思わない','やってないよ','頼んでおいて','食べなくていいって伝えて',
          '買っておきなさい','さっき買っとく','あなたに言われておいた','今から言うことをよく聞いて'):
        ok(not pre(src),'protect aspect '+src)
    # Simulate a full-looking string returned by a cancelled token stream.
    def done(**kw):
        if 'stopping_criteria' in kw:ok(kw['stopping_criteria']([],[]),'cut off late generation')
        return {'choices':[{'finish_reason':'stop','text':'완료처럼 보이는 조각'}]}
    model=NS(tokenize=lambda *a,**k:[1,2,3],n_ctx=lambda:128,create_completion=done)
    with patch('ja_context.time.monotonic',side_effect=[.1,.9,1.1]):
        ok(not decode(model,'request',16,.4),'completed after deadline')
    ok(decode(model,'request',16)=='완료처럼 보이는 조각','export has no deadline')
    local=Local(Path.cwd(),False)
    local.started=True
    local.lag=3.6
    with patch('ja_pipeline.available',return_value=8200*1048576):
        ok(not local.suggest('閉めて') and local.cpu_queue is None,'do not spawn when slack is short')
        local.lag=20.
        held=Future()
        local.cpu_job=held
        ok(not local.suggest('待って') and local.cpu_queue is None,'worker already occupied')
        held.set_result('이전 대사')
        def fake(src,prev,deadline):
            return '지금 대사' if src=='言って' else ''
        with patch.object(local,'fast_cpu',fake):
            ok(local.suggest('言って')=='지금 대사','drop previous output')
            ok(not local.suggest('聞いて'),'empty next cue')
    local.close()
    ok(not local.cpu_job and not local.cpu_queue and local.off,'clean shutdown')
