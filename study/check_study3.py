"""Run offline in the Study Python environment, python -I -B check_study3.py."""
import sys,os,hashlib,tempfile,re,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from ja_dialog import *
from ja_voice import Line,valid,compact,key_conflict
from ja_pipeline import Dialogue
from captions import ROOT,sidecar,sidecar_source,publish,add,render,write
count=0
def check(ok,note):
    global count
    if not ok:raise AssertionError(note)
    count+=1
def reject(call,ex=ValueError):
    global count
    try:call()
    except ex:count+=1
    else:raise AssertionError('invalid data accepted')
for jp,expect in (('二千二十六年','2026年'),('二階から九階','2階から9階'),('千二百三十四円','1234円'),
                  ('３万５千円','35000円'),('第４章','第4章'),('七時半','7時半'),
                  ('十分に考えて','十分に考えて'),('あと十分です','あと10分です'),('千歳空港','千歳空港'),
                  ('一番好き','一番好き'),('１２月２４日','12月24日'),('3,200円','3200円')):
    check(numeric(jp)==expect,(jp,numeric(jp)))
for jp,ko,expected in (
        ('3時から5時まで','오후 3시부터 5시까지',True),('3時から5時まで','5시부터 3시까지',False),
        ('二人います','두 명 있어요',True),('二人います','세 명이에요',False),
        ('千円','천 엔',True),('千円','1000원',False),('千円','1,000엔',True),
        ('4種類の料金','네 종류의 요금',True),('十六歳','열여섯 살',True),
        ('十八歳','열여섯 살',False),('3枚','3개',False),('一人二枚まで','1인 2장까지',True),
        ('8時間','여덟 시간',True),('8時間','8분',False),('1日','하루',True),
        ('一万二千三百四十四種類','네 종류',False)):
    check(number_ok(jp,ko)==expected,(jp,ko,counts(jp),ko_numbers(ko)))
for j,k,fail in [
    ('明日は行きません。','내일 가요.',True),('行かないでください。','가 주세요.',True),
    ('一緒に行きませんか？','같이 갈까요?',False),('忘れませんでした。','잊지 않았습니다.',False),
    ('弟に本を借りました。','동생에게 책을 빌려줬어요.',True),('妹に本を貸しました。','여동생에게 책을 빌렸어요.',True),
    ('昨日帰りました。','어제 돌아와요.',True),('思いたかった。','생각했어.',True),
    ('やっていただけますか。','해도 될까요?',True),('やっていただけますか。','해 주시겠어요?',False),
    ('理由を聞いた。','사유를 확인しました.',True),('提出してください。','꺼내 주세요.',True),
    ('予約しました。','신청했어요.',True),('行った。','번역: 갔다.',True)]:
    check(bool(audit(j,k,[('予約','예약')]))==fail,(j,k))
for jp,needle in [('彼に本を貸してもらいました。','借りました'),('子供に本を貸しました。','貸しました'),
                  ('妹に写真を送ってもらった。','妹が私に写真を送ってくれた'),('妹に写真を送ってあげた。','妹に写真を送ってあげた'),
                  ('座ってもらっていいですか。','座っていただけますか'),('ここに座ってもいいですか。','座ってもいいですか')]:
    check(needle in prepare(jp),jp)
check('提出' in prepare('それでは出してください。','試験は終わりましたか？'),'context')
check('提出' not in prepare('出してください。','カバンを開けて。'),'no context')
check('料金' not in prepare('旅行プランです。','飛行機。'),'unrelated plan')
for jp,ko in [('ただいま。','다녀왔어.'),('おかえりなさい。','다녀오셨어요?'),('また明日。','내일 봐.'),('失礼します。','실례하겠습니다.')]:
    check(fixed(jp)==ko,jp)
check(not fixed('「ただいま」と言います。'),'quotation')
check(not fixed('すみませんが、会議を始めます。'),'partial idiom')
check(all(len(x)<=44 and tab and len(tab)<=64 for x,tab in expressions().items()),'glossary')
check(numeric_split('4','4',True) and not numeric_split('4','4',False),'numeric break')
check(spoken_total('1,2,3,4、4種類あるのよ')=='하나, 둘, 셋, 넷… 네 종류야.','counting')
for unsafe in ('1,2,3,44種類あるのよ','12344種類あるのよ','1,2,3、4種類あるのよ','1,2,4、4個ある','12,344円です。'):
    check(not spoken_total(unsafe),'ambiguous sequence')
for a,b,d,expected in [('この店は','高いです',.22,True),('駅の','近くです',.11,True),('今日は','休みです',1.,False),
                       ('待って','行きます',.13,False),('本当？','そうだよ',.12,False),('私は','はい',.1,False),('聞いて','この前ね',.1,False)]:
    check(attach(Line(0,1,a),Line(1+d,2+d,b))==expected,(a,b))
check(not attach(Line(0,2,'荷物が','청취 불명'),Line(2.15,3.45,'あります')),'uncertain join')
check(not valid('これはなんでしょうかね',.25),'bad duration')
check(key_conflict('あの研究のベンツ法について','あの研究のベチ法について','あの研究の弁調法について'),'content disagreement')
check(not key_conflict('今日は晴れそうですね','きょうは晴れそうですね','今日は晴れそうですね'),'spelling')
check(len(wrap('같은 말을 여러 번 반복하다가 문장이 너무 길어지면 어디에서 끊을까?').splitlines())==2,'wrap')
with tempfile.TemporaryDirectory() as tmp:
    f=Path(tmp)/'공백 & テスト [2].mp4'
    f.write_bytes(b'fixture')
    ja=f.with_suffix('.ja.srt')
    raw=b'\xef\xbb\xbf'+'1\r\n00:00:00,004 --> 00:00:02,104\r\n<i>ありがとう。</i>\r\n'.encode()
    ja.write_bytes(raw)
    check(sidecar(f,0,4.,sidecar_source(f))==[(4,2104,'ありがとう。')],'SRT time')
    reject(lambda:sidecar(f,0,1.,sidecar_source(f)))
    out=f.with_suffix('.srt')
    write(out,'existing',True)
    reject(lambda:write(out,'overwrite',True),FileExistsError)
    check(out.read_text('utf-8')=='existing' and ja.read_bytes()==raw,'no clobber')
    check(not list(f.parent.glob('*.part')),'pending files')
    f.with_suffix('.jpn.srt').write_bytes(raw)
    reject(lambda:sidecar_source(f))

from ja_voice import align_spoken
from ja_search import phonetic_match
from ja_pipeline import normalize_ko
for jp,ko,fail in [
    ('何もしなかったわけじゃない。','아무것도 안 했잖아.',True),
    ('何もしなかったわけじゃない。','아무것도 안 했다는 건 아니야.',False),
    ('何も知らないというわけではない。','아무것도 모른다는 건 아니야.',False),
    ('行きたくないわけじゃない。','가기 싫은 건 아니야.',False),
    ('行きたくないわけじゃない。','가기 싫어.',True),
    ('私に聞かれても困る。','내가 물어봐도 곤란해.',True),
    ('私に聞かれても困る。','나한테 물어봐도 곤란해.',False),
    ('早く来てもらえない？','빨리 오면 되잖아?',True),
    ('早く来てもらえない？','빨리 와 줄래?',False),
    ('高いじゃない。','비싸잖아.',False),
    ('何も食べなかったよ。','아무것도 안 먹었어.',False)
    ]:
    check(bool(audit(jp,ko,[]))==fail,(jp,ko))
for jp,phrase in [
    ('田中さんに本を買ってもらったの？','田中さんが本を買ってくれたの'),
    ('昨日も友達に送ってもらったの？','昨日も友達が送ってくれたの'),
    ('弟に鍵を渡してあげたの？','弟に鍵を渡してあげた'),
    ('弟に本を読んでもらうつもりだ。','もらうつもり'),
    ('古屋さんは遅刻しました。','古屋さん'),
    ('パン屋さんは準備中。','パン屋の人は'),
    ('僕に聞かれても分からない。','僕に聞いても'),
    ('私に聞かれてもいいか。','私に聞かれても'),
    ('友達とゆっくり過ごすぐらいしかしてないかな。','友達とのんびり過ごしただけだよ'),
    ('どうしても出なきゃだめ？','どうしても出なきゃいけないの'),
    ('どうしても出なきゃだめ。','どうしても出なきゃだめ。')]:
    check(phrase in prepare(jp),(jp,prepare(jp)))
check(phonetic_match('ベルガモットとカステラ','카스테라와 차'),'kana evidence')
check(not phonetic_match('ベルガモットとカステラ','카스텔라와 차'),'phonetic uncertainty')
check(normalize_ko('これを渡しておいて。','이거 넘겨놔.')=='이거 전해 줘.','request')
check(normalize_ko('木を倒して。','나무를 쓰러뜨려.')=='나무를 쓰러뜨려.','no unrelated change')
core='休みに家族と旅行に出かけるのが好き'
held='午後から一人でどこかへ出発する'
check(align_spoken(core,'えっと'+core,'なんか'+core,.83)==(core,''),'filler comparison')
check(not align_spoken(core,'えっと'+core,'なんか'+core,.38),'weak third opinion')
check(not align_spoken(core,core+'じゃない',core,.95),'negative discrepancy')
check(not align_spoken(core,core+'4回',core,.98),'quantity discrepancy')
check(not align_spoken(core,held,core,.90),'topic mismatch')
tail='それでもやっぱり出かけようと思うよ'
check(align_spoken('今日は雨だよ'+tail,'明日は雪だね'+tail,'明後日は風だな'+tail,.95)==('…'+tail,'일부 청취 불명'),'partial rule')


from ja_pipeline import term_plan,restore_term
from ja_voice import tidy
from captions import sidecar_text,translate_cue
for jp,ko,expected in [
    ('身長は一七〇センチ','키가 170cm',True),
    ('百七十cm','백이십 센티미터',False),('百七十cm','170밀리미터',False),
    ('5kgを3km運ぶ','5km를 3kg 운반해.',False),('5kgを3km運ぶ','5kg을 3km 운반해.',True),
    ('1.8メートル','1.8미터',True),('2.3ミリメートル','2.3cm',False),
    ('60パーセント','60%',True),('60％','6퍼센트',False),
    ('マイナス3度','3도',False),('マイナス3度','영하 3도',True),
    ('八十ミリリットル','80ml',True),('この道は四百メートル','이 길은 400m',True),
    ('3万500円','3만 500엔',True),('8千ドル','8000원',False),('6階から8階','6층에서 8층',True)]:
    check(number_ok(jp,ko)==expected,(jp,ko,numeric(jp),ko_numbers(ko)))
check('忙しい' in prepare('忙しいです。'),'adjective')
check(audit('仕事が忙しい。','일이 서툴다.',[])=='의미 확인 필요','wrong adjective')
check(prepare('鶏が餌をつつく。')=='鶏が餌をつつく。','non-food idiom')
check(prepare('夕食をみんなでつつく。')=='夕食をみんなでつつく。','no direct object')
check('食べる' in prepare('一緒に寿司をつつく。'),'shared food')
check('婚家' not in prepare('コンカが踊る。'),'unknown proper noun')
check(tidy('［あいさつ］')=='あいさつ' and tidy('［洗剤を買う')=='洗剤を買う','ASR decorations')
check(term_plan('枝豆は安い。')==('大豆は安い。','콩','풋콩'),'food noun')
check(term_plan('枝豆と大豆を混ぜる。') is None,'already present')
check(term_plan('枝豆とたこ焼き。') is None,'two distinct nouns')
check(not restore_term('콩과 콩','콩','풋콩'),'ambiguous anchor')
check(restore_term('생선 요리를 먹었어.','생선 요리','연어회')=='연어회를 먹었어.','lexical restore')
check(not restore_term('콩을 먹었어.','콩','고기'),'bad postposition')
check(not restore_term('완두콩을 먹었어.','콩','풋콩'),'substring')
check(sidecar_text(['<ruby>今日<rt>きょう</rt></ruby>は','晴れ。'])=='今日は 晴れ。','ruby split')
check(sidecar_text(['＜太郎＞','ありがとう。'])=='＜太郎＞ ありがとう。','fullwidth')
check(sidecar_text(['<i>大丈夫</i>','ですか？'])=='大丈夫 ですか？','wrapped single speaker')
speech=sidecar_text(['- ありがとう。','- また明日。'])
check(speech=='– ありがとう。\n– また明日。','explicit turns')
tr=Dialogue(ROOT,[],False)
check(translate_cue(tr,speech,0,4,False)=='– 고마워.\n– 내일 봐.','bilingual turns')
check(translate_cue(tr,'（足音）',4,5,False)=='(발소리)','sound label')
check(translate_cue(tr,'♪',5,6,False)=='♪','music label')


from ja_pipeline import ambiguous_audio
check('뜻 확인 필요' in ambiguous_audio('あついトーストを食べる','뜨거운 토스트를 먹는다.'),'ambiguous temperature')
check('뜻 확인 필요' not in ambiguous_audio('焼きたての熱いトースト','갓 구운 뜨거운 토스트'),'disambiguated')
check('뜻 확인 필요' not in ambiguous_audio('厚い本を読みます','두꺼운 책을 읽어요.'),'different noun')
check(normalize_ko('画面が割れているのに','액정이 깨지는데도 팔렸어?')=='액정이 깨졌는데도 팔렸어?','concessive ending')

from ja_embedded import choose,language,horizon
from types import SimpleNamespace as Obj
def track(idx,lang='jpn',codec='srt'):return Obj(index=idx,metadata={'language':lang},codec_context=Obj(name=codec))
ja=track(1);second=track(2,'ja','ssa');en=track(3,'eng');und=track(4,'und')
check(choose([en,ja],3) is ja,'prefer unique Japanese')
check(choose([en,ja,second],2) is second,'respect selection')
check(choose([und],4) is und,'untagged explicitly selected')
check(language('JA-jp')=='ja','region tag')
reject(lambda:choose([ja,second],-1))
reject(lambda:choose([en],3))
reject(lambda:choose([und],-1))
reject(lambda:choose([track(6,'ja','hdmv_pgs_subtitle')],6))
reject(lambda:list(horizon([],10)))
check(list(horizon([(21,120,'はい'),(240,510,'はい')],1.0))==[((21,120,'はい'),.24),((240,510,'はい'),1.0)],'progress timing')

print('PASS',count,'checks and',len(expressions()),'fixed expressions')