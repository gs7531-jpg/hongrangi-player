"""Cross-boundary resets, prices, short discourse and timing."""
def run(ok):
    from ja_local_terms import note,resolve,acoustic,split_reply
    from ja_clause_breaks import plausible
    from ja_participle import restore
    from ja_voice import Line
    from ja_pipeline import Dialogue
    from ja_dialog import audit
    from ja_conversation import Reading
    from types import SimpleNamespace as NS
    from pathlib import Path
    def scenario(s,word,domain='',excluded=''):
        got=resolve(s,domain,domain,()) or ''
        ok(word in got and not (excluded and excluded in got),'sense '+s+' '+str(got))
        ok(got and not audit(s,got,()),'audit '+s)
        ok(not resolve(s,domain,domain,((s,'표기'),)),'terms '+s)
    for s,n,avoid in [
        ('室内の有線で二台','두 대',''),
        ('屋内の有線で一個','한 대','유젠'),
        ('無線LANなら繋がるんだけど','무선 랜으로는',''),
        ('有線だといけるんだけど','유선으로는 되는데',''),
        ('繋がんないかもとか思って','안 될까',''),
        ('奥の部屋まで飛ばなくてさ','신호가 안 닿','날'),
        ('子機を置いて','보조 기기를 놓고','세요'),
        ('その親機を設置して','주 기기를 설치','하세요'),
        ('中継機を増やして','중계기','세요'),
        ('子機を置いて、WiFiとWiFiの間で','와이파이 기기끼리','사이'),
        ('通信してエリアをね','범위를…','정합'),
        ('Wi-FiとWi-Fiの間で','와이파이 기기끼리','사이'),
        ('そっからWi-Fiを飛ばして','신호를','날'),
        ('屋内で有線で一台つなぐじゃん','연결하잖아','하세요'),
        ('隣の事務所まで自宅のWi-Fiが使えますみたいな','옆 사무실에서도','가능한가'),
        ('スカスカな家だったからよかったけど今新しい家は頑丈に建っているから','허술해서','스커트'),
        ('心配だったから小さい部屋なのに中継器を設置した','작은 방인데도',''),
        ('Wi−Fiのルーターを','와이파이 공유기','')]:
        scenario(s,n,'wifi',avoid)
    for w in ('Wi-Fi','wi‑fi','WI‐FI','Wi−Fi','Wi-Fi','ＷｉＦｉ','ワイファイ','わいふぁい','Wi Fi'):
        state=NS()
        left,right=note(state,Line(3,5,w+'を設置した'))
        ok((left,right)==('','wifi'),'network '+w)
        ln=Line(6,9,'屋内の有泉で一個','','屋内の有線で1個',-.23)
        state.terms=()
        acoustic(state,ln)
        ok(ln.text=='屋内の有線で一個','orthographic repair '+w)
        for other,s,at,terms in [
            ('','屋内の有泉で一個',6,()),('屋内の優先で一個','屋内の有泉で一個',6,()),
            ('屋内の有線で一個','屋内の有泉で一個',39,()),
            ('屋内の有線で一個','屋内の有泉で一個',2,()),
            ('屋内の有線で一個','屋内の有泉で一個',6,(('有泉','아리이즈미'),)),
            ('屋内の有線で一個','屋内の有泉で二個',6,()),
            ('有線さんに聞いた','有泉さんに聞いた',6,()),
            ('優先で繋いで','優先で繋いで',6,()),
            ('屋内の有線で一個','屋内の有泉で一台',6,())]:
            r=Line(at,at+2,s,'',other,-.23)
            state.terms=terms
            acoustic(state,r)
            ok(s==r.text,'veto '+w+' '+s+' '+other)
    for s,k in [('固定電話','phone'),('結婚式','event'),('パソコンの料金','price'),('留学','')]:
        state=NS(domain=('wifi',1,1))
        _,now=note(state,Line(2,4,s))
        ok(now==k,'reset '+s)
    for times in ((11,12),(.5,1)):
        ok(note(NS(domain=('phone',2,2)),Line(*times,'子機を置いて'))==('',''),'seek '+str(times))
    for i in range(1,6):
        for unit in ('人','台','個'):
            s='毎月一'+unit+str(i*100)+'円ずつかかります'
            scenario(s,'매달 '+str(i*100)+'엔씩','price')
    scenario('月々一台三千円ほどかかっている','매달 3,000엔 정도','price')
    scenario('これが何か月一個五百円ずつぐらいかかってるからさ','매달 500엔 정도','wifi','몇 달')
    scenario('子機を買い足したの','무선 수화기','phone')
    for t in ['何ヶ月一人三百円','何か月一台三百円','何か月間一個五百円','何か月か月一台三百円','月一台五百円じゃない','毎月一人三百円？','二人で月に一万円','これが何ヶ月かかりますか','月一台三百円じゃなくて二百円','料金は毎月一人何円','来月一台九百円','月に一台三千円足りない']:
        ok(not resolve(t,'','',()),'no monthly inference '+t)
    for s,n,avoid in [
        ('疲れた普通に','피곤했어','평범'),
        ('普通に嬉しかった','기뻤어','평범'),
        ('余興が長かった','축하 공연','흥이'),
        ('披露宴の余興を頼まれちゃって','공연을 해 달라는','부탁해서'),
        ('披露宴の時間がかなり伸びて','꽤 길어져서',''),
        ('数年たったあとから','몇 년이 지나고','지났다.'),
        ('最初の頃は三時間目安だったはずなんだけど','3시간 정도로 잡았던',''),
        ('後半二時間目安とか長いと三時間くらい研修やってた時とかあって','3시간 가까이','후반'),
        ('授業の時間が伸びちゃって','수업 시간이',''),
        ('私が友人の結婚式に出席し始めた時よりも','내가 친구 결혼식에',''),
        ('研修がすごく長かった','연수가 정말 길었어','')]:
        scenario(s,n,'event',avoid)
    for s in ('普通に来た','普通に歩けない','普通に話して','普通に戻った','余興が長くなかった','高かった普通に','誰が余興を頼まれた？','余興が長かったって言ってない','披露宴の時間が延びない','数年経ったあとからじゃない'):
        ok(not resolve(s,'event','event',()),'limit '+s)
    small=[('あのちょっと',-.37),('数年たっ',-.16),('はい',-.91),('ら',-.63)]
    k='ちょっと数年たったあとから';s='あの、ちょっと数年経った後から。'
    ok(plausible(k,s,small,-.18,4.3)==k,'geminate')
    for peer in ['数年経っていない','三年経った後から','数年経ったら','数年立った後から','数年経った後からかな','']:
        ok(not plausible(k,peer,small,-.18,4.3),'different '+peer)
    for z in [('はい',-.09),('いいえ',-.48),('二時間',-.53),('いけない',-.21),('行った',-.2)]:
        ok(not plausible(k,s,small[:2]+[z]+small[3:],-.18,4.3),'short '+z[0])
    line=Line(0.,2.,'そしたら','청취 불명','',-.37)
    d=Reading('そしたら、何それ?',-.03,0.,0.,1)
    a=restore(line,'そしたら何それ？','そしたら結局何それ?',.68,d)
    ok(a and split_reply(a[0],())=='– 그랬더니…\n– 그게 뭐야?','short question')
    ok(not restore(line,'そしたら何それ？','そしたら別にそれ',.89,d),'dissent')
    ok(not restore(line,'そしたら何それ？','そしたら結局何それ?',.68,Reading('そしたら、何それ?',-.21)),'score')
    line=Line(0,3.,'そのいっとき何か研修','청취 불명','',-.21)
    ok(not restore(line,'その一時何か研修','一時から研修',.97,Reading('そのいっときなんか研修',-.04,0.,2.,1)),'clock')
    obj=Dialogue(Path('.'),())
    obj.domain=('wifi',2.,2.)
    ln=Line(2.5,4.1,'屋内の有泉で一個','','屋内の有線で1個',-.22)
    ok(obj.translate(ln,0)=='실내에서 유선으로 한 대를…' and ln.text=='屋内の有線で一個','same cue')
    ln=Line(4.5,7.7,'披露宴の時間がめちゃくちゃ延びて…','일부 청취 불명')
    ans=obj.translate(ln,0)
    ok('피로연' in ans and '길어져서' in ans and '일부 청취 불명' in ans,'partial '+ans)

    ln=Line(0,2.4,'それで','청취 불명','',-.31)
    tr=NS(flat='それで何それ',model='d',pts=(.17,.36,.42,1.36,1.58,1.62),score=(-.013,)*6,seconds=2.41)
    d=Reading('それで、何それ?',-.17,.17,1.62,(tr,))
    def call(short,wh='それで結局何それ？'):
        return restore(ln,short,wh,.66,d)
    ok(call('それで何それ？')==('それで ／ 何それ？',''),'word confidence despite punctuation')
    ok(not call('それで何それ？','それで何それ'),'no question')
    ok(not call('それで何それ？','それで何その話？'),'different question')
    tr.score=(-.03,-.004,-.011,-.334,-.006,-.001)
    ok(not call('それで何それ？'),'weak word')
    tr.score=(-.01,)*6
    tr.pts=(.17,.36,.42,.42,.58,.72)
    ok(not call('それで何それ？'),'no pause')

    from ja_clock_ending import plan,preceding,school,scoped
    from ja_tape import Tape
    from ja_passages import norm
    from dataclasses import replace
    body='僕なんか四つくらい受けていいよって言ってたはずなんだけど'
    speech=body+'学校はね'
    stem=body[:-3]+'ですけど'
    ok(school(body,speech,speech,.93),'strong class context')
    ok(not school(body,speech,speech,.56),'no weak reading')
    ok(not school(body,speech,body+'仕事はね',.97),'different subjects')
    ok(not school(body,speech,speech,.97,'今年は面接'), 'late contradiction')
    ok(not school(body,speech,speech,.97,'五つくらい受けて'),'late amount')
    ok(not school(body,speech,speech.replace('四つ','五つ'),.92),'mismatch')
    ok(not school(body,speech,body+'学校ではない',.89),'school negated')
    ok('지원해도 된다고' in scoped(body,'난 네 개 정도는 괜찮다고 했던 것 같은데…',speech,speech,.94),'school')
    a=5.
    times=[round(a+.1+.131*i,3) for i in range(len(body))]
    def sample(model,x,pts,base=4.8):
        assert len(pts)==len(x)
        return Tape(model,base,10.,x,x,tuple(range(len(x))),tuple(pts),(-.021,)*len(x))
    old=sample('k',stem,times[:-3]+[8.63,9.,12.36,12.9])
    peer=sample('s',speech,times+[9.,9.15,9.42,9.56])
    early=sample('d',body,times)
    crop=sample('k',body,[3.06]+times[1:],3.06)
    clip=NS(start=5.,stop=9.1,mask_left=False,mask_right=True)
    hint=NS(a=5.,b=14.,raw=stem)
    ok(plan(hint,old,peer,0,16*16000)==(48960,153600),'trailing gap reread')
    ok(not plan(hint,early,peer,0,16*16000),'complete ending')
    def check(c=crop,h=peer,p=.92,w=speech,q='',k=old):
        return preceding(norm(body),clip,c,[k,h,early,c],w,p,q)
    ok(check(),'reliable first token')
    ok(not check(w=speech.replace('四つ','三つ')) and not check(p=.75),'other count')
    ok(not check(q='今はそれが五つだけ') and not check(q='四つじゃない'),'veto late')
    ok(not check(c=replace(crop,pts=(3.06,4.1)+crop.pts[2:])),'early next token')
    ok(not check(c=replace(crop,pts=(3.06,5.27,6.68)+crop.pts[3:])),'time disagreement')
    ok(not check(k=replace(old,pts=tuple(times)+(.1,))),'no old gap')
    ok(not check(h=replace(peer,model='k')),'independent')
    ok(not check(h=replace(peer,flat=peer.flat.replace('いい','だめ'))),'opposite')
