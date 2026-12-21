"""Compositional commands and quoted questions.
The main verb of 帰れってこと？ is not an instruction to the viewer.
Match the whole turn, retaining the command's sign and the outer speech act.
No guessing addressees, agents, tense, politeness or what came after a cut."""
import re,unicodedata
from ja_quotation import _SAY,_ADVERB

_IMP={
 '継げ':'물려받으','全部継げ':'전부 물려받으','家業を継ぐな':'가업을 잇지 말','継ぐな':'물려받지 말','家を継げ':'집안을 이으','家業を継げ':'가업을 이으',
 '後を継げ':'뒤를 이으','跡を継げ':'뒤를 이으','店を継げ':'가게를 물려받으',
 '会社を継げ':'회사를 물려받으','同居しろ':'같이 살','一緒に住め':'같이 살','同居するな':'같이 살지 말','一緒に暮らせ':'같이 살',
 '一緒に行け':'같이 가','出ていけ':'나가','出て行け':'나가','出ろ':'나가','出てこい':'나오','出て来い':'나오',
 '来るな':'오지 말','くるな':'오지 말','帰ってこい':'돌아오','帰って来い':'돌아오',
 '黙れ':'입 다물','黙ってろ':'가만히 있으','ほっとけ':'그냥 두','放っておけ':'내버려 두',
 '言え':'말하','言うな':'말하지 말','話せ':'말하','答えろ':'대답하','返せ':'돌려주',
 '連れてこい':'데려오','連れて来い':'데려오','手を離せ':'손을 놓으','離れろ':'떨어지',
 'やれ':'하','しろ':'하','辞めろ':'그만두','止まれ':'멈추','やめろ':'그만하','起きろ':'일어나',
 '使え':'쓰','買え':'사','売れ':'팔','飲め':'마시','飲むな':'마시지 말',
 '払え':'내','逃げろ':'도망치','逃げるな':'도망치지 말','信じろ':'믿으','信じるな':'믿지 말',
 '教えろ':'알려 주','手伝え':'도와주','頑張れ':'힘내','聞け':'들으','急げ':'서두르',
 '読め':'읽으','座れ':'앉으','座りなさい':'앉으','帰れ':'돌아가','戻れ':'돌아오',
 '入れ':'들어가','忘れろ':'잊으','聞くな':'듣지 말','振り返るな':'뒤돌아보지 말',
 'ご飯を食べろ':'밥을 먹으','ご飯を食べなさい':'밥을 먹으','食べろ':'먹으','食え':'먹으',
 '食べなさい':'먹으','落ち着け':'진정하','気をつけろ':'조심하','早くしろ':'서두르',
 '待て':'기다리','待って':'기다리','休め':'쉬','休みなさい':'쉬','寝ろ':'자','寝なさい':'자',
 '片付けなさい':'치우','動け':'움직이','死ね':'죽으','やり直せ':'다시 하','やり直しなさい':'다시 하'
}
# Only unambiguous Korean stems. A bare request to "lend" or "give"
# requires perspective. It is deliberately absent.
for _ja,_ko in _SAY.items():
    if _ko.endswith('지 마'):_IMP.setdefault(_ja,_ko[:-1]+'말')
    elif _ko.endswith('해'):_IMP.setdefault(_ja,_ko[:-1]+'하')
    elif _ko in ('가','와','봐','일어나','자','돌아가'):_IMP.setdefault(_ja,{'봐':'보','와':'오'}.get(_ko,_ko))

_OPENER={'つまり':'그러니까 ','要するに':'결국 ','じゃあ':'그럼 ','じゃ':'그럼 ',
 'それとも':'아니면 ','もしかして':'혹시 ','結局':'결국 ','だったら':'그러면 ','だから':'그러니까 ',
 'それで':'그래서 ','ってことは':'그럼 ','え':'어, ','えっ':'어, ','何':'뭐, ','なに':'뭐, '}
_MOD={'単純に':'그냥 ','ただ':'그냥 ','とにかく':'아무튼 ','さっさと':'얼른 ',
 '自分で':'직접 ','一人で':'혼자 ','一緒に':'같이 ','今度は':'이번엔 ','絶対に':'절대 ',**_ADVERB}
_SUBJ={'私':'나','わたし':'나','俺':'나','僕':'나','ぼく':'나','私たち':'우리','私達':'우리',
 '俺ら':'우리','僕ら':'우리','こっち':'이쪽','僕たち':'우리','俺たち':'우리','俺達':'우리','僕達':'우리','あいつ':'걔','あの人':'그 사람','君':'너','あなた':'너'}
def pattern(d):
    return '|'.join(map(re.escape,sorted(d,key=len,reverse=True)))

_FRAME=re.compile('('+pattern(_OPENER)+')?(?:('+pattern(_SUBJ)+')(に|には|が|は|も))?('+pattern(_MOD)+')?'
    r'(.{1,14}?)(っていう|って言う|という|って|と)(話|意味|こと|事|わけ|訳|言いたい|言ってる|言っている|言った|言ってん|言う|言います|言いました|おっしゃる)'
    r'(で言った|で言ってる|で言っている|で言いました|で言ってます)?'
    r'(なの|かな|なのかな|なのか|だよね|だよ|だな|なんだね|でしょ|だったの|の|のか|んだ|んだよ|んだよね|ってこと|ってことなの|のかな|よね|よ|か|んですか|んです|んですよ|んですよね|です|ですか|なんですか|ですよね|ですよ|でしょうか|でしたか|でしたよ|でした)?')
def mark_subject(person,p,polite):
    if not person:return ''
    ko=_SUBJ[person]
    if polite:
        if ko=='너':return None
        ko={'우리':'저희','나':'저','걔':'그 사람'}.get(ko,ko)
    if p=='に':return ko+'한테 '
    if p=='には':return ko+'한테는 '
    if p=='も':return ko+'도 '
    if p=='が':return {'저':'제가 ','나':'내가 ','너':'네가 '}.get(ko,ko+('이 ' if ko[-1] in '람쪽' else '가 '))
    return ko+('은 ' if ko[-1] in '람쪽' else '는 ')

def quoted(t,q):
    m=_FRAME.fullmatch(t)
    if not m:return ''
    opening,person,p,adv,cmd,link,speech,meaning,end=m.groups()
    stem=_IMP.get(cmd)
    if not stem or cmd in ('入れ','聞くな','聞け','教えろ','返せ'):return ''
    end=end or ''
    noun=speech in ('話','意味','こと','事','訳','わけ')
    if noun:
        if link=='と' or not meaning and end in ('の','のか','のかな','んだよ','んだ','んだよね','んです','んですか','ってこと','ってことなの'):return ''
        if meaning and speech!='意味':return ''
    elif link not in ('と','って') or meaning:return ''
    if p=='が' and (meaning or not noun):return ''
    if person and p in ('は','も') and not noun:return ''
    if adv in ('今すぐ','すぐ','早く','さっさと','はやく') and cmd=='早くしろ':return ''
    if adv=='絶対に' and not stem.endswith(' 말'):return ''
    if adv=='一緒に' and (cmd.startswith('一緒に') or cmd=='同居しろ'):return ''
    polite=bool(re.search(r'ます|でした|です|でしょう|ました|おっしゃ',t))
    subj=mark_subject(person,p,polite)
    if subj is None:return ''
    pre=_OPENER.get(opening,'')+subj+_MOD.get(adv,'')
    inquiry=q or end.endswith('か') or end in ('なの','だったの','ってことなの','の') or opening=='それとも'
    if end in ('だよ','ですよ','でしたよ','んですよ','んだよ','よ') and inquiry:return ''
    if not noun or meaning:
        if end in ('なの','なのか','だよ','でしょ','だな','だったの','だよね','なのかな','でしょうか','ですよ','です','でしたか','でした'):return ''
        said=meaning or speech
        past=said.endswith(('言った','言いました'))
        if speech=='言いたい':
            if not inquiry and end not in ('んだ','んだよ','んです','んですよ'):return ''
            answer='말하고 싶은 거'+('예요' if polite else '야')
        elif end in ('ってこと','ってことなの'):
            answer='했다는 거야' if past else '한다는 거야'
        elif end in ('よね','よ'):
            if not past or polite:return ''
            answer='했지' if end=='よね' else '했어'
        elif end=='のかな':answer='한 걸까' if past else '하는 걸까'
        elif said.endswith('言う') and end not in ('の','のか','んだ','んだよ','んですか'):return ''
        elif said=='おっしゃる':answer='하시는 거예요'
        elif (not inquiry and not end and not past):return ''
        elif end in ('んだよね','んですよね','ですよね'):
            answer=('한 거' if past else '하는 거')+('죠' if polite else '지')
        elif end or meaning:
            answer=('한 거' if past else '하는 거')+('예요' if polite else '야')
        else:answer=('했어요' if polite else '했어') if past else ('해요' if polite else '해')
        return pre+stem+'라고 '+answer+('?' if inquiry or end in ('んだよね','んですよね','のかな','よね') else '.')
    if end in ('よね','よ'):return ''
    noun_ko='얘기' if speech=='話' else '뜻' if speech=='意味' else '거'
    if end in ('なのかな','かな'):
        tail='걸까' if noun_ko=='거' else noun_ko+'일까'
        return pre+stem+'라는 '+tail+'?'
    if end in ('だよね','でしょ','ですよね','なんだね'):
        tail=noun_ko+('죠' if polite else '지')
        return pre+stem+'라는 '+tail+('.' if end=='なんだね' and not q else '?')
    if end in ('だったの','でしたか','でしたよ','でした'):
        suffix=('였' if noun_ko=='얘기' else '이었')
        tail=('거였' if noun_ko=='거' else noun_ko+suffix)+('어요' if polite else '어')
        return pre+stem+'라는 '+tail+('?' if inquiry else '.')
    if end=='だな' and not q:return pre+stem+'라는 '+noun_ko+'구나.'
    if not end and not q and not opening and speech in ('わけ','訳','意味','話'):return ''
    suffix=('이에요' if polite else '이야') if noun_ko=='뜻' else ('예요' if polite else '야')
    if end=='でしょうか':
        return pre+stem+'라는 '+('걸까요' if noun_ko=='거' else noun_ko+'일까요')+'?'
    return pre+stem+'라는 '+noun_ko+suffix+('?' if inquiry else '.')

def resolve(src):
    if not src or len(src)>70 or re.search(r'[\d「」『』【】<>…／/\\A-Za-z!！\n]',src):return ''
    raw=unicodedata.normalize('NFKC',src)
    t=re.sub(r'[、, \t]','',raw)
    q=t.endswith('?')
    if re.search(r'(?:の|なの|だったの)[。.]$',t):return ''
    t=t[:-1] if q or t.endswith(('。','.')) else t
    if not t or re.search(r'[。.?]',t):return ''
    return quoted(t,q)
