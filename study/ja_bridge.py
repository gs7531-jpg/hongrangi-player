"""Case, request and polarity across subtitle boundaries. Do not combine
timestamps or modify the source track, a user glossary or a saved pair."""
import re

# A verb in 〜なければ なりません has an affirmative obligation.
# Conversely 〜ては いけません forbids the very same action.
MUST=re.compile(r'(?:なければ|なくては|ないと)(?:ならない|なりません|いけない|いけません)(?:んです|のです|ってこと|の|んだ|です)?(?:か|よ|ね)?[。?？!！]*$')
BAN=re.compile(r'(?:[てで]は|ちゃ|じゃ)(?:いけ(?:ない|ません)|ならない|なりません|だめ|ダメ|駄目)(?:んです|です|の|だ|だよ|ですぞ|ですよ|だぞ|よ|ね|ぞ|よね|ですか)?[。?？!！]*$')
def intention(src,t):
    """Empty for unrelated forms, or the expected polarity and its proof."""
    if 'しない' in src and src.endswith(('?','？')):
        from ja_interests import invite_ok
        if invite_ok(src,t):return '권유',True
    if MUST.search(src):
        k=t.replace(' ','')
        positive=re.search(r'(?:야(?:겠|지|죠|만|해|할|했|됩|되|돼|하|합|한다|한대|될)|필요(?:가)?있|지않으면안|지않고는안|안[가-힣]{1,9}면안)',k)
        wrong=re.search(r'(?:야(?:할|한|[하되]는)(?:필요(?:가)?없|건아니|것은아니)|지말아야|(?:하지않아도|안해도)돼|면안(?:되|돼|됩))',k)
        double=re.search(r'지않으면안|지않고는안|안[가-힣]{1,9}면안',k)
        if re.search(r'(?:^|\s)안 [가-힣]{1,8}야|지 않[아어]야|지 말아야',t):return '의무',False
        return '의무',bool(positive and (not wrong or double))
    if BAN.search(src):
        k=t.replace(' ','')
        return '금지',bool(re.search('(?:면|선|서는|도|면절대|서|게)안(?:돼|되|된|됩|될|될까)|지마|지말|지않아야|금지|해서는안',k))
    return '',False

def clean(s):
    return s.strip().rstrip('.,、… ').strip()

def acc(t):
    return '을' if (ord(t[-1])-44032)%28 else '를'

def echo(l,r,t):
    # A declarative の。 remains declarative. An unpunctuated, bare
    # repetition directly following 〜たんだよ is a confirmation question.
    if not r.endswith('たの') or not t.endswith('.') or '…' in t:return
    v=re.sub('^お(?=引っ越し)','',r[:-1]).replace('引っ越しした','引っ越した')
    if (re.fullmatch(r'(?:引っ越した|引越した|帰ってきた|戻ってきた|結婚した|合格した|辞めた|終わった|着いた|買った|決まった|来た|帰った|食べた|出かけた|行った)',v)
            and re.search(re.escape(v)+r'(?:んだ(?:よ|けど)?|のよ|よ)[。！!]*$',l)):
        return t[:-1]+'?'

def required(left,right,a):
    if not left.endswith(('なければ','なくては','ないと')):return
    match=re.fullmatch(r'(ならない|いけない|なりません|いけません)(ってこと|んですか|のですか|の|か|よ|ね|ですか)?([？?。!]*)',right)
    if not match:return
    stem=re.fullmatch(r'(.{0,53}?[가-힣]야)(?:만)? ?(?:지|겠다|겠네|겠어|죠|겠어요|지요|해|해요|돼|돼요|합니다|하네|될 텐데|하는데|할 텐데|하는|겠는데)?',a)
    if not stem or '말아야' in a or '않아야' in a:return
    polite='ません' in match[1] or 'です' in right
    question=match[2] in ('か','ですか','んですか','のですか') or bool(re.search('[?？]',match[3]))
    if match[2]=='ってこと':k='한다는 거야' + ('?' if question else '.')
    elif question:k='하나요?' if polite else '해?'
    elif match[2]=='よ':k='해요.' if polite else '해.'
    elif match[2]=='ね':k='하네요.' if polite else '하네.'
    else:k='합니다.' if polite else '해.'
    return stem[1],k

def request(left,right,a):
    # Restrict the second cue to a bare auxiliary, never to a new noun
    # phrase which may describe receiving an object.
    if not left.endswith(('て','で')) or left.endswith(('なくて','ないで','まで','ので','くて','だけで')):return
    if not re.search('[ぁ-ヶ一-龥]',left[:-1]) or '받' in a and not re.search('受け|もら',left):return
    if not re.fullmatch(r'(?:くれる|くれない|もらえる|もらえない|もらえますか|もらえませんか|いただけますか|いただけませんか|(?:(?:もら|貰)って|いただいて)(?:も)?(?:良い|いい|よろしい)(?:ですか|かな|かしら|でしょうか)?)[。?？]*',right):return
    if not re.search('か[。?？]*$|[?？]$|(?:いい|良い)かな$',right):return
    if re.search('てくれ|てもら|すみません|たくて|ないで|貸して|借りて|渡されて|くれて',left):return
    a=re.sub(' ?(?:ください|주십시오|주세요|주실래요|주실래|주시겠어요|줄래|주겠어|줄래요|주시죠|줘요|줘)$','',a)
    # Only use a real Korean connective e.g. 읽어, 해, 와, 써, 기다려.
    if not re.search('[아어여해봐춰꿔워쳐겨려와내켜셔펴써져혀둬줘]$',a):return
    if re.search('받아야|안 |없어$|같아$|있어$|싫어$|(?:지|해) 말|게 해$|왔어$|했어$|졌어$|됐어$|싶어$|않아$|주시|줘$',a):return
    if 'いただ' in right or 'ません' in right:ending='주실 수 있을까요?'
    elif re.search('ます|です|でしょう',right):ending='주실 수 있나요?'
    elif re.search('かな|かしら',right):ending='줄 수 있을까?'
    else:ending='줄래?'
    return a,ending

def optional(left,right,a):
    if not left.endswith(('なくて','なくても')):return
    if not re.fullmatch(r'(?:いい|良い|大丈夫)(?:って言った(?:でしょ|よね)|んですか|ですか|からね|ですよ|よ|の|です|ですから)?[。?？!！]*',right):return
    # Only action verbs. 〜じゃなくて, high/low and adjective clauses
    # are different constructions and must not inherit this reading.
    m=re.search('(来|行か|帰ら|戻ら|待た|買わ|使わ|急が|食べ|飲ま|読ま|書か|払わ|言わ|話さ|見|し)なくても?$',left)
    if not m or 'じゃなくて' in left or 'ないで' in left:return
    lex={'来':('와','오','오셔'),'行か':('가',),'帰ら':('돌아가','돌아와','가','돌아오'),'戻ら':('돌아가','돌아와','돌아오'),
         '待た':('기다려','기다리'),'買わ':('사',),'使わ':('써','쓰'),'急が':('서둘러','서두르'),
         '食べ':('먹어','먹'),'飲ま':('마셔','마시','먹어','먹'),'読ま':('읽어','읽'),'書か':('써','쓰','적어','적'),
         '払わ':('내','지불해','지불하'),'言わ':('말해','말하','말','얘기해','얘기하','하','해'),'話さ':('말해','말하','얘기해','얘기하'),
         '見':('봐','보'),'し':('해','하')}
    if m[1]=='行か':a=re.sub(r'안 ?가지고$','안 가서',a)
    verbs=lex[m[1]]
    v='|'.join(sorted(verbs,key=len,reverse=True))
    # Keep the verb if a natural subordinate was already produced.
    if re.search('지 않아도(?: 돼(?:요)?)?$',a):base=re.sub(' 돼(?:요)?$','',a)
    else:
        match=re.fullmatch(r'(.*?)(?:안 ?('+v+')(?:서요?|도|서|고|가지고|도 돼요?|서요|고서)?|('+v+')지 않(?:아서|고|아도|아요|아))',a)
        if not match:return
        prefix=match[1]
        if '안 ' in prefix:return
        root=match[2] or match[3]
        if root.startswith('돌아오'):final='돌아와'
        elif root=='먹':final='먹어'
        elif root=='적':final='적어'
        elif root in ('얘기하','얘기해'):final='얘기해'
        elif root in ('지불해','지불하'):final='지불해'
        else:final=verbs[0]
        if m[1] in ('言わ','話さ') and prefix.endswith(('말도 ','말을 ','말 ')):final='해'
        base=prefix+'안 '+final+'도'
    if 'って言った' in right:k='된다고 했잖아.' if 'でしょ' in right else '된다고 했지?'
    elif 'ですか' in right or '？' in right or '?' in right:k='되나요?' if 'です' in right else '돼?'
    elif 'からね' in right:k='돼.'
    else:k='돼요.' if 'です' in right else '돼.'
    return base,k

def adjust(left,right,terms=()):
    """Return whether Korean changed. Both cues remain individually seekable."""
    if not 0<=right[0]-left[1]<=850:return False
    from ja_scenes import fix_pair
    if fix_pair(left,right,terms):return True
    l,r=left[2].strip(),right[2].strip()
    p,k=left[3],right[3]
    if not (l and r and p and k) or len(l)+len(r)>102:return False
    if any(t in l+r for t in (' ／ ','\n','「','」','“','”','『','』','《','》','♪','[')) or '– ' in p+k:return False
    if any(key in l+r for key,_ in terms):return False
    front='[일부 청취 불명] …' if p.startswith('[일부 청취 불명] …') and l.startswith('…') else ''
    if '[' in p[len(front):] or ('[' in k and k!='[부정 표현 확인 필요]'):return False
    if not front and 0<=right[0]-left[1]<=230 and not l.endswith(('。','?','!','？','！')):
        lead=re.fullmatch(r'もう(この|その|あの)時点で(?:既に|すでに)?(全部|すべて|全て)',l.replace('、',''))
        last=re.fullmatch(r'(使い切っ|使いきっ|食べきっ|食べ切っ|飲み切っ|飲みきっ|売り切っ|売りきっ)て(?:い)?るんだけど(みたいな|みた)?[。…]?',r.replace('、',''))
        if lead and last:
            where={'使':'써','飲':'마셔','食':'먹어','売':'팔아'}[last[1][0]]
            lhs=('이때' if lead[1]=='この' else '그때')+' 이미 전부…'
            rhs=where+' 버린 거나 마찬가지잖아.' if last[2]=='みたいな' else where+' 버린 셈인데…' if last[2] else where+' 버렸는데…'
            if p!=lhs or k!=rhs:
                left[3]=lhs;right[3]=rhs
                return True
            return False
    adjusted=echo(l,r,k)
    if adjusted and right[0]-left[1]<=690 and not front:
        right[3]=adjusted
        return True
    if l.endswith(('。','?','？','!','！','ね','よ')) or p.endswith(('?','!')):return False
    l=l.strip('… 、,')
    if not l or not re.search('[가-힣]',p):return False
    if re.match(r'(?:はい|あの、|そうですね|いや、|でも、|ところで|ですか[?？]|いいえ|うん)',r):return False
    a=clean(p[len(front):].replace('\n',' '))
    b=k.replace('\n',' ')
    pair=None
    if not front:
        from ja_turns import agent,spoken_lead
        pair=spoken_lead(l,r,a,b) or required(l,r,a) or request(l,r,a) or optional(l,r,a) or agent(l,r,a,b)
    if not pair and not front and re.fullmatch(r'(?:きのう|昨日|今日|明日|今朝|さっき|今度|この前)',l):
        from ja_turns import speak,time_shift
        if (re.fullmatch('어제|오늘|내일|오늘 아침|아까|다음에|지난번에',a) and
                not r.startswith(('昨日','今日','明日','今朝','今度','この前','さっき')) and
                (speak(r) or time_shift(l+r)) and
                re.search('빌렸|빌려|일찍|늦게|일어|나섰|나가',b) and
                not re.search('겠죠|아니|못 |없',b)):
            pair=(a,b)
    if pair:
        a,b=pair
    elif k.startswith('[') or re.match('もら|貰|いただ|くれ|くんない',r):return False
    elif (l.endswith('に') and re.match(r'^(?:お?会[えいうわっ]|逢[えいうわっ])',r)
            and re.match(r'^(?:못 |안 |다시 )?(?:만[나났날난납]|뵙|뵐|뵈|뵀|뵌|뵤)',b)):
        # Japanese uses a dative whereas Korean normally takes an object.
        obj=re.fullmatch(r'(.+[가-힣]|[가-힣])(?:에게|한테|께|을|를)',a)
        if not obj:return False
        a=obj[1]+acc(obj[1])
        if r.startswith('お会い') and a.endswith(('님을','분을')):b=re.sub('^만났습니다','뵈었습니다',b)
    elif front:return False
    elif (re.search('に$',l) and re.search(r'^(?:お金|本|自転車|車|傘|鍵|ペン|携帯|電話|服|財布|バッグ|鞄|パソコン)を(?:貸して(?:もら|貰)|借り)',r)
            and re.match('^.+빌[렸린려리릴]',b)):
        a=re.sub('(?:한테|에게|께)$',lambda m:m[0]+'서',a)
    elif re.search(r'(?:\d|[一二三四五六七八九十])人で$',l) and re.search('(?:이서|끼리|혼자서|함께|명이|둘이|셋이|넷이)$',a) and re.match(r'^(?:[0-9一二三四五六七八九十]+分(?:間)?)?(?:待|出かけ|遊|見|歩|来|食べ|行|帰|過ご|泊|働|買|作|読|乗|飲|訪|走|暮|住)',r):
        pass
    elif l.endswith('ことが') and re.fullmatch(r'(?:まあ|まず)?(?:そもそも)?(?:かなり|すごく|とても|すごい)?少ない(?:です|んです|んだ)?[。]*',r) and re.search(r'(?:일이|게|경우가|기회가)$',a):
        if re.search(r'는 게$',a):a=a[:-1]+'일이'
        if a.endswith('일이'):
            b=b.replace('아주 적어','아주 드물어').replace('적어','드물어')
    elif l.endswith('とは') and re.match(r'^(?:言ってない|言っていない|言わなかった|言ってません)',r) and a.endswith('라니'):
        a=a[:-2]+'라고는'
        b=re.sub(r'^말 안 했어','안 했어',b)
    elif ('一度も' in l and re.search('たこと(?:が|は)ない',r)
            and re.search('적이? 없',b) and '한 번이라도' in a):
        a=a.replace('한 번이라도','한 번도')
        if l.endswith('に') and r.startswith('行っ'):a=re.sub('해외로$','해외에',a)
        b=b.replace('가본 적','가 본 적')
    elif (re.search(r'(?:(?:[をがにではへとも]|までに|まで|については|絶対に|もう|ちょっと|よかったら))$',l)
            and re.match('^[가-힣0-9]',b)
            and not re.search(r'(?:かも|だが|けれども|ですが|なので|けど|でも|それは|とは|のに)$',l)
            and re.search('(을|를|는|은|이|가|께|부터|까지|에|에게|로|으로|조차|한테|에게는|한테는|한테서|벌써|좀|대로|하면|라면|다면|도)$',a)):
        from ja_open_clause import detachable
        if not detachable(l,r,p,b):return False
        if l.endswith('予約を'):a=re.sub('예약 ?좀$','예약을',a)
        if '私たちが' in l and r.endswith(('よ。','よ','よ！')) and b.endswith(('야.','어.','아.')):
            a=a.replace('저희가','우리가')
        if ('妹が' in l or '弟が' in l) and 'てくれた' in r and 'くださ' not in r:
            b=b.replace('와 주셨어요','와 줬어요').replace('해 주셨어요','해 줬어요')
    else:return False
    if not a or not b:return False
    from ja_dialog import audit,wrap
    if audit(l+r,a+' '+b,terms):return False
    t,u=wrap(front+a),wrap(b)
    if t==p and u==k:return False
    left[3],right[3]=t,u
    return True

# Cardinal forms used as subjects. Avoid reading 둘러, 한눈, 삼촌,
# a surname or the pronoun 네 as a number. Match companion and subject
# slots in order, in addition to the main date/amount/measure check.
def people(src,ko):
    import unicodedata
    src=unicodedata.normalize('NFKC',src)
    jp=re.compile(r'(?<![0-9一二三四五六七八九十百])([1-9一二三四五六七八九])人(?!前|称|者|暮らし|歩き|っ子|息子|娘|一人|芝居|勝ち|仕事)')
    if not jp.search(src):return
    numbers='零一二三四五六七八九'
    def val(x):return x if x.isdigit() else str(numbers.index(x))
    refs=[val(m[1]) for m in jp.finditer(src)]
    t=ko.replace('\n',' ')
    if re.search(r'(?<![0-9一二三四五六七八九十百])[2二]人(?:きり|っきり|だけ)',src):
        t=re.sub(r'(?<![가-힣])단둘(?=이|만|뿐|로|의|[.?! …]|$)','2명',t)
    minutes=bool(re.search(r'(?:\d|[一二三四五六七八九十])分',src))
    if minutes:
        # Only unambiguous people counters are replaced near durations.
        t=re.sub(r'([0-9]+) ?분(?=께|이서|만[이을]|씩[이을])',r'\1명',t)
    t=re.sub(r'(?<![가-힣])혼자(?=[가-힣.,…!? ]|$)','1명',t)
    nouns={'하나':'1','둘':'2','셋':'3','넷':'4','다섯':'5','여섯':'6','일곱':'7','여덟':'8','아홉':'9'}
    t=re.sub(r'(?<![가-힣])('+'|'.join(nouns)+r')(?!(?: ?(?:명|사람|분|시|살|개|달|년|번|장|층|킬로|원|초)))(?=이|씩|뿐|만|인데|인 |은|에서|으로|에게|보다|까지|[,.…!? ]|$)',lambda m:nouns[m[1]]+'명',t)
    names={'한':'1','두':'2','세':'3','네':'4',**nouns}
    t=re.sub(r'(?<![가-힣])('+'|'.join(names)+r') ?(?=명|사람|분(?:이|은|께|만|도|[?.,! ]|$))',lambda m:names[m[1]],t)
    unit='명|사람|인(?:이|은|용|조|[.,!? ]|$)' if minutes else '명|분|사람|인(?:이|은|용|조|[.,!? ]|$)'
    spoken=re.findall(r'(?<![0-9.])([1-9])\s*(?:'+unit+')',t)
    if spoken!=refs:return False
    source=jp.sub(lambda m:val(m[1])+'人',src)
    if minutes:source=re.sub(r'([一二三四五六七八九])分(?=待|掛|かか|休|遅|経|走|歩|寝|煮|茹|焼|冷|温)',lambda m:val(m[1])+'分',source)
    return source,t

def weeks(src,t):
    from ja_dialog import numeric
    key=numeric(src)
    want=re.findall(r'(?<![0-9.])(\d+)週間',key)
    if not want:return t
    t=t.replace('일주일','1주일')
    week={'한':'1','두':'2','세':'3','네':'4','다섯':'5','여섯':'6','일곱':'7','여덟':'8','아홉':'9','열':'10'}
    ending=r'주(?:일|간)?(?=이후|지나|정도|씩|도|야|입니다|만|는|가|에|를|동안|내|째|마다|후|전|뒤|간|까지|[ ,.!?…]|$)'
    t=re.sub('(?<![가-힣])('+'|'.join(week)+') ?(?='+ending+')',lambda m:week[m[1]],t)
    got=re.findall(r'(?<![0-9.])(\d+)\s*'+ending,t)
    return t if got==want else ''
