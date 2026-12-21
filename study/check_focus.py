"""Tests for acoustic boundaries, contested sources, late updates and ranges."""
def run(ok):
    from ja_surround import trace,logical,pair
    from ja_voice import Line
    from ja_homophones import proposal,vote,concern
    from ja_recheck import Revisit
    from ja_ranges import continuation,caption
    from types import SimpleNamespace as NS
    from unittest.mock import patch
    def spans(s,skew=0.,before='',after='',p=-.05,ctc=False,overrides=None):
        word=before+s+after
        stamps=[.15]*len(before)+[.9+skew+1.58*j/(len(s)-1) for j in range(len(s))]+[3.1]*len(after)
        data=dict(text=word,tokens=list(word),timestamps=stamps,ys_log_probs=[] if ctc else [p]*len(word))
        data.update(overrides or {})
        return trace(NS(**data),-.86,3.5,not ctc)
    for src in ('記憶がない','予定はなかった','連絡がありました','意識があった','お金がありません','勇気はないよ','反応がなかった'):
        k=spans(src,before='それで')
        s=spans(src,.09,after='そうだね',ctc=True)
        ok(logical(src,src,'',0.,k,s,2.)==(src,''),'two readers '+src)
        for bad in [spans(src,-.46),spans(src,.49),spans(src,p=-1.),spans(src+'一人'),
                    spans(src,overrides={'tokens':[]}),spans(src,overrides={'text':'違う'}),
                    spans(src,overrides={'timestamps':[.9,1.2,1.41,.4]+[2.]*(len(src)-4)}),
                    spans(src,overrides={'timestamps':[float('nan')]*len(src)})]:
            ok(not pair(bad,s,src,2.),'missing or displaced '+src)
        for bad in [src+'んじゃない',src+'かもしれない',src+'わけではない',src+'とは言わない',src+'と思うけどそれはない',src+'のに返事がない',src+'先生',src+'五',
                  '時間があった' if src!='時間があった' else '話がない']:
            ok(not logical(src,src,bad,.92,k,s,2.),'speaker or modality '+src)
        ok(not logical(src,src,'',0.,k,s,4.2),'wrong end '+src)
    t='思うとね待って'
    ok(logical('思うと待って','思うと','って思うとね、',.76,spans(t),spans(t,.09,ctc=True),2.)==('思うとね、待って',''),'brief response inside a turn')
    t='考えるとね待って'
    ok(logical(t,'考えると','',0.,spans(t),spans(t,.1,ctc=True),2.)==('考えるとね、待って',''),'reply aligned')
    ok(not logical(t,'考えると','',0.,spans(t),spans(t,.1,ctc=True),.71),'reply outside')
    for noun,bad,right in [('彼女と','やくぞく','約束'),('家族に','れんだく','連絡'),('会議の','じゅんぴ','準備'),
                ('名前を','かくみん','確認'),('ホテルを','よやっく','予約'),('母を','しんたい','心配')]:
        k=noun+bad+'してくれた'
        s=noun+right+'してくれた'
        line=Line(1.3,3.71,k,'청취 불명','',-.15)
        ok(proposal(k,s)==s and vote(line,s,'',0.,s)==(s,''),'corroborated '+right)
        for other,p,d in [('',0.,''),(s,.72,''),(s,.84,s+'らしい'),(s+'の',.95,s),(s+'から',.98,''),('',0.,s+'？って言った')]:
            ok(not vote(line,s,other,p,d),'disputed '+right)
        for u in ['僕は'+s,s+'けど',s+'って言って',s+'からって',s+'と言わないで','まだ'+s,s+'かもしれない']:
            ok(not proposal(k,u),'role changed '+right)
    ok(not proposal('友達をしんたいしてくれた','友達を信頼してくれた'),'other word')
    ok(concern('それって私のことを心配してくれてるってこと',False)=='그럼 내 걱정해 주는 거야?','voice role')
    ok(concern('母のことを心配してくれたのか',True)=='엄마 걱정해 준 거야?','past for subject')
    ok(not concern('母のことを心配してくれなかった',False),'negative')
    for end,jp,ko,want in [(2410,'連絡して','[청취 불명]',1),(2450,'連絡して','[청취 불명]',0),
                           (2410,'連絡した','[청취 불명]',0),(2410,'連絡して','확인했어.',0),
                           (2410,'連絡して','[청취 불명]',0)]:
        line=Line(1.021,2.41,'連絡して','청취 불명','',-.16)
        new=Line(1.021,2.41,'連絡して','','',-.16)
        rows=[[1021,end,jp,ko]]
        rev=Revisit()
        ret=('[청취 불명]' if not want and end==2410 and jp==line.text and ko=='[청취 불명]' else '연락해 줘.')
        rev.held=[(line,None,'連絡して',NS(translate=lambda r,u:ret,terms=[]))]
        with patch('ja_recheck.follow',return_value=(new,False)):
            ok(rev.update(rows)==want and rows[0][3]==('연락해 줘.' if want else ko),'late timestamp')
        ok(not rev.update(rows) and rev.recovered==want,'one update only')
    places='僕の部屋と台所と玄関'
    tail='歩ぐらいで一日終わっちゃうことがあって'
    k=places+'と往復したら二十万三百'+tail
    w=places+'を往復したら2,300'+tail
    s=places+'を往復したら二三百'+tail
    line=Line(0.,7.,k,'수치 확인 필요','',-.16)
    z=continuation(line,s,w,.91)
    ok(z and caption(z[0],[]).startswith('[수치 확인 필요]\n내 방, 부엌, 현관…'),'no count guess')
    if z:
        ok(not caption(z[0],[('台所','주방')]),'respect user names')
    for v in [w.replace('玄関','台所'),w.replace('台所','学校'),w.replace('往復','出かけ'),w.replace('僕の','君の')]:
        z=continuation(line,s,v,.91)
        ok(not z or '부엌' not in caption(z[0],[]),'no unsupported location')
    ok(not continuation(line,s,w+'じゃない',.91),'negative extension')
