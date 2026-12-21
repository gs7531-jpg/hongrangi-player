"""Keep the direction of everyday actions when Japanese omits the subject.
Only complete clauses are handled. A role is never inferred from a name,
an adjacent caption or the fact that the conversation has two speakers."""
import re

_PERSON={'母':'엄마','お母さん':'엄마','父':'아빠','お父さん':'아빠','親':'부모님','両親':'부모님',
         'お母様':'어머님','お父様':'아버님','家族':'가족','子ども':'아이','子供':'아이',
         '子供たち':'애들','子どもたち':'애들','先生':'선생님','弟':'남동생','妹':'여동생',
         '友達':'친구','友だち':'친구','みんな':'다들','皆':'다들','皆さん':'여러분','みなさん':'여러분',
         '人':'남','他の人':'다른 사람','ほかの人':'다른 사람','周り':'주위 사람들','周りの人':'주위 사람들',
         '私':'나','わたし':'나','僕':'나','ぼく':'나','俺':'나','君':'너','きみ':'너','お前':'너',
         'あの人':'그 사람','彼':'그 사람','彼女':'그 사람','誰':'누구','だれ':'누구'}
_PARTY='(?:'+'|'.join(sorted(_PERSON,key=len,reverse=True))+')'
_ADVERB={'もう':'이제','これ以上':'더는','これからは':'앞으로는','もうこれ以上':'더 이상','あまり':'너무',
 'あんまり':'너무','そんなに':'그렇게','あんなに':'그렇게','こんなに':'이렇게','これから':'앞으로','できれば':'되도록',
 '余計な':'괜한','あれだけ':'그렇게나','いつも':'늘','また':'또','絶対に':'절대','絶対':'절대','もう二度と':'다시는'}
_ADV='(?:'+'|'.join(sorted(_ADVERB,key=len,reverse=True))+')'
_WORRY=re.compile(r'(?P<adv>'+_ADV+r')?(?:(?P<person>'+_PARTY+r')(?P<part>にも|には|に|を))?(?P<adv2>'+_ADV+r')?(?P<act>心配(?:を)?(?:かけ|掛け)|しんぱい(?:を)?かけ|ご心配(?:を)?(?:おかけ|かけ|掛け)|心配させ|迷惑(?:を)?(?:かけ|掛け)|ご迷惑(?:を)?(?:おかけ|かけ|掛け)|困らせ|悲しませ|泣かせ|待たせ|無理(?:を)?させ|がっかりさせ|怒らせ|驚かせ|苦しめ|傷つけ|嫌な思い(?:を)?させ)(?P<end>して申し訳ありません|してすみません|たくない|たくはない|たくなかった|たくありません|ないで|ないでください|ないでほしい|てごめん|ちゃってごめん|てすみません|て申し訳ありません|てしまってごめん|ちゃった|てしまった|てしまいました|ちまった|た)(?P<tail>んだ|んですよ|んです|から|し|ね|だよ|んだよね|の|な|よ|んだよ|です|よね|からね|だけ|なあ|なぁ)?')
def burden(t,q):
    """心配する has a different agent from 心配をかける and 心配させる."""
    if q:return ''
    m=_WORRY.fullmatch(t)
    if not m:return ''
    if m['adv'] and m['adv2']:return ''
    a,person,part,act,end,tail=(m[k] for k in ('adv','person','part','act','end','tail'))
    a=a or m['adv2']
    act=act.replace('しんぱい','心配').replace('掛け','かけ').replace('を','').removeprefix('ご').replace('おかけ','かけ')
    if end.startswith('して'):
        if not 'おかけ' in m['act']:return ''
        end=end[1:]
    indirect=act in ('心配かけ','迷惑かけ','無理させ','嫌な思いさせ')
    if person and (part=='を')==indirect:return ''
    if tail in ('よね','の','んです') and end=='ないで':return ''
    if person in ('誰','だれ') and end=='ないでほしい':return ''
    if person in ('誰','だれ') and (part!='にも' or 'ない' not in end and 'ません' not in end):return ''
    if end=='た' and tail not in ('よ','んだ','んです','ね','んだよ','んだよね'):return ''
    if tail in ('だけ','だよ') or (a=='余計な' and act not in ('心配かけ','心配させ')):return ''
    polite='す' in end+str(tail) or 'さい' in end or 'ません' in end
    if tail in ('な','なぁ','なあ') and 'った' not in end and 'ごめん' not in end:return ''
    if a in ('絶対に','絶対','もう二度と') and 'ない' not in end and 'ません' not in end:return ''
    if person in ('母','父') and polite:
        who={'母':'어머니','父':'아버지'}[person]
    elif person and _PERSON[person]=='나' and polite:who='저'
    else:who=_PERSON.get(person,'')
    if who=='다들':who='모두'
    if who:
        if part=='を':
            if who in ('나','너','저'):who={'나':'날','너':'널','저':'절'}[who]
            else:who+=('을' if (ord(who[-1])-44032)%28 else '를')
        else:
            who+=('께' if polite and who in ('부모님','아버지','어머니','선생님','아버님','어머님') else '한테')+{'には':'는','にも':'도','に':''}[part]
    prefix=(' '.join(w for w in (who,_ADVERB.get(a)) if w)+' ').lstrip()
    verb,connected={'心配かけ':('걱정 끼치','걱정 끼쳐'),'心配させ':('걱정시키','걱정시켜'),
      '迷惑かけ':('폐를 끼치','폐를 끼쳐'),'無理させ':('무리시키','무리시켜'),'嫌な思いさせ':('불쾌하게 하','불쾌하게 해'),
      '困らせ':('곤란하게 하','곤란하게 해'),'悲しませ':('슬프게 하','슬프게 해'),'泣かせ':('울리','울려'),
      '待たせ':('기다리게 하','기다리게 해'),'がっかりさせ':('실망시키','실망시켜'),'怒らせ':('화나게 하','화나게 해'),
      '驚かせ':('놀라게 하','놀라게 해'),'苦しめ':('괴롭히','괴롭혀'),'傷つけ':('상처 주','상처 줘')}[act]
    if end.startswith('たく'):
        core=prefix+verb+('고 싶진 않' if 'は' in end else '고 싶지 않')
        if 'かった' in end:core+='았'
        if tail in ('から','からね'):return core+'아서…'
        if tail=='し':return core+'고…'
        if tail in ('んだよね','よね'):return core+'거든.'
        return core+('아요.' if polite else '아.')
    if end.startswith('ないで'):
        if end=='ないでほしい':return prefix+verb+'지 않았으면 '+('좋겠어요.' if polite else '좋겠어.')
        return prefix+verb+'지 '+('마세요.' if polite else '마.')
    if 'ごめん' in end or 'すみません' in end or '申し訳' in end:
        if tail not in (None,'な','ね','よ'):return ''
        return prefix+connected+'서 '+('죄송합니다.' if '申し訳' in end else '죄송해요.' if polite else '미안해.')
    if end=='た' or 'った' in end or 'ました' in end:
        if tail in ('し','から','からね'):return ''
        if end=='た':
            word=connected[:-1]+chr(ord(connected[-1])+20)
            return prefix+word+('어요.' if polite else '네.' if tail in ('ね','んだよね') else '어.')
        return prefix+connected+(' 버렸어요.' if polite else ' 버렸네.' if tail in ('ね','な','なぁ','なあ') else ' 버렸어.')
    return ''

_OBJECT={'本':'책','漫画':'만화책','マンガ':'만화책','小説':'소설책','雑誌':'잡지','CD':'CD','DVD':'DVD',
  'お金':'돈','金':'돈','現金':'현금','傘':'우산','鍵':'열쇠','かぎ':'열쇠','カギ':'열쇠','車':'차','自転車':'자전거',
  'カメラ':'카메라','パソコン':'컴퓨터','携帯':'휴대폰','スマホ':'휴대폰','充電器':'충전기','ノート':'공책',
  '辞書':'사전','服':'옷','ペン':'펜','ボールペン':'볼펜','上着':'겉옷','帽子':'모자','時計':'시계','ゲーム':'게임',
  '道具':'도구','財布':'지갑','鞄':'가방','かばん':'가방','カバン':'가방','資料':'자료','靴':'신발'}
_DATE={'前に':'전에','前':'전에','こないだ':'저번에','この前':'저번에','この間':'저번에','先日':'얼마 전에','さっき':'아까',
       '昨日':'어제','先週':'지난주에','先月':'지난달에','去年':'작년에','一昨日':'그저께','おととい':'그저께','以前':'전에','以前に':'전에'}
_RETURN=re.compile(r'(?P<date>'+ '|'.join(_DATE)+r')?(?P<dir>借りた|かりた|借りていた|借りてた|貸した|かした|貸していた|貸してた)(?P<what>'+ '|'.join(_OBJECT)+
                   r')(?P<case>は|を|が|って)?(?P<still>まだ|もう|とっくに)?(?P<v>返し|返せ|返して|返してい|返してもらって|返してもらってい|返してくれて|返してくれてい|返ってきて|返ってきてい|返って来て|返って来てい|返ってこ|返してくれ|返してもらえ|返してもらっ|返ってき|返って来)(?P<neg>た|てる|ていた|ない|なかった|ません|ませんでした|ました)(?P<end>よね|よ|ね|でしょ|でしょね|ですよね|んだ|んだけど|んだよ|んだよね|んです|んですか|の|っけ|かな|よな|か)?')
def repayment(t,q):
    m=_RETURN.fullmatch(t)
    if not m:return ''
    date,role,what,case,still,v,neg,end=m.groups()
    owed=role.startswith(('借','かり'))
    cash=what in ('金','お金','現金')
    v=v.replace('来','き')
    active=v in ('返し','返せ','返して','返してい')
    if active!=owed or owed and case=='が':return ''
    if not owed and case=='を' and 'もら' not in v and 'くれ' not in v:return ''
    minus=neg not in ('た','ました','てる','ていた')
    if still in ('もう','とっくに') and minus or still=='まだ' and not minus:return ''
    if minus and v in ('返し','返してもらっ','返ってき') or not minus and v not in ('返し','返せ','返してもらっ','返ってき','返してくれ','返してもらえ'):return ''
    if neg in ('てる','ていた') or v=='返してもらっ' and neg=='ました':return ''
    if minus and v in ('返して','返してもらって','返ってきて','返してくれて') and 'ませ' in neg:return ''
    if v in ('返してくれ','返してもらえ') and neg in ('ない','ません') and q:return ''
    if end in ('でしょね',) or v in ('返ってきて','返ってきてい') and neg in ('なかった','ませんでした') and end in ('の','んですか'):return ''
    polite='ま' in neg or 'です' in (end or '')
    topic=(_DATE[date]+' ' if date else '')+('빌린 ' if owed else '빌려준 ')+_OBJECT[what]+', '
    adv={'まだ':'아직 ','もう':'벌써 ','とっくに':'진작 '}.get(still,'')
    ability=v in ('返せ','返してもらえ')
    if owed:
        action='갚' if cash else '돌려주'
    elif v.startswith('返って'):
        action='돌아오'
    elif 'くれ' in v:action='갚아 주' if cash else '돌려주'
    else:action='돌려받'
    if minus:
        if action=='돌려받':past='돌려받지 못했'
        else:past=('못 ' if ability else '안 ')+{'돌려주':'돌려줬','돌아오':'돌아왔','갚':'갚았','갚아 주':'갚아 줬'}[action]
    else:
        if ability:return ''
        past={'돌려주':'돌려줬','돌려받':'돌려받았','돌아오':'돌아왔','갚':'갚았','갚아 주':'갚아 줬'}[action]
    if end in ('よね','ですよね','でしょ','よな'):suffix='죠?' if polite else '지?'
    elif end=='っけ':suffix='던가요?' if polite else '던가?'
    elif end=='かな':suffix='을까?'
    elif end=='んだけど':suffix='는데…'
    elif end=='ね':suffix='네요.' if polite else '네.'
    elif q or end in ('か','んですか'):suffix='어요?' if polite else '어?'
    elif end in ('んだよね','んだよ'):suffix='거든.'
    else:suffix='어요.' if polite else '어.'
    return topic+adv+past+suffix

def resolve(src):
    if not src or len(src)>60 or re.search(r'[/／…「」『』\d{}【】\n<>]',src):return ''
    q=bool(re.search('[？?][。!！]*$',src))
    t=re.sub('[ 　、,]','',src).rstrip('。!！?？')
    if re.search('[?？!。！]',t):return ''
    return burden(t,q) or repayment(t,q)
