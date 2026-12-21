"""Control for device context, change of actor, cache fallback."""
def run(ok):
    from ja_topic_speech import resolve as topic
    from ja_journeys import resolve as travel
    from ja_scenes import context
    from ja_quoted_wish import protect
    from ja_dialog import audit,number_ok,wrap
    from ja_voice import Line
    from ja_pipeline import Dialogue
    from pathlib import Path
    device='うちさテレビもさ一番潰れてほしいのがテレビなんやけど'
    dialect='そんなんに限って潰れへんやん'
    device_ko='우리 집도 제일 먼저 고장 났으면 하는 게 TV인데…'
    dialect_ko='꼭 그런 것만 고장이 안 나잖아.'
    for ja,ko,prior in [
          (device,device_ko,''),
          (dialect,dialect_ko,device),
          ('実家では真っ先に壊れてほしいのは洗濯機なんですけど。','본가에선 제일 먼저 고장 났으면 하는 게 세탁기인데요…',''),
          ('そういうのに限ってなかなか壊れないじゃん。','꼭 그런 것만 좀처럼 고장이 안 나잖아.','洗濯機が古い。'),
          ('扇風機に限って潰れへんやん。','꼭 선풍기만 고장이 안 나잖아.',''),
          ('でほら店員さんとかも徐々にいなくなってって','그리고 매장 직원들도 점점 사라지고…',''),
          ('対人みたいなのは結構高コストなサービスになる','사람이 직접 응대하는 서비스 같은 건 비용이 꽤 많이 들 거야.',''),
          ('対面サービスはもっと高額なサービスになると思う。','대면 서비스는 요금이 더 비싸질 것 같아.',''),
          ('レジの人は少しずつ減ってきたよね。','계산원들은 조금씩 줄어들었잖아.','')]:
        found=topic(ja,prior)
        ok(found==ko and not protect(ja,found),'service turn '+ja+' '+found)
        ok(context(ja,ja,'','',prior,())==ko and number_ok(ja,ko),'service route '+ja)
        ok(not topic(ja,prior,[(ja[:3],'avoid')]),'service term override')
        ok(not topic('「'+ja+'」',prior),'outer quote')
    d=Dialogue(Path('.'),(),False)
    try:
        for i,src in enumerate((device,dialect)):
            out=d.translate(Line(i*4.,i*4.+3.95,src),0)
            ok(out==wrap((device_ko,dialect_ko)[i]),'service adjacency '+out)
    finally:d.extra.close()
    for other in ('','コンビニが潰れた。','テレビ局が潰れた。','パソコンの店の話。','エアコンメーカーが倒産した。','液晶が割れた。','テレビを落とした。','「テレビの話」','テレビが…'):
        ok(not topic(dialect,other),'no unsupported subject '+other)
    ok(not topic(dialect,device,[('テレビ','custom')]),'terms affect previous context')
    ok(bool(protect(dialect,'그런 거에 한해서 망하는 법이야.')),'negation in dialect')
    ok(not protect('そんなんに限って潰れるやん。','꼭 그런 게 고장 나더라.'),'positive control')
    for raw,expected in [
        ('僕、車出すからさ、帰りだけ運転代わってくれないかな。','내가 차를 가져갈 테니까 돌아올 때만 운전 좀 해 줄래?'),
        ('車出すから行きだけ運転代わってもらえますか？','차를 가져갈 테니까 갈 때만 운전 좀 해 주시겠어요?'),
        ('旦那さんが行きも帰りも運転してくれててだからビール工場とか行っても私試飲しまくるみたいな',
          '남편이 갈 때도 올 때도 운전해 주니까 맥주 공장 같은 데 가도 난 실컷 시음하는 거지.'),
        ('家族が行きも帰りも運転してくれるから私は寝まくるみたいな。','가족이 갈 때도 올 때도 운전해 주니까 난 실컷 자는 거지.'),
        ('友達が帰りも運転をしてくれたから私も食べまくった。','친구가 돌아갈 때도 운전해 줘서 나도 실컷 먹었어.'),
        ('公園とか行っても私は写真撮りまくってる。','공원 같은 데 가도 난 실컷 사진을 찍고 있어.'),
        ('海に行くと、泳ぎまくる。','바다에 가면 실컷 수영해.'),
        ('遊びまくった。','실컷 놀았어.'),
        ('私が踊りまくった。','내가 실컷 춤췄어.')]:
        out=travel(raw)
        ok(out==expected,'travel '+raw+' '+out)
        ok(context(raw,raw,'','','',())==expected and number_ok(raw,out),'travel routing '+raw)
        ok(not context(raw,raw,'','','',[(raw[:2],'manual')]),'explicit term '+raw)
        ok(not travel('「'+raw+'」'),'reported travel')
    for other in ('私が運転してくれるから私は飲みまくる。','彼が運転してくれるから彼も飲みまくる。','飲みまくるみたいな。',
        '行きも帰りも運転してくれててでも写真を撮りまくった。','送ってもらえないかな。','歩きまくったって言われた。',
        '僕が車を出すから帰りだけ運転代わってくれない。','車を出さないから行きだけ運転交代して。','運転してない。'):
        ok(not travel(other),'travel hold '+other)
    import ja_mt_cache as cache
    from unittest.mock import patch
    import os
    root=Path('.').resolve()
    with patch.dict(os.environ,{'TEUREUM_MT_CACHE':'0'}):
        ok(cache.files(root) is None,'cache opt out')
    with patch.object(cache,'Original',return_value='orig') as fallback:
        for setting in (None,root):
            with patch.object(cache,'files',return_value=setting),patch.object(cache,'Compiled',side_effect=RuntimeError('offline test')) as fast:
                ok(cache.load(root)=='orig','both original sessions restored')
                ok(fast.call_count==int(setting is not None),'probe only if verified')
        ok(fallback.call_count==2,'two fallbacks')
    with patch.object(cache,'files',return_value=root),patch.object(cache,'Compiled',return_value='test') as f:
        for amount in [4000,6000]:
            with patch('ja_pipeline.available',return_value=amount*1048576):
                ok(cache.load(root)=='test' and f.call_args[0][2]==(amount>5160),'cache pack control')

    from ja_layout import balanced
    for raw,stay in [
        ('우리 집도 제일 먼저 고장 났으면 하는 게 TV인데…','고장 났으면'),
        ('남편이 갈 때도 올 때도 운전해 주니까 맥주 공장 같은 데 가도 난 실컷 시음하는 거지.','맥주 공장'),
        ('신경 쓰지 말라고 해도 신경 쓰이는 건 신경 쓰이는 거지.','신경 쓰이는'),
        ('사람이 직접 응대하는 서비스 같은 건 비용이 꽤 많이 들 거야.','서비스 같은')]:
        result=balanced(raw)
        ok(result.replace('\n',' ')==raw and result.count(stay)==raw.count(stay),'line break '+result)