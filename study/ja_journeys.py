"""Short causal chains in spontaneous travel talk.
Subject / route / driver and the activity after the ride are parsed
independently. The second person's action must not inherit the driver.
"""
import re
from ja_embedded_modal import full
from ja_review_motion import _PEOPLE,_SELF,_TRIP,_WHO,role,keys

_ACTION={
    '飲み':'마시','食べ':'먹','試飲し':'시음하','試食し':'시식하','買い':'사',
    '寝':'자','写真を撮り':'사진을 찍','写真撮り':'사진을 찍','遊び':'놀','撮影し':'촬영하',
    '観光し':'관광하','見':'보','笑い':'웃','話し':'얘기하','練習し':'연습하',
    '撮り':'찍','歌い':'노래하','歩き':'걷','使い':'쓰','読み':'읽','質問し':'질문하','泳ぎ':'수영하','買い物し':'쇼핑하','踊り':'춤추'}
_PLACES={'現地':'현지','会場':'행사장','お店':'가게','店':'가게','市場':'시장','観光地':'관광지',
   '酒蔵':'양조장','ワイナリー':'와이너리','工場':'공장','ビール工場':'맥주 공장','試飲会':'시음회',
   'レストラン':'식당','海':'바다','居酒屋':'이자카야','実家':'본가','旅行':'여행','温泉':'온천',
   '飲み会':'술자리','友達の家':'친구 집','お祭り':'축제','イベント':'행사','道の駅':'도로 휴게소',
   'ビーチ':'해변','動物園':'동물원','水族館':'수족관','遊園地':'놀이공원','美術館':'미술관',
   'ライブ':'공연','カラオケ':'노래방','映画館':'영화관','公園':'공원','地元':'고향','デパート':'백화점'}
_KOREAN={'思いっきり':'실컷 ','好きなだけ':'마음껏 ','たくさん':'잔뜩 ','ずっと':'계속 ','めっちゃ':'엄청 '}
def result_clause(t):
    m=re.fullmatch('(?:('+_WHO+r')(は|が|も)?)?(?:('+keys(_PLACES)+r')(とか|なんか)?(?:に|へ)?(行っても|行くと|行ったら|行った時も|行って|行ったときも|行く時も|行くときも))?(?:('+_WHO+r')(は|が|も)?)?(思いっきり|好きなだけ|たくさん|ずっと|めっちゃ)?('+keys(_ACTION)+r')まく(る|った|ってる|っている|ってた|っていた)(みたいな|みたいな感じ|んだよね|んだ|んだよ|の|よ|ね|んですよ|んですよね|んです)?',t)
    if not m:return ''
    who1,c1,place,focus,motion,who2,c2,adverb,action,asp,ending=m.groups()
    if who1 and who2:return ''
    who=who1 or who2
    if ending in ('んですよ','んですよね','んです') or who=='俺' and ending=='の':return ''
    if who and not (c1 or c2) and not place and who not in _SELF:return ''
    def topic(w,particle):
        if particle=='が':return role(w)
        if w in _SELF:return '나도 ' if particle=='も' else '난 '
        kr=_PEOPLE[w][0]
        return kr+('도 ' if particle=='も' else '은 ' if (ord(kr[-1])-44032)%28 else '는 ')
    before=topic(who1,c1) if who1 else ''
    after=topic(who2,c2) if who2 else ''
    if place:
        noun=_PLACES[place]
        postfix=(' 같은 걸 ' if focus else '을 ') if place=='旅行' else ' 같은 데 ' if focus else '에 '
        where=noun+postfix+{'行っても':'가도 ','行くと':'가면 ','行ったら':'가면 ','行って':'가서 ',
            '行った時も':'갔을 때도 ','行ったときも':'갔을 때도 ','行く時も':'갈 때도 ','行くときも':'갈 때도 '}[motion]
    else:where=''
    mood=_KOREAN.get(adverb) or ('실컷 ' if action not in ('使い','笑い','歩き','質問し') else '엄청 ')
    stem=_ACTION[action]
    natural={'마시':'마셔','먹':'먹어','사':'사','놀':'놀아','자':'자','사진을 찍':'사진을 찍어','찍':'찍어','걷':'걸어',
             '읽':'읽어','춤추':'춤춰','보':'봐','웃':'웃어','쓰':'써'}
    say=natural.get(stem,stem[:-1]+'해')
    past=asp in ('った','ってた','っていた')
    if past and motion in ('行くと','行ったら'):return ''
    informal=ending in ('みたいな','みたいな感じ')
    if asp.startswith('って') and not past and not informal:
        conclusion=stem+('고 있거든.' if ending=='んだよね' else '고 있어.')
    elif past:
        if asp in ('ってた','っていた'):conclusion=stem+'고 있었'
        else:conclusion=say[:-1]+chr(ord(say[-1])+20)
        conclusion+='지, 뭐.' if informal else '거든.' if ending=='んだよね' else '어.'
    elif informal:
        # みたいな here can also mark a guess about someone else.
        # In that case it does not mark a speaker's own experience.
        if who not in _SELF:return ''
        conclusion=('노' if stem=='놀' else stem)+'는 거지.'
    elif ending in ('んだ','んだよ','んだよね'):conclusion=stem+'거든.'
    else:conclusion=say+'.'
    if informal and who not in _SELF:return ''
    return before+where+after+mood+conclusion

def drive_cause(t,p):
    if p=='?':return ''
    m=re.fullmatch(r'(?:('+_WHO+r')が)?('+keys(_TRIP)+r')?(?:('+_WHO+r')が)?運転(?:を)?して(くれてて|くれていて|くれてるから|くれているから|くれたから|くれるから|くれたんで|くれて)(だから|それで|おかげで)?(.+)',t)
    if not m:return ''
    who1,trip,who2,kind,why,tail=m.groups()
    if who1 and who2 or (who1 or who2) in _SELF or not trip and not (who1 or who2):return ''
    if why=='おかげで' or (who1 or who2) and any(tail.startswith((who1 or who2)+z) for z in 'はがも'):return ''
    if kind.startswith('くれた') and 'った' not in tail and 'ってた' not in tail:return ''
    result=result_clause(tail)
    if not result:return ''
    driver=role(who1 or who2)
    route=_TRIP[trip]+' ' if trip else ''
    reason='운전해 줘서' if kind in ('くれたから','くれたんで','くれて') else '운전해 주니까'
    return driver+route+reason+' '+result

def request_drive(t,p):
    m=re.fullmatch(r'(?:('+keys(_SELF)+r')(が|は)?)?(?:自分の|うちの)?車(?:を)?出す(?:から|ので)(?:さ|ね)?(帰り|行き)(だけは|だけ|くらい|は)(?:ちょっと|少し)?運転(?:を)?(?:代わって|替わって|かわって|して)(くれないかな|くれない|くれる|くれませんか|もらえますか|もらえないかな|ほしい|ほしいんだけど)',t)
    if not m:return ''
    who,mark,leg,limit,request=m.groups()
    formal=request.endswith('か')
    if not formal and p!='?' and request in ('くれない','くれる'):return ''
    if not formal and request.startswith('ほしい') and p=='?':return ''
    if formal and who=='俺':return ''
    lead=role(who,formal)
    if mark=='は':lead='전 ' if formal else '난 '
    route='돌아올 때' if leg=='帰り' else '갈 때'
    focus={'だけは':'만은','だけ':'만','くらい':' 정도는','は':'는'}[limit]
    end='운전 좀 해 주시겠어요?' if formal else '운전 좀 해 줬으면 좋겠어.' if request=='ほしい' else '운전 좀 해 줬으면 좋겠는데…' if request=='ほしいんだけど' else '운전 좀 해 줄래?'
    return lead+'차를 가져갈 테니까 '+route+focus+' '+end

def resolve(src):
    if not src or not ('まく' in src or '車' in src and '運転' in src):return ''
    f=full(src)
    if not f:return ''
    t,p=f
    return request_drive(t,p) or drive_cause(t,p) or (result_clause(t) if p!='?' else '')
