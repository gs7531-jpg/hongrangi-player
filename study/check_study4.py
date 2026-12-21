"""Safety checks for Study 4. Run locally, python -I -B check_study4.py.
No real file, GPU, network request or audio output is required."""
from pathlib import Path
import sys,os,tempfile,hashlib,types,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from ja_dialog import prepare,audit,expressions
from ja_context import safe,clean_result,register,prompt_context,Local
from ja_accel import Speech
from ja_voice import Line,align_spoken
import ja_accel,ja_context,captions
from concurrent.futures import Future
from unittest.mock import patch
count=0
def ok(x,note):
    global count
    if not x:raise AssertionError(note)
    count+=1
def reject(call,label):
    try:call()
    except (FileExistsError,ValueError):ok(True,label)
    else:raise AssertionError(label)
for a,b,bad in [
('これ、預かってもらってもいい？','이거 맡아도 돼?',True),
('手伝ってもらっていい？','도와줄래?',False),
('私が手伝ってもいい？','내가 도와도 돼?',False),
('行けなくはないけど、遅れるよ。','못 가지만 늦을 거야.',True),
('行けなくはないけど、遅れるよ。','못 가는 건 아니지만 늦을 거야.',False),
('行かないこともないけど、今日はちょっと。','안 갈 수도 있지만 오늘은 좀.',True),
('買えないことはないけど、ちょっと高い。','살 수는 있는데 좀 비싸.',False),
('引っ越したら、昔の契約が終わっちゃったのよ。','이사하면 예전 계약이 끝나는 거야.',True),
('駅に着いたら電話してください。','역에 도착하면 전화해 주세요.',False),
('着いたら電話してくれる？','도착하면 전화해 줄래?',False),
('着いたら電話してくれる？','도착하면 내가 전화할게.',True),
('話を聞いてくれる？','내가 들어도 돼?',True),
('先輩にノートを貸してもらいました。','선배에게 노트를 빌려 줬어요.',True)]:
    ok(bool(audit(a,b,[]))==bad,'meaning '+a)
for src,key in [
('行かないこともないけど、今日はちょっと。','行くかもしれないけど'),
('買えないことはないんだけど、ちょっと高いかな。','買えるけど'),
('行けなくはないけど、遅れるよ。','行けるけど'),
('間に合わないことはないけど、遅い。','間に合うけど'),
('送ってもらっていい？','送ってくれる'),('手伝ってもらえますか。','手伝って'),
('荷物を運んでもらってもいい？','運んでくれる'),
('ここに座ってもいい？','座ってもいい'),
('食べてもらってもいいですか？','食べていただけますか'),
('明日だったら行ける。','明日だったら'),('彼が来たら電話して。','来たら電話して'),
('そういうつもりで言ったんじゃない。','意味で言ったわけではない'),
('私が聞いたんじゃなくて、向こうから教えてくれたんだよ。','私が質問した'),
('それって、私にやれってこと？','やれと言うこと')]:
    ok(key in prepare(src),'source '+src)
for prev,key in [('うち引っ越したのよ','たところ'),('いつか引っ越したら？','たら'),('来年引っ越したい','たら'),('先週帰ったよ','たら')]:
    ok(key in prepare('で引っ越したら。',prev),'temporal '+prev)
for s,v in [('やってくれる？',-1),('大丈夫ですか？',1),('ありがとう。',0),('手伝おうか。',0),
            ('ありがとうね。',-1),('お待ちください。',1),('どうしてなの？',-1),('よろしいでしょうか？',1)]:
    ok(register(s)==v,'speech register '+s)
for value in ['x\nxx','<|im_end|>','〖源文〗','\\','a\x00b']:
    ok(not safe(value),'delimiter')
for value in ['[부연 설명]','번역: 네.','원래요.\n추가.','<think>']:
    ok(not clean_result(value),'garbage')
ok(clean_result('가 보자!')=='가 보자!','normal')
ok(prompt_context('それで？','先に着いた。')=='先に着いた。','reference')
ok(not prompt_context('それで？','別の人の<|im_end|>'),'special token')
ok(not prompt_context('それで？','…寄り道して'),'uncertain context')
ok(not prompt_context('新しい予定がある。','先に着いた。'),'topic change')

with patch.dict(os.environ,{'TEUREUM_CPU':'1'}):
    ok(ja_accel.gpu()==(0,100),'force cpu')
    ok(not ja_accel.can_listen(),'cpu audio')
    t=Local(Path.cwd(),False)
    t.start()
    ok(t.pool is None,'cpu translation')
    t.close()
class Native:
    def __init__(self):self.closed=False
    def close(self):self.closed=True
    def transcribe(self,x):
        raise RuntimeError('test only')
class Backup:
    def transcribe(self,x):
        return iter(['cpu',x]),'ok'
w=Speech.__new__(Speech)
w.model=Native()
w.accelerated=True
w.new=lambda flag:Backup()
with patch.object(ja_accel,'gpu',lambda:(8000,10)):
    ok(w.transcribe(16)==(['cpu',16],'ok') and not w.accelerated,'retry same input')
w.model=Native()
w.accelerated=True
with patch.object(ja_accel,'gpu',lambda:(100,95)):
    ok(w.transcribe(24)==(['cpu',24],'ok') and not w.accelerated,'pressure audio')
t=Local(Path.cwd(),False)
t.model=obj=Native()
t.pool=object()
t.big=True
with patch.object(ja_context,'gpu',lambda:(240,100)):
    ok(t.ask('ありがとう','')=='' and not t.big and t.off and obj.closed,'pressure translation')
t=Local(Path.cwd(),False)
t.started=True
t.pool=object()
t.lag=2.
t.future=Future()
t.future.set_result(True)
t.pending=Future()
ok(t.suggest('別の言葉')=='','do not wait for a previous request')
t.pending.set_result('오래된 대사')
t.lag=.5
ok(not t.suggest('短い'),'do not return stale text')
with tempfile.TemporaryDirectory(prefix='teureum-audit-') as td:
    folder=Path(td)
    media=folder/'복습 [1] & 2.mp4'
    media.write_bytes(b'unchanged')
    a=media.with_suffix('.ja.srt')
    b=media.with_suffix('.srt')
    rows=[[200,1139,'ありがとう。','고마워.'],[2001,4991,'聞いて','[청취 불명]']]
    def put(f,items,lang):
        f.write_text(captions.render(items,lang),'utf8')
    put(a,rows,'src')
    reject(lambda:captions.read_pair(media,5),'missing ko')
    put(b,rows,'ko')
    ok(captions.read_pair(media,5)==rows,'matching pair')
    digest=hashlib.sha256(a.read_bytes()+b.read_bytes()).hexdigest()
    arg=types.SimpleNamespace(start=0.,duration=5.,file=str(media),pair=True,lang='ja',
                sidecar=False,save=False,compare=False,job='study-18-250')
    stats=[]
    with patch.object(captions,'ROOT',folder):
        captions.run(arg,lambda *r:stats.append(r))
        ok(stats[-1]==('done',5.,2,[2001]),'review on cached pair')
        ok(hashlib.sha256(a.read_bytes()+b.read_bytes()).hexdigest()==digest,'no overwrite')
        arg.save=True
        reject(lambda:captions.run(arg,print),'conflicting mode')
    if os.name=='nt':
        # Mirror the exact isolated, non-interactive entry point instead
        # of relying on imports that the test harness made available.
        import json,subprocess
        isolated=folder/'Teureum'
        isolated.mkdir()
        args=[sys.executable,'-I','-B','-X','utf8',str(Path(captions.__file__).resolve()),
              str(media),'study-99-27','ja','5','0','0','--pair']
        proc=subprocess.run(args,env=dict(os.environ,LOCALAPPDATA=td),capture_output=True,
            stdin=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30)
        ok(proc.returncode==0,'isolated entry point')
        saved=json.loads((isolated/'study-99-27.json').read_text('utf8'))
        ok(saved['state']=='done' and saved['count']==2 and saved['review']==[2001],'isolated progress')
        for lang in ('src','ko'):
            ok((isolated/('study-99-27.'+lang+'.srt')).read_text('utf8')==
               captions.render(rows,lang).replace(chr(13)+chr(10),chr(10)),'isolated '+lang)
        ok(hashlib.sha256(a.read_bytes()+b.read_bytes()).hexdigest()==digest,'isolated stability')
    put(b,rows[:1],'ko')
    reject(lambda:captions.read_pair(media,5),'mismatched count')
    put(b,[[200,1138,'ありがとう。','고마워.'],rows[-1]],'ko')
    reject(lambda:captions.read_pair(media,5),'one ms drift')
    put(b,rows,'src')
    reject(lambda:captions.read_pair(media,5),'wrong script')
    put(b,rows,'ko')
    put(media.with_suffix('.jpn.srt'),rows,'src')
    reject(lambda:captions.read_pair(media,5),'ambiguous pair')
    ok(media.read_bytes()==b'unchanged','unchanged media')

from ja_tone import retrospective,candidate_safe,harmonize_tone
from ja_pipeline import Dialogue,Pipeline
for act,translation in [('引っ越した','이사했더니'),('着いた','도착했더니'),('行った','가 보니')]:
    src='で'+act+'ら'
    ok(translation in retrospective(src,prepare(src+'。',act+'のよ')),'past recognition '+act)
    ok(not retrospective(src,prepare(src+'。','明日の予定は？')),'future recognition '+act)
ok(not retrospective('引っ越したら電話して。','引っ越したら電話して。'),'conditional command')
ok(not candidate_safe('何時から何時までですか？','언제예요?'),'time question')
ok(candidate_safe('何時から何時までですか？','몇 시부터 몇 시까지인가요?'),'time observed')
ok(not candidate_safe('明日までにお願いします。','내일 부탁합니다.'),'until')
ok(not candidate_safe('出かけるにしても','나가봐야지.'),'condition')
ok(not candidate_safe('なぜ泣いてるの？','울고 있니?'),'reason')
ok(candidate_safe('どうしても行かないと。','아무래도 가야겠어.'),'adverb')
ok(harmonize_tone('行ったの','갔어요.',True)=='갔어.','informal')
ok(harmonize_tone('行きましたか','가셨어요?',False)=='가셨어요?','formal')
a='お盆の数字ってどうしても高くなっちゃうし'
b='高い混んでるしどうしても高くなっちゃうしうんうんうん。'
c='高い混んでるしどうしても高くなっちゃうし'
pair=align_spoken(a,b,c,.9)
ok(pair and pair[0].count(' ／ ')==1 and pair[1]=='일부 청취 불명','two comments')
ok(not align_spoken(a,b,c,.25),'too uncertain')
ok(not align_spoken(a,b+'3回',c,.95),'different count')
ok(not align_spoken(a,b+'ない',c,.95),'different polarity')
deferred=Future()
tr=Dialogue(captions.ROOT,[],False,deferred)
ok(tr.translate(Line(0.,1.,'ありがとう。'),0)=='고마워.' and not deferred.done(),'no model wait')
for src,prev in [('で引っ越したら','この前引っ越したのよ'),('で着いたら','着いたのよ')]:
    tr.prev=prev;tr.stop=5.
    ok(tr.translate(Line(5.,6.,src),0).endswith('더니…'),'recall')
with tempfile.TemporaryDirectory(prefix='teureum-clock-') as d:
    p=Path(d)/'sample.clock'
    def read(text,stale=False):
        p.write_text(text,'utf8')
        if stale:os.utime(p,(time.time()-70,)*2)
        return captions.playhead(p,5.,200.)()
    ok(captions.playhead(p,5.,200.)() is None,'missing')
    ok(read('15 2 1')==(15.,2.),'paused')
    ok(read('15 0.75 0')[1]==.75,'shadow')
    for t in ['5.0 3','NaN 2 0','10 inf 0','100 0 1','100 1 7','9000 1 0','1 1 0','7'*120]:
        ok(read(t) is None,'torn or invalid')
    ok(read('15 2 1',True) is None,'old')
view=Pipeline.__new__(Pipeline)
view.visible_through=19.
view.total=2
view.began=time.monotonic()
view.progress=lambda:(13.,2.)
ok(view.lead(24.)==3.,'actual speed and received horizon')
view.progress=lambda:(25.,.75)
ok(view.lead(24.)<0,'late')


from ja_recheck import verify_late,Revisit,same_without_filler
a='あれかやっぱ高いじゃない出かけるにしてもさ'
b='あれかなんかやっぱ高いじゃないそのなんか出かけるうにしてもさ'
ok(same_without_filler(a,b,-.13,.94),'filler-only disturbance')
ok(not same_without_filler(a,b,-.53,.94),'weak')
ok(not same_without_filler(a,b+'三人',-.13,.94),'number')
ok(not same_without_filler(a,b.replace('高い','安い'),-.13,.94),'opposite')
term=Line(1.0,2.2,'聞いて','청취 불명','',-.47)
ok(verify_late(term,'て来て','聞いて',.96).text=='聞いて','late exact')
ok(verify_late(term,'て来て','来て',.96) is None,'late mismatch')
ok(verify_late(term,'て来て','聞いて',.63) is None,'late weak')
def trial(ko,edge,text,failure,expected):
    f=Future()
    term.later=(f,'て来て')
    obj=Revisit()
    obj.defer(term,tr)
    docs=[[edge,2200,'聞いて',ko]]
    ok(not obj.update(docs) and len(obj.held)==1,'non-blocking recheck')
    if failure=='cancelled':f.cancel()
    elif failure=='missing':f.set_exception(ValueError())
    else:f.set_result({(1.,2.2):(text,.97)})
    n=obj.update(docs)
    ok(not obj.held and n==int(ko!=expected) and docs==[[edge,2200,'聞いて',expected]],'strict replacement')
    ok(not obj.update(docs),'at most once')
trial('[청취 불명]',1000,'聞いて',None,'들어 봐.')
trial('[청취 불명]',1000,'聞いて','missing','[청취 불명]')
trial('[청취 불명]',1000,'聞いて','cancelled','[청취 불명]')
trial('[청취 불명]',1001,'聞いて',None,'[청취 불명]')
trial('기존 번역',1000,'聞いて',None,'기존 번역')
trial('[청취 불명]',1000,'来て',None,'[청취 불명]')

from ja_alignment import pivot_dispute
from ja_voice import Recognizer
import numpy as np
for k,s,w,expected in [
 ('木村さんに電話を貸してもらいました','皆さんに電話を貸してもらいました','',True),
 ('木村さんに電話を貸してもらいました','皆さん電話を貸してもらいました','木村さんに電話を借りました',False),
 ('木村さんに電話を貸してもらいました','木村さんに電話を買ってもらいました','木村さんに電話を',True),
 ('あした山田さんが来ます','あした山本さんが来ます','あした山田さんが来ます。',False),
 ('先生が行きます','先生が言います','',False),
 ('午後に会おう','午前に会おう','また会おう',True),
 ('右に曲がります','左に曲がります','右に曲がります',False),
 ('東口で待って','南口で待って','北口で待って',True),
 ('右か左か','左か右か','',False),
 ('送ったよ','おくったよ','',False),
 ('田中さんと山田さんに会った','田中さんに会った','',False),
 ('銀行で借りて返した','銀行で借りた','',False)]:
    ok(bool(pivot_dispute(k,s,w))==expected,'position '+k)
ok(not pivot_dispute('木村さんが来た','キムラさんが来た','',lambda t:'きむら'),'name spelling')
def disputed(k,s,w,confidence=.93):
    rec=Recognizer(None,None,None)
    rec.hear=lambda pcm,rate=1:(k,-.125)
    rec.witness=lambda pcm:s
    return rec.pick(0.,3.2,np.zeros(51200,np.float32),w,confidence)
k='木村さんに電話を貸してもらいました'
s='皆さんに電話を貸してもらいました'
ok(disputed(k,s,'').reason=='청취 불명','do not guess the caller')
ok(disputed(k,s,k).reason=='','independent name check')
ok(disputed(k,s,k,.21).reason=='청취 불명','weak corroboration')
ok(disputed(k,'木村さんに電話を買ってもらいました','').reason=='청취 불명','transaction check')
ok(disputed(k,k,'木村さんに電話を買ってもらいました').reason=='','trusted transaction')
from ja_alignment import two_part_support
w='木村さんに電話をかけてもらいました'
ok(two_part_support(k,s,w,-.126,.851),'separate disagreements')
ok(verify_late(Line(0,3,k,'청취 불명','',-.126),s,w,.851).text==k,'late separate checks')
ok(not two_part_support(k,s,w,-.42,.99),'weak primary')
ok(not two_part_support(k,s,w,-.1,.80),'weak third')
ok(not two_part_support(k,s,w.replace('木村','佐藤'),-.1,.99),'three names')
ok(not two_part_support(k,s,w.replace('ました','ません'),-.1,.99),'polarity')
ok(not two_part_support(k,s,w.replace('電話','電話二台'),-.1,.99),'new number')
ok(not two_part_support(k,s,w.replace('木村','皆'),-.1,.99),'overlap')
rec=Recognizer(None,None,None)
p='皆さんに電話を貸してもらいますか'
rec.hear=lambda pcm,rate=1:(p,-.517)
rec.witness=lambda pcm:'皆なさん電の方かしてもらいますた。'
ok(rec.pick(1.,3.8,np.zeros(48000,np.float32),'皆さんに電話をかけてもらいますか?',.664).reason=='청취 불명','weak disputed verb')
from ja_alignment import confirmed_count
main='一万二千三百四十四種類あるのよ'
witness='12三4四種類あるのよ。'
counted='1、2、3、4、4種類あるのよ。'
for m,s,w,conf,expect in [
 (main,witness,counted,.9,True),
 (main,witness,counted,.75,False),
 (main,witness,counted.replace('3、4','1、4'),.9,False),
 (main,witness.replace('4四','4三'),counted,.9,False),
 (main.replace('百四十','百五十'),witness,counted,.9,False),
 (main,witness,counted.replace('種類','円'),.99,False),
 (main,witness,counted.replace('4、4','4、5'),.99,False),
 (main,witness,'12,344種類あるのよ。',.99,False),
 (main,'一万二千三百四十四種類あるのよ',counted,.99,False),
 (main,witness.replace('ある','ない'),counted,.99,False),
 (main+'二人で',witness,counted,.99,False),
 ('一千二百三十三枚あります','1二三3枚あります','1、2、3、3枚あります。',.91,True)]:
    ok(bool(confirmed_count(m,s,w,conf))==expect,'numbers '+repr((m,s,w)))
def later_count(text):
    line=Line(1.,4.,main,'수치 확인 필요',witness,-.21)
    f=Future();line.later=(f,witness)
    revisit=Revisit()
    revisit.defer(line,tr)
    docs=[[1000,4000,main,text]]
    f.set_result({(1.,4.):(counted,.91)})
    result=revisit.update(docs)
    return result,docs[0][2:]
ok(later_count('[수치 확인 필요]')==(1,[counted,'하나, 둘, 셋, 넷… 네 종류야.']),'count recovery')
ok(later_count('기존 확인')==(0,[main,'기존 확인']),'respect edited count')
for left,right,lines,reviewed in [
    ('– 들어 줘.','– [청취 불명]',2,True),
    ('– [청취 불명]','– 괜찮아.',2,True),
    ('– 늦었어.','– [일부 청취 불명] …이미 출발했어.',2,True),
    ('– 다녀왔어.','– …어서 와.',2,False),
    ('– あのさ','– …そうだね',2,False),
    ('– 이쪽이야.','– 네.',2,False),
    ('- 첫 번째','이어지는 말',1,False),
    ('첫 줄','둘째 줄',1,False)]:
    actual=captions.sidecar_text([left,right])
    ok(len(actual.splitlines())==lines and captions.needs_review(actual)==reviewed,
       'review on saved turns '+repr((left,right)))
# Simulate a busy GPU with and without enough available host RAM.
for full,save,ram,voice,exists,want in [
    (False,False,20000,False,True,False), (True,False,20000,False,True,False),
    (False,True,20000,False,True,False), (True,True,20000,False,True,True),
    (True,True,9800,False,True,False), (True,True,12000,True,True,False),
    (True,True,15600,True,True,True), (True,True,16000,False,False,False)]:
    obj=Local(Path.cwd(),full)
    obj.export=save
    with patch.object(Path,'is_file',lambda p:exists), \
         patch.object(Path,'stat',lambda p:types.SimpleNamespace(st_size=5780090304)), \
         patch('ja_pipeline.available',lambda:ram*1048576), \
         patch.object(ja_context,'gpu',lambda:(950,100)):
        obj.start(voice)
        ok(obj.big==want and obj.pool is None,'CPU full export only')
    obj.close()
obj=Local(Path.cwd(),True)
obj.started=obj.export=obj.big=True
obj.model=probe=Native()
with patch('ja_pipeline.available',lambda:1200*1048576):
    ok(obj.ask('どうして？','')=='' and obj.off and probe.closed,'host pressure')
obj=Local(Path.cwd(),True)
obj.started=obj.export=obj.big=True
with patch('ja_pipeline.available',lambda:7100*1048576), \
     patch.object(obj,'load',lambda path,big:not big), \
     patch.object(obj,'ask',lambda src,ctx:src+' '+ctx):
    ok(obj.suggest('だから','いいよ')=='だから ' and not obj.big,'pressure before first token')

from ja_boundaries import needs_split,balanced
def chunks(*dur):
    return [dict(start=round(a*16000),end=round(b*16000)) for a,b in dur]
dense=chunks((0,6),(6,12.5),(13.,18.))
fine=chunks((0.,1.1),(1.15,4.4),(4.41,6.2),(6.21,12.5),(13.,15.),(15.2,18.))
ok(needs_split(dense) and balanced(dense,fine)==fine,'speech with few pauses')
ok(not needs_split(chunks((0,6),(12,19))),'long silence')
ok(not needs_split(chunks((0,4),(4.1,7.8),(7.9,12.9))),'already short')
ok(balanced(dense,[])==dense,'no alternative')
ok(balanced(dense,chunks((0,2),(2.8,4),(4.1,12.5)))==dense,'speech hole')
ok(balanced(dense,chunks((0,2),(1.9,4),(4.1,12.5)))==dense,'no overlap')
ok(balanced(dense,chunks((0,.13),(.13,5),(5.1,12.5)))==dense,'no clipped tails')
ok(balanced(dense,chunks((0,.55),(.56,6.4),(6.6,11.5)))==dense,'preserve edges')
from ja_consensus import recover_clause
for k,s,w,score,confidence,expected in [
  ('まだある','まだあるのよ次もある','まだあるのよ今日は',-.32,.855,'まだあるのよ…'),
  ('まだある','まだあるのよ次もある','まだあるのよ今日は',-.52,.855,''),
  ('まだある','まだあるのよ次もある','まだあるのよ今日は',-.11,.76,''),
  ('まだある','まだあるのよ次もある','まだあるのよ1個',-.21,.99,''),
  ('まだある','まだあるのよ次もある','まだあるのよ今日はない',-.21,.99,''),
  ('まだある','まだあるのよ次もある','ここにはもうありません',-.21,.99,''),
  ('まだある','まだあると言うつもりだった','まだあるかは知らない',-.21,.99,''),
  ('今日は特別に交換していただいた','うん今日は特別に交換していただいた','ああそれ今日は特別に交換していただいた',-.1,.9,'…今日は特別に交換していただいた')]:
    ans=recover_clause(k,s,w,score,confidence)
    ok((ans[0] if ans else '')==expected,'two-pass clauses '+k)
    if ans:ok(ans[1]=='일부 청취 불명','flag incomplete')
from ja_spoken import disambiguate,refine
from ja_dialog import number_ok,subtitle,attach
for text,context,key in [
  ('引っ越してきた時につけたエアコンやねん。','','設置した'),
  ('引っ越しの夜はエアコンをつけて寝た。','','つけて寝た'),
  ('寒くなったのでエアコンをつけた。','','つけた'),
  ('電気をつけた。','新居だよ','電気をつけた'),
  ('テレビがつぶれた。','','故障した'),
  ('テレビの箱が潰れた。','','箱が潰れた'),
  ('エアコンの基盤を直して頂いて。','','電子基板を修理してもらって'),
  ('会社の基盤が壊れた。','パソコン','会社の基盤'),
  ('シャツが着れなかった。','保証期間','着れなかった'),
  ('一ヶ月早かったら着れなかった。','保証期間','期限内'),
  ('友達が来るとか言ってて。','','と言っていた'),
  ('これを読んでって言って。','','読んでって言って'),
  ('昨日のパーティーから退散した。','','立ち去った'),
  ('会議が終わって退勤した。','','退勤した')]:
    ok(key in disambiguate(text,context),'context '+text)
for src,ko,want in [('1か月','한 달',True),('二ヶ月','두 달 후에',True),('一か月','한 달러',False),
        ('1か月','한 달력',False),('1か月','1월',False),('三か月','세 달이 지났어.',True),
        ('1ヶ月','한달밖에',True),('1か月','두 달',False),('2か月','2개월',True)]:
    ok(number_ok(src,ko)==want,'duration '+ko)
ok(subtitle('"그래"라고 말했다.')=='“그래”라고 말했다.','quoted sentence')
ok(subtitle('"그래."')=='그래.','outer quotes')
ok(refine('修理してもらって','기판을 수리해 달라고 해.')=='기판을 수리받았고…','received help')
ok(not refine('そうすると言っていた','그렇게 말해줘.'),'reported speech')
ok(attach(Line(0,1.25,'なんと先月'),Line(1.4,3.,'三回目壊れました')),'time phrase with event')
ok(not attach(Line(0,1.25,'なんと先月'),Line(1.4,3.,'はい')),'time reply')

from ja_spoken import topic_history,reported_clause,nominalize
from ja_consensus import joined_reading,combine_stubs,dependent
def context_cases(init,lines):
    topic=types.SimpleNamespace(anchor='',anchor_end=-1.,anchor_at=-1.)
    topic_history(topic,Line(8.,11.,init))
    for line in lines:last=topic_history(topic,line)
    return last
for src,r,k in [
    ('授業料はいくらかな',[Line(11.,12.,'そうか'),Line(12.,14.,'かかるのって')],'お金'),
    ('時間はどのくらい',[Line(12.,14.,'かかるのって')],''),
    ('お金がかかる',[Line(11.,12.,'何分ぐらい'),Line(12.,14.,'かかるのって')],''),
    ('お金がかかる',[Line(11.,12.,'いい店だね'),Line(12.,14.,'かかるのって')],''),
    ('お金がかかる',[Line(21.,22.,'かかるのって')],''),
    ('お金がかかる',[Line(5.,7.,'かかるのって')],''),
    ('お金がかかる',[Line(11.,14.,'不明','청취 불명'),Line(14.,15.,'かかるのって')],''),
    ('保証期間が',[Line(11.,12.,'はい','청취 불명'),Line(12.,14.,'一か月早かったら着れなかった')],'保証期間')]:
    ok(context_cases(src,r)==k,'near context '+src)
ok(not reported_clause('なんて言う'),'not a fragment')
ok(nominalize('사립학교에 간다고 한다.')=='사립학교에 간다는…','unresolved modifier')
ok(nominalize('어디로 간다고?')=='어디로 간다고?','actual question')
left=Line(0.,2.5,'外国へ行くっていう')
right=Line(2.5,3.8,'考えがなかった','청취 불명')
pcm=np.zeros(4*16000,dtype=np.float32)
expected=left.text+right.text
def evidence(k,s,score=-.19):
    return types.SimpleNamespace(hear=lambda x:(k,score),witness=lambda x:s)
ok(dependent(left.text) and attach(left,Line(2.5,3.8,'次')),'await head')
ok(joined_reading(evidence(expected,expected),left,right,pcm,0.)==expected,'unbroken original')
for k,s,q in [(expected[:-1],expected,-.2),(expected,expected[:-1],-.2),
       (expected,expected,-.59),(expected,expected.replace('なかった','あった'),-.12)]:
    ok(not joined_reading(evidence(k,s,q),left,right,pcm,0.),'do not extend a dispute')
ok(not joined_reading(evidence(expected,expected),left,Line(3.,4.,right.text,right.reason),pcm,0.),'gap')
ok(not joined_reading(evidence(expected,expected),left,Line(2.5,3.8,right.text),pcm,0.),'already translated')
with patch.dict(ja_accel._running,{'asr':'','mt':''},clear=True):
    for backend in ('9B CPU','9B CPU','CPU','CPU'):
        ja_accel.mark('mt',backend)
    info=ja_accel.status()
    ok(info['mt_first']=='9B CPU' and info['mt']=='CPU' and info['mt_changes']==1,'label fallback')
    info.clear()
    ok(ja_accel.status()['mt']=='CPU','read-only state')


from ja_evidence import ask_again,select,known_intent,check_foreign
from ja_fluent import polish,guided,cleanup
from ja_listen import Compare,checked
import ja_listen
def evidence_line(t,why='청취 불명',score=-.18):
    return Line(1.,5.5,t,why,'',score)
for role in ('校長','責任者','担当者','監督','社長'):
    t='公認の'+role+'選びに時間がかかった'
    c=evidence_line(t)
    right=t.replace('公認','後任')
    second=t.replace('公認','公任')
    ok(ask_again(c,second)=='job','appointment context')
    ok(not select(c,second,'',0.,case='job'),'role does not rewrite audio')
    ok(select(c,second,t,.93,right,'job')==(right,''),'supported role')
    ok(not ask_again(evidence_line('公認の'+role+'です'),'公認です'),'genuine designation')
    ok(not select(c,second,t,.93,right+'ね','job'),'full words required')
for p,s,w in [('カシオペア','カシアペア','カシオペヤ'),('メルカル','メルカレ','メルカリ')]:
    r=evidence_line(p+'とかにしてるみたいな')
    sv='あの'+s+'とかにしてるみたいな'
    wh=w+'とかにしてるみたいな'
    ok(ask_again(r,sv)=='loan','transliterated term')
    ok(not select(r,sv,wh,.94,'','loan'),'independent read needed')
    ok(not select(r,sv,wh,.65,wh,'loan'),'weak term reading')
    ok(not select(r,sv,wh,.94,wh+'よ','loan'),'conflict')
    ok(select(r,sv,wh,.94,wh,'loan')==(wh,''),'two independent words')
ok(not check_foreign('コーヒーはとても美味しい','コーヒーが美味しい'),'loan inflection')
for a,b in [('50円です','100円です'),('午後十時に寝ました','午後七時に寝ました'),('時間がないの','時間があるの'),
            ('食べました','食べていません'),('あれだけです','あれです'),('必要ですか','必要です')]:
    ok(not known_intent(a,b),'no number, polarity or force change')
t='歩いている途中に財布を拾ったんだ'
r=evidence_line(t)
ok(select(r,t,'',.0,t)==(t,''),'exact confirmation')
ok(not select(r,t,'',0.,'') and not select(r,t,'',0.,'我是一个人'),'no single or foreign')
ok(not select(evidence_line(t,'수치 확인 필요'),t,t,.95,t),'numbers require separate verification')
ok(not select(evidence_line('借りてしまった'), '貸してしまった','買ってしまった',.99,'返してしまった'),'opposite direction')
ok(not select(evidence_line('10人の子供が公園で遊んでいました'), '20人の子供が公園で遊んでいました',
     '20人の子供が公園で遊んでいました',.92,'10人の子供が公園で遊んでいました'),'numeric conflict')
for s in ('手紙をゆっくり読んで','自宅でゆっくり食べたい','家でゆっくり歩いた','家でのんびり話したい','家でゆっくりしたらどう？'):
    ok(polish(s)==s,'manner not rest '+s)
for where in ('ホテル','自宅','部屋'):
    ok('休む' in polish(where+'でゆっくりした方がいいかなみたいな。'),'rest '+where)
ok('챗GPT' in cleanup('ChatGPTに質問した','Cat GPT에 물어봤어.'),'Latin name')
ok(not cleanup('スマホを立てかけて','스마트폰으로 들이닥쳐서.'),'placement error')
ok(not cleanup('ジェミニで質問','재민이 질문'),'entity mistaken as person')
noop=lambda s:''
ok('“나는 목소리가 없는데”' in guided('僕声ないけどねとかってChatGPTが言ったりとか',noop,[]),'postposed speaker')
ok(not guided('僕声ないけどねとかってChatGPTが言ったりとか',noop,[('ChatGPT','사용자 용어')]),'glossary priority')
ok(not guided('僕声ないけどねとかって誰かが言ったりとか',noop,[]),'unidentified talker')
ok(not guided('僕声あるけどねとかってChatGPTが言ったりとか',noop,[]),'do not invent negation')
ok('제미니' in guided('ジェミニとかにしてるみたいな',noop,[]),'entity')
ok('올여름에' in guided('まだあるんだよ今年の夏に',noop,[]),'next story')
ok('작년 봄에' in guided('まだあるのよ去年の春に',noop,[]),'last year')
with tempfile.TemporaryDirectory() as td:
    m=Compare(Path(td),False)
    ok(not checked(td),'no implicit download')
    with patch.object(ja_listen,'mb',lambda:750):
        ok(not m.ask(np.zeros(17000,np.float32)) and not m.pool,'memory guard')
    with patch.object(ja_listen,'mb',lambda:9200):
        ok(not m.ask(np.zeros(120,np.float32)) and not m.pool,'short span guard')
        ok(not m.ask(np.zeros(16000*13,np.float32)) and not m.pool,'length guard')
        f=m.ask(np.zeros(16000,np.float32))
        ok(f and f.result(timeout=3)=='' and m.off,'missing model')
        m.close()
        ok(m.pool is None and m.model is None and m.off,'bounded shutdown')
    d=Path(td)/'models'/ja_listen.FOLDER
    d.mkdir(parents=True); (d/'checksums.json').write_text('{}')
    ok(not checked(td),'altered manifest')
with patch.dict(ja_accel._running,{'asr':'','mt':''},clear=True):
    r=evidence_line('メルカルとかにしてるみたいな')
    sv='あのメルカレとかにしてるみたいな'
    right='メルカリとかにしてるみたいな'
    a,b=Future(),Future()
    r.later=(a,sv)
    r.supplement=(b,'',0.,'loan')
    tr=types.SimpleNamespace(names={},translate=lambda r,allow:'메루카리 같은 걸 쓰는 것 같아.')
    z=Revisit();z.defer(r,tr)
    docs=[[1000,5500,r.text,'[청취 불명]']]
    ok(not z.update(docs),'no live wait')
    a.set_result({(r.start,r.end):(right,.90)})
    ok(not z.update(docs) and z.held,'no single independent spelling')
    b.set_result(right)
    ok(z.update(docs)==1 and docs[0][2]==right and not z.held,'revisit on second read')
    ok(z.update(docs)==0 and ja_accel.status()['revised']==1,'no duplicate revision')


from ja_final import note_check,replay,signature,unchanged
with patch.dict(ja_accel._running,{'asr':'','mt':''},clear=True):
    pcm=np.arange(16000*7,dtype=np.float32)/90000
    def fixture(start,end):
        r=Line(start,end,'公認の校長が決まった','청취 불명','',-.135)
        first,last=round(start*16000),round(end*16000)
        note_check(r,pcm[first:last],start,'公任の校長が決まった','公認の校長が決まった',.9,'job')
        ok(not any(isinstance(x,np.ndarray) for x in r.replay),'never store the waveform')
        return r
    tracker=[]
    reading=lambda x:tracker.append(signature(x)) or '後任の校長が決まった。'
    fake=types.SimpleNamespace(ask=reading,off=False)
    marks=[]
    progress=lambda *args:marks.append(args)
    lines=[fixture(0,2.),fixture(2.,4.),fixture(4.,6.)]
    stream=[(0.,2.,pcm[:16000*3]),(1.,5.,pcm[16000:16000*6]),(4.,7.,pcm[16000*4:])]
    replay(lines,stream,fake,progress)
    ok(len(tracker)==3 and len(marks)==3 and marks[-1][1]==1.,'no overlap duplication')
    ok(all(not l.reason and l.text.startswith('後任') for l in lines),'recovered all three')
    ok([l.start for l in lines]==[0.,2.,4.] and [l.end for l in lines]==[2.,4.,6.],'times unchanged')
    ok(ja_accel.status()['confirmed']==3,'confirmed count')
    for mode in ('shifted','short','wrong'):
        lines=[fixture(2.,4.)]
        signal=pcm.copy()
        if mode=='wrong':signal[34175]=0.
        offset=.0000625 if mode=='shifted' else 0.
        if mode=='short':signal=signal[:61000]
        replay(lines,[(offset,7.,signal)],fake,progress)
        ok(lines[0].reason=='청취 불명' and len(tracker)==3 and ja_accel.status()['skipped']==1,'same PCM required '+mode)
    lines=[fixture(1.,3.)]
    fake.ask=lambda x:''
    replay(lines,stream,fake,progress)
    ok(lines[0].reason=='청취 불명' and ja_accel.status()['skipped']==1,'model unavailable')
    a=Line(1.,2.,'聞いて')
    note_check(a,pcm[:8020],1.,'聞いて','',0.,'')
    ok(not hasattr(a,'replay'),'short cue excluded')
with tempfile.TemporaryDirectory() as td:
    f=Path(td)/'input.bin';f.write_bytes(b'abcd')
    identity=f.stat();unchanged(f,identity)
    f.write_bytes(b'abcdef')
    reject(lambda:unchanged(f,identity),'source changed')


from ja_evidence import omission
from ja_fluent import fit_end
from ja_voice import punctuation
for s in ('大切な会議なんですけど早く終わった','どうしても学校に行った','何でも食べた','なんでも買うの','何時もそうだった','どこにも行かなかった'):
    ok(punctuation(s).endswith('。'),'declaration '+s)
for s in ('どうして来たの','なぜ彼が帰った','どうしても行きたいですか','難しいですか','駅に着いたの？','いつ出発しますか'):
    ok(punctuation(s).endswith('？'),'actual question '+s)
p='ジュビリとかにしてるみたいな'
s='あのジェビリとかにしてるみたいな。'
w='ジェミニとかにしてるみたいな'
r=evidence_line(p,score=-.39)
ok(select(r,s,w,.77,w,'loan')==(w,''),'two independent names with acoustic support')
for q,prob,sv in [(w,.71,s),(w+'よ',.98,s),(w,.77,'メトロニとかにしてるみたいな'),('',.99,s),
    ('ジェミンとかにしてるみたいな',.79,s),(w,.77,'ジェベルとかにしてるみたいな')]:
    ok(not select(r,sv,w,prob,q,'loan'),'weak unrelated loan')
p='すべての人々に日々奉仕するという'
ok(omission(p,p.replace('する','する人間である'))=='すべての人々に日々奉仕する…','unresolved inserted noun')
ok(not omission(p,p),'same report')
ok(not omission(p,p.replace('奉仕','奉仕しない')),'negation')
ok(not omission(p,p.replace('する','する500人の人間である')),'quantity')
ok(fit_end('前に検索してたのをただ','전에 검색하던 것을.').endswith('걸…'),'open accusative')
ok(fit_end('有名私立を受けたい','유명한 사립을 원해.')=='유명한 사립을 원해.','no inferred university')
ok('사립대' in fit_end('有名私立を受けたい','유명한 사립을 원해.','','university'),'university context')
ok('느긋하게' in cleanup('家でゆっくりしたい','집에서 천천히 하는 게 좋아.'),'relax')
with patch.dict(ja_accel._running,{'asr':'','mt':''},clear=True):
    class EmptyASR:
        def create_stream(self):
            return types.SimpleNamespace(accept_waveform=lambda rate,x:None,
                result=types.SimpleNamespace(text='ありがとう。'))
        def decode_stream(self,stream):pass
    for mem,kind in [(3600,'0.6B'),(8000,'1.7B')]:
        model=Compare(Path('.'),True)
        with patch.object(ja_listen,'mb',lambda:mem),patch.object(ja_listen,'checked',lambda root,light:Path('ok')),patch.object(ja_listen,'load_model',lambda d,n:EmptyASR()):
            ok(model.ask(np.zeros(16300,np.float32))=='ありがとう。' and ja_accel.status()['reader']==kind,'reader chosen')
            model.close()

from check_links import run as test_links
test_links(ok)
from check_dialogue import run as test_dialogue
test_dialogue(ok)
from check_speech_context import run as test_context
test_context(ok)
print('PASS',count,'Study 4 checks and',len(expressions()),'fixed expressions')
