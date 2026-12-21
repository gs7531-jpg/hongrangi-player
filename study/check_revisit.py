"""Boundary tests for independent rechecks in live mode."""
def run(ok):
    from concurrent.futures import Future
    from ja_pending import join_first
    from ja_boundaries import Review
    from ja_voice import Recognizer,Line
    from ja_recheck import follow
    from unittest.mock import patch
    import numpy as np
    for action in ['skip','cancel','error','match','other','early','review','wrong_review','broken','late_cancel']:
        task=Future()
        f=Future()
        result={(0.,1.):('今日は大丈夫です',.99)}
        if action=='early':task.set_result(result)
        join_first(f,None if action=='skip' else task,(0.,1.))
        if action not in ('skip','early'):ok(not f.done(),'wait outside first yield')
        if action=='cancel':task.cancel()
        if action=='error':task.set_exception(RuntimeError())
        if action=='match':task.set_result(result)
        if action=='other':task.set_result({(0.,1.001):('今日は大丈夫です',.99)})
        if action in ('review','wrong_review'):
            task.set_result(Review([(0.,1. if action=='review' else 1.001,None)], [[(.04,.93,'今日は大丈夫です',.99,0)]]))
        if action=='broken':task.set_result('bad')
        if action=='late_cancel':
            f.cancel()
            task.set_result(result)
        ok(f.done(),'ticket resolved '+action)
        ln=Line(0.,1.,'今日は大丈夫です','청취 불명','',-.19)
        fixed,wait=follow(ln,f,'今日はだいじゅうぶ')
        ok(not wait and bool(fixed)==(action in ('early','match','review')),'ticket tied to exact span '+action)
    # Exercise the real generator in the CPU-only, late-WH path. No user
    # file, audio, external process or decoder is used by this fixture.
    def fake(rec,a,b,*args):
        rec.calls+=1
        rec.last_witness='今日はだいじゅうぶ'
        return Line(a,b,'今日は大丈夫です','청취 불명','',-.19)
    for mode in ('launch','skip','cancel'):
        rec=Recognizer(None,None,None)
        rec.config={'quality':'fixture'}
        calls=[]
        audio=np.zeros(16000,dtype=np.float32)
        def check(*a):
            calls.append('decode')
            return Review([(0.,1.,None)], [[(.04,.93,'今日は大丈夫です',.99,0)]])
        with patch('ja_accel.can_listen',return_value=False),patch('ja_pipeline.available',return_value=(5000 if mode!='skip' else 3140)*1048576),\
             patch('ja_gaps.ending',side_effect=lambda rec,r,*args:r),patch('ja_gaps.count_group',return_value=None),\
             patch.object(rec,'subdivide',side_effect=lambda p:[(p,None)]),patch.object(rec,'background',side_effect=check),\
             patch.object(Recognizer,'pick',new=fake):
            lines=rec.lines([(0.,1.,audio)],audio,0.)
            line=next(lines)
            future,sense=line.later
            ok(not future.done() and not calls,'independent first render')
            if mode=='cancel':lines.close()
            else:ok(not list(lines),'no repeated cue')
            rec.close()
            fixed,wait=follow(line,future,sense)
            ok(future.done() and not wait,'first resolved '+mode)
            ok(bool(fixed)==(mode=='launch') and len(calls)==int(mode=='launch'),'no extra launch '+mode)

    from ja_overlap import compare,speech
    from ja_bridge import adjust
    from ja_conversation import Reading
    from ja_scenes import context
    def pick(t,s,x,w='',q='',p=.93,sc=-.18,ds=-.055,stop=5.3):
        return compare(Line(0.,7.5,t,'청취 불명','',sc),s,w,p,Reading(x,ds,.16,stop),q)
    k='第三志望の結果が出たらそれも保険として払わなきゃいけないでしょう'
    c=k.replace('志望','脂肪')+'金じゃない'
    h=k.replace('第三志望','第3死亡')+'手付金じゃないけど'
    ok(pick(k,c,k,h)==(k+'…','일부 청취 불명'),'independent completed obligation')
    ok(pick(k,c,k,'',h)==(k+'…','일부 청취 불명'),'independent untimed obligation')
    for other in (h.replace('3','2'),h.replace('払わ','受け取ら'),h.replace('払わなきゃ','払わなくても'),
                  h+'けど違う',h+'よねだけど',h+'二万円',h.replace('結果','入金'),h.replace('死亡','希望')):
        ok(not pick(k,c,k,other) and not pick(k,c,k,'',other),'ordinal content must agree')
    ok(not pick(k,c,k.replace('三','二'),h) and not pick(k,c,k,h,stop=8.),'no differing turn')
    ok(not pick(k,c,k,h,sc=-.44) and not pick(k,c,k,h,ds=-.22),'no weak reading')
    a='伝えてあげることができなかったんです'
    x='もう手紙の内容を'+a
    y='だからちょっと詳しいことを'+a
    ok(pick(x,y,x,y)==('…'+a,'일부 청취 불명'),'confirmed past inability')
    ok(speech(a)=='전해 주지 못한 거예요.','recipient retained')
    for bad in [x.replace('あげる','もらう'),x.replace('できなかった','できた'),x+'か',x+'と聞いた',x+'けど違う','もし'+x,x.replace('内容','一万円')]:
        ok(not pick(x,y,bad,y) and not pick(x,y,x,y,bad),'no opposite or different attribution')
    a='高校もやっぱ地元にあるのは公立が'
    k='近所だと'+a+'多くて'
    x='田舎だから'+a+'多いじゃないですか'
    y='村にも'+a
    ok(pick(k,y,x)==('…'+a+'多くて','일부 청취 불명'),'interrupted comparative')
    ok(speech(a+'多くて')=='고등학교도 우리 동네에는 역시 공립이 많아서…','contextual adjective')
    for z in [y+'少ない',y+'多くなかった',y.replace('高校','大学'),y.replace('公立','私立'),y.replace('地元','地元以外')]:
        ok(not pick(k,z,x) and not pick(k,y,x,z),'comparative veto')
    t='返ってこないんですよ'
    q='返ってこないんだっけそういうのって'
    u=q+t
    ok(pick(t,u,q,u)==('…'+t,'일부 청취 불명'),'question separate from answer')
    ok(not pick(t,u,q,u+'ね') and not pick(t,u,q) and not pick(t,u,q,u,q+'返ってきた'),'return tense and evidence')
    left=[0,3760,'必要な予約金を払ったよ','예약금 냈어.']
    right=[4020,6640,'…'+t,'[일부 청취 불명] …안 돌아오는 거예요.']
    old=right[-1]
    ok(adjust(left,right) and right[-1]=='[일부 청취 불명] …그 돈은 못 돌려받는 거예요.','return money')
    for l,r,begin,terms in [(left[2],right[2],4420,()),('父が入学金を払った',right[2],4000,()),('手紙を書いた',right[2],4000,()),
                         (left[2],'…帰ってこないんですよ',4000,()),(left[2],right[2],4000,[('予約金','예치금')])]:
        test=[begin,6640,r,old]
        adjust([0,3760,l,left[3]],test,terms)
        ok(test[-1]==old,'refund requires nearby term and explicit kanji')
    ok(not context(a+'多くて','',False,'','',[('高校','고교')]),'spoken glossary')

    from ja_preview import safe_core,stage,seen
    from ja_recheck import Revisit
    from types import SimpleNamespace
    # Independent core first. A late disagreeing number must not survive,
    # even when the same phrase recurs on the following row.
    k='第三志望の結果が出たらそれも保険として払わなきゃいけないでしょう'
    c=k.replace('志望','脂亡')+'金じゃない'
    v=Line(7.,14.5,k,'청취 불명','',-.17)
    masked=safe_core(v,c)
    ok(masked and '3' not in masked[1] and '第三' not in masked[0] and '결과' in masked[1] and masked[1].startswith('[일부 청취 불명]'),'display only supported predicate')
    for bad in (c.replace('三','四'),c.replace('払わ','渡さ'),c.replace('結果','口座'),c.replace('それも','そこも'),
                c.replace('払わ','五万円払わ'),c+'なんて言ってない',c+'けど訂正',c+'違う',c.replace('なきゃ','なくて')):
        ok(not safe_core(v,bad),'mask forbids changing intent')
    ok(not safe_core(v,c,terms=[('志望','지원')]),'preview respects terms')
    d=Reading(k,-.041,.2,5.1)
    def demo():
        p=Revisit()
        ln=Line(7.,14.5,k,'청취 불명','',-.17)
        w=Future()
        ln.turn=Future()
        ln.supplement=(None,'',0.,'')
        ln.later=(w,c)
        test_dialog=SimpleNamespace(names={},terms=[],translate=lambda r,n:'최종… [일부 청취 불명]')
        p.defer(ln,test_dialog)
        rows=[[7000,14500,k,'[청취 불명]'],[15000,22500,k,'[청취 불명]']]
        return p,ln,w,rows
    for test in ['confirm','veto','edit','end','row','expired']:
        p,ln,w,rows=demo()
        other=rows[1][:]
        ok(p.update(rows)==1 and tuple(rows[0][2:])==masked,'first live partial '+test)
        ok(p.update(rows)==0 and len(p.held)==1,'idempotent provisional '+test)
        ln.turn.set_result(d)
        ok(p.update(rows)==1 and '3지망' in rows[0][3] and '[일부 청취 불명]' in rows[0][3],'confirm ordinal only after dialogue reader '+test)
        stale=rows[0][:]
        if test=='edit':rows[0][3]='다른 번역'
        if test=='end':rows[0][1]=14501
        if test=='row':rows[0]=rows[0][:]
        if test=='expired':
            nxt=Line(104.,111.5,k,'청취 불명','',-.17);nxt.later=(Future(),c)
            p.defer(nxt,SimpleNamespace(names={},terms=[]))
        w.set_result({(7.,14.5):(k if test=='confirm' else k.replace('三','四'),.94)})
        p.update(rows)
        ok(rows[1]==other,'do not rewrite repetitions')
        if test=='confirm':ok(rows[0][3]=='최종… [일부 청취 불명]','promote exact provisional')
        elif test in ('veto','expired'):ok(rows[0][3]=='[청취 불명]' and rows[0][2]==k,'restore conflict or expiry '+test)
        elif test=='edit':ok(rows[0][3]=='다른 번역','do not rewrite edit')
        else:ok(rows[0][2:]==stale[2:],'do not rewrite changed row '+test)
    action='伝えてあげることができなかったんだよ'
    v=Line(2.,7.,'怪我の話を'+action,'청취 불명','',-.194)
    x=safe_core(v,'手紙の話を'+action)
    ok(x and x[0]=='…'+action and '부상' not in x[1] and '편지' not in x[1],'argument omitted')
    for m in (action+'とは言ってない',action.replace('あげる','もらう'),action.replace('なかった','た')):
        ok(not safe_core(v,'手紙の話を'+m),'do not reverse speaker')

    from ja_ordinals import ranks,conflict,disputed
    from ja_dialog import number_ok
    from ja_conversation import decide
    from ja_evidence import select
    for a,b,wrong in [
        ('第2回です','두 번째입니다.','첫 번째입니다.'),('第一回','첫 번째','두 번째'),
        ('第三志望です','3지망이에요.','4지망이에요.'),
        ('第二希望です','두 번째 희망이에요.','세 번째 희망이에요.'),
        ('第1話から第3話','1화부터 3화','3화부터 1화'),
        ('第十章の第七節','제10장 7절','제10장 7화'),
        ('第21回戦','21라운드','2라운드'),('第五位','5위','5월'),
        ('第7話','제7회','제7항'),('第四候補','네 번째 후보','다섯 번째 후보'),
        ('第二次大戦','제2차 대전','제1차 대전'),('第一志望に三人','1지망에 세 명','3지망에 한 명'),
        ('第三話','제삼화','제2화'),('第三希望','3순위','4순위'),('第３号','제3호','제3장')]:
        ok(number_ok(a,b) and not number_ok(a,wrong),'rank and unit '+a)
    ok(not conflict('第三志望','第３死亡','第3候補') and conflict('第五希望','第4希望'),'homophones cannot create a new number')
    ok(disputed('第七条です','条文') and not disputed('第七条です','第7条'),'rank requires corroboration')
    ok(conflict('第１話と第２話','第二話と第一話'),'ordinal sequence must agree')
    ok(ranks('私が第一希望で第十希望まで')==(1,10) and not ranks('必要次第です'),'ordinal list')
    for n in range(1,10):
        jp='一二三四五六七八九'[n-1]
        key='第'+jp+'志望の結果が出たらそこも保険として払わなきゃいけないよね'
        trip=key.replace('志望','死亡')+'金じゃない'
        c=Line(7.,14.5,key,'청취 불명','',-.17)
        fake=key.replace(jp,str(n%9+1),1)
        k2=Reading(key,-.036,.2,5.)
        ok(not decide(c,trip,fake,.93,k2) and not select(c,trip,fake,.93),'do not override a competing rank')
        ok(not safe_core(c,trip,fake,k2),'no out of order ordinal')
        for mode in ['timed','turn','extra']:
            w=Future();w.set_result({(7.,14.5):(fake if mode=='timed' else key,.92)})
            d=Future();d.set_result(k2 if mode!='turn' else Reading(fake,-.01,.2,5.))
            q=Future();q.set_result(fake if mode=='extra' else key)
            c.turn=d
            c.supplement=(q,'',0.,'')
            ret,wait=follow(c,w,trip)
            ok(not ret and not wait and not seen(c,w,trip,()),'ordinal disagreement '+mode)

    from ja_spelling import finish
    for src,bad,good in [
        ('わざとじゃなかった','일부러 그런 게 아니였어.','일부러 그런 게 아니었어.'),
        ('行くはずだった','갔을텐데요.','갔을 텐데요.'),
        ('まだ終わってない','아직 안끝났다고 하네요.','아직 안 끝났다고 하네요.'),
        ('待ってくれたの？','기다려 준거야?','기다려 준 거야?'),
        ('頼まれたものを買ってきた','부탁받은거 잘 사왔어.','부탁받은 거 잘 사 왔어.'),
        ('戻るよ','금방올게.','금방 올게.'),
        ('行ってくるね','편의점 갔다올게.','편의점 갔다 올게.'),
        ('明後日の夜だよ','내일 모레 저녁이야.','내일모레 저녁이야.'),
        ('話すつもりだよ','제대로 이야기 할 거야.','제대로 이야기할 거야.'),
        ('忘れるところだった','잊을뻔했어.','잊을 뻔했어.'),
        ('読める','읽을수있어요.','읽을 수 있어요.')]:
        out=finish(src,bad)
        ok(out==good and finish(src,out)==out,'spacing '+bad+': '+out)
    for t in ['수없이 많은 사람들.','안내원입니다.','사와는 집에 있어.','그건 정말 안됐어.','계속 노력할 수 있어.','“안끝났다고” 말했어.','내일 모레 둘 다 돼.','수가 많아요.','이런 거리에서는 조심해.','이건 그냥 이야기 한 편이야.']:
        ok(finish('大丈夫',t)==t,'protect token '+t)
    from ja_preview import after_boundary
    key='第一志望の結果が出たらそこも保険として払わなきゃいけないでしょ'
    ctc='第一脂亡の結果が出たらそこも保険として払わなきゃいけないでょ金じゃない'
    end='結局いいんじゃないけどそうそうそう'
    t0=key.replace('第一志望','第1死亡')
    cue=Line(2.,11.,key,'청취 불명','',-.20)
    def timed(prefix,value,conf=.19,delta=0.):
        row=[(2.+i*.20,2.+(i+1)*.20,v,.975,0) for i,v in enumerate(prefix)]
        cut=row[-1][1]+delta
        row.extend((cut+i*.10,cut+(i+1)*.10,v,conf if i<=2 else .93,0) for i,v in enumerate(value))
        return Review([(2.,11.,None)],[row])
    view=timed(t0,end)
    ok(after_boundary(cue,view,t0+end),'low tail after a clear verb')
    cue.turn=Future()
    f=Future();f.set_result(view)
    ok(seen(cue,f,ctc,())==safe_core(cue,ctc) and seen(cue,f,ctc,()),'retain same masked preview')
    for txt,rest,confidence in [(t0.replace('1','2'),end,.16),(t0.replace('払','買'),end,.15),(t0,end,.90),
        (t0,end+'けど本当は違う',.14),(t0,end+'三万円',.13),(t0,'払わなくてもいい',.14)]:
        r=timed(txt,rest,confidence)
        ok(not after_boundary(cue,r,txt+rest),'do not suppress a clear correction')

    z='ってことは同じタイミングでつけたやつが立て続けに'
    s='ああってことは同じタイミングでつけが立て続けに6年目ね'
    c=z+'6年目ね';w=z+'そう6年目ね'
    q='あってことは同じタイミングで付けたやつがこの子の六年目ね'
    ok(pick(z,s,c,w,q,stop=6.)==(z+' ／ 6年目ね',''),'confirmed year despite a missed adverb')
    ok(pick(z,s,c,w,stop=6.)==(z+' ／ 6年目ね',''),'same year in all three independent readings')
    for y in (q.replace('六','五'),q.replace('六年','六月'),q+'じゃない',q.replace('この子の','一年前の'),q.replace('同じ','別の'),q.replace('六','まだ六')):
        ok(not pick(z,s,c,w,y,stop=6.),'no other value or unit in extra')
    for y in (c.replace('6','5'),c.replace('6年','6か月'),c.replace('6','6年と6'),c.replace('6年目','6年目じゃない')):
        ok(not pick(z,s,c,y,q,stop=6.) and not pick(z,s,y,w,q,stop=6.),'misaligned speech cannot verify a year')
    ok(not pick(z,s,c,w,q,stop=1.5) and not pick(z,s,c,w,q,p=.78,stop=6.),'time and confidence guard')
