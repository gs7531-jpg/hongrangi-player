"""Cross person, perspective, modality and the reporting verb."""
def run(ok):
    from pathlib import Path
    from ja_scenes import context
    from ja_review_motion import resolve
    from ja_embedded_modal import condition
    from ja_pipeline import Dialogue
    from ja_voice import Line
    def test(sentence,wanted,prev=''):
        r=resolve(sentence,prev)
        ok(r==wanted,'modality '+sentence+' -> '+r)
    for stem,out in [('듣','들으면'),('먹','먹으면'),('살','살면'),('도와주','도와주면'),('돕','도우면')]:
        ok(condition(stem)==out,'conditional '+stem)
    for neg,plain,link,ks,kp in [
        ('来','来る','来て','오','와'),('行か','行く','行って','가','가'),
        ('謝ら','謝る','謝って','사과하','사과해'),('食べ','食べる','食べて','먹','먹어'),
        ('飲ま','飲む','飲んで','마시','마셔'),('待た','待つ','待って','기다리','기다려'),
        ('運転し','運転する','運転して','운전하','운전해'),
        ('連絡し','連絡する','連絡して','연락하','연락해'),
        ('言わ','言う','言って','말하','말해'),
        ('迎えに来','迎えに来る','迎えに来て','데리러 오','데리러 와'),
        ('迎えに行か','迎えに行く','迎えに行って','데리러 가','데리러 가')]:
        for a,b in ((neg+'なくていい',ks+'지 않아도 된'),(neg+'なくてもいい',ks+'지 않아도 된'),
                    (neg+'なきゃいけない',kp+'야 한'),(neg+'なくてはならない',kp+'야 한'),
                    (link+'もいい',kp+'도 된'),(link+'はだめ',condition(ks)+' 안 된')):
            for tail,out in [('って言われた。','다고 들었어.'),('って言ったよね？','다고 했지?'),
                    ('ってことですか？','다는 거예요?'),('とは言ってない。','다고는 한 적 없어.')]:
                test(a+tail,b+out)
        test(plain+'なって言われた。',ks+'지 말라는 말을 들었어.')
        test(neg+'ないでって言ったじゃない。',ks+'지 말라고 했잖아.')
        test(link[:-1]+('ちゃ' if link[-1]=='て' else 'じゃ')+'いけないって言ってた。',condition(ks)+' 안 된다고 하더라.')
        test(neg+'なくてもいいとは言ってません。',ks+'지 않아도 된다고는 한 적 없어요.')
    for jp,kr in [
        ('帰りは私が送るね。','돌아갈 땐 내가 데려다줄게.'),
        ('じゃあ帰りは僕が送りますよ。','그럼 돌아갈 땐 제가 데려다줄게요.'),
        ('駅まで送ってくれますか？','역까지 데려다주시겠어요?'),
        ('家まで送らなくていいって言ったよね。','집까지 데려다주지 않아도 된다고 했지?'),
        ('お父さんに迎えに行ってもらおうか。','아빠한테 데리러 가 달라고 할까?'),
        ('お母さんに迎えに来てもらおうか。','엄마한테 데리러 와 달라고 할까?'),
        ('母に迎えに来てもらいました。','어머니가 데리러 와 줬어요.'),
        ('いや、迎えに行くのはこっちだって。','아니, 데리러 가는 건 우리 쪽이라고.'),
        ('行きも帰りも俺が運転したよ。','내가 갈 때도 올 때도 운전했어.'),
        ('夫が行きも帰りも運転してくれてて。','남편이 갈 때도 올 때도 운전해 주고 있어서…'),
        ('帰りも運転してくれる？','돌아갈 때도 운전해 줄래?'),
        ('迎えに行ってほしいって言われた。','데리러 가 달라는 부탁을 받았어.'),
        ('来てくれなきゃ困るよ。','와 주지 않으면 곤란해.'),
        ('気にしないでって言われました。','신경 쓰지 말라는 말을 들었어요.'),
        ('急いでくれないと困りますよ。','서둘러 주지 않으면 곤란해요.'),
        ('手伝ってくれなきゃ困る。','도와주지 않으면 곤란해.'),
        ('待つ必要はないって言ってたよ。','기다릴 필요 없다고 하더라.'),
        ('謝らないでとは言ってない。','사과하지 말라고는 한 적 없어.'),
        ('明日は来なくてもいいって言われた。','내일은 오지 않아도 된다고 들었어.'),
        ('写真を見てると本物なのか合成なのかわからない。','사진을 보다 보면 진짜인지 합성인지 구분이 안 돼.')]:
        test(jp,kr)
        ok(context(jp,jp,'','','',[])==kr,'scene '+jp)
    for t in ('なきゃよかったって言った。','人に謝れとは言ってない。','行けないって言われた。',
              '明日は来るって言われた。','待たなきゃよかったって言った。','待ってもいいなんて言っていない。',
              '来なきゃいけないとは限らない。','行かなくてよかったって言ったよね？',
              '私が明日やらなきゃいけないから','知らなくていいって言ってた。','行かなくていいかどうか聞いた。',
              '私を迎えに行ってもらう。','迎えに行かないのはこっちだよ。',
              '帰りは荷物を送るね。','帰りは私が写真を送るね。','送ってくれない。','送らないで。',
              '送らなくていいって言ったじゃない。','駅まで送らないでほしいとは言ってない。',
              '迎えに行ったら困るよ。','家まで送るなよ。','駅まで送るねという話。','あの人が行きも私が運転した。',
              '行きも帰りも運転してくれなかった。','初めての実録映画。','実録なのか本当なのか。','メールを送ってほしいって言われた。',
              'つないでって言ってるの。','来ないで困るよ。','待たないと困る。','待ってもらえなかった。','困ってる。',
              '行かなくていいって言ったのは誰？','行くなって言わないで。','行くなって！言ったの？',
              '私は駅まで迎えに行きません。','私が行くと彼に言われた。','先生も来なくていいって言ってた。',
              '来なくていいって言われた…','帰りは送るね\n写真を','別に、何も言ってない。'):
        ok(not resolve(t),'defer unknown '+t)
    quote='送らなくていいって言ったじゃない。'
    test(quote,'데려다주지 않아도 된다고 했잖아.','じゃあ帰りは私が送るね。')
    for other in ('車で送るって言ったのは写真だよ','手紙を送ろう','運転免許証の画像','迎えに行く…','【別人】迎えに行くよ'):
        test(quote,'',other)
    q='AIなのか、実録なのか、ちょっと分からないときない?'
    v='あれじゃん何か動画とか見ててもさ'
    test(q,'AI가 만든 건지 직접 찍은 건지 구분이 안 될 때 없어?',v)
    test(q,'AI가 만든 건지 실제 녹음인지 구분이 안 될 때 없어?','音声を聞いてて')
    for x in ('歴史の動画','実録映画の映像','実録に出てくる話','AIの技術',''):
        test(q,'',x)
    ok(not resolve(q,v,[('実録','실록')]),'preserve user word')
    ok(not context(q,q,'','',v,[('実録','실록')]),'scene preserves term')
    class Standin:
        def generate(self,s):return '기본 번역.'
    dialog=Dialogue(Path(),[],False,Standin())
    def translate(prev,stop,start,jp,reason=''):
        dialog.prev=prev;dialog.stop=stop
        return dialog.translate(Line(start,start+4,jp,reason),0).replace('\n',' ')
    x=translate(v,7.,7.1,q+'…','일부 청취 불명')
    ok('직접 찍은 건지' in x and '[일부 청취 불명]' in x,'partial and history '+x)
    for vstop,begin in [(5.,10.),(7.,5.)]:
        ok('직접 찍은 건지' not in translate(v,vstop,begin,q),'discard old context')
    ok('데려다주지' in translate('今日は車で送ります',5.,5.2,quote),'recent ride')
    ok('데려다주지' not in translate('車で送ります',5.,10.,quote),'no stale ride')
    dialog.extra.close()


    from ja_dialog import wrap
    for body in ["AI가 만든 건지 직접 찍은 건지 구분이 안 될 때 없어?","만약 이대로 가면 오늘은 세 시간 정도 기다려야 할 것 같아.","아무리 오래 기다려도 여기서는 네가 할 수 있는 일이 없어.","어제는 열두 시 전까지 오라고 했는데 안 될 수도 있겠네.","그 이야기를 해 줘서 너무 고마웠어. 어떻게 도와줄까?","아까 거기서 무슨 소리를 들었다고 했지?… [일부 청취 불명]","[일부 청취 불명] …그렇지 않으면 내일도 우린 기다려야 하잖아.","AI가 만든 건지 직접 찍은 건지 구분이 안 될 때 없어?… [일부 청취 불명]","엄마한테 데리러 와 달라고 할까?","먼저 들어가도 된다는 거예요?","사진을 직접 보고 나면 확인할 수 있을 것 같아요.","한 사람당 15 kg 정도만 부칠 수 있다고 들었어요."]:
        split=wrap(body)
        ok(split.replace('\n',' ')==body and split.count('\n')<=1,'break preserves words')
        ok(split==wrap(split),'idempotent break')
        if len(body)>27:ok('\n' in split,'two readable lines')
        else:ok(split==body,'short caption kept')
        ok(not any(q in split for q in ('\n건지','\nkg','\n수 ','\n시간','\n정도','안\n','직접\n','라고\n했','\n청취','청취\n','\n불명','할\n수','될\n때','\n[일부 청취 불명]')),'safe break '+split)
    for body in ('첫 대사입니다.\n다른 화자의 대사입니다.','한글'*30,'[청취 불명]',''):
        ok(wrap(body)==body,'source breaks')
    ok(wrap('AI가 만든 건지 직접 찍은 건지 구분이 안 될 때 없어?')=='AI가 만든 건지 직접 찍은 건지\n구분이 안 될 때 없어?','parallel nouns')


    from ja_relative import translate,recover,apply
    from ja_tape import tape
    from ja_voice import Line
    from types import SimpleNamespace as NS
    from dataclasses import replace
    h=b'v'*32
    body='三年前とかはまだ区別できた気がする'
    for unit,label in [('年','년'),('か月','개월'),('カ月','개월'),('ヶ月','개월'),('週間','주'),('時間','시간'),('分','분'),('秒','초'),('日','일')]:
        for raw in ('一','1','四','4','六','6','八','8'):
            t=raw+unit+'前まではまだ覚えていたと思う。'
            v=translate(t)
            ok(label+' 전까지는 아직 기억하고 있었던 것 같아.' in v,'durations '+t+' -> '+v)
    for s in ('何年か前は判断がついてた気がする','四日前は区別できなかった','三年後なら区別できると思います',
              '十年前は区別できた気がする','去年は一週間前までは覚えていたと思う','まだ３分後は区別できた',
              '３年前は区別できたと聞いた','４時間前は区別できた？','…二年前は区別できた','１日後は覚えていた',
              '8.2年前までは区別できた','去年、前は覚えてた','３年前は覚えてたけど今は知らない',
              '一年前とかはまだ区別できた気がするって','全然。1年前はまだ区別できた気がする',
              '三分前に電話した','一人で二日前のことを覚えていた','１年８ヶ月前は覚えていたと思う'):
        ok(not translate(s),'keep other contexts '+s)
    def clock(family,text,delta=0.,shift=0.):
        times=[.89+.163*i+delta+(shift if i<4 else 0.) for i in range(len(text))]
        return tape(family,0.,6.,text,list(text),times,[-.015]*len(text))
    def example():
        num=body.replace('三','3')
        u=Line(17.,23.,body,'청취 불명','',-.08)
        u.replay=(272000,96000,h,num,'',0.,'')
        u.traces=(h,clock('k',body),clock('s',num,.19))
        u.spoken=NS(trace=(h,clock('d',num,.11)),text=num)
        return u
    e=example()
    z=recover(e,e.spoken,'',0.,'',[])
    ok(z and z.mask_left and z.mask_right and 17.<z.start<z.stop<23.,'time exact narrowed')
    for tag in ('sign','future','digit','unit','other','positive','range','mistake','name','doubled'):
        ref={'sign':'三年前とかはまだ区別できなかった気がする','future':body.replace('前','後'),
             'digit':body.replace('三','４'),'unit':body.replace('年','週間'),'other':'来月はちょっとね',
             'positive':'いいよ','range':body+'から十年後','mistake':body+'じゃなくて',
             'name':'お姉さんが'+body,'doubled':body*2}[tag]
        ok(not recover(e,e.spoken,ref,.93,'',[]) and not recover(e,e.spoken,'',0.,ref,[]),'extra disagreement '+tag)
    for issue in ('name','case','score','mismatch','stamp','count','prob','signal','shift','another','badbody','terms','claim','kind'):
        z=example()
        terms=[]
        if issue=='name':z.text='太郎さんが'+body
        if issue=='case':z.replay=(*z.replay[:6],'reported')
        if issue=='score':z.score=-1.
        if issue=='mismatch':z.spoken.trace=(b'z'*32,z.spoken.trace[1])
        if issue=='stamp':z.replay=(z.replay[0]+21000,*z.replay[1:])
        if issue=='count':z.replay=(z.replay[0],96001,*z.replay[2:])
        if issue=='prob':z.replay=(*z.replay[:5],5.,'')
        if issue=='signal':z.traces=(b'z'*32,*z.traces[1:])
        if issue=='shift':z.traces=(h,z.traces[1],clock('s',z.replay[3],1.35))
        if issue=='another':z.traces=(h,z.traces[1],replace(z.traces[2],model='d'))
        if issue=='badbody':z.spoken.text=z.spoken.text.replace('3','9')
        if issue=='terms':terms=[('区別','분간')]
        if issue=='claim':z.reason='수치 확인 필요'
        if issue=='kind':z.dialogue_partial=('区別した','일부 청취 불명')
        ok(not recover(z,z.spoken,'',0.,'',terms),'duration guard '+issue)
    e=example()
    base=[17000,23000,body,None]
    for row in ([17001,23000,body,None],[17000,23000,body,'manual'],[17000,23000,'other',None]):
        old=row[:]
        ok(not apply([e],[row],()) and old==row,'skip modified intervals')
    rows=[base.copy()];lines=[e]
    ok(apply(lines,rows,())==1 and rows[0][0]>17000 and rows[0][1]<23000 and lines[0].reason=='일부 청취 불명','safe partial timing')
    ok(not apply(lines,rows,()),'no second application')

    from ja_daily import resolve as daily
    from ja_polarity import check as audit_daily
    from ja_dialog import number_ok
    examples=[
        ('明日、来られたら来ます。','내일 올 수 있으면 올게요.'),
        ('参加できたら参加します。','참여할 수 있으면 참여할게요.'),
        ('行けたら行くって言ってたよ。','갈 수 있으면 간다고 하더라.'),
        ('私も行けたら行きます。','저도 갈 수 있으면 갈게요.'),
        ('食べられたら食べるって言ったよね。','먹을 수 있으면 먹는다고 했지?'),
        ('貸せたら貸すって言ってた。','빌려줄 수 있으면 빌려준다고 하더라.'),
        ('僕も手伝えたら手伝うと伝えてください。','저도 도울 수 있으면 돕는다고 전해 주세요.'),
        ('会えたら会うね。','만날 수 있으면 만날게.'),
        ('窓、閉めといた方がよくない？','창문을 닫아 두는 게 낫지 않아?'),
        ('窓、閉めないほうがいいんじゃない？','창문을 닫지 않는 게 낫지 않아?'),
        ('先にドアを開けておいた方がよくないですか。','먼저 문을 열어 두는 게 낫지 않아요?'),
        ('電源切っといてください。','전원을 꺼 두세요.'),
        ('電気をつけておいてくれない？','불을 켜 둬 줄래?'),
        ('ドアを開けておいてくれる？','문을 열어 둬 줄래?'),
        ('次の電車は何時に出ますか。','다음 전철은 몇 시에 출발하나요?'),
        ('その特急は何時に到着する？','그 특급열차는 몇 시에 도착해?'),
        ('次のバスはいつ着くの？','다음 버스는 언제 도착해?'),
        ('始発は何時ですか。',''),
        ('それいくら掛かるか分かりますか？','그거 얼마 들지 아세요?'),
        ('いくらかかるか分からない。','얼마 들지 모르겠어.'),
        ('何分かかるかは分からないんです。','몇 분 걸릴지는 모르겠어요.'),
        ('何日かかるかわからないね。','며칠 걸릴지 모르겠네.'),
        ('どのくらい時間がかかるか教えてください。','시간이 얼마나 걸릴지 알려 주세요.'),
        ('交通費はどれぐらいかかるか分からない。','교통비가 얼마 들지 모르겠어.'),
        ('私の分まで食べないで。','내 몫까지 먹지 마.'),
        ('お母さんの分は飲まないでね。','엄마 몫은 마시지 마.'),
        ('彼の分まで使わないでほしい。','그 사람 몫까지 쓰지 않았으면 좋겠어.'),
        ('好きにしたらいいんじゃない？','마음대로 하면 되지 않아?'),
        ('よくこんな所まで来られたね。','이런 데까지 용케 왔네.'),
        ('気が向いたらでいいから。','마음 내킬 때 하면 되니까…'),
        ('落ち着いたらでいいですよ。','여유가 생길 때 하면 돼요.'),
        ('別に欲しくて買ったわけじゃないよ。','딱히 갖고 싶어서 산 건 아니야.'),
        ('飲みたくて来たわけじゃないです。','마시고 싶어서 온 건 아니에요.')]
    for ja,ko in examples:
        t=daily(ja)
        ok(t==ko,'everyday pair '+ja+' -> '+t)
        if ko:
            found=context(ja,ja,'','','',())
            ok(number_ok(ja,ko) and not audit_daily(ja,ko) and found==ko,'everyday routing '+ja+' -> '+found)
            ok(not context(ja,ja,'','','',[(ja[:2],'custom')]),'explicit term overrides '+ja)
    for neg in ['行けたら行くって言ってない。','明日行けたら帰る。','行ったら行くよ。','私に会えたら行くよ。',
                '行けたら行く？','食べれたら食べない？','行けたら行くって言ったわけではない。','私も行けなかったら行かないよ。',
                '「行けたら行く」','…行けたら行く…','電話がかかるか分からない。','何分お金がかかるか分からない。',
                '時間はいくらかかるか分かる？','好きになったらいいんじゃない？','窓閉めたほうがよくない。','窓を開けておいた方が良くない。',
                '電源を開けといて。','電気を消さないで。','窓を閉めておいてくれない。','次の電車は何時に出る。','今までの電車の話だ。',
                '私の分まで食べないで帰った。','僕の分も食べてください。','よくこんな所まで来るね。','よくこの人を見ました。',
                'お言葉に甘えないように。','時間ができたらいいね。','あなたが欲しくて来たわけじゃない。']:
        ok(not daily(neg),'unresolved daily '+neg)
    from ja_layout import balanced
    z=balanced('근데 세상이 이렇다 보니 아마 안 쓰기 힘든 시대가 오겠지… [일부 청취 불명]')
    ok('안 쓰기 힘든' in z and '[일부 청취 불명]' in z,'do not separate Korean infinitive '+z)
