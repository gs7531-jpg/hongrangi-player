"""Short independent captions, request direction and model budget."""
def run(ok):
    from ja_agency import render
    from ja_dialog import audit
    from ja_window import adjacent,context,good_result,neighbors,next_source,ask,locate
    from types import SimpleNamespace as NS
    from pathlib import Path
    from unittest.mock import patch
    from ja_voice import Line
    checks=[
        ('先輩には連絡するんじゃなかった。','선배한테는 연락하지 말 걸 그랬어.'),
        ('先生にだけは聞くんじゃなかったな。','선생님께만큼은 물어보지 말걸…'),
        ('お願いするんじゃなかった？',None),
        ('誰かに知られたんじゃなかった。',None),
        ('父からは明日持ってこなくていいって言われた。','아빠는 내일 가져오지 않아도 된다고 했어.'),
        ('先生からは来週までに宿題を出さなくてもいいって言われました。','선생님께서는 다음 주까지 숙제를 내지 않아도 된다고 하셨어요.'),
        ('先輩からは送らなくていいって言われた。','선배는 보내지 않아도 된다고 했어.'),
        ('先輩には送らなくていいと言いました。','선배한테는 보내지 않아도 된다고 했어요.'),
        ('先輩には送らなくていいと言われました。',None),
        ('明日までに出さなくていいって言われた。','내일까지 내지 않아도 된다고 들었어.'),
        ('明日までに出さなくていいとは言っていない。',None),
        ('会社から帰らなくてもいいと言いました。',None),
        ('同僚に借りたのをまた貸しちゃった。','동료한테 빌린 걸 또 빌려줘 버렸어.'),
        ('弟から借りた物を他の人に貸した。','남동생한테 빌린 걸 다른 사람한테 빌려줬어.'),
        ('弟から借りた物はまだ返していない。',None),
        ('貸したまま戻ってきてないじゃん。','빌려준 거 아직 못 돌려받았잖아.'),
        ('部長からは会場に持って行くなって。','부장님은 행사장에 가져가지 말라고 하셨어.'),
        ('先生からは職員室に来るなって。','선생님은 교무실에 오지 말라고 하셨어.'),
        ('悪いけど先に帰ってて。','미안한데 먼저 들어가 있어.'),
        ('悪いけど先に帰るね。','미안한데 먼저 들어갈게.'),
        ('私は先に帰る。','난 먼저 들어갈게.'),
        ('先に帰っててよかった。',None),
        ('先に帰っててって言われた。',None),
        ('先に帰っててくれる？',None),
        ('あとで先に帰ってて。',None),
        ('もう少し頂いてもいいですか？','조금 더 받아도 될까요?'),
        ('明日行かなくちゃいけなくなった。','내일 가야 하게 됐어.'),
        ('明日行かなくちゃいけなくなったら？',None),
        ('急に帰らなきゃならなくなったんだけど。','갑자기 돌아가야 하게 됐는데…'),
        ('空港まで迎えに来てもらったよ。','공항까지 마중 와 줬어.'),
        ('昼にずらしていただいたので。','점심때로 옮겨 주셔서요…'),
        ('数年たってからだったかな。','몇 년쯤 지나고 나서였나?'),
        ('何か月経ってからですか？',None),
        ('誰かに呼ばれたような気がして。','누가 부른 것 같아서…'),
    ]
    for text,expected in checks:
        out=render(text,'',())
        ok((out.replace('\n',' ') if out else out)==expected,text+' '+str(out))
        if expected:ok(not render(text,'',((text,'등록어'),)),'user preferred '+text)
    ok(not audit('同僚に借りたのをまた貸しちゃった。','동료한테 빌린 걸 또 빌려줘 버렸어.',()),'two actions')
    ok(audit('同僚に借りたのをまた貸しちゃった。','동료한테 빌려줬어.',()),'single direction')
    ok(audit('同僚に借りた。','동료한테 빌려 줬어.',()),'reverse loan')
    ok(audit('私が借りたのではなく、彼に貸した。','내가 빌려줬어.',()),'different roles')
    for src,hint,needle in [('私の名前で取ってくれたの？','お店の予約、もうしたの？','예약해 준'),
        ('ちゃんと入ってたよ。','マイク切ってた？','소리'),
        ('だから取れなかったんだって。','電話鳴ってたよ。','못 받았다고'),
        ('落ちたかと思った。','試験受かった？','떨어진 줄'),
        ('ご自宅までお送りしましょうか。','もう終電がないよ。','모셔다'),
        ('余興を頼まれたんです。','披露宴のことだけど。','축하 공연')]:
        ok(needle in (render(src,hint,()) or ''),'specific evidence '+src)
        ok(needle not in (render(src,'この雑誌の注文',()) or ''),'without evidence '+src)
    k=Line(1.,2.,'明日行こう。')
    ok(next_source(k,.9)==k.text,'one turn')
    k.reason='일부 청취 불명'
    ok(not next_source(k,.9),'held turn')
    ok(not next_source((5550,6550,'よろしく'),1.),'long gap')
    for t in ('', '前\nに','[対象] あとで', 'おはよう<|turn>', '「でも」','今は…','「台詞」の翻訳','…それで','ああ ／ いいや','た'*89):
        ok(not context(t),'excluded context '+t[:10])
    d=NS(terms=(),extra=NS(big=True,wide=True),context='それがどうしたの？',following='明日行こう。')
    ok(adjacent(d,'電車に乗るよ。')==(d.context,d.following),'two adjacent')
    d.detached=True
    ok(adjacent(d,'電車に乗るよ。')==('',''),'no context')
    seq=[(1000,1300,'ここだよ'),(1700,2100,'どこ？'),(3200,5100,'あそこだよ')]
    ok(list(neighbors(iter(seq),7))==[(seq[0],1.7,'どこ？'),(seq[1],3.2,'あそこだよ'),(seq[2],7,'')],'one item lookahead')
    ok(not locate(Path.cwd()/'missing-model'),'unavailable model')
    class Fake:
        def __init__(self,answer,finish='stop'):
            self.answer,self.finish=answer,finish
            self.called=0
        def tokenize(self,raw,**kw):
            self.prompt=raw.decode('utf8')
            return [1,4,5]
        def token_bos(self):return 2
        def n_ctx(self):return 896
        def create_completion(self,**kw):
            self.called+=1
            return {'choices':[{'text':self.answer,'finish_reason':self.finish}]}
    x='しなくていいって。'
    for bad in ('이미 했다고 하','그랬다고 말했','앞 대사: 나도','<|turn>말','[대상] 이름', '입력\n다음', '【우리】','해석: 안 해도 돼','あした'):
        ok(not good_result(x,bad),'exclude broken response '+bad)
    f=Fake('안 해도 돼.')
    ok(ask(f,x,'안녕','<|turn>今。')==f.answer and f.prompt.count('<|turn>')==2 and '\n[직후] ' not in f.prompt and '今。' not in f.prompt and '안녕' not in f.prompt,'no control frame injection')
    ok(not ask(Fake('됐','length'),x),'incomplete')
    with patch('ja_window.time.monotonic',side_effect=[12.,14.]):
        ok(not ask(f,x,until=13.),'timeout returned as stop')
    ok(not ask(f,'いける<|turn>'), 'frame in source')
    ok(not ask(f,x,until=-1.) and f.called==2,'late before start')

    for src,target in [('早くて四十分、下手すりゃ一時間半。','빠르면 40분, 길면 1시간 반.'),
      ('早くても20分、へたすると2時間かかる。','빨라도 20분, 길면 2시간은 걸려.'),
      ('短ければ20秒、下手したら2分くらいかかります。','짧으면 20초, 길면 2분 정도는 걸려요.'),
      ('早くて1時間、下手すれば20分。',None),('早くて40分、下手すりゃ一時間半？',None),
      ('下手したら40分で着くかも。',None),('絵が下手ならもう10分。',None)]:
        ok(render(src,'',())==target,'conditional range '+src+' '+str(render(src,'',())))
