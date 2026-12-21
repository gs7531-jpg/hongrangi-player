"""Minimal pairs for role, modality, politeness and unrelated script leakage."""
def run(ok):
    from ja_pragmatics import resolve,mismatch
    from ja_register import resolve as spoken,apology
    from ja_scenes import context
    from ja_dialog import negative,audit
    from ja_context import clean_result
    from ja_spelling import foreign_script
    cases=[
        ('私が行くまでもないと思う。','내가 갈 필요까진 없는 것 같아.'),
        ('今から行ったところで無駄だよ。','지금 가 봐야 소용없어.'),
        ('やっぱり私が行くまでもない',''),
        ('俺が説明するまでもない。','내가 설명할 필요까진 없어.'),
        ('電話するまでもありません。','전화할 필요까진 없어요.'),
        ('先生には言われたくありません。',''),
        ('君にだけは言われたくなかった。','너한테만은 그런 말 듣고 싶지 않았어.'),
        ('先輩にだけは言われたくなかったです。','선배한테만은 그런 말 듣고 싶지 않았어요.'),
        ('上司には怒られたくないです。','상사한테는 혼나고 싶지 않아요.'),
        ('そんなことはあなたには言われたくない。','그런 말은 당신한테는 듣고 싶지 않아.'),
        ('できれば来てほしくなかった。','되도록 오지 않았으면 했어.'),
        ('そうしてほしくない。','그렇게 하지 않았으면 좋겠어.'),
        ('そのペン、貸してもらえませんか。','그 펜 좀 빌려 주시겠어요?'),
        ('傘を貸してもらえませんか。','우산 좀 빌려 주시겠어요?'),
        ('あの本を貸してもらえないかな。','저 책 좀 빌려 줄래?'),
        ('先に帰ってって言ったじゃん。','먼저 돌아가라고 했잖아.'),
        ('すぐ電話してって言ったじゃん。','바로 전화하라고 했잖아.'),
        ('ちょっと言い過ぎたかもしれない。','말이 좀 심했을지도 몰라.'),
        ('お忙しいところすみません。','바쁘신데 죄송합니다.'),
        ('お休みのところ申し訳ございませんでした。','쉬시는 중에 죄송했습니다.'),
        ('それではお言葉に甘えて。','그럼 사양하지 않을게요.'),
        ('お言葉に甘えてもいいですか？','호의를 받아도 될까요?'),
        ('ではありがたくお言葉に甘えます。','그럼 감사히 받겠습니다.'),
        ('おことばに甘えさせていただきます。','사양하지 않겠습니다.'),
        ('今から行っても間に合わへんで。','지금 가도 시간을 못 맞춰.'),
        ('いくら急いでも間に合わへん。','아무리 서둘러도 시간을 못 맞춰.'),
        ('せやから何回も言うたやん。','그러니까 몇 번이나 말했잖아.'),
        ('むっちゃ楽しかったで。','엄청 즐거웠어.'),
        ('めっちゃおもろかったで。','엄청 재밌었어.'),
        ('ほんまに可愛かったな。','진짜 귀여웠어.')]
    for src,answer in cases:
        v=resolve(src) or spoken(src)
        ok(v==answer,src+' '+repr(v)+' / '+repr(answer))
        if answer:
            ok(context(src,src,'','','',[])==answer,'direct '+src)
            ok(not context(src,src,'','','',[(src[:2],'단어')]),'terms '+src)
            ok(not (resolve('「'+src+'」') or spoken('「'+src+'」')),'quotation '+src)
            ok(not (resolve(src+'と言わなかった') or spoken(src+'と言わなかった')),'longer '+src)
    for source in ('私には言わないで','君にだけ言いたくない。','私が来ないでほしくなかった。','あいつには聞かれたくない',
         '行かなかったところで待ってた','行ったところで拾った。','行くまでもないとは言えません','行ったところでどうにかなるよ',
         '電話してって言ってない','待ってって言われた','傘を貸してもらえなかった。','貸してあげましょうか。','明日まで貸してくれない。','耳を貸してもらえませんか。',
         'せやから言うてへん。','そやから行ったやん','おもしろくなかったで','いま行ったら間に合うで','言い過ぎたわけじゃない',
         'ちょっと待っててよ','お言葉に甘えて帰ります','すみませんが、今日は行けません。','お忙しいところお邪魔しました。'):
        ok(not (resolve(source) or spoken(source)),'no inferred act '+source)
    for src in ('休みません。','仕事が進みません。','もう住みません。','すみませんが行けません。','もうここにはすみません。','音がすみません。'):
        ok(not apology(src) and negative(src), 'real negative '+src)
    for src in ('お仕事中のところすみません。','お忙しいところ申し訳ありません。','申し訳ございませんでした。'):
        ok(apology(src) and not negative(src),'apology '+src)
    for src in ('そのペンを貸してもらえませんか。','傘を貸してもらえませんか。'):
        ok(not audit(src,resolve(src),[]),'direction request')
        for target in ('내가 빌려 줄래?','빌려 줬어.','내가 우산을 빌려 주시겠어요?'):
            ok(mismatch(src,target),'no role inversion '+target)
    for bad in ('รถไฟ가 멈췄어','음성\u202etext','电车가 안 와요.','Мама가 와요.','贈り物 고마워','감사합니다。ね','परीक्षा 할게요.'):
        ok(foreign_script(bad) and not clean_result(bad) and bool(audit('来ます',bad,[])),'foreign script')
    for good in ('내일 봐.','Wi-Fi 비밀번호는요?','USB-C로 돼요.','café.','3분 30초','(문소리)','AI는요?','음… 멋지네!'):
        ok(not foreign_script(good) and clean_result(good)==good,'keep '+good)
