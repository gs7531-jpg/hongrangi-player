"""Casual Japanese, quoted instructions, questions and scope guards."""
def run(ok):
    from ja_register_flow import explain,tail,_CMD
    from ja_tape import key
    for jp,kr in _CMD.items():
        for j in ['っていう意味で言ったの？','という意味で言ったの?','って意味ですか？']:
            src=jp+j
            t=explain(src)
            ok(kr in t and t.endswith('?') and '하자' not in t and '말자' not in t,'quotation '+src)
            ok(not explain(src,'','',[(jp,'다른 용어')]),'terms')
        for j in ['って意味じゃないよ','っていう意味で言ったわけじゃない']:
            t=explain(jp+j)
            ok(kr in t and '아니야' in t,'scope '+jp+j)
        ok(not explain(jp+'って意味じゃない？'),'question vs negation')
    for jp in ['公園を一周回って逆に好きになった。','嫌でも一周回って逆に面白いよね。','嫌でも行くよ。',
            '一週間あったらなんかもう逆に','この写真のイメージとしては分かる','早く帰れっていう意味で言ったと聞いた。','黙れっていう意味じゃないかもしれない。','「早く帰れ」って意味なの？','触るなって意味なの？ 本当に？',
            '行けって意味じゃないわけじゃない。','話すなって意味のはずはない。','それはないんじゃないかって言わなくもない。',
            '楽しいっていうか、落ち着く。','君が悪いっていうかさ、むしろ…','みんなで行こうっていう意味で言ったの？',
            'あれはあれでよかったんじゃないかって言ってた。','見に行ったほうがいいんじゃない？']:
        ok(not explain(jp),'context exclusion '+jp)
    ok(not explain('いやでも一周回って逆に面白いよね。','公園で毎朝走ってる。'),'literal track')
    examples=[
       ('一周回って逆に好きになった','돌고 돌아'),('いや、でもそれにしてもさ','그래도 그렇지'),
       ('言いたいことはイメージとしては分かるよ','무슨 말인지'),('もう行かないんじゃないかって気がする','안 가지 않을까'),
       ('間に合わないのではないかという気がします','못 맞추지 않을까'),('使わないってどういう','안 쓴다니'),
       ('そういう感じっていうか','그런 느낌'),('季節をちゃんと楽しめてるっていうかさ','계절을 제대로'),
       ('それはそれで困るよね','곤란하'),('偶然にしては出来すぎてる','우연치고는'),('ここ、前にも来た気がする','와 본'),
       ('あれはあれでよかったんじゃない？','괜찮지 않았어?'),('もう伝えたつもりでいました。','전한 줄 알았어요'),
       ('そうかも。えー、でもすごい。','그럴지도'),('何となくね',''),('ここは前に来たような気がするんだけど','와 본')]
    for src,expected in examples:
        if expected:ok(expected in explain(src),'meaning '+src)
    src='あなたたちが泊まればいいんじゃないとかっていう両親の考えとしては一緒に住めっていう意味で言った'
    nxt='それとも引っ越せということ'
    a=[1000,6200,src,explain(src)]
    b=[6380,8400,nxt,'아니면 이사하라고?']
    ok(a[3].endswith('.') and tail([a,b],()) and a[3].endswith('?'),'question follow-up')
    ok(not tail([a,b],()),'stable')
    for first,later in [(a[:3]+['[청취 불명]'],b),(a,[8000,8400,nxt,'뭐야?']),(a,b[:3]+['[청취 불명]'])]:
        ok(not tail([first,later],()),'guarded change')
    a=[0,4300,'たくさん受けるというのはイメージとしては分かるんだけど…','많이 받는 건… [일부 청취 불명]']
    b=[4400,5400,'いやでもそれにしても','그래도.']
    c=[5800,7800,'同じ大学を4回…','같은 대학에 4번… [일부 청취 불명]']
    ok(not tail([a,b,c],[('大学','학교')]),'protected term')
    ok(not tail([a,b,c[:2]+['大学の授業を受ける','수업을 듣는다고']],()),'class not admissions')
    ok(tail([a,b,c],()) and '지원' in a[3] and a[3].endswith('[일부 청취 불명]'),'academic sense')
    ok(not tail([a,b,c],()),'no oscillation')

    a=[0,2940,'いっぱい受けるっていうのはイメージとしてはわかるんだけど…','받는 건… [일부 청취 불명]']
    b=[4628,6680,'いやでもそれにしても','그래도.']
    c=[6680,10335,'同じ大学を5回、合計5回だよね…','같은 대학에 5번… [일부 청취 불명]']
    ok(not tail([a,b,c[:2]+['大学を受けてみた','지원해 봤어']],()),'gap without count')
    ok(not tail([a[:1]+[2510]+a[2:],b,c],()),'long cut')
    ok(not tail([a,b[:2]+['話変わるけど','그건 그렇고'],c],()),'new subject')
    ok(tail([a,b,c],()) and '여러 번 지원' in a[3],'time-cropped admission')
