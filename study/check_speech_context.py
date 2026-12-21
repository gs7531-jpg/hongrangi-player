"""Management of uncertainty, language scope and sequential preview checks."""
def run(ok):
    from ja_broadcast import switching,support
    from ja_register_style import presents,residences,borrowed
    from ja_speech_context import before,water
    from ja_clause_core import support_clause,describe,early_title
    from ja_dialog import negative
    from ja_reactions import surprise
    from ja_tape import key,Tape
    from ja_voice import Line
    import ja_conversation as speech,ja_listen
    from dataclasses import replace
    from unittest.mock import patch
    import os,types
    from concurrent.futures import Future
    from pathlib import Path
    def call(s,other='',terms=()):
        return (before(s,'','',terms,other) or '').replace('\n',' ')
    for prefix,target in [('昨日','어제'),('この前','얼마 전에'),('先週','지난주에'),('今日','오늘')]:
        for mode in ('ニュース','番組','情報番組','朝のニュース','テレビ'):
            for subject,noun in (('円安','엔화 약세'),('格安スマホ','알뜰폰'),('医薬品','')):
                text=prefix+mode+'で'+subject+'のことやってました。'
                out=call(text)
                if noun:
                    ok(target in out and noun in out and '다뤘어요.' in out,'news time and meaning')
                    ok(not call(text,terms=((subject,'용어집'),)),'override media term')
                else:ok(not out,'unknown product')
    for topic in ('販売していた','売ってた','売り出してる','売っていなかった','やらなかった','やっていません','やってたのかな'):
        ok(not call('ニュースで格安スマホを'+topic+'。'),'no broadcast guess')
    for item,noun in [('別のキャリア','다른 통신사'),('格安SIM','알뜰폰 유심'),('格安スマホ','알뜰폰')]:
        for ending,expected in [('ました','바꿨어요'),('てください','바꿔 주세요'),('たい','바꾸고 싶어'),('なかった','바꾸지 않았어'),('るよ','바꿀게')]:
            text=item+'に乗り換え'+ending
            t=call(text,terms=(('乗り換え','환승'),))
            ok(noun in t and expected in t and '환승' not in t,'mobile change '+text)
            ok(not call(text,terms=(('乗り換え','특수 표기'),)),'term wins')
        for travel in ('地下鉄','電車','バス'):
            text=item+'に乗り換えたけど'+travel+'では使えない。'
            t=call(text,terms=(('乗り換え','환승'),))
            ok('바꿨는데' in t and '쓸 수 없어' in t and '환승' not in t,'same cue two domains')
    for travel in ('地下鉄','電車','バス','特急'):
        ok('환승' in call(travel+'に乗り換えた。'),'transfer')
        for lost in ('落としました','置き忘れた','なくした','忘れました'):
            ok('갈아탈 때' in call('池袋で'+travel+'を乗り換えたときにスマホを'+lost),'phone is lost item')
    for s,noun in [('携帯','휴대폰'),('スマホ','스마트폰')]:
        for v,out in [('使わなかった','안 썼어'),('使ってる','써'),('使っていませんでした','안 썼어요')]:
            ok(noun in call(s+'を'+v) and out in call(s+'を'+v),'ordinary use')
    for s in ('でもじゃあもう高くてもいいって言い出した。','だからもう遠くてもいいとかって言い始めたりして。'):
        ok('시작' in call(s),'change mind in quote')
    ok('안 봤어' in call('報道ステーションは見てない。'),'broadcast polarity')
    ok('비즈니스' in call('ワールドビジネスサテライトってニュース番組あるの知らない？'),'title')
    ok('괜찮을까' in call('安いなって思ったけど契約するまでは本当に大丈夫かなって。'),'quoted fear')
    stem='便利だと思ったけど使うまではすごく'
    ok('괜찮을까' in call(stem+'大丈夫',stem+'大丈夫?大丈夫?'),'confirmed question')
    for other in ('',stem+'大丈夫。',stem+'大丈夫じゃない。','大丈夫?'):
        ok('괜찮을까' not in call(stem+'大丈夫',other),'no inferred question')
    ok('없었어?' in surprise('何もなかったの?'),'past question')
    ok('여자친구가 생기면' in call('誕生日のプレゼントに彼女がほしいです。'),'personal wish')
    for obj in ('彼女','彼氏','友達','スマホ','犬'):
        for event in ('卒業','誕生日','クリスマス'):
            head=event+'のプレゼントに'+obj+'が欲しい'
            ok('생기면' in call(head) if obj not in ('犬','スマホ') else '받고 싶어' in call(head),'wish scope')
            for suffix in ('ものです。','ですか？','と聞きました。','わけじゃない。','本です。','のは妹です。','と言われた。'):
                ok(not call(head+suffix),'relative or attitude')
    for noun,ko in [('フランス','프랑스'),('オーストラリア','호주'),('オーストリア','오스트리아'),('横浜','요코하마')]:
        ok(ko+'에 몇 년 계셨어요?'==residences(noun+'に何年いらっしゃいましたか?'),'residence duration')
        ok(ko+'에 몇 년 살았어요?'==residences(noun+'に何年住んでいましたか?'),'duration question')
        ok(not residences(noun+'へいらしたんですか?'),'move not duration')
    ok(not negative('すみません、スープに虫が入ってた。') and negative('すみません、来ない。'),'apology vs negation')
    ok('머리카락이' in call('すみません、コーヒーに髪の毛が入っていたんですが。'),'complaint')
    ok(borrowed('私は','저 sendiri는',()) and not borrowed('ABC mysql','이건 mysql이야',()),'language leak')
    ok(not borrowed('会計','fiscal 적용',(('会計','fiscal'),)),'glossary Latin')
    for src,peer,ctx,aft,passage in [('黒い皮が','黒い川が','その間には深くて','',1),
            ('小さなかわが','小さな河が','','対岸に着いた',1),('黒い皮が','黒い川が','このバッグの','',0),
            ('牛の皮が','川が','長くて','そこは渡れない',0),('黒い革が','黒い川が','','泳いだ',0),
            ('黒い皮が','黒い川を','深くて','橋があった',0),('黒い皮が','白い川が','その間には深くて','',0),
            ('皮が','川が','果物の','水がある',0),('白い皮が','白い川が','遠く','',0)]:
        holder=types.SimpleNamespace(prev=ctx,stop=4.,following=aft,terms=())
        line=Line(4.1,5.,src,'',peer,-.1)
        water(holder,line)
        ok(line.text==(peer if passage else src),'homophone')
        holder.terms=((src,'어휘'),)
        line=Line(4.1,5.,src,'',peer,-.1)
        water(holder,line)
        ok(line.text==src,'override homophone')

    def tape(lang,text,off):
        t=key(text)
        return Tape(lang,0.,9.,text,t,tuple(range(len(t))),tuple(.73+off+i*.15 for i in range(len(t))),(-.03,)*len(t))
    def turn(s,noise=.06,weak=False):
        sig=b'z'*32
        k,u,v=tape('k',s,0.),tape('s',s,noise),tape('d',s,.08)
        if weak:v=replace(v,score=(-.44,)*len(v.pts))
        line=Line(6.,15.,s,'청취 불명',s,-.12)
        line.traces=sig,k,u
        line.replay=(96000,144000,sig,s,s,.90,'')
        d=speech.Reading(s,-.09,trace=(sig,v))
        return line,d,s,.90,s
    for phrase,expected in [('家族のために貯金するために','저축하려고'),('夫婦のために節約するために','절약하려고'),
            ('だって外国語とかもフランス語とか','프랑스어'),('選択肢が広がるなと思うけども','선택의 폭'),
            ('できたらもっと楽しいんじゃないかな','즐겁지 않을까'),('でも負けず嫌いかも','지기 싫어하는')]:
        s=phrase+'その時'
        x=turn(s)
        rel=support_clause(*x,())
        ok(rel and rel.mask_right and rel.src==phrase and expected in describe(rel.src),'shared: '+phrase)
        ok(not support_clause(*x,((phrase[:2],'용어'),)),'term veto')
        ok(not support_clause(*turn(s,1.1),()) and not support_clause(*turn(s,weak=True),()),'clock and score')
        ok(not support_clause(*turn(s+s),()),'duplicate')
        ok(not support_clause(*turn(phrase+'って言わない'),()),'no denial')
        ok(not support_clause(*x[:4],'そうじゃない'+s,()),'extra contradiction')
        x[0].replay=(96000,144000,b'n'*32,s,s,.91,'')
        ok(not support_clause(*x,()),'digest mismatch')
    title='ワールドビジネスサテライトってニュース番組あるの知らない'
    s='なんかね'+title+'夜に'
    line,d,*_=turn(s)
    line.turn=Future()
    ok(early_title(line,None,()) and '새틀라이트' in early_title(line,None,())[1][1],'agreeing early clocks')
    ok(not early_title(line,None,(('ニュース','보도'),)),'retract on override')
    line.turn.set_result(d)
    ok(early_title(line,None,()),'matching late result')
    line.turn=Future()
    line.turn.set_result(replace(d,text=s.replace('知らない','知ってる')))
    ok(not early_title(line,None,()),'turn mismatch')
    for t in ('訂正'+s,s+'とは思わない',s+'3円',s+s,'名前は'+s):
        line=turn(t)[0];line.turn=Future()
        ok(not early_title(line,None,()),'veto early title')
    line=turn(s,.57)[0];line.turn=Future()
    ok(not early_title(line,None,()),'early misalignment')
    line=turn(s)[0];line.turn=Future()
    line.supplement=(None,s.replace('知らない','知ってる'),.93,'')
    ok(not early_title(line,None,()),'preliminary veto')
    for mb,sec,expected in ((10500,7.,'large'),(6800,7.,'small'),(4100,7.,'skip'),(11000,2.5,'small'),(10500,11.,'skip')):
        with patch.dict(os.environ,{'TEUREUM_FAST_CONFIRM':'1','TEUREUM_DIALOGUE_ASR':'1'}),patch.object(os,'cpu_count',lambda:8):
            reader=speech.DialogueReader(Path('.'),False)
            import ja_quick
            with patch.object(ja_listen,'mb',lambda:mb),patch.object(speech,'model_directory',lambda root:Path('ok')), \
                    patch.object(speech,'model',lambda src,precise:'large'),patch.object(ja_quick,'load',lambda root:'small'), \
                    patch.object(reader.backlog,'prepare',reader.warm):
                reader.prepare([(0.,1.93),(2.,2.+sec)],0.)
                ok((reader.decoder or reader.mapped or 'skip')==expected,'early reader budget')
                reader.close()
