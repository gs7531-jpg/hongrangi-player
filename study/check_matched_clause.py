"""Adversarial role, age, polarity, waveform, clock and re-entry controls."""
def run(ok):
    import numpy as np,types,hashlib
    from dataclasses import replace
    from ja_tape import Tape,key
    from ja_voice import Line
    from ja_conversation import Reading
    from ja_year_gap import render as age
    from ja_closed_response import render,apply as echo
    from ja_acoustic_gate import PathScore,trace,acceptable,Review
    from ja_stitch import Relief
    from ja_matched_clause import plan,select,apply
    for word,num in (('一回り',12),('ひと回り',12),('二回り',24),('ふた回り',24),('ふたまわり',24),('三回り',36),('２回り',24)):
        for name,pronoun in (('私','저'),('僕','저'),('母','어머니'),('父','아버지'),('彼','그')):
            for tail,stem in (('年上です。','많아요.'),('年下でした。','어렸어요.'),('年上ですか？','많아요?'),('年下ですね。','어리네요.')):
                source='彼女は'+name+'より'+word+tail
                target=age(source,())
                ok(target=='그녀는 '+pronoun+'보다 '+str(num)+'살 '+stem,'number and direction '+source)
                ok(not age(source,((name,'고정'),)),'preserve term')
    for s in ('彼女は私より一回り年上じゃない','二回り年上じゃなかった','二回り違う','二回り大きいです。',
            '庭を一回りした。','二回り小さい','ひと回り上のサイズ','十回り年上','まだ二回りにはならない','ふたまわりも走った',
            '二回り年下だと思う','二回り年下はちょっと','一回り年上なら','二回り年上がいい','二回り年下とは言えない'):
        ok(not age(s,()),'lexical ambiguity or modality '+s)
    def path(a,sep=True):
        idx=np.array(a,dtype=np.int32)[:,None]
        prob=np.full(idx.shape,-.07,dtype=np.float32)
        blank=np.where(idx==0,-.07,-12.)
        return trace(idx,prob,blank,{1:'は',2:'い',0:'<blk>'},'はいはい' if sep else 'ははい',0.,.06*(len(a)-1),.061)
    ok(acceptable(path([1,2,1,2])),'legal path')
    ok(acceptable(path([1,0,1,2],False)),'blank between repeated labels')
    ok(not path([1,1,2],False),'no double counting')
    ok(not path([1,0,1,2]),'missing character')
    ok(not acceptable(PathScore(0.,1.,(0.,.99,1.),0.,0.,-.04,0)),'long empty gap')
    ok(not acceptable(PathScore(0.,.4,(0.,.25,.4),1.,3.,-.04,0)),'buried label')
    ok(not acceptable(PathScore(0.,.4,(0.,.25,.4),0.,0.,-2.,0)),'weak voice')
    ok(not acceptable(PathScore(0.,.4,(0.,.25,.4),0.,0.,-.04,2)),'several uncertain observations')
    def clock(net,s,dur,step=.13,shift=0.):
        f=key(s)
        idx=tuple(i for i,w in enumerate(s) if w not in '。、. ?!')
        ticks=tuple(round(.12+j*step+shift,4) for j in range(len(f)))
        return Tape(net,0.,dur,s,f,idx,ticks,(-.035,)*len(f))
    def make(k,s,d,w,q,sec=5.4):
        proof=b'p'*32
        a=Line(7.,7.+sec,k,'청취 불명',s,-.096)
        a.replay=(112000,round(sec*16000),proof,s,w,.86,'')
        a.traces=(proof,clock('k',k,sec),clock('s',s,sec,shift=.064))
        if d:a.spoken=Reading(d,-.05,trace=(proof,clock('d',d,sec,shift=.03)))
        a.additional=q
        return a
    def check(a):
        c=plan(a,())
        if not c:return
        p=PathScore(c.anchor[0],c.anchor[-1],c.anchor,0.,0.,-.03,0)
        span=select(a,c,p,())
        if not span:return
        a.frame_match=(a.start,a.end,a.text,a.replay[2],c,span)
        return [round(a.start*1000),round(a.end*1000),a.text,None]
    for loc in ('塾','学校','高校','小学校','大学'):
        for ev in ('面談','試験','授業','説明会'):
            phrase=loc+'の'+ev+'とかあった時に'
            s='あのなんか'+phrase+'そういうことを考える'
            for third in ('',s):
                a=make(s,s,third,s,s)
                row=check(a)
                ok(row,'time expression '+phrase)
                if row:
                    old=row[:];lines=[a]
                    ok(apply(lines,[row],())==1 and row[0]>old[0] and row[1]<old[1],'cropped')
                    ok('일부 청취 불명' in render(lines[0],()),'anchor flag')
                    ok(apply(lines,[row],())==0,'idempotent')
                for alt in (s.replace('あった','なかった'),s+'？',s.replace(loc,'中学校'),s.replace(ev,'行事'),s.replace('時に','時にだけ'),s.replace('あった','ありそうな'),s.replace(phrase,phrase+phrase)):
                    ok(not plan(make(s,s,third,s,alt),()),'changed '+alt)
                ok(not plan(make(s,s,third,s,s),((ev,'제목'),)),'glossary')
                a=make(s,s,third,s,s)
                a.traces=(b'x'*32,*a.traces[1:])
                ok(not plan(a,()),'mismatch')
    k='なんか塾の面談があった時にそういう話をした'
    x=make(k,k,'',k,k)
    for at in ('とき','時'):
        ok(check(make(k,k,'',k.replace('時に',at),k)),'optional particle '+at)
        for wrong in ('こそ','だけ','しか','まで','にだけ','の','は','も','ほど','でも','じゃなく','が','なんて'):
            ok(not check(make(k,k,'',k.replace('時に',at+wrong),k)),'contrastive time '+at+wrong)
    ok(not check(make(k,k,'',k.replace('時にそういう','とき違う'),k)),'following idea changed')
    r=check(x)
    ok(r,'timestamp witness')
    if r:
        wrong=r[:];wrong[0]+=1
        ok(not apply([x],[wrong],()),'foreign row')
        sig=x.replay;x.replay=(*sig[:2],b'Y'*32,*sig[3:])
        ok(not apply([x],[r],()),'foreign proof')
        x.replay=sig;x.additional=k+'？'
        ok(not apply([x],[r],()),'late disagreement')
    x=make(k,k,'',k,k)
    x.traces=(*x.traces[:2],clock('s',k,5.4,shift=.95))
    ok(not plan(x,()),'different clock')
    c=make(k,k,'',k,k)
    q=Review(None,())
    q.blocked=False
    q.examine(c,np.zeros(c.replay[1],np.float32))
    ok(not q.scored and not q.blocked and not getattr(c,'frame_match',None),'different bytes')
    q.close()
    for what,reverse in (('古い','新しい'),('安い','高い'),('長い','短い'),('白い','黒い')):
        text=what+'やつ使っててこのテレビが壊れた'
        ok(check(make(text,text,text,text,text)),'device '+what)
        for alt in (text.replace(what,reverse),text.replace('てて','てても'),text.replace('テレビ','スマホ'),text+'？',text.replace('使って','使わなく')):
            ok(not plan(make(text,text,text,alt,text),()),'disagreement '+alt)
    for who in ('私','僕','私たち'):
        for verb in ('楽しんでる','疲れてる','頑張ってる'):
            phrase='結構'+who+'は'+verb+'かもしれないって今思い始めた'
            t='こう考えると'+phrase+'。次の話だけど'
            ok(check(make(t,t,t,t,t,7.)),'tentative statement '+t)
            for bad in (t.replace(who,'彼女'),t.replace('かもしれない','はずだ'),t.replace('るかも','ないかも'),t.replace('始めた','始めたわけじゃない'),t.replace(verb,'勘違いしてる')):
                ok(not plan(make(t,t,bad,t,t,7.),()),'tentative veto')
    for word in ('待って','聞いて','やめて'):
        phrase=word*3+'みたいな'
        long=phrase+'。いやそういう感じだよね'
        x=make(long,long,long,long,long,4.8)
        x.clue=Relief(long,7.,11.8,33.,len(long),True,False,False)
        row=[7000,11800,long,None]
        out=[x]
        ok(echo(out,[row],())==1 and row[1]<11500,'corroborating sentence boundary')
        for alt in (long.replace('。','、'),long.replace(word,'行って'),long.replace(word*3,word),long.replace('。','の。')):
            x.clue=replace(x.clue,src=alt)
            ok(not echo([x],[[7000,11800,long,None]],()),'cropped echo conflict')

    from ja_live_clause import arm,live,stamp,Clock,likely
    from concurrent.futures import Future
    from unittest.mock import patch
    def done(v):
        q=Future();q.set_result(v);return q
    def evidence(u):
        p=plan(u,())
        v={i+1:k for i,k in enumerate(dict.fromkeys(p.focus))}
        reverse={k:i for i,k in v.items()}
        idx=np.zeros((90,1),np.int32)
        for i,sym in enumerate(p.focus):idx[round(p.anchor[i]/.06),0]=reverse[sym]
        probs=np.full(idx.shape,-.04,np.float32)
        blank=np.where(idx==0,-.04,-20.)
        return stamp(u),(v,(idx,probs,blank))
    s='あのなんか学校の試験とかあった時にそういう話をした'
    ok(likely(s,s),'focused live gate')
    ok(not likely('天気がいい','天気がいい'),'no acceleration on irrelevant input')
    x=make(s,s,'',s,s)
    x.supplement=(done(s),s,.86,'')
    x.acoustic=done(evidence(x))
    u=live(x,None,())
    ok(u and '학교에서 시험' in render(u,()).replace('\n',' '),'live agreement')
    ok(live(x,done({(7.,x.end):(s,.8)}),()),'same clock')
    ok(not live(x,done({(7.,x.end):(s.replace('あった','なかった'),.96)}),()),'strong denial')
    ok(not live(x,None,(('試験','고정약속'),)),'changed terms')
    x.supplement=(done(s.replace('学校','大学')),s,.86,'')
    ok(not live(x,None,()),'changed final reading')
    x.supplement=(done(s),s,.86,'')
    other=make(s,s,'',s,s);other.acoustic=x.acoustic;other.supplement=x.supplement
    other.start+=.001
    ok(not live(other,None,()),'replayed on new clock')
    other.start=x.start;other.replay=(*x.replay[:2],b'1'*32,*x.replay[3:])
    ok(not live(other,None,()),'replayed on unrelated sound')
    old=x.acoustic
    x.acoustic=Future();ok(not live(x,None,()),'nonblocking')
    x.acoustic.cancel();ok(not live(x,None,()),'cancelled')
    x.acoustic=old
    f=types.SimpleNamespace(root='x')
    c=make(s,s,'',s,s);c.supplement=(done(s),s,.86,'')
    pcm=np.zeros(86400,np.float32)
    with patch('ja_listen.mb',return_value=12000):
        arm(f,c,pcm,1.)
        ok(not getattr(c,'acoustic',None),'no wait during startup')
        arm(f,c,pcm,9.)
        if getattr(f,'clock',None):
            f.clock.close()
            ok(f.clock.pool is None and not f.clock.queue and f.clock.dead and not live(c,None,()),'worker closed, PCM mismatch')
    with patch('ja_listen.mb',return_value=700):
        arm(f,c,pcm,12.)
        ok(not live(c,None,()),'memory pressure')

    from ja_rehear import vote,fresh,eligible
    import types
    fixed='なんか学校の試験とかあった時にその場で話をした'
    x=make(fixed,fixed,'',fixed,fixed)
    term='料理番組'
    short=.53
    x.replay=(*x.replay[:4],term,short,'')
    proof=hashlib.sha256(memoryview(pcm)).digest()
    x.replay=(*x.replay[:2],proof,*x.replay[3:])
    x.traces=(proof,*x.traces[1:])
    bound=(x.start,x.end)
    rec=types.SimpleNamespace(whisper=True,wh_words={bound:((10.92,11.3,term,short,0),)})
    ok(not plan(x,()),'weak tail')
    for rival in ('面談','授業に行く','会わない','三年','違います','無料','試験','前の学校','禁止'):
        ok(not eligible(fixed,fixed,rival,.42),'old transcript veto')
    for first,expected in ((7.4,False),(10.92,True)):
        rec.wh_words[bound]=((first,11.3,term,short,0),)
        with patch('ja_listen.mb',return_value=6800),patch('ja_boundaries.review_words',return_value={bound:(fixed,.852)}):
            fresh(rec,x,pcm,7.,term,.53,fixed)
        ok(bool(plan(x,()))==expected,'overlap check')
    ok(not plan(x,((term,'번역'),)),'honor term in previous observation')
    x.replay=(*x.replay[:4],'番組',short,'')
    ok(not plan(x,()),'stale isolated clip')
    from ja_listen import Compare
    old=Compare(None,False)
    old.off=False
    old.pool=types.SimpleNamespace(submit=lambda *a:Future())
    old.queue=[Future(),Future(),Future()]
    with patch('ja_listen.mb',return_value=6400):
        ok(old.ask(pcm) is None,'regular slots full')
        ok(old.ask(pcm,priority=True) and old.ask(pcm,priority=True),'two buffered turns')
        ok(old.ask(pcm,priority=True) is None,'extra cap')

    from ja_rehear import prepare_live
    from concurrent.futures import ThreadPoolExecutor
    class Words(dict):
        words={bound:((10.7,11.3,term,.53,0),)}
    x=make(fixed,fixed,'',fixed,fixed)
    x.traces=(proof,*x.traces[1:])
    x.replay=(*x.replay[:2],proof,fixed,term,short,'')
    x.supplement=(done(fixed),term,short,'')
    x.later=(done(Words({bound:(term,.53)})),fixed)
    with ThreadPoolExecutor(1) as executor,patch('ja_listen.mb',return_value=7400),patch('ja_boundaries.review_words',return_value={bound:(fixed,.84)}):
        fake=types.SimpleNamespace(extra=True,pool=executor)
        prepare_live(fake,x,pcm)
        got=x.short_whisper.result(timeout=3.)
        ok(got and got[-2]==fixed,'one contextual reread')
        x.isolated_result=got
        x.acoustic=done(evidence(x))
        del x.isolated_result
        ok(live(x,x.later[0],()),'short time vote')
        x.later=(done(Words({bound:('面談',.93)})),fixed)
        ok(not live(x,x.later[0],()),'strong contradictory word')
        prepare_live(fake,x,pcm)
        ok(x.short_whisper.result(timeout=3.) is None,'stay blocked on strong evidence')

    from ja_turn_scope import early
    for who in ('親戚','会社','家族','学校','保護者','私','本人'):
        head='もちろんそうなの'
        clause='だから'+who+'としては'
        prior=head+'。'+clause+'。'
        regular=make(head,prior,prior,prior,prior,2.74)
        if len(who)==1:
            regular.traces=(regular.replay[2],clock('k',head,2.74),clock('s',prior,2.74,step=.146))
            regular.spoken=Reading(prior,-.05,trace=(regular.replay[2],clock('d',prior,2.74,step=.14)))
        ok(check(regular),'new topic '+who)
        for tail in ('から','って','だめ','じゃない','だけ','やっぱり','だったら','だった','という話','なら','？'):
            other=make(head,prior,prior,prior,prior[:-1]+tail,2.74)
            ok(not plan(other,()),'new limiting particle or reported speech')
        for rival in ('相手','従業員','生徒','彼','店員'):
            other=make(head,prior,prior,prior.replace(who,rival),prior,2.74)
            ok(not plan(other,()),'changed source position '+rival)
        other=make(head,prior,prior.replace('。'+clause,'、ではないで'+clause),prior,prior,3.1)
        ok(not plan(other,()),'hidden request')
        other=make(head,prior,prior,prior,prior,3.8)
        ok(not plan(other,()),'uncovered audio')
        other=make(head,prior,prior.replace('。',''),prior,prior,2.74)
        ok(not plan(other,()),'no punctuation')
    for kind in ('健康にいい','美容にいい','体にいい','美味しい'):
        hedge='なんていうんだろう'
        core=kind+'じゃないけどさすごいよさそうな感じするよね'
        raw=hedge+core
        d=raw+'。'
        w=d+'おいしそうな感じするよね。'
        t=make(core,raw,d,w,'',6.1)
        k=clock('k',core,6.1,shift=.13*len(hedge)-.02)
        t.traces=(t.replay[2],k,t.traces[2])
        t.supplement=(Future(),w,.94,'')
        t.turn=done(t.spoken)
        pair=early(t,None,raw,())
        ok(pair and '지만' in pair[1] and '[일부 청취 불명]' in pair[1],'keep hesitation '+kind)
        for rival in (w.replace('よさそう','よくなさそう'),w.replace('よさそう','難しそう'),w.replace('じゃないけど','だから'),
                w.replace('じゃないけど','じゃなかったら'),w.replace('。おいし','。とは限らない。おいし'),w+'嘘',
                'そうなの'+w,w.replace('すごい','すごくない'),w.replace(hedge,'だから')):
            t.supplement=(Future(),rival,.94,'')
            ok(not early(t,None,raw,()),'rival hedge')
        t.supplement=(Future(),w,.58,'')
        ok(not early(t,None,raw,()),'weak prior')
        t.supplement=(Future(),w,.94,'')
        ok(not early(t,None,raw,((kind,'고정'),)),'reserved spelling')
        t.supplement[0].set_result(w)
        ok(not early(t,None,raw,()),'no preview after vote')

    from ja_spelling import finish
    for a,b in (('학생인가봐','학생인가 봐'),('아닌거같은데','아닌 거 같은데'),('뭔가 했나봐요','뭔가 했나 봐요'),('하는거같아','하는 거 같아')):
        ok(finish('そんな感じみたい',a)==b,'predicate spacing')
        ok(finish('そんな感じみたい',b)==b,'already spaced')
    ok(finish('そのまま','학생인가봐')=='학생인가봐','no style context')

    from ja_live_clause import partial
    from ja_preview import stage
    for stem in ('古い','新しい','黒い','白い','小さい','大きい'):
        phrase=stem+'やつ使ってて'
        t=phrase+'このパソコンが動かない'
        x=make(t,t,t,t,t)
        frames=evidence(x)
        x.acoustic=done(frames)
        x.turn=done(x.spoken)
        x.supplement=(Future(),t,.86,'')
        x.additional=''
        shown=partial(x,None,())
        ok(shown and '[일부 청취 불명]' in shown[1][1],'three independent readings before extra result')
        ok(not partial(x,None,(('パソコン','PC'),)),'no glossary change')
        old=[7000,12400,x.text,'[청취 불명]']
        rows=[old[:],[12410,14200,'はい','네.']]
        if shown:
            pick,pair=shown
            ok(stage(x,rows,pair,pick)==1 and rows[0][1]<=8990,'limited preview')
        x.supplement[0].set_result(t.replace('パソコン','カメラ'))
        ok(not partial(x,None,()) and not live(x,None,()),'disagreement withdraw')
        ok(stage(x,rows,None)==1 and rows[0]==old,'undo provisional time+text')
        x.supplement=(Future(),t,.55,'')
        ok(not partial(x,None,()),'weak audio must wait')
        x.supplement=(Future(),t.replace('てて','てても'),.86,'')
        ok(not partial(x,None,()),'open condition')
        x.supplement=(Future(),t,.94,'')
        x.acoustic=done((frames[0],None))
        ok(not partial(x,None,()),'no clock proof')

    from ja_turn_scope import words
    head='もちろんそうなの'
    role='だから家族としては'
    prior=head+'。'+role+'。'
    x=make(head,prior,prior,prior,prior,2.74)
    times=[(7.11+.13*i,7.18+.13*i,t,.22 if i<len(head) else .975,0) for i,t in enumerate(head+role)]
    from ja_boundaries import Review as ReviewText
    phrase0,pr=ReviewText.summarize(times)
    x.replay=(*x.replay[:4],phrase0,pr,'')
    ok(.60<=pr<.67 and not plan(x,()),'weak whole transcript has no evidence')
    bound=(x.start,x.end)
    words(x,{bound:times})
    ok(plan(x,()),'actual words are timely and reliable')
    x.additional=prior.replace('家族','親戚')
    ok(not plan(x,()),'changed actor')
    x.additional=prior
    for label,obs in (
        ('word shifts',[(l+.63,h+.63,t,p,g) for l,h,t,p,g in times]),
        ('switched role',[(l,h,'親' if t=='家' else t,p,g) for l,h,t,p,g in times]),
        ('timing overlap',[(l,.9 if i==10 else h,t,p,g) for i,(l,h,t,p,g) in enumerate(times)]),
        ('weak noun',[(l,h,t,(p-.61 if t=='家' else p+.61 if i==0 else p),g) for i,(l,h,t,p,g) in enumerate(times)])):
        item=make(head,prior,prior,prior,prior,2.74)
        item.replay=x.replay
        words(item,{bound:obs})
        ok(not plan(item,()),label)
    x.word_proof=(*x.word_proof[:3],tuple([0]*7),*x.word_proof[4:])
    ok(not plan(x,()),'stale transcript')
    from ja_interests import render as outings
    def scene(txt):return outings(txt,'','',()).replace('\n',' ')
    for source,expect in (
        ('おすすめのお店はありますか？',''),('マイブームはヨガです','요가'),('旅行が今のマイブームなんだ。','여행에'),
        ('最近のマイブームは何ですか？','빠져 있어요?'),('推し活がマイブームです。','덕질에'),
        ('マイブームじゃない','아니야'),('前ははまってたけど','빠져 있었는데'),('最近ハマってることある？','있는 게 있어?'),
        ('最近何にはまってるの？','뭐에 빠져 있어?'),('今のマイブームって何？','빠져 있어?'),
        ('マイブームっていうか、最近よく行くお店なんです。','자주 가는 가게예요.'),
        ('マイブームというか最近のお気に入り楽しみな場所かもしれない。','곳일지도 몰라.'),
        ('地ビールの日本酒版みたいな。','지역 맥주의 사케 버전'),('ところがあって','데가 있는데…'),
        ('お出かけ先としては','나들이할 곳으로는'),('水がきれいだと','물이 깨끗하면'),
        ('たまには気分転換しない？','기분 전환할래?'),('今度一緒に散歩しませんか？','산책할래요?'),
        ('この後お茶しない？','차 한잔할래?'),('ランニングが最近のマイブームです。','달리기에 푹 빠져 있어요')):
        if expect:
            ok(expect in scene(source),'interest '+source)
            ok(not outings(source,'','',((source,'고정'),)),'custom term')
        else:ok(not scene(source),'unrelated question')
    for query in ('地ビールじゃないよ','「マイブーム」はブランドだよ','「マイブーム」です','マイブームという名前のお店です。',
          'マイブームを卒業した。','マイブームは何だった？','料理が嫌いなわけじゃない。','推し活はしてません。','水が綺麗だといいな。',
          '水がきれいだと思った','行き先は言えない。','今度は散歩しない。','たまには気分転換しない。',
          'たまには気分転換しないといけない。','一緒に勉強しないで','あの店には行かない。','今から休憩しないって言ってた。',
          '店の名前はマイブームです。','マイブームというブランド','昔ハマった','料理が今月のマイブームです。','マイブームは何のこと？'):
        ok(not scene(query),'avoid invention '+query)
    for tail in ('言った','思います','聞きました','いいんだけど','嬉しい','考えていた'):
        ok(not outings('水が綺麗だと','',tail,()),'following report '+tail)
    ok(not outings('マイブームです。','商品の名前は','',()),'name rather than an interest')
    from ja_dialog import audit as inspect_translation
    ok(inspect_translation('たまには気分転換しない？','그럴 거야.',()),'not any positive answer')
    ok(inspect_translation('一緒に散歩しない。','같이 산책할래?',()),'non-question negation')
