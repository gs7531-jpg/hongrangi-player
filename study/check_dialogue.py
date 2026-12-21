"""Synthetic regressions for short utterances and word alignment."""
import re
def run(ok):
    from ja_clauses import short,group,cleanup,plan,restore,errands
    from ja_fluent import guided
    def refuse(text):return '[검증 실패]'
    for src,want in [
       ('来る途中で、薬局で薬を買ってきてね。','오는 길에 약국에서 약 좀 사 와 줘.'),
       ('学校の帰りに本屋で新聞買ってきた','학교 끝나고 오는 길에 서점에서 신문 사 왔어.'),
       ('帰りに駅で傘を買って来てもらえますか？','오는 길에 역에서 우산 좀 사다 주시겠어요?'),
       ('帰りにパンを買ってきました','오는 길에 빵 사 왔어요.'),
       ('来る途中で水を買ってきてくれる？','오는 길에 물 좀 사다 줄래?'),
       ('会社の帰りにコンビニでお茶買ってきて','퇴근하는 길에 편의점에서 차 좀 사 와.'),
       ('連絡は誰からでしたか？','연락 누구한테서 왔어요?'),
       ('困っているじゃない！','곤란해하잖아!'),
       ('元気じゃないよ','기운이 없어.'),
       ('無事ではないです。','무사하지 않아요.'),
       ('空を見てごらん','하늘 좀 봐.'),
       ('寝てるじゃない！','자고 있잖아!'),
       ('手をごらんよ。','손 좀 봐.')]:
        ok(short(src)==want,'turn '+src)
    for t in ('行く途中で駅で傘を買ってきて','帰りにお水を買ってこないで','帰りにパンを二つ買ってきて','帰りに花を買ってきてくれない。','会社に行く時に','帰りにパンを買ってきた？'):
        ok(not errands(t),'preserve omitted context '+t)
    for t in ('泣いてないじゃない','寝てるじゃない？','表情を見ないで','手をご覧になる','元気じゃないの？'):
        ok(not short(t),'preserve modal '+t)
    ok(group('無事じゃないよ！顔見てごらん。困ってるじゃない！',refuse,[])=='무사하지 않아! 얼굴 좀 봐. 곤란해하잖아!','independent polarity')
    ok(group('「電話は誰からでしたか？」「間違い電話でした」',refuse,[])=='– 전화 누구한테서 왔어요?'+'\n'+'– 잘못 걸려 왔어요.','explicit turns')
    ok(not group('無事じゃないよ！顔見てごらん。',refuse,[('顔','낯')]),'prefer glossary')
    ok(not group('「顔見てごらん」と言ってた。',refuse,[]),'no false turn')
    ok(not group('「来る途中で傘買ってきて」「忘れた」',refuse,[]),'no half pair')
    for a,b,c in [
       ('이 괴물은 뭘까?','괴물','이 설녀는 뭘까?'),('괴물과','괴물','설녀와'),
       ('괴물이야.','괴물','설녀야.'),('괴물을 봤어.','괴물','설녀를 봤어.'),
       ('괴물로 변했어.','괴물','설녀로 변했어.')]:
        ok(restore(a,b,'설녀')==c,'particle '+a)
    for text in ('괴물을 괴물로','괴물상','[청취 불명] 괴물','괴물이랑 설녀','대괴물'):
        ok(not restore(text,'괴물','설녀'),'non-unique '+text)
    for t in ('雪女と妖怪','回文とアナグラム','カラーパングラム','ピータン風','茶碗蒸しとは違う'):
        ok(not plan(t),'noun safety '+t)
    ok(cleanup('おじさんは','아저 씨는')=='아저씨는','title')
    ok(cleanup('候補者と支援者','지원자가')=='지원자가','distinct roles')
    ok(cleanup('支援者を募集します','지원자를 찾는다.')=='후원자를 찾는다.','supporters')
    ok(cleanup('怪物の巣だ。','괴물들의 보금자리다.')=='괴물들의 소굴이다.','den')
    ok(cleanup('鳥の巣','새들의 보금자리')=='새들의 보금자리','nest')
    ok('어제' in cleanup('昨日誰が来たの？','어제 누가 왔어?'),'retain time')
    ok(not guided('泣いてるじゃない！',refuse,[('泣','울다')]),'custom word priority')

    from ja_scenes import context,period,benefit,ambient,paired,fix_pair,check_audio,daily
    from ja_voice import Line
    from ja_conversation import Reading,decide
    from ja_attest import slot,attest,with_extra,focus,independently_cut
    from ja_dialog import number_ok
    def cue(t,score=-.2,why='청취 불명'):
        return Line(2.,9.,t,why,'',score)
    for term,case in [('茶碗蒸し','일본식 달걀찜'),('回文','회문'),('擬音語','의성어'),('ピータン','피단'),('人食い鬼','식인귀')]:
        ok(plan(term+'を見た。')[-1]==case,'named item')
    ok(restore('예시라니 재밌네.','예문','팬그램')=='팬그램이라니 재밌네.','final consonant')
    ok(restore('식재료를 보면','식재료','피단')=='피단을 보면','object')
    ok('하지 마' in daily('タイトルからネタバレするな'),'prohibit')
    ok('버벅임 없이' in daily('処理速度がよくなってサクサク動く'),'tech')
    ok(not daily('サクサク食べる'),'edible')
    ok('최고' in daily('パンは専門店で買うに限る'),'preference')
    for t in ('社会の基盤を直していただいて','会社の基盤を直していただきました',
              '基盤を調べて','テレビが壊れて動かない','冷蔵庫を直していただけますか？','時計を直してください','ドアを直していただいてもいい？'):
        ok(not benefit(t,True),'no role '+t)
    for t in ('仕方がないのでタイヤを交換してもらって','どうしようもないから自転車を見ていただいて',
              'でも仕方ないから部品を取り替えていただいて','それで画面を修理して頂いて'):
        a=benefit(t,True)
        ok('받고' in a and '주세요' not in a and not a.endswith('?'),'beneficiary '+t)
    ok(not benefit('だから基盤を直して頂いて',False),'no inferred board')
    ok('기판을 수리받고' in benefit('だから基盤を直して頂いて',True),'device context')
    ok('[뜻 확인 필요]'==check_audio('だから基盤を直して頂いて','그래서 기반을 고쳐 주세요.'),'do not invent request')
    ok(check_audio('会社の基盤を直して頂いて','조직의 기반')=='조직의 기반','outside scope')
    ok(check_audio('好意的直観','x').startswith('['),'homophone')
    for t,what in [('今日は保証期間があと二ヶ月早かったら','2개월만 더 빨랐다면'),
                   ('今回ギリギリ契約期間があと三週間遅ければ','3주만 더 늦었다면'),
                   ('有効期限があと一時間早ければ','1시간만 더 빨랐다면')]:
        ok(what in period(t) and number_ok(t,period(t)),'period '+t)
    ok(not period('シャツが着れなかったけど一か月','契約期間'),'not expiry')
    ok(not period('切れなかったんですけど一か月','洋服'),'no context')
    ok(not context('仕方がないから基板を修理してもらって','','','','',[('基板','보드')]),'override')
    for price,ko,no in [('有償','유상으로','무상'),('無料','무상으로','유상'),('有料','유상으로','무상'),('無償','무상으로','유상')]:
        t='今度だけ特別に'+price+'で修理させていただきますと言ってくれたの'
        out=benefit(t,False)
        ok(ko in out and no not in out and '주겠다고' in out,'cost '+t)
        z='今日だけ特別に'+price+'で交換させていただきますって言ってくれたんだ'
        line=cue('ちょっと別の話で'+z)
        extra=Reading('そのため'+z,-.04)
        ok(attest(line,z,'',0,extra)==('…'+z,'일부 청취 불명'),'anchored offer '+price)
        for bad in [z.replace(price,'有償' if price!='有償' else '無料'),z.replace('交換','修理'),
                    z.replace('いただきます','いただきません'),z.replace('今日','明日')]:
            ok(not attest(line,bad,'',0,extra),'refuse conflict '+bad)
    k='寒すぎる気がするので冷たい風は出てる気がするけど'
    core='ちょっと24度くらいまで一回上げよう'
    full=k.replace('ので','ので'+core)
    alt=Reading(full,-.04)
    ok(slot(cue(k),full,'',0,alt),'temp insert')
    ok(with_extra(cue(k),full,'',0,alt,full),'temp confirmation')
    text=slot(cue(k),full,'',0,alt)[0]
    ok('24도쯤' in ambient(text) and '올리자' in ambient(text),'unit')
    for bad in ('24度以上まで上げよう','三十度くらいまで一回上げよう','24度くらいまで一回下げよう','24度くらいまで一回上げない','マイナス24度まで一回上げよう','2.4度くらいまで上げよう','24分くらいまで上げよう'):
        diff=full.replace(core,bad)
        ok(not slot(cue(k),diff,'',0,alt),'different value '+bad)
        ok(not slot(cue(k),full,diff,.96,alt),'fourth veto '+bad)
    a='今度はギリギリ契約期間があと二ヶ月遅かったら'
    b=a.replace('あと二ヶ','2か')
    ok(slot(cue(a),b,'',0,Reading(b,-.10))==(a,''),'duration alternate')
    ok(not slot(cue(a),b.replace('遅','早'),'',0,Reading(b,-.10)),'direction')
    ok(not slot(cue(a),b.replace('2か月','2月'),'',0,Reading(b,-.10)),'calendar month')
    for rank in ('一','二','三'):
        k='第'+rank+'志望の学校が決まったら入学金をもう払わなきゃいけないでしょ'
        s=k.replace('志望','志亡')+'お金じゃない'
        a=attest(cue(k),s,'',0,Reading(k,-.05))
        ok(a and a[1]=='일부 청취 불명','held tail')
        ok(not attest(cue(k),s.replace(rank,'四'),'',0,Reading(k,-.05)),'rank conflict')
        ok(not attest(cue(k),s,'',0,Reading(k.replace('いけない','いける'),-.05)),'force conflict')
        ok(not attest(cue(k),s,'',0,Reading(k,-.2)),'weak reading')
    x='いやよくさほら育児で一番時間かかるのは学校っていうけど'
    # A change of ない to る is never an orthographic variant by itself.
    bad=x.replace('かかるの','かかんない')
    ok(not attest(cue(x),bad,'',0,Reading(x,-.04)),'no majority polarity')
    ok(not with_extra(cue(x),bad,'',0,Reading(x,-.04),bad),'no opposite')
    ok(not with_extra(cue(x),bad,bad,.97,Reading(x,-.04),x),'timed veto')
    ok(with_extra(cue(x),bad,'',0,Reading(x,-.04),x)==(x,''),'verified contraction')
    y='ってことは同じ時期に買ったものが続けて'
    z=y+'7年目ね'
    ok(with_extra(cue(y),z,'',0,Reading(z,-.05),z)==(y+' ／ 7年目ね',''),'late timed')
    ok(not with_extra(cue(y),z,'',0,Reading(z,-.05),z.replace('7','6')),'no conflicting years')
    ok('7년째' in paired(y+' ／ 7年目ね',True,'',[]),'timed line')
    ok(not paired(y+' ／ 7年目ね',False,'',[]),'device required')
    ok(not paired(y+' ／ 7年目ね',True,'',[(y,'custom')]),'glossary')
    a=[220,550,'教育にお金が必要なんだ','교육에는 돈이 필요해.']
    b=[645,1330,'もうそこからなんだねかかるのって','그때부터 걸리네.']
    ok(fix_pair(a,b,[]) and '돈이' in b[3],'confirmed expense')
    a[2]='時間もお金も必要なんだ'
    b[-1]='그때부터 걸리네.'
    ok(not fix_pair(a,b,[]) and '돈이' not in b[3],'time and cost ambiguous')
    a[2]='学費が大変'
    b[0]=1950
    ok(not fix_pair(a,b,[]),'long gap')
    ok('입시 비용' in paired('受験貧乏になるみたい ／ 大学大変','','',[]),'two subject reply')

    from unittest.mock import patch
    from types import SimpleNamespace
    from ja_pending import Deferred,priority
    from ja_conversation import DialogueReader
    import numpy as np
    import ja_accel
    ok(priority('5時まで')>priority('行けません')>priority('元気だよ'),'risk order')
    ok(priority('遅い','loan_party')>priority('5分前'),'named risk')
    with patch.dict(ja_accel._running,{},clear=True),patch('ja_listen.mb',return_value=220) as mem:
        sequence=[]
        owner=SimpleNamespace(enabled=True,decoder=None,waiting=False,
            once=lambda pcm:sequence.append(int(pcm[0])) or str(sequence[-1]))
        d=Deferred(owner)
        samples=np.zeros(16000,np.float32)
        fs=[]
        for x in range(9):
            samples[:]=x+1
            fs.append(d.ask(samples,4 if x==8 else 1))
        samples[:]=30
        ok(not d.ask(samples,1),'no backlog growth')
        ok(len(d.pending)==8 and not sequence and not d.pool,'hold on pressure')
        ok(fs[7].done() and fs[7].result() is None and not fs[8].done(),'priority eviction')
        mem.return_value=5300
        d.tick()
        d.close()
        ok(sequence==[9,1,2,3,4,5,6,7],'recheck by rank then time')
        ok(all(f.done() for f in fs) and fs[0].result()=='1','audio copy')
        ok(d.retried==8 and d.missed==2 and not d.pool and d.closed,'bounded close')
        ok(not d.ask(samples,4),'closed to new work')
        mem.return_value=900
        d=Deferred(owner)
        f=d.ask(samples,3)
        d.close()
        ok(f.done() and not f.result() and not d.pending,'discard on final low memory')
        d=Deferred(owner)
        ok(not d.ask(np.zeros(90000,np.float64),1),'bytes limit')
        ok(not d.ask(np.zeros(176001,np.float32),4),'duration limit')
        f=d.ask(samples,4)
        f.cancel()
        mem.return_value=5900
        d.tick()
        d.close()
        ok(f.cancelled() and len(sequence)==8,'cancelled recheck')
        def error(pcm):raise MemoryError
        owner.once=error
        d=Deferred(owner)
        f=d.ask(samples,3)
        d.close()
        ok(f.done() and not f.result() and not owner.enabled,'optional failure')
        mem.return_value=1000
        test=DialogueReader('fake',False)
        # No real files or recognizers are accessed even with the optional
        # reader disabled by the developer environment.
        test.enabled=True
        f=test.schedule(samples,'返していない')
        ok(f and not f.done() and test.backlog.held==1,'busy dialogue reader')
        mem.return_value=5100
        test.once=lambda pcm:'戻った'
        test.tick()
        test.close()
        ok(f.done() and f.result()=='戻った' and not test.decoder and not test.enabled,'dialogue recovery')
        mem.return_value=910
        test=DialogueReader('fake',True)
        test.enabled=True
        ok(test.schedule(samples,'聞こえる') is None and test.waiting and not test.backlog,'direct on save')
        test.close()

    from ja_variants import heard,unresolved,conflict,limits
    from ja_scenes import heard_expression
    from ja_evidence import ask_again
    from ja_recheck import follow
    from concurrent.futures import Future
    ok(limits('今度だけ見ていただけます')==['だけ'],'potential is not a limit')
    ok(limits('それだけ聞いただけ')==['だけ','だけ'],'retain two particles')
    ok(limits('いただけません')[-1]=='ません','negative potential')
    ok(limits('今週しか使えない')==['しか','ない'],'negative and restriction')
    ok(cleanup('どうして','왜,,,,,,?')=='왜?','trailing commas')
    ok(cleanup('今日は','오늘，， 학교에....')=='오늘, 학교에…','repeated punctuation')
    ok(heard_expression('あれなんか寒くない？','','')=='어, 왠지 춥지 않아?','temperature question')
    ok('덥지' in heard_expression('えっなんか暑くない？','',''),'hot outside')
    ok('뜨겁지' in heard_expression('えっなんか熱くない？','',''),'hot object')
    ok('두껍지' in heard_expression('えっなんか厚くない？','',''),'thick')
    ok(not heard_expression('えっなんか厚くない','',''),'avoid assumed pitch')
    ok(not heard_expression('凍えんけどみたいな感じで','',''),'no polarity guess')
    ok('춥' in heard_expression('すごい寒いんだけどっていう感じで','','') or '추운데' in heard_expression('すごい寒いんだけどっていう感じで','',''),'cold quote')
    ok('작년에' in heard_expression('去年ね','',''),'date not year end')
    ok('시간이' in heard_expression('もうそこからなんだねかかるのって','','それ時間もかかるの'),'time from preceding text')
    ok('시간이' not in heard_expression('もうそこからなんだねかかるのって','','時間とお金がかかるの'),'do not guess a unit')
    ok('돈이' in heard_expression('もうそこからなんだねかかるのって','お金',''),'expense from preceding text')
    # The verbs, lead-ins and values differ across trials. No application
    # rule can dispatch by file, timestamp, voice identity or corpus item.
    for lead in ['終わってるから','切れているので','遅れてるから']:
        for kind,cost in [('返金','無償'),('修理','有料'),('交換','有償')]:
            tail='今度だけ特別に'+cost+'で'+kind+'させていただきますと言ってくれたよ'
            k='原則は無理なんですけど'+tail
            s=lead+'原則は可能なんですけど'+tail
            x=lead+'原則はだめなんですけど'+tail
            v=cue(k)
            case=ask_again(v,s)
            ok(case=='reported_claim','detect conflict')
            p=Reading(x,-.04)
            out=heard(case,v,s,'',0.,p,x)
            ok(out==(lead+'…'+tail,'일부 청취 불명'),'safe clauses')
            ok(heard(case,v,s,'',0.,p)==('…'+tail,'일부 청취 불명'),'cause needs support')
            ok(not heard(case,v,s.replace(cost,'禁止'),'',0.,p,x),'price veto')
            ok(not heard(case,v,s,'',0.,p,x.replace(cost,'禁止')),'q veto')
            ok(not heard(case,v,s,x.replace(kind,'中止'),.96,p,x),'timeline veto')
            ok(not heard(case,v,s,'',0.,Reading(x,-.28),x),'low score')
            ko=context(out[0],out[0],'','','',[])
            ok(('무상' if cost=='無償' else '유상') in ko and '…' in ko,'offer meaning')
            ok(not context(out[0],out[0],'','','',[(cost,'fixed')]),'custom terms first')
            a,b=Future(),Future()
            v.turn=a
            v.supplement=(b,'',0.,case)
            a.set_result(p)
            ok(follow(v,None,s)[1],'wait for independent timing')
            b.set_result(x)
            read,wait=follow(v,None,s)
            ok(not wait and read and read.text==out[0] and read.reason==out[1],'recheck keeps the gap')
    k='外に出てあれ何か熱くないみたいなこと思って'
    s='外に出てあれなんか暑くないみたいなこと思って'
    case=conflict(k,s);x=s.replace('暑くない','暑くない？')
    ok(case=='temperature_quote' and unresolved(k),'weather and object disagreement')
    ok(not conflict(k,k),'no disagreement')
    ok(heard(case,cue(k),s,'',0,Reading(x,-.09),s)==('…あれなんか暑くない？…','일부 청취 불명'),'retain question')
    ok(not heard(case,cue(k),s,'',0,Reading(s,-.09),s),'question mark needed')
    ok(not heard(case,cue(k),s,'',0,Reading(x,-.09),k),'heat conflict')
    ok(not heard(case,cue(k),s,'',0,Reading(x,-.09),x+'5度'),'number conflict')

    import ja_final
    from ja_final import note_check,signature
    pcm=np.linspace(-.4,.4,8*16000,dtype=np.float32)
    def saved_cues():
        group=[]
        for pos in range(0,8,2):
            v=Line(pos,pos+2.,'公認の責任者が決まった','청취 불명','',-.155)
            note_check(v,pcm[pos*16000:(pos+2)*16000],pos,'公任の責任者が決まった','公認の責任者が決まった',.91,'job')
            group.append(v)
        return group
    def replay_fake(inputs,free=5000,after='後任の責任者が決まった。',off=False):
        jobs=saved_cues()
        heard=[]
        def ask(data):
            heard.append(signature(data))
            return after
        owner=SimpleNamespace(problem='',off=off,ask=ask)
        def immediate(reader,data,allow,notice):
            reason=inputs.pop(0)
            if reason=='engine':reader.off=True
            reader.problem=reason
            return ('' if reason else ask(data)),allow
        with patch.dict(ja_accel._running,{},clear=True),patch('ja_listen.mb',return_value=free),patch('ja_final.wait_for_memory',side_effect=immediate):
            ja_final.replay(jobs,[(0.,8.,pcm)],owner,lambda *a:None)
            return jobs,heard,ja_accel.status()
    e,r,d=replay_fake(['memory','','',''])
    ok(all(not x.reason and x.text.startswith('後任') for x in e),'recover deferred speech')
    ok(d.get('backfilled')==1 and d['confirmed']==4 and 'skipped' not in d,'deferred count')
    ok(len(r)==4 and r[1]==signature(pcm[:32000]),'retry original samples')
    ok(len({*r})==4 and [x.start for x in e]==[0,2,4,6],'retry no duplication')
    e,r,d=replay_fake(['memory','speech','','model'],1200)
    ok(d['skipped']==sum(d['skip_causes'].values())==len(d['incomplete'])==3,'miss totals')
    ok(d['incomplete']==[[0,'memory'],[2000,'speech'],[6000,'model']],'sorted misses')
    ok(e[2].text.startswith('後任') and len(r)==1,'only one valid replay')
    e,r,d=replay_fake(['memory','engine'])
    ok(d['skipped']==4 and d['skip_causes']=={'memory':1,'engine':3} and not r,'terminal model failure')
    e,r,d=replay_fake(['speech','memory','memory',''])
    ok(d['backfilled']==2 and len(r)==3 and d['incomplete']==[[0,'speech']],'two held no silent retry')
    e,r,d=replay_fake(['','memory','speech','memory'])
    ok(d['skip_causes']=={'memory':2,'speech':1} and d['incomplete'][-1]==[6000,'memory'],'no blind retry at end')
    e,r,d=replay_fake(['','other','engine'])
    ok(d['skip_causes']=={'engine':3} and 'other' not in str(d),'bounded reason vocabulary')

    from ja_variants import timed_edge,second_reply
    from ja_evidence import select
    for rank in ('一','二','三','四'):
        k='第'+rank+'志望の結果が出たらそれもでも念のため払わなきゃいけないでしょ'
        c=k.replace('志望','脂亡').replace('でしょ','でょ')+'費用じゃない'
        h=k.replace('それもでも','それも')+'必要費用じゃないけどそうそう'
        a=timed_edge(cue(k),c,h,.91)
        ok(a==(k+'…','일부 청취 불명'),'same rank with separate noun')
        ok(select(cue(k),c,h,.91)==a,'route aligned utterance')
        ok(not timed_edge(cue(k),c,h,.79),' weak time')
        ok(not timed_edge(cue(k),c.replace(rank,'九'),h,.95),'other choice ctc')
        ok(not timed_edge(cue(k),c,h.replace(rank,'八'),.95),'other choice timed')
        ok(not timed_edge(cue(k),c,h.replace('払わなきゃいけない','支払わない'),.91),'negation must match')
        ok(not timed_edge(cue(k),c.replace('費用','電話'),h,.91),'tail mismatch')
        ok(not timed_edge(cue(k),c,h+'いや違う',.95),'retraction veto')
    k='明日までに全部まとめて書類を出してくれたよね'
    ok(timed_edge(cue(k),k+'そうそう',k+'はい',.95)==(k+'…','일부 청취 불명'),'different domain')
    ok(not timed_edge(cue(k),k,k,.97),'without separate reply')
    ok(not second_reply('そうそう','ううん'),'no affirmative inference')
    ok(not second_reply('金じゃない','金じゃないんだ'),'veto denial')
    ok(not second_reply('約束じゃない','話じゃない'),'same noun required')

    from ja_ranges import continuation,caption,clash,interval,risks
    import captions
    from ja_pipeline import Dialogue
    for a,b,n in [('二','三',2),('三','四',3),('四','五',4),('七','八',7)]:
        for f,v in [('百',100),('千',1000),('万',10000)]:
            left=a+'、'+b+f+'円ぐらいでした。'
            result=interval(left,[])
            ok(result==format(n*v,',')+'~'+format((n+1)*v,',')+'엔쯤이었어요.','explicit adjacent range')
            ok(not interval(left,[(left[:4],'금액')]),'user price term')
            ok(not interval(left.replace('、',''),[]),'no punctuation no range')
            ok(not interval(b+'、'+a+f+'円ほどです',[]),'descending values')
            ok(not interval(a+'、'+b+f+'円です',[]),'no approximate marker')
            raw=str(v*n)+str(v*(n+1))
            p=raw+'歩ほどで1日が終わることもある'
            c=a+b+f+'歩ほどで一日が終わることもある'
            other=format(n*v*10+(n+1)*v,',')+'歩ほどで1日が終わることもある'
            ok(clash(p,c,other)==(n,len(str(v))-1,'歩'),'joined number conflict')
            z=continuation(cue(p),c,other,.91)
            ok(z and caption(z[0],[]).startswith('[수치 확인 필요]\n'),'keep known words')
            ok(not re.search('[0-9]',caption(z[0],[])),'no guessed number')
            ok(not continuation(cue(p),c,other+'とは思わない',.96),'veto opposing ending')
            ok(not continuation(cue(p),c,other,.45),'uncertain timeline not used')
            ok(not continuation(cue(p),c,other.replace('歩','円'),.9),'different unit')
            ok(not clash(p,p,p) and not clash(other,other,other),'identical exact numbers')
    ok(not interval('2,300円ぐらいです',[]),'standard price')
    ok(not interval('二、五百円ぐらいです',[]),'nonsequential price')
    ok(not interval('一、二百円ぐらいではない',[]),'negative amount')
    k='二十万三百歩ぐらいで一日が終わることもある'
    s='二三百歩ぐらいで一日が終わることもある'
    w='2,300歩ぐらいで1日が終わることもある'
    ok(clash(k,s,w)==(2,2,'歩') and not clash(k,'二千三百歩',w),'ambiguous magnitude')
    x=continuation(cue(k),s,w,.9)
    q=Dialogue(None,[],False)
    ko=q.translate(Line(0,7,*x),0)
    ok(ko.startswith('[수치 확인 필요]\n') and '하루' in ko,'cue rendering')
    ok(captions.needs_review(ko),'numeric review point')
    jp=captions.render([[0,7000,x[0],ko]],'src',speech_ja=True).strip().splitlines()[-1]
    ok(captions.translate_cue(None,jp,0,7,0)==ko,'preserve uncertainty on reread')
    ok(captions.translate_cue(None,'【数値要確認】200300歩',0,7,0)=='[수치 확인 필요]','no numeric guess on re-open')
    f=Future()
    f.set_result({(2.,9.):(w,.97)})
    z=cue(k,why='수치 확인 필요')
    z.supplement=(None,'',0.,'')
    read,wait=follow(z,f,s)
    ok(read and read.reason=='일부 청취 불명' and read.text==x[0] and not wait,'late safe suffix')
    t='本当はうそなんですけど今度だけ特別に無料でも交換させていただきますって言ってくれたんだ'
    a='遅れてるから'+t.replace('うそ','無理')
    w=a.replace('でも交換','で保管')
    r='reported_claim'
    z=cue(t,-.19)
    ok(heard(r,z,a,w,.97,Reading(a,-.04),a)==('遅れてるから…'+t.split('なんですけど')[1],'일부 청취 불명'),'four agree on service')
    ok(not heard(r,z,a,w,.97,Reading(a,-.04),''),'insufficient service support')
    ok(not heard(r,z,a,w.replace('無料','有料'),.97,Reading(a,-.04),a),'price disagreement')
    ok(not heard(r,z,a,w.replace('保管','修理'),.97,Reading(a,-.04),a),'service disagreement')
    ok(not heard(r,z,a.replace('交換','保管'),w,.97,Reading(a,-.04),a),'divided service')


    from ja_recheck import streaming_finish
    from threading import Event,get_ident
    # A slow, unrelated last reader must not hold an earlier correction.
    showed=Event()
    one,two=Future(),Future()
    state=[]
    owner=get_ident()
    listener=SimpleNamespace(revisit=SimpleNamespace(held=[(SimpleNamespace(),one,'a',None),(SimpleNamespace(),two,'b',None)]))
    def shutdown():
        one.set_result('first')
        state.append(showed.wait(5.))
        two.set_result('second')
    def refresh():
        for item in listener.revisit.held[:]:
            if item[1].done():
                state.append((item[1].result(),get_ident()==owner))
                listener.revisit.held.remove(item)
                if item[1] is one:showed.set()
    listener.rec=SimpleNamespace(close=shutdown)
    listener.dialog=SimpleNamespace(extra=SimpleNamespace(close=lambda:state.append('closed')))
    streaming_finish(listener,refresh)
    ok(state==[('first',True),True,('second',True),'closed'],'early delivery before last reader')
    ok(not listener.revisit.held and one.done() and two.done(),'no leftover live cues')
    listener.close=lambda:state.append('quiet')
    streaming_finish(listener,refresh)
    ok(state[-1]=='quiet' and state.count('closed')==1,'no worker for no-op')

    from ja_fragments import quick_reply,terminal,lead_and_tail
    k='で家業を継ぐ人がいないと今後いろいろ困るからね'
    d='息子がいるから'+k[1:]
    s='うちには'+d
    ok(lead_and_tail(cue(k),s,d,.92,Reading(d,-.04))==('…'+d,'일부 청취 불명'),'attested full subject')
    ok(not lead_and_tail(cue(k),s.replace('息子','娘'),d,.92,Reading(d,-.04)),'subject mismatch')
    ok(not lead_and_tail(cue(k),s.replace('いない','いる'),d,.92,Reading(d,-.04)),'opposite polarity')
    ok(not lead_and_tail(cue(k),s,d,.92,Reading(d.replace('息子','娘'),-.04)),'no subject invention')
    ok(not lead_and_tail(cue(k),s,d,.56,Reading(d,-.04)),'low confidence source')
    k='兄弟も年を取っていくしでそこが実家なんだけど'
    s='昔のことだしそこが実家なんだけどあの'
    d='古い話でそこが実家なんだけど。'
    ok(terminal(cue(k),s,s,.85,Reading(d,-.04))==('…そこが実家なんだけど','일부 청취 불명'),'confirmed ending')
    ok(not terminal(cue(k),s,s.replace('実家','本家'),.85,Reading(d,-.04)),'term mismatch')
    ok(not terminal(cue(k),s+'まさか',s,.85,Reading(d,-.04)),'not actually terminal')
    ok(not terminal(cue(k+'？'),s,s,.85,Reading(d,-.04)),'terminal question')
    for t in ['そうだね','分かる','なるほど']:
        rep=cue(t,-.49);rep.end=rep.start+3.
        ok(quick_reply(rep,'まあ'+t+'あの',t+'その',.81)==('…'+t+'…','일부 청취 불명'),'response with gaps')
        ok(not quick_reply(rep,'まあ'+t+'あの',t+'？',.81),'response question')
        ok(not quick_reply(rep,'まあ'+t+'あの',t+'じゃない',.81),'negative disagreement')
        ok(not quick_reply(rep,'まあ'+t+'あの','いや'+t,.81),'response reversal')
    ok(context('…分かる…','',False,'','',[])=='알아.','no invented object')
    ok(not context('…分かる…','',False,'','',[('分かる','이해돼')]),'prefer user gloss')

    from ja_ready import checked,acquire,prepare
    from pathlib import Path
    import hashlib
    paths=Path(__file__).absolute()
    ok(checked(paths,paths.stat().st_size,hashlib.sha256(paths.read_bytes()).hexdigest()),'startup acceleration file verification')
    ok(not checked(paths,paths.stat().st_size,'bad'),'decline unmatched cache')
    ok(not checked(paths,0,'bad'),'decline wrong size')
    ok(not checked(Path('local.bin'),0,'bad'),'decline relative model path')
    ok(prepare(None,None,6100*1048576,True) is None,'no GPU and preload under pressure')
    ok(prepare(None,None,600*1048576,False) is None,'no CPU preload under pressure')
    for why in ['ready','failed','cancelled','unavailable']:
        task=Future()
        called=[]
        def build(x):
            called.append(x)
            return 'fallback'
        reader=SimpleNamespace(root='original',ctc_warm=task)
        if why=='ready':task.set_result('done')
        if why=='failed':task.set_exception(RuntimeError('load'))
        if why=='unavailable':task.set_result(None)
        if why=='cancelled':task.cancel()
        ok(acquire(reader,build)==('done' if why=='ready' else 'fallback'),'obtain CTC '+why)
        ok(reader.ctc_warm is None and called==([] if why=='ready' else ['original']),'release CTC reference '+why)

    from ja_fragments import dependent,outgoing
    from ja_links import phrase,clause
    z=cue('らしいんです')
    end='窓が割れているらしいんです'
    ts=Reading('する'+end,-.04)
    ok(dependent(z,'する'+end,end,.96,ts)==('…'+end,'일부 청취 불명'),'independently attested clipped front')
    for p in ('しない','しなかった','開けてはいけない','しません','僕の','教室','選んだ','2回目の','だめな','別の','あるはずの'):
        ok(not dependent(z,p+end,end,.96,ts),'no left-edge argument removal '+p)
    ok(not dependent(z,'する'+end,end.replace('窓','扉'),.96,ts),'object disagreement')
    ok(not dependent(z,'する'+end,end,.73,ts),'uncertain timed words')
    ok(not dependent(z,'する'+end+'?',end,.97,ts),'uncertain quotation')
    ok(not dependent(z,'する'+end,end,.93,Reading(end,-.18)),'weak confirmation')
    anchor='事情を聞いたら'
    part='写真を保存する'
    t=anchor+part
    ok(outgoing(anchor,t[:-2],t,t,.92,Reading(t,-.07))==part,'do not lose next modifier')
    ok(not outgoing(anchor,t[:-2],t+'な',t,.92,Reading(t,-.07)),'no dropped prohibition')
    ok(not outgoing(anchor,t[:-2],t,t.replace('保存','印刷'),.92,Reading(t,-.07)),'no action vote')
    ok(not outgoing(anchor,t[:-2],t,t,.71,Reading(t,-.07)),'low probability boundary')
    ok(phrase('資料を印刷する')=='자료를 인쇄하는','dependent verb')
    ok(phrase('温度を調節する')=='온도를 조절하는','dependent setting')
    ok(phrase('荷物を移動する')=='짐을 옮기는','object particle')
    ok(not phrase('写真を保存しない'),'negative modifier')
    ok(clause('窓が割れているみたいなんで',None,False)=='창문이 깨진 것 같아서…','conversational inflection')
    ok(clause('窓が割れていますみたいなんで',None,False)=='창문이 깨진 것 같아서…','original evidential')
    ok(clause('部品が外れていますと言われました',None,False)=='부품이 빠진 거라고 들었어요.','reported speech')
    ok(clause('部分が詰まってるらしいです',None,False)=='부분이 막힌 모양이에요.','preserve indirectness')
    ok(not clause('鍵が壊れていないらしいんです',None,False),'no polarity deletion')
    ok(not context('…部品が壊れてるらしいです','',False,'','',[('部品','부속품')]),'specific glossary is stronger')

    from ja_quotation import reported
    for a,words,tail in [
       ('お父さんは朝から早く起きろ起きろって言い続けて、だから','', ''),
       ('お母さんは毎日早く寝ろ寝ろって言ってた','엄마는 날마다 “빨리 자, 자”','하셨어.'),
       ('祖母がずっと亡くなるまでさ勉強しろ勉強しろって言い続けてたから','할머니가 돌아가실 때까지 계속 “공부해, 공부해”','하셨으니까…'),
       ('先生は無理するなって言ってるから','선생님은 “무리하지 마”','하시니까…'),
       ('部長は急げって言い続けているから','부장님은 계속 “서둘러”','하시니까…'),
       ('部長がもっと練習しろと言っていました','부장님이 “더 연습해”','하셨어요.'),
       ('祖母は朝から早く食べなさいって言い続けていた','할머니는 아침부터 계속 “빨리 먹어”','하셨어.'),
       ('父はずっと最後まで確認しろって言っていた','아버지는 마지막까지 계속 “확인해”','하셨어.'),
       ('先生も無理するなって言った','선생님도 “무리하지 마”','하셨어.'),
       ('お父さんは死ぬまでさ忘れるな忘れるなって言い続けてだから','아빠는 돌아가실 때까지 계속 “잊지 마, 잊지 마”','하셨어. 그래서…'),
       ('部長は何度も確認しろって言っていました','부장님은 몇 번이고 “확인해”','하셨어요.'),
       ('先生が毎日早く起きろって言い続けてる','선생님이 날마다 “빨리 일어나”','하셔.'),
       ('祖母は朝から早く食べなさいって言い続けていました','할머니는 아침부터 계속 “빨리 먹어”','하셨어요.'),
       ('先生は走るな走るなと言ってた','선생님은 “뛰지 마, 뛰지 마”','하셨어.')]:
        k=reported(a).replace('\n',' ')
        ok(k==(words+' '+tail).strip(),'quoted command '+a)
    for t in ['お母さんは死ぬまで寝ろって言い続けてる','係長は急げって言ってた','先生が行けって言ってないよ',
          '母はあの人に結婚しろって言った','母は二回休めって言った','お母さんが誰かに連絡しろって言いました',
          '母が結婚しろと命令した','先生が練習しろと言ったの？','先生が走れ走るなって言ってた',
          '先生は言うなと言ってきた','母が言うなとは言ってなかった','父が座ってよって言った','母は行けと言うだけだ']:
        ok(not reported(t),'retain other arguments '+t)
    ok(not context('お母さんが毎日早く寝ろって言ってた','',False,'','',[('お母さん','어머님')]),'speaker glossary overrides')

    from check_intent import run as check_intent
    check_intent(ok)

    from check_revisit import run as check_revisit
    check_revisit(ok)

    from check_requests import run as check_requests
    check_requests(ok)

    from check_speech_act import run as test_act
    test_act(ok)

    from check_focus import run as test_focus
    test_focus(ok)

    from check_direction import run as test_direction
    test_direction(ok)

    from check_quick import run as test_quick
    test_quick(ok)

    from check_parties import run as test_parties
    test_parties(ok)

    from check_islands import run as test_cuts
    test_cuts(ok)

    from check_sources import run as test_sources
    test_sources(ok)

    from check_register import run as test_register
    test_register(ok)

    from check_pragmatics import run as test_pragmatics
    test_pragmatics(ok)

    from check_tape import run as test_tape
    test_tape(ok)

    from check_stitch import run as test_stitch
    test_stitch(ok)

    from check_relay import run as test_relay
    test_relay(ok)

    from check_scan import run as test_scan
    test_scan(ok)

    from check_motion import run as test_motion
    test_motion(ok)

    from check_quoted_wish import run as test_scope
    test_scope(ok)

    from check_topic_travel import run as test_topic_travel
    test_topic_travel(ok)

    from check_passages import run as test_bands
    test_bands(ok)
    from check_topics import run as test_school
    test_school(ok)
    from check_revision import run as test_revision
    test_revision(ok)
    from check_short_clock import run as test_short_clock
    test_short_clock(ok)
    from check_glance import run as test_glance
    test_glance(ok)
    from check_limits import run as test_limits
    test_limits(ok)

    from check_spoken_terms import run as test_live_terms
    test_live_terms(ok)

    from check_window import run as test_window
    test_window(ok)

    from check_shared_span import run as test_shared
    test_shared(ok)
    from check_register_flow import run as check_flow
    check_flow(ok)
    from check_closed_response import run as test_closed
    test_closed(ok)
    from check_matched_clause import run as test_pulse
    test_pulse(ok)
