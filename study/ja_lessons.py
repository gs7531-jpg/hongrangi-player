"""Classes, exams and reported plans in informal speech.
Use only explicit objects or a subject and its local course/exam cue.
A standalone 受ける can also mean receiving a service or being well received.
"""
import re,unicodedata
from ja_daily import keys
from ja_dialog import number_ok

SUB={'日本史':'일본사','世界史':'세계사','現代文':'현대문','歴史':'역사','英語':'영어',
     '数学':'수학','算数':'산수','国語':'국어','日本語':'일본어','韓国語':'한국어','英会話':'영어 회화',
     '生物':'생물','物理':'물리','化学':'화학','地理':'지리','地学':'지구 과학','古文':'고전',
     '倫理':'윤리','社会':'사회','理科':'과학','中国語':'중국어','フランス語':'프랑스어','ドイツ語':'독일어',
     'スペイン語':'스페인어','美術':'미술','音楽':'음악','情報':'정보','政治経済':'정치·경제'}
EXAM={'受験':'입시','テスト':'시험','試験':'시험','入試':'입시','模試':'모의고사','面接':'면접',
      '英検':'영어 검정시험','期末試験':'기말고사','中間試験':'중간고사','実技試験':'실기 시험'}
PLACE={'塾':'학원','学習塾':'학원','予備校':'입시 학원','学校':'학교','大学':'대학','オンライン':'온라인',
       '自宅':'집','家':'집','教室':'교실'}
INSTITUTION={'大学':'대학','大学院':'대학원','高校':'고등학교','専門学校':'전문학교','学校':'학교','私立高校':'사립 고등학교','公立高校':'공립 고등학교'}
LESSON={'授業':'수업','補習':'보충 수업','講座':'강좌','レッスン':'레슨','講義':'강의','個別指導':'개인 지도'}
WHEN={'今年の':'올','去年の':'작년 ','来年の':'내년 ','一昨年の':'재작년 ','この':'이번 '}
SEASON={'春':'봄','秋':'가을','冬':'겨울','夏':'여름','新学期':'새 학기'}
WHO={'うちの子':'우리 애가','息子':'아들이','娘':'딸이','子供':'아이가','子ども':'아이가','私':'내가','僕':'내가','俺':'내가',
       '弟':'남동생이','妹':'여동생이','うちの息子':'우리 아들이','うちの娘':'우리 딸이'}
TRY={'受けた':'봤어.','受けました':'봤어요.','受ける':'볼 거야.','受けるよ':'볼 거야.','受けるの':'볼 거야?',
     '受けます':'볼 거예요.','受けたんだ':'봤어.','受けるつもり':'볼 생각이야.','受ける予定です':'볼 예정이에요.',
     '受けてみた':'한번 봤어.','受けなかった':'안 봤어.','受けない':'안 볼 거야.','受けてない':'안 봤어.',
     '受けられなかった':'못 봤어.','受けましたか':'보셨어요?','受けますか':'보실 거예요?','受けたの':'봤어?'}
CLASS={'受けてて':'듣고 있었는데…','受けていて':'듣고 있었는데…','受けてる':'듣고 있어.','受けた':'들었어.',
       '受けていた':'듣고 있었어.','受けてた':'듣고 있었어.','受けてるんだけど':'듣고 있는데…',
       '受けました':'들었어요.','受けてます':'듣고 있어요.','受けてました':'듣고 있었어요.','受けている':'듣고 있어.','受けています':'듣고 있어요.',
       '受ける':'들을 거야.','受けない':'안 들을 거야.','受けたの':'들었어?','受けなかった':'안 들었어.',
       '受けられなかった':'못 들었어.','受けるつもり':'들을 생각이야.','受けたい':'듣고 싶어.'}
SUBS,EXAMS,PLACES,WHOSE,LESSONS,SCHOOLS=map(keys,(SUB,EXAM,PLACE,WHO,LESSON,INSTITUTION))
def particle(z,a,b):
    return z+(a if (ord(z[-1])-44032)%28 else b)
def obj(z):return particle(z,'을','를')
def and_word(z):return particle(z,'과','와')
def via(z):return z+('로' if (ord(z[-1])-44032)%28 in (0,8) else '으로')
def spoken(z,p):
    return z[:-1]+'?' if p=='?' and z.endswith('.') else z

def attend(t,p):
    m=re.fullmatch(r'(先月|先週|今月|今週|去年|今年|春|夏|秋|冬)から('+SUBS+r')の教室に(?:通い|行き)始めた(んだけど|んですけど|の|んだ|よ|)',t)
    if m and p!='?':
        start={'先月':'지난달','先週':'지난주','今月':'이번 달','今週':'이번 주','去年':'작년','今年':'올해',**SEASON}[m[1]]
        finish={'んだけど':'는데…','んですけど':'는데요…'}.get(m[3],'어.')
        return start+'부터 '+SUB[m[2]]+' 수업을 들으러 다니기 시작했'+finish
    m=re.fullmatch(r'(?:で|まあ)?(?:なんか|何か)?('+WHOSE+r')(?:は|が|って|も)?(?:さ|ね)?(今年の|去年の|一昨年の|この)?(春|夏|秋|冬|新学期|先月|先週|今月|今週|去年|今年)(?:から)(塾|学習塾|予備校|教室|学校|大学|英会話|スイミング|ピアノ教室)(?:に|へ)(?:通い|行き|いき)(?:始め|はじめ)た(んだけど|んですけど|んだよ|んだ|の|よ|んだって|って|んです|)(?:最初は(?:なんか|何か)?('+SUBS+r')(?:と('+SUBS+r'))?)?',t)
    if not m or p=='?' or m[2] and m[3] not in SEASON:return ''
    who=WHO[m[1]]
    if m[5] in ('んだって','って') and m[1] in ('私','僕','俺'):return ''
    if m[1]+'も' in t:who='나도' if who=='내가' else who[:-1]+'도'
    if m[1]+'は' in t:who='나는' if who=='내가' else particle(who[:-1],'은','는')
    when=WHEN.get(m[2],'')+SEASON.get(m[3],{'先月':'지난달','先週':'지난주','今月':'이번 달','今週':'이번 주','去年':'작년','今年':'올해'}.get(m[3],''))
    if when=='올새 학기':when='올해 새 학기'
    place=PLACE.get(m[4],{'英会話':'영어 회화 수업','ピアノ教室':'피아노 학원','スイミング':'수영 수업'}.get(m[4],''))
    start=who+' '+when+'부터 '+place+('을 듣기 시작했' if place.endswith(' 수업') else '에 다니기 시작했')
    ending={'んだけど':'는데…','んですけど':'는데요…','んだよ':'어.','んだ':'어.','よ':'어.','の':'어.','':'어.',
            'んです':'어요.','んだって':'대.','って':'대.'}[m[5]]
    if m[6]:
        if not m[5]=='んだけど':return ''
        return start+'는데, 처음엔 '+(and_word(SUB[m[6]])+' '+SUB[m[7]] if m[7] else SUB[m[6]])+'…'
    return start+ending

def reception(t,p):
    m=re.fullmatch(r'(?:で|それで)?(?:('+PLACES+r')で)?(?:('+SUBS+r')(?:の)?)?('+EXAMS+r'|'+LESSONS+r')?(?:を)?(?:('+PLACES+r')で)?(受け.+)',t)
    if m and not (m[1] and m[4]):
        if p!='?' and m[5].endswith('の'):return ''
        base=SUB.get(m[2],'')
        loc=m[1] or m[4]
        at=PLACE[loc]+'에서 ' if loc else ''
        course=m[3] in LESSON or not m[3] and loc and base and m[5] in CLASS and m[5].startswith('受けて')
        if course and m[5] in CLASS:
            if m[3]=='個別指導':return ''
            lesson=((base+' ') if base else '')+LESSON.get(m[3],'수업')
            return at+obj(lesson)+' '+spoken(CLASS[m[5]],p)
        if m[3] in EXAM and m[3]!='受験' and m[5] in TRY:
            exam=((base+' ') if base else '')+EXAM[m[3]]
            return at+obj(exam)+' '+spoken(TRY[m[5]],p)
    m=re.fullmatch(r'(この|あの|その|同じ)('+SCHOOLS+r')を?(受ける|受けた|受けました|受けなかった|受けるの|受けない|受けるつもり|受けますか|受けましたか|受けるんですか|受けるんだよね|受けなかったんですか|受けないんですか|受けましたよね)',t)
    if m and (p=='?' or not m[3].endswith('の')):
        name={'この':'이','あの':'저','その':'그','同じ':'같은'}[m[1]]+' '+INSTITUTION[m[2]]
        form={'受けますか':'지원하실 거예요?','受けましたか':'지원하셨어요?','受けるんですか':'지원하시는 거예요?',
              '受けなかったんですか':'지원 안 하셨어요?','受けないんですか':'지원 안 하실 거예요?',
              '受けるんだよね':'지원할 거지?','受けましたよね':'지원하셨죠?','受ける':'지원할 거야.','受けた':'지원했어.','受けました':'지원했어요.','受けなかった':'지원하지 않았어.',
              '受けるの':'지원할 거야?','受けない':'지원 안 할 거야.','受けるつもり':'지원할 생각이야.'}[m[3]]
        return name+'에 '+spoken(form,p)
    return ''

def report(t,p):
    m=re.fullmatch(r'(?:で|それで)?('+SUBS+r')にする(わ|よ|ね|つもり|って|)(?:(?:とか|って)(?:言って|いって)?(?:する\2じゃないよ(?:みたいな)?|する\2じゃないでしょ))?',t)
    if m:
        sub=via(SUB[m[1]])
        if 'じゃない' in t:
            if p=='?' or m[2] not in ('わ','よ','ね'):return ''
            return '“'+sub+' 할게”라는데, 그렇게 간단한 일이 아니잖아.'
        return sub+' '+spoken({'わ':'할게.','よ':'할게.','ね':'할게.','つもり':'할 생각이야.','って':'한대.','':'할래.'}[m[2]],p)
    m=re.fullmatch(r'(?:で|それで)?(?:(塾|予備校|学校)に入ってから)?(多分|たぶん)?(あの|この|その)('+SCHOOLS+r')を?受ける(?:んだったら|なら)('+SUBS+r')の(?:方|ほう)がいいよ(?:って|と)(言われて教えてもらって|言われた|言われて|言ってた|言ってたんだ|言ってたよ|勧められた)',t)
    if m and p!='?':
        intro=PLACE[m[1]]+'에 다니기 시작한 뒤에 ' if m[1] else ''
        name={'この':'이','あの':'저','その':'그'}[m[3]]+' '+INSTITUTION[m[4]]
        pick=particle(SUB[m[5]],'이','가')
        return intro+('아마 ' if m[2] else '')+name+'에 지원하려면 '+pick+' 더 낫다고 '+{
            '言われて教えてもらって':'알려 줘서…','言われた':'들었어.','言われて':'들어서…','言ってた':'했어.',
            '言ってたんだ':'하더라고.','言ってたよ':'했어.','勧められた':'추천받았어.'}[m[6]]
    m=re.fullmatch(r'(?:しかも(?:さ|ね)?|それに|で)?('+SUBS+r')(?:の(?:試験|テスト))?を?受ける(?:ってことは|ということは)(\1の)?(塾|予備校)(?:とか)?(?:に|にも|も|へ)?(行かなきゃ|行かないと|通わなきゃ|通わないと)(?:いけない|いけなくなる|ならない)(?:ってことでしょ|ということでしょ|んでしょ|でしょ|んですよね|ってことだよね)',t)
    if m:
        if m[1] in ('生物','社会','情報','地学') and not m[2] and '試験' not in t:return ''
        subj=SUB[m[1]]
        lead='게다가 ' if t.startswith(('しかも','それに')) else ''
        teaching=(subj+' ' if m[2] else '')+PLACE[m[3]]
        return lead+subj+' 시험을 보려면 '+teaching+('도' if re.search('(?:塾|予備校)(?:とか)?に?も',t) else '에')+' 다녀야 한다는 '+('거죠?' if t.endswith('んですよね') else '거잖아?')
    m=re.fullmatch(r'(私|僕|俺)?(?:は|が)?(?:なんか|何か)?([1-9一二三四五六七八九])(つ|校|社|科目|教科)(?:ぐらい|くらい)(?:なら|は)?受けて(?:も)?(?:いいよ|いい|良い)(?:って|と)(?:言ってた|言っていた|言った)(?:はずなんだけど|はずなんですけど|はずだけど|んだよね|よね)',t)
    if m and p!='?':
        n=m[2]
        if not n.isdecimal():n=str('一二三四五六七八九'.index(n)+1)
        number=(dict(zip('123456789',('한','두','세','네','다섯','여섯','일곱','여덟','아홉')))[n] if not m[2].isdecimal() else n)
        who=('내가 ' if m[1] else '')
        if m[1] and m[1]+'は' in t:who='나는 '
        # Do not infer a school, employer or recipient from つ.
        portion=number+{'つ':' 개 정도는 괜찮다고','校':' 곳 정도는 지원해도 된다고','科目':' 과목 정도는 봐도 된다고',
            '教科':' 과목 정도는 봐도 된다고','社':' 군데 정도는 지원해도 된다고'}[m[3]]
        tail=' 했던 것 같은데' if 'はず' in t else ' 했잖아.'
        return who+portion+tail+('요…' if t.endswith('ですけど') else '…' if 'はず' in t else '')
    return ''

def resolve(src,terms=()):
    if not src or len(src)>88 or any(k in src for k,v in terms) or re.search(r'[\n<>／/\\「」『』【】\[\]]',src):return ''
    z=re.sub('[ 、,\t]','',unicodedata.normalize('NFKC',src.strip('… ')))
    pair=re.fullmatch(r'([^?!.。]+)[?？](増えたの|そう増えたの|うん|そう|そうだよ|そうですね)[。.!]?',z)
    if pair:
        lead=report(pair[1],'?')
        if lead.endswith('?'):
            answer={'増えたの':'늘었어.','そう増えたの':'응, 늘었어.','うん':'응.','そう':'응.','そうだよ':'맞아.','そうですね':'그렇죠.'}[pair[2]]
            return lead+' '+answer if number_ok(src,lead+answer) else ''
        return ''
    m=re.fullmatch(r'([^?!.。]+)([?!.。]?)',z)
    if not m:return ''
    t,p=m.groups()
    if t in ('一応目標とするちょっと上','一応目標にするちょっと上') and p!='?':
        return '일단 목표로 잡은 것보다 조금 위…'
    if t in ('もうその時点で全部','もうこの時点で全部','もうその時点で全て','その時点ですでに全部','もうその時点ですべて') and not p:
        return ('이때' if 'この' in t else '그때')+' 이미 전부…'
    if '受け' in t and 'から' in t:
        dated=re.fullmatch(r'(先月|先週|今月|今週|去年|今年|春|夏|秋|冬)から(.+)',t)
        if dated:
            value=reception(dated[2],p)
            if value and '受けて' in dated[2] and ('수업' in value or '강좌' in value or '강의' in value):
                start={'先月':'지난달','先週':'지난주','今月':'이번 달','今週':'이번 주','去年':'작년','今年':'올해',**SEASON}[dated[1]]
                return start+'부터 '+value if number_ok(src,value) else ''
    value=attend(t,p) or reception(t,p) or report(t,p)
    return value if value and number_ok(src,value) else ''

def scoped(src,ko):
    if ' 개 정도는 괜찮다고' not in ko or re.search('社|検査|病院|授業|診察|企業|医療|仕事|面接',src):return ko
    if re.match(r'(?:私|僕|俺)(?:なんか|何か)',src):ko=re.sub(r'^내가 ','나는 ',ko)
    return ko.replace(' 개 정도는 괜찮다고',' 군데 정도는 지원해도 된다고')
