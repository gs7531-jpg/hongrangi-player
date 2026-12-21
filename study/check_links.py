"""Cross-cue assertions. All examples here are synthetic."""
def run(ok):
    from ja_bridge import adjust
    from ja_dialog import audit
    for src,yes,no in [
        ('車を返さなければなりません。','차를 반납해야 합니다.','차를 반납하면 안 됩니다.'),
        ('少し待たなければいけません。','조금 기다려야 해요.','조금 기다리지 않아도 돼요.'),
        ('払わないといけないの？','내야 해?','안 내야 해?'),
        ('授業中に寝てはいけません。','수업 중에 자면 안 돼요.','수업 중에 자야 해요.'),
        ('あの階段を使ってはならない。','그 계단을 쓰지 마.','그 계단을 써.'),
        ('こっちを見ちゃダメだよ。','여길 보면 안 돼.','여길 봐야 해.'),
        ('運転してはいけない。','운전하면 안 된다.','운전해야 한다.'),
        ('話さなくてはなりません。','얘기해야죠.','말하지 말아야 해요.')]:
        ok(audit(src,yes,[])=='','reject valid '+src)
        ok('확인 필요' in audit(src,no,[]),'wrong modal '+src)
    for l,r,x,y,a,b in [
        ('同僚に','会いました。','동료한테.','만났습니다.','동료를','만났습니다.'),
        ('従兄弟に','会った。','사촌에게.','만났어.','사촌을','만났어.'),
        ('恩師に','お会いしました。','은사님께.','만났습니다.','은사님을','뵈었습니다.'),
        ('…家族に','会いに行く','[일부 청취 불명] …가족에게…','만나러 가.','[일부 청취 불명] …가족을','만나러 가.'),
        ('友人に','傘を借りた。','친구에게.','우산을 빌렸어.','친구에게서','우산을 빌렸어.'),
        ('カードを返さなければ','なりません。','카드를 돌려줘야겠다.','안 됩니다.','카드를 돌려줘야','합니다.'),
        ('やらなければ','ならないってこと？','해야지.','안된다는 거야?','해야','한다는 거야?'),
        ('働かなくては','いけないの？','일해야 해.','안 돼?','일해야','해?'),
        ('駅まで来て','くれる？','역까지 와.','받을래?','역까지 와','줄래?'),
        ('窓を閉めて','いただいてもよろしいでしょうか。','창문을 닫아줘.','안 될까요?','창문을 닫아','주실 수 있을까요?'),
        ('少し読んで','もらってもいいかな？','조금 읽어.','받을 수 있을까?','조금 읽어','줄 수 있을까?'),
        ('ありがとうって言わなくて','いいよ。','고맙단 말 안 하고…','좋아.','고맙단 말 안 해도','돼.'),
        ('来なくて','いいって言ったでしょ。','안 와서.','좋다 했잖아.','안 와도','된다고 했잖아.'),
        ('無理して行かなくて','いいの？','무리해서 안가지고…','괜찮아?','무리해서 안 가도','돼?'),
        ('急いで帰らなくても','大丈夫ですよ。','서둘러 안 돌아가서.','괜찮아요.','서둘러 안 돌아가도','돼요.'),
        ('一度も外国に','行ったことがない。','한 번이라도 외국에.','가본 적이 없어.','한 번도 외국에','가 본 적이 없어.'),
        ('本を買ったんだよ。','買ったの','책을 샀어.','샀어.','책을 샀어.','샀어?')]:
        rows=[[0,1980,l,x],[2000,3730,r,y]]
        ok(adjust(*rows) and rows==[[0,1980,l,a],[2000,3730,r,b]],'boundary '+l+str(rows))
        ok(not adjust(*rows),'stable '+l)
        for gap,terms in [(2100,()),(100,((l,x),))]:
            p=[0,1980,l,x]
            q=[1980+gap,6880,r,y]
            ok(not adjust(p,q,terms) and (p[3],q[3])==(x,y),'gap or terms '+l)
    for l,r,x,y in [
        ('前に来たよ。','来たの。','전에 왔어.','왔어.'),
        ('昨日来たよ。','弟が来たの','어제 왔어.','남동생이 왔어.'),
        ('少し待って。','もらえる？','잠깐 기다려.','받을 수 있어?'),
        ('使わなくて','いい本を買って。','안 써서…','좋은 책을 사.'),
        ('私はここまで','もらえる？','난 여기까지.','받을 수 있어?'),
        ('会いに来て','もらった。','만나러 와.','받았어.'),
        ('食べなければ','食べないほど','먹어야지.','안 먹을수록.'),
        ('借りて','くれる？','빌려 줘.','줄래?'),
        ('おじさんに','会った','아저씨한테.','[청취 불명]'),
        ('母に','会いたい','[청취 불명]','만나고 싶어.'),
        ('母に','会ったの','어머니에게?','만났어.'),
        ('聞いて ／ はい','もらえる？','들어.','받을래?'),
        ('書いて','もらったお金はどこ？','적어.','받은 돈은 어디 있어?')]:
        ok(not adjust([2,1210,l,x],[1230,2110,r,y]),'unrelated '+l)

    from ja_dialog import number_ok
    for src,yes,no in [
        ('二人で行こう。','둘이 가자.','셋이 가자.'),
        ('男二人で暮らしています。','남자 둘이 살고 있어요.','남자 셋이 살고 있어요.'),
        ('三人で五分待つ。','셋이서 5분 기다려.','다섯이서 3분 기다려.'),
        ('今二人で住んでて男二人だからね','지금 둘이서 사는데 남자 둘이라서.','지금 둘이 사는데 남자 셋이라서.'),
        ('一人で十分です。','혼자면 충분합니다.','둘이면 충분합니다.'),
        ('二人で三千円です。','두 분이 3천 엔입니다.','두 분이 3천 원입니다.'),
        ('四人なら大丈夫。','네 명이면 괜찮아.','네 살이면 괜찮아.'),
        ('日本から二人が来た。','일본에서 두 사람이 왔다.','일본에서 2층으로 왔다.'),
        ('二人から三人に増えた。','둘에서 셋으로 늘었다.','세 명에서 두 명으로 늘었다.')]:
        ok(number_ok(src,yes),'missing native count '+src)
        ok(not number_ok(src,no),'wrong native count '+src)

    from ja_final import wait_for_memory
    from ja_accel import status
    from ja_edges import edges,reply
    import ja_final,ja_listen,types
    from unittest.mock import patch
    def test_wait(reason,mem,free):
        clock=[0.]
        stamp=[]
        got=[]
        read=types.SimpleNamespace(off=False,problem=reason)
        def ask(data):
            got.append(data)
            if len(got)>1:read.problem='';return '読める'
        read.ask=ask
        def advance(n):clock[0]+=n
        with patch.object(ja_final,'time',types.SimpleNamespace(monotonic=lambda:clock[0],sleep=advance)),patch.object(ja_listen,'mb',lambda:mem):
            window=object()
            answer,extra=wait_for_memory(read,window,free,lambda:stamp.append(status()['pressure']))
            ok(all(t is window for t in got),'same PCM')
            ok(not status().get('pressure'),'wait counter cleared')
        return answer,extra,stamp,len(got)
    ok(test_wait('memory',4210,24)==('読める',23.625,[True],2),'recovers')
    ok(test_wait('memory',960,24)==(None,12,[True],1),'cap at 12')
    ok(test_wait('memory',960,2)==(None,0,[True],1),'cap at 2')
    ok(test_wait('memory',4500,0)==(None,0,[],1),'cap at 0')
    for r in ['model','engine','','sync']:ok(test_wait(r,8500,24)==(None,24,[],1),'avoid retries')
    ok(reply('はい','うん','','うん',-.18,.89)==('うん',''),'affirmative')
    for k,s,w,x in [('はい','うん','いいえ','うん'),('うん','ううん','','ううん'),('うん','うん','ううん','うん'),
            ('もう','うん','','うん'),('いや','はい','','はい'),('そうじゃない','そうそう','','そうそう'),
            ('はい','はい','','ううん'),('ねえ','うん','','うん')]:
        ok(not reply(k,s,w,x,-.21,.83),'short reply dispute')
    for score,dur in [(-.76,.91),(-.16,.18),(-.2,3.7)]:
        ok(not reply('はい','うん','','うん',score,dur),'short noise')
    tail='そこが指定校なんだよ'
    parts=['その時代はもう分からないけど'+tail,'なんとなくだったけど'+tail+'うん','途中で'+tail+'あの','途中で'+tail]
    ok(edges(*parts,-.2,.89,6.)==('…'+tail,'일부 청취 불명'),'same end')
    for j in range(4):
        z=parts[:]
        z[j]=z[j].replace('指定校','合宿所')
        ok(not edges(*z,-.2,.89,6.),'different content')
        z=parts[:];z[j]='4人で'+z[j]
        ok(not edges(*z,-.2,.89,6.),'different count')
    fragment='っていう意見が出てきて'
    full='働いてみたらいいんじゃないか'+fragment
    ok(edges(fragment,full,full,full+'あーそう',-.2,.86,5.)==(full+'…','일부 청취 불명'),'shared report')
    ok(not edges(fragment,full.replace('たら','たらだめだったら'),full,full+'あーそう',-.2,.86,5.),'different suggestion')
    ok(not edges(fragment,full,full,full+'はい',-.2,.86,5.),'unclear end')
    ok(not edges(fragment,full,full,full+'あーそう',-.2,.29,5.),'insufficient timed proof')
    from ja_fluent import polish,direct
    for final in ['。','…','...','']:
        ok('どうかという' in polish('手伝ったらいいんじゃないかという提案が出てきて'+final),'suggestion '+final)
        ok('どうかという' not in polish('来なかったらいいんじゃないかという提案が出てきて'+final),'negative '+final)
    ok('시시한' in direct('YouTubeとかで見てるとさくだらないのばっかりしか見てないんだけど'),'casual')
    ok(not direct('YouTubeの機能を試すよ'),'other context')
    ok('가업' in direct('家業を継ぐ人がいないと将来困るよね'),'successor')

    for src,t,wrong in [('一週間前だ。','일주일 전이야.','1년 전이야.'),
                        ('二週間後。','두 주 후.','한 주 후.'),
                        ('三週間以内。','3주 안에.','3시간 안에.'),
                        ('一週間に2回','일주일에 두 번','일주일에 세 번')]:
        ok(number_ok(src,t),'week '+src)
        ok(not number_ok(src,wrong),'week mismatch '+src)

    from ja_pipeline import ambiguous_audio
    from ja_dialog import counts,negative,numeric
    from captions import render,translate_cue
    for src,good,bad in [
        ('一万歩で十分。','만 보로 충분해.','10만 보로 충분해.'),
        ('千歩なら平気。','천 걸음은 괜찮아.','천 미터는 괜찮아.'),
        ('千歩歩けば千歩ごと。','천 걸음을 걸으면 천 걸음마다.','천 걸음마다.'),
        ('六千歩か八千歩。','6천 보나 8천 보.','8천 보나 6천 보.'),
        ('二万三千歩歩いた。','23,000걸음 걸었어.','2,300걸음 걸었어.'),
        ('1,000歩歩いた。','1,000보 걸었어.','1,000미터 걸었어.'),
        ('今日は三万歩。','오늘은 3만 보.','오늘은 3만 원.'),
        ('毎朝五分歩いた。','아침마다 5분 걸었어.','아침마다 6분 걸었어.')]:
        ok(number_ok(src,good),'quantity '+src)
        ok(not number_ok(src,bad),'wrong quantity '+src)
    for s in ('二三百歩','三四千歩'):
        ok(not counts(s) and not number_ok(s,'2,300보'),'ambiguous range')
    for s in ('一歩前へ','一歩ずつ','一歩進もう','一歩も譲らない','千歩道','二歩兵'):
        ok(not counts(s),'metaphor '+s)
    for s in ('行かない','言わない。','人がいない','運動しない','安くない','見なかった','全然ない','そうじゃない。'):
        ok(negative(s),'negative '+s)
    for s in ('少ない','危ない。','くだらない','もったいない','そう言うんだって言うじゃない','なぜか幼い'):
        ok(not negative(s),'lexical '+s)
    for s in ('なんか家でないと本当に','家でないと','うちでないとやっぱり','部屋でないとさ'):
        ok(ambiguous_audio(s,'집이 아니면.')=='[뜻 확인 필요]','ambiguous house '+s)
    for s in ('家を出ないと','家の中にいないと','家でないと困ります','ここは家でない','もう出ないと'):
        ok(ambiguous_audio(s,'그대로.')=='그대로.','specific place '+s)
    for s,w in [('目標は三千歩です。','3천 보'),('毎朝目指せ四千歩とかって言うじゃない','4천 보'),
                ('五百歩ごとにコインが貯まる','코인이 쌓여'),('携帯に地図のアプリを入れた','지도 앱'),
                ('スマホにね歩数計を入れてるんだけどアプリで','만보기 앱'),
                ('だからって外で運動しようとか体動かそうとかって全然しないから','전혀 없으니까')]:
        item=direct(s)
        ok(item and w in item and not audit(s,item,[]),'activity '+s)
    for s in ('携帯に地図のアプリを入れなかった','毎朝目指せなのに五千歩','五千歩じゃない','毎日アプリを開いています','アプリを入れるな','一歩を踏み出す'):
        ok(not direct(s),'other app '+s)
    a,b=[0,700,'友達三人で','친구 셋이서.'],[710,1900,'五分待ちました。','5분 기다렸어요.']
    ok(adjust(a,b) and a[3]=='친구 셋이서','number bridge')
    wrong=[0,700,'友達三人で','친구 둘이서.']
    ok(not adjust(wrong,b),'wrong number bridge')
    for reason,tag in [('수치 확인 필요','【数値要確認】'),('청취 불명','【聞き取り不明】'),('뜻 확인 필요','【意味要確認】')]:
        x='その金額は二千円です'
        hold='['+reason+']'
        rows=[[100,2400,x,hold]]
        ok(tag+x in render(rows,'src',speech_ja=True),'mark Japanese candidate')
        ok(tag not in render(rows,'ko',speech_ja=True),'Korean unchanged')
        ok(tag not in render(rows,'src') and rows[0][2]==x,'authored unaffected')
        ok(translate_cue(None,tag+x,0,2,1)==hold,'reopened review')
        rows[0][3]='그 금액은 2천 엔이에요.'
        ok(tag not in render(rows,'src',speech_ja=True),'clear after review')

    from ja_gaps import onset,cut_probe,beats,acoustic_count,independently_supported,same_content,device_boundary
    from ja_turns import qualify,frequency
    import numpy as np
    case='一万二千三百四十四種類あるのよ'
    cv='12三4四種類あるのよ。'
    trail=(list(cv),[.18,.48,.84,1.32,1.68,1.92,2.04,2.28,2.4,2.52,2.64,2.88])
    ok(beats(case,cv,trail,2.9)==(1.5,'1234','4種類あるのよ'),'distinct beats')
    for i in range(6):
        bad=list(trail[1]);bad[i]=bad[i-1]+.04
        ok(not beats(case,cv,(trail[0],bad),2.9),'not audible breaks')
    for unit in ('万円','円','キロ','月','日','人','時','秒','歳','錠','割','階','点'):
        x=cv.replace('種類',unit)
        ok(not beats(case.replace('種類',unit),x,(list(x),trail[1]),3.),'tampered unit '+unit)
    for c,s,r in [(case.replace('一万','二万'),cv,trail),(case,cv.replace('三','二'),trail),(case,cv.replace('四','五'),trail),(case,cv,(['12']+list(cv[2:]),trail[1][1:])),(case,cv,([],[])),(case,cv,([],[2.]))]:
        ok(not beats(c,s,r,3.),'ambiguous count')
    pcm=np.full(46080,.18,dtype=np.float32)
    # Speech energy must actually be separated. Timestamp regularity alone
    # also occurs in readings of a large cardinal.
    from ja_gaps import pauses,ambiguous_unit
    ok(not pauses(pcm,trail[1][:5]),'continuous speech')
    for anchor in [.48,.84,1.32,1.68]:pcm[round((anchor-.12)*16000):round(anchor*16000)]=.0003
    ok(pauses(pcm,trail[1][:5]),'distinct pauses')
    ok(ambiguous_unit('三千五百戸あります','3500個あります。','',0.),'different homophone')
    ok(not ambiguous_unit('三千五百戸あります','3500戸あります。','',0.),'housing')
    ok(not ambiguous_unit('一戸建てに住んでいます','一戸建てに住んでいます。','',0.),'house')
    ok(not ambiguous_unit('七個あります','七戸あります。','七個あります。',.93),'two clear transcriptions')
    class Sensor:
        ctc_trace=trail
        def __init__(self,first='12三4。',tail='4種類あるのよ。',final='四種類あるのよ',conf=-.20):
            self.first,self.tail,self.final,self.conf=first,tail,final,conf
        def hear(self,clip):
            ok(len(clip)==22080 and np.shares_memory(clip,pcm),'split first')
            return self.final,self.conf
        def witness(self,clip):return self.first if len(clip)==24000 else self.tail
    def hypothesis(tester,score=-.13,other='',confidence=0):
        return acoustic_count(tester,case,cv,pcm,score,other,confidence)
    ok(hypothesis(Sensor())=='1、2、3、4、4種類あるのよ','acoustic list')
    for sensor in (Sensor('千二百三十四'),Sensor('12三3。'),Sensor(tail='4種類ないのよ。'),Sensor(final='四個あるのよ'),Sensor(conf=-.6)):
        ok(not hypothesis(sensor),'cut disagrees')
    for z in ('12,344種類あるのよ','12345種類あるのよ','一万二千三百四十四種類あるのよ','1、2、3、4、4人いるよ。'):
        ok(not hypothesis(Sensor(),other=z,confidence=.84),'separate cardinal '+z)
    ok(not hypothesis(Sensor(),score=-.86),'weak signal')
    for stamps in [[0,.16,.4],[0,1.7],[0,1.8,1.6],[.81,1.98,2.46],[.1,4.1,4.3]]:
        ok(not onset(stamps,3.17),'invalid onset')
    ok(onset([.02,1.78,2.3],3.77)==1.78,'detect omitted onset')
    pcm=np.arange(46080,dtype=np.float32)
    prefix='七百歩行かないんだよね'
    tail='普段の生活の中で'
    sv=prefix+'。'+tail+'。'
    timed='700歩行かないんだよね'+tail
    class Partial:
        onset=1.78
        def __init__(self,t):self.t=t
        def hear(self,pcm):
            ok(len(pcm)==29680 and pcm[720]==0 and pcm[721]==1 and pcm[-1281]==27679,'reread same PCM')
            return self.t,-.06
    def outcome(p=prefix,s=sv,w=timed,prob=.93):
        return cut_probe(Partial(p),pcm,tail,s,w,prob,-.15)
    ok(outcome()==prefix+'、'+tail,'restore prefix')
    for x in [prefix.replace('七','三'),prefix.replace('歩','人'),prefix.replace('行かない','行く'),'行かないんだよね']:
        ok(not outcome(x),'wrong probe')
    ok(not outcome(w=timed.replace('700','800')),'value mismatch')
    ok(not outcome(s=sv.replace('歩','回')),'unit mismatch')
    ok(not outcome(prob=.75),'voice confidence')
    ok(not outcome(w=''),'third reading needed')
    for t,expected in [('あの仕事中だとその','일할 때는'),('何だろう時々僕もこんなことがある','나도 가끔 이런 일이'),
                        ('でもさほら子供のためには','아이를'),('職場でなんかあの','직장에서는'),
                        ('たまに私もそういう経験があります','저도 가끔 그런 경험이'),('家業を継いでもらえるじゃないって言う人もいる','가업을 이을')]:
        k=qualify(t)
        ok(k and expected in k and not audit(t,k,[]),'conversational '+t)
    for t in ('彼がそう言った','普段だと何か問題がある','仕事中だと何かできるの','これから健康のためにも歩きます','体のために薬を飲む','私はそういう日がない','本家も継いでもらえないじゃない'):
        ok(not qualify(t),'different turn '+t)
    ok(frequency('今は家にいることが','집에 있는 일이 많아.')=='집에 있는 일이…','open frequency')
    ok(frequency('今は家にいることが多い','집에 있는 일이 많아.')=='집에 있는 일이 많아.','closed frequency')
    s='会社も引き継いでもらえるじゃないって言う人がいます'
    for who,expected in [('息子に','아들이'),('娘に','딸이'),('子供に','아이가')]:
        name=expected[:-1]
        y=[0,1200,who,name+'한테…']
        z=[1200,5100,s,qualify(s)]
        ok(adjust(y,z) and y[-1]==expected,'agent '+who)
        ok('회사도 물려받을' in z[-1],'correct succession')
    for t in ('明日に','先生に','学校に','娘に。','父の娘に？'):
        from ja_turns import agent
        ok(not agent(t,s,'딸한테',qualify(s)),'not agent '+t)
        phrase=[0,900,t,'딸한테.']
        adjust(phrase,[1000,4200,s,qualify(s)])
        ok('딸이' not in phrase[-1],'unrelated dative '+t)
    k='携帯にね家計簿を入れてるんだけどアプリで'
    a=k+'あるよね'
    b=k.replace('家計簿','火系母')+'あるよね'
    x=device_boundary(k,b,b,a,.86,-.19)
    ok(x and x[0].endswith(' ／ あるよね'),'listener boundary')
    for alt in (b+'うん',b.replace('あるよね','ないよね'),b.replace('である','かもある')):
        ok(not device_boundary(k,b,alt,a,.86,-.19),'response disagreement')
    ok(not device_boundary(k,b,b,a.replace('家計簿','家庭簿'),.81,-.16),'alternative term')
    t='たまにiPhoneのアプリで見ていると本当に'
    k='でそのたまにそのアイフォンのアプリで見ていると本当に'
    ok(same_content(t,k,t,k,.91,-.21)==(t,''),'script')
    ok(not same_content(t,k,t,k.replace('見ている','見ていない'),.91,-.21),'different predicate')

    from ja_gaps import cadence,read_group,ending
    from ja_voice import Line,Span
    from ja_turns import check_roles,spelling,participant,time_shift
    from ja_evidence import loan,select,ask_again,hear_party
    from ja_recheck import follow
    from concurrent.futures import Future
    seq=[(1.,1.51,None),(1.6,2.12,None),(2.23,2.7,None),(2.9,4.25,None)]
    ok(cadence(seq)==4 and cadence(seq+[(6.,6.4,None)])==4,'multi VAD count cadence')
    for v in (seq[:3],seq[:2]+[(2.19,3.5,None)]+seq[3:],seq[:-1]+[(2.6,3.9,None)],
              seq[:-1]+[(2.95,5.87,None)],seq[:-1]+[(3.33,4.6,None)],seq[:-1]+[(2.78,3.6,None)]):
        ok(not cadence(v),'bounded cadence')
    spoken='1、2、3、3枚あります'
    for timed,quality,expected in [('',0.,''),('一、二、三、三枚あります',.8,''),('3枚あります',.85,''),
                              ('1、2、3、6枚あります',.8,'수치 확인 필요'),('1,233枚あります',.97,'수치 확인 필요'),
                              ('1、2、3、3個あります',.79,'수치 확인 필요')]:
        x=read_group((spoken,'1233枚あります。',-.23),1.,4.25,timed,quality)
        ok(x.start==1. and x.end==4.25 and x.text==spoken and x.reason==expected,'independent count '+timed)
    speech='その時は家を出ることが'
    cloud=types.SimpleNamespace(last_witness=speech,last_context=('',0.),hear=lambda x:(speech+'あまり',-.19))
    y=Line(10.1,12.,speech+'なかった','',score=-.22)
    a=np.zeros(42000,dtype=np.float32)
    p=Span(y.start,y.end,a[:33000],10.)
    ok(ending(cloud,y,p,a,10.).text==speech,'truncated subject')
    ok(ending(cloud,y,p,a[:-3800],10.) is y,'no extra samples')
    cloud.last_context=(y.text,.91)
    ok(ending(cloud,y,p,a,10.) is y,'timed supports closure')
    cloud.last_context=('',0.)
    for more,v in [('なかった',-.21),('あまり',-.61),('そこにいる',-.19),('',-.11)]:
        cloud.hear=lambda x:(speech+more,v)
        ok(ending(cloud,y,p,a,10.) is y,'uncertain continuation '+more)
    for jp,ko in [
        ('きのうせんぱいにかさをかしてもらった','어제 선배한테 우산을 빌렸어.'),
        ('この前、先生に本を貸してもらいました','지난번에 선생님께 책을 빌렸어요.'),
        ('今度、わたしの自転車をかしてあげようか？','다음에 내 자전거를 빌려줄까?'),
        ('あした僕のノートを貸してあげるよ','내일 내 공책을 빌려줄게.'),
        ('さっきのはなしもういちどきかせてくれる？','아까 하던 얘기 한 번만 더 들려줄래?'),
        ('まだそうきまったわけじゃないよ','아직 그렇게 정해진 건 아니야.'),
        ('けさはいつもより二十分早く家を出た','오늘 아침엔 평소보다 20분 일찍 집을 나섰어.'),
        ('昨日は、いつもよりも一時間遅く起きました','어제는 평소보다 1시간 늦게 일어났어요.'),
        ('明日はいつもより10分早く起きる','내일은 평소보다 10분 일찍 일어나.')]:
        out=direct(jp)
        ok(out==ko and not audit(jp,out,[]),'role/reading '+jp+' '+str(out))
    for k in ['けさを着る','けさの色は青','けさはお坊さんのもの','わたした本','手をかして','鍵をかけて']:
        ok(spelling(k)==k,'homophone '+k)
    for k in ['職場で耳を貸した','昨日の先生に本を貸した','友達に本を貸してもらえなかった',
              'まだそう決めたわけではない','昨日はいつもより早く起きるつもり','明日いつもより三分早く起きた']:
        from ja_turns import speak
        ok(not speak(k) and not time_shift(k),'do not infer '+k)
    for jp,wrong in [('けさは早かった','수술은 빨랐어.'),('昨日の話をもう一度聞かせて','어제 노래 들려줘.'),
                     ('友達に本を貸してもらった','내가 친구한테 책을 빌려 줬어.'),('かさをかしてあげる','우산을 빌릴게.')]:
        ok(bool(check_roles(jp,wrong)),'wrong '+jp)
    ok(not audit('先生に本を貸してもらいました','선생님이 책을 빌려 주셨어요.',[]),'explicit inverted subject')
    ok(not check_roles('耳を貸してあげる','얘기 들어 줄게.'),'idiom')
    casual='なんか私もうやってないんだよね'
    polite='저는 이제 안 하거든요.'
    ok(participant(casual,polite)=='난 이제 안 하거든.','explicit casual')
    for t in ['先生はやってないんだよね','私はもうやってないんです','「私やってないんだよね」って','彼もやってないんだよね']:
        ok(participant(t,polite)==polite,'polite '+t)
    bad='船体に自転車を貸してもらった'
    yes='先輩に自転車を貸してもらった'
    line=Line(4.2,6.7,bad,'청취 불명',score=-.19)
    ok(ask_again(line,bad)=='loan_party' and loan(bad),'unexpected counterpart')
    ok(not loan(yes) and not loan('戦隊に所属していた') and not loan('仙台に行きたい'),'other sense')
    ok(ambiguous_audio(bad,'선체한테 자전거를 빌렸어.')=='[뜻 확인 필요]','spoken guard')
    rec=types.SimpleNamespace(witness=lambda x:yes)
    part,s=hear_party(rec,line,np.zeros(39555,dtype=np.float32),bad)
    ok(part.text=='…自転車を貸してもらった' and part.reason=='일부 청취 불명' and s==yes,'known action only')
    ok(select(part,s,yes,.93,'','loan_party')==(yes,''),'two independent decoders')
    ok(select(part,s,'',0.,yes,'loan_party')==(yes,''),'independent ASR on replay')
    for w,p,q in [('',0.,''),(yes,.61,''),(yes.replace('自転車','傘'),.9,''),(yes.replace('に','から'),.9,''),('',0.,bad),(yes.replace('先輩','先生'),.95,'')]:
        ok(not select(part,s,w,p,q,'loan_party'),'cannot infer speaker '+w)
    given=Future()
    part.supplement=(given,'',0.,'loan_party')
    ok(follow(part,None,s)==(None,True),'defer')
    given.set_result(yes)
    result,waiting=follow(part,None,s)
    ok(not waiting and result.text==yes and not result.reason,'late correction')

    from ja_boundaries import Review,review_words
    from ja_voice import contextual
    words=[[(10.,10.2,'最近',.96,0),(10.5,10.84,'会社で',.94,0),(11.,11.,'あの',.77,0),
            (11.1,11.38,'先輩に',.95,0),(11.7,11.8,'聞いた',.98,1)],
           [(13.,13.4,'12',.78,0),(13.44,13.58,'4枚',.78,1)]]
    pieces=[(10.,12.,None),(13.,14.,None)]
    table=Review(pieces,words)
    ok(table.get((10.,12.))[0]=='最近会社であの先輩に聞いた','whole voice')
    ok(table.get((10.,11.))==('最近会社で',.95),'same child')
    ok(table.get((11.,12.))[0]=='あの先輩に聞いた','next child, no repeated boundary')
    ok(table.get((13.,14.))[0]=='12、4枚','segment split enumeration')
    for x in [(11.,13.3),(11.2,12.45),(9.999,11.),(14.,15.),(10.205,10.485),(10.,10.12),(0.,20.)]:
        ok(table.get(x) is None,'outside disjoint timeline '+str(x))
    conflict=Review(pieces,[[(10.1,11.6,'無理です',.94,0)],[]])
    ok(conflict.get((10.,11.)) is None,'ambiguous long straddler')
    def make_word(a,b,w,c=.95):return types.SimpleNamespace(start=a,end=b,word=w,probability=c)
    def stream(pcm,**kw):
        ok(kw['word_timestamps']==True and kw['language']=='ja','word output')
        # Include a rejected hallucination and a word past the end.
        return [types.SimpleNamespace(no_speech_prob=.8,avg_logprob=-.54,compression_ratio=1.,words=[make_word(.3,.4,'無視')]),
                types.SimpleNamespace(no_speech_prob=.1,avg_logprob=-.37,compression_ratio=1.2,words=[
                make_word(.2,.4,'600'),make_word(.48,.82,'歩だよ'),make_word(1.4,1.9,'分かる'),
                make_word(3.12,3.41,'はい'),make_word(4.31,4.52,'無視')])],None
    fake=types.SimpleNamespace(transcribe=stream)
    pcm=np.zeros(80000,dtype=np.float32)
    followup=review_words(fake,pieces,pcm,10.)
    expected=[('600歩だよ分かる',.95),('はい',.95)]
    for v,e in zip(contextual(fake,pieces,pcm,10.),expected):
        ok(v[0]==e[0] and abs(v[1]-e[1])<1e-6,'contextual legacy')
    ok(followup.get((10.,11.04))[0]=='600歩だよ','late number child')
    ok(followup.get((11.2,11.94))[0]=='分かる','late response child')
    ok(followup.get((10.,13.8)) is None,'refuse spanning two parents')

    from ja_conversation import reading,Reading,decide,DialogueReader
    from ja_recheck import Revisit
    from ja_voice import Line
    from ja_evidence import hear_party
    from ja_fluent import cleanup
    from ja_turns import frequent
    from ja_listen import examine
    from ja_bridge import adjust
    def transcript(t='買い物に行く',s=-.08,times=(.04,.27,.48,.65),n=4):
        return types.SimpleNamespace(text=t,ys_log_probs=[s]*n,timestamps=times,tokens=['a']*4)
    test=reading(transcript(),.9)
    ok(test and test.text=='買い物に行く' and abs(test.score+.08)<.00001,'supported ASR input')
    for v in [transcript(s=-.35),transcript(t=''),transcript(t='한국어로出た'),transcript(s=float('nan')),
              transcript(t='https://<さ>'),transcript(t='https://さ'),transcript(t='あの＜テスト＞'),transcript(t='あの[注]'),
              transcript(times=(.04,.08,.32,6.)),transcript(times=(.6,.4,.3,.7)),
              transcript(times=(.01,.02,float('nan'),.6)),transcript(n=3),transcript(n=0)]:
        ok(not reading(v,.9),'bad timestamps or content')
    null=DialogueReader(None,False)
    ok(null.ask(pcm) is None,'no decoder fallback')
    null.close()
    ok(null.ask(pcm) is None,'closed decoder')
    src='弟に自転車を貸してもらった'
    bad='戦隊に自転車を貸してもらった'
    alt='先輩に自転車を貸してもらった'
    wrong=Line(1.45,3.7,bad,score=-.19)
    result=Future()
    probe=types.SimpleNamespace(last_witness=bad,last_context=('',0.),whisper=None,budget=lambda s:0.,
                              witness=lambda data:alt,turns=types.SimpleNamespace(ask=lambda a:result))
    first=examine(probe,wrong,np.zeros(27600,np.float32),None,1.41)
    ok(first.text=='…自転車を貸してもらった' and first.reason=='일부 청취 불명','partial while pending')
    result.set_result(Reading(alt,-.05))
    class OldTerms:
        terms=()
        names={}
        def translate(self,r,level):return direct(r.text)
    pending=Revisit()
    pending.defer(first,OldTerms())
    turns=[[430,1350,'きのう','어제.'],[1450,3700,first.text,'[일부 청취 불명] …자전거를 빌렸어.']]
    ok(pending.update(turns)==1,'recover explicit party')
    ok(turns[0][-1]=='어제' and turns[1][2:]==[alt,'선배한테 자전거를 빌렸어.'],'late dependent pair')
    ok(not pending.update(turns),'complete only once')
    for swap in [True,False]:
        pending.defer(first,OldTerms())
        altered=[[1450 if swap else 1451,3700,first.text,'직접 입력' if swap else '[일부 청취 불명] …자전거를 빌렸어.']]
        ok(not pending.update(altered),'late result on changed cue')
    for other in (src,bad,alt.replace('自転車','傘'),alt.replace('に','から')):
        ok(not decide(first,alt,'',.0,Reading(other,-.05),'loan_party'),'one reader or wrong role')
    ok(decide(first,alt,'',0.,Reading(alt,-.05),'loan_party')==(alt,''),'two readers on role')
    ok(not decide(first,alt,'',0.,Reading(alt,-.19),'loan_party'),'weak role')
    r=Line(0.,3.65,'普段の生活の中で','청취 불명',score=-.2)
    r.onset_candidate='七百歩行かないんだよね、普段の生活の中で'
    alt='700歩行かないんだよね、普段の生活。その中で。'
    ok(decide(r,r.onset_candidate,'',0.,Reading(alt,-.12))==(r.onset_candidate,''),'corroborated onset')
    for wrong in (alt.replace('700','600'),alt.replace('歩','個'),alt.replace('行かない','行く'),alt.replace('普段','仕事')):
        ok(not decide(r,r.onset_candidate,'',0.,Reading(wrong,-.08)),'different onset')
    ok(not decide(r,r.onset_candidate,'700歩行くんだよね普段の生活の中で',.92,Reading(alt,-.12)),'timed veto')
    value='毎朝目指せ七千歩とか九千歩とかって言うじゃない'
    line=Line(0.,5.6,value,'청취 불명',score=-.22)
    other='毎朝目指せ7000個とか9000歩とかって言うじゃない'
    ok(decide(line,other,'',0.,Reading(value,-.05))==(value,''),'step goals')
    for sample in [other.replace('7000','8000'),other.replace('9000','3000'),other.replace('歩','個'),other.replace('個','人')]:
        ok(not decide(line,sample,'',0.,Reading(value,-.05)),'ambiguous goal')
    ok(not decide(line,other,value.replace('七','三'),.94,Reading(value,-.05)),'contradictory timed reading')
    r=Line(2.,7.6,'みたいな話が出てきて','청취 불명',score=-.22)
    topic='やってみたらいいんじゃないのみたいな話が出てきて'
    ok(decide(r,topic,'',.0,Reading(topic,-.11))==(topic,''),'suggestion restored')
    ok(not decide(r,topic.replace('たら','るな'),' ',0.,Reading(topic,-.08)),'different condition')
    for src,want in [('子どもがいるから、家業を継ぐ人がいないと困るからね','가업을 이을 사람'),
                     ('娘がいるので、店の跡を継ぐ人がいないと今後困るよね','가게를 물려받을 사람'),
                     ('兄弟がいるので、家名を継ぐ人がいないと困るんです','가문의 이름을 이을 사람'),
                     ('子供がいるから、本家を継ぐ人がいないと将来困るでしょう','집안의 대를 이을 사람'),
                     ('私普段読書することがなくて日常的に','독서할 일이 없어서'),
                     ('あたし普段あまり仕事をする機会がなくて','일할 기회가 별로 없어서'),
                     ('駅の南口で会いましょう','역 남쪽 출구에서 만나요')]:
        phrase=direct(src)
        ok(phrase and want in phrase and not audit(src,phrase,[]),'compound '+src)
    for src in ('子供がいないから、店を継ぐ人がいないと困るよ','私普段読書することが多くて','駅の南口で会わないで','駅に行ったら会えるよ'):
        ok(not direct(src),'unrelated '+src)
    ok(cleanup('こういうことになって','그런것도 가끔 있지.')=='그런 것도 가끔 있지.','spacing')
    left=[0,1300,'午前九時半に','오전 9시 반에요.']
    right=[1480,3200,'南口で待ってます','남쪽 출구에서 기다릴게요.']
    ok(adjust(left,right) and left[-1]=='오전 9시 반에','defer time ending')
    for change in ['午前九時半に？','午前九時半に。','「午前九時半に」']:
        ok(not adjust([0,1300,change,'오전 9시 반에요.'],right),'time terminal')

    import ja_accel,tempfile,hashlib
    from pathlib import Path
    from unittest.mock import patch
    with tempfile.TemporaryDirectory() as d,patch.object(ja_accel,'_seen',None):
        path=Path(d).resolve()
        name=path/'x'
        name.write_bytes(b'abc')
        test={'x':(3,hashlib.sha256(b'abc').hexdigest())}
        ok(ja_accel.verified(path,test) and ja_accel.verified(path,test),'cached')
        ok(not ja_accel.verified(path,{'x':(3,'0'*64)}),'wrong digest')
        name.write_bytes(b'abcd')
        ok(not ja_accel.verified(path,test),'wrong size')
        name.unlink()
        ok(not ja_accel.verified(path,test),'missing')
    with patch.object(ja_accel,'can_listen',return_value=False),patch.object(ja_accel,'light',return_value='light'),patch.object(ja_accel,'Speech',return_value='turbo'):
        ok(ja_accel.live({'quality':1},3200)==('light',True),'busy')
        ok(ja_accel.live({'quality':1},1750)==(None,False),'no memory')
        with patch.object(ja_accel,'light',return_value=None):
            ok(ja_accel.live({'quality':1},6300)==(None,False),'wait')
            ok(ja_accel.live({'quality':1},13000)==('turbo',False),'memory')
        with patch.object(ja_accel,'can_listen',return_value=True):
            ok(ja_accel.live({'quality':1},9400)==('turbo',False),'GPU')
