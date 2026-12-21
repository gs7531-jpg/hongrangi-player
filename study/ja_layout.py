"""Break Korean captions at natural pauses, preserving the original words.
Use East Asian column width as an estimate, not a font measurement."""
import re,unicodedata

_GLUE=re.compile(r'^(?:거|것|건|게|걸|거예요|건데|거야|건지|거지|건가요|거라고|것인지|것도|건지도|거라|정도|가량|이상|이하|것만|것은|것을|것처럼|것이|것까지|걸까|수|수는|수도|수가|뿐|데|데가|데다|뿐이야|줄|줄도|줄은|줄게|때|때도|때는|때가|땐|대로|대로만|만큼|만한|리|리가|적|적이|적은|법|중|중에|중이야|지|채|척|덕분에|덕에|때문에|탓에|그대로)(?=$|[\s…?!.,])')
_BOUND=re.compile(r'(?:[0-9]+(?:[.,:][0-9]+)*|한|두|세|네|다섯|여섯|일곱|여덟|아홉|열|스무|몇|여러|수십|첫|마지막)$')
_UNIT=re.compile(r'^(?:시간|초|분|시|명|살|번|개월|년|회|잔|원|엔|배|번째|개|권|달|킬로|그램|키로|대|마리|가지|월|일|층|개째|도|주|단계|km|cm|mm|kg|m|g|GB|MB|%)')
_WEAK={'안','못','막','아마','그','저','이','더','훨씬','좀','가장','정말','너무','다시','먼저','또','다','꼭',
       '몇','전혀','금방','굳이','벌써','아직','이런','그런','어떤','무슨','단','바로','함께','직접','여러','아주','좀처럼'}
_BOUND_AUX=re.compile(r'^(?:않|못하|말라|마[.?!]|말아|안[ ]*돼|안[ ]*되|않아|드리|드릴|드려|주세요|주실|주는|주지|주고|주면|줬|줘|싶|봤|보니|보면|있|없|같|때문|하기|했|한다고|하더|해도|된다|될|되는|되면|됐|된다고|좋겠|필요)')
_PAUSE=re.compile(r'(?:지만|는데|은데|다가|면|라서|니까|더니|어도|는데도|이어서|해서|고서|아도|에선|을수록|거나|건지|인지|하고|다면|가면|니까요|부터는|이라도|거든)$')
# Keep frequently separated Korean predicate components and domain
# compounds on one line when another reasonably balanced break exists.
_CHAIN=re.compile(r'(?:'
    r'(?:신경|마음|손|힘|애|정신|돈)(?:이|을|에|를|도|만)? (?:쓰|써|썼|쓸|쓴|씁|쓰이)|'
    r'(?:고장|문제|차이|사고|소리|기억|생각|연락|냄새|화|눈물|결과|걱정|틈)(?:이|가|도|만)? (?:나|난|났|날|납|생기|생겨|드|들|든|떠오|오|온|왔)|'
    r'(?:할|볼|될|갈|올|알|쓸|있을|없을|좋을) (?:만한|수|걸|뻔|리가|줄|것|때|정도)|'
    r'(?:것|건|게|거|걸|말|줄|생각|마음)(?:이|은|는|을|로)? (?:아니|아닌|아냐|아닐|아는데|몰랐|알았|같)|'
    r'(?:맥주|와인|자동차|부품|전자|주류|반도체|라면|과자|음료|식품|기계|플라스틱|제조) (?:공장|제조|부품|회사|산업|박물관|창고|전시장)|'
    r'(?:운전|학생|학교|대학|자격|입학|졸업|운동|통신|휴대폰|보험|한국어|일본어|외국어|영어|영화|서비스|대면|전화|일본사|한국사|국어) (?:면허|시험|공부|학원|생활|습관|모임|요금|번호|회화|수업|자막|직원|계약|회사)|'
    r'(?:들어|해|말해|와|보여|설명해|알려|연락해|태워|데려다|돌려|빌려|도와|줘|보내|알아|줘서) (?:주|줘|줬|줄|준|주실|달|달라|봤|보|봐)|'
    r'(?:뭔가|한번|제일|벌써|정말|아주|훨씬|왜|좀|꽤|미리|그냥|무슨|어쩌면|상당히|별로|꼭|굳이|아무리|아무것도|아무) [가-힣])')
_MARK=re.compile(r'\[[^]\n]*\]')
def size(t):
    return sum(0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in ('W','F') else 1 for c in t)

def balanced(text,limit=27):
    if not text or len(text)<=limit or '\n' in text or len(text)>400:return text
    if text.startswith('[') and not text.startswith('[일부 청취 불명] '):return text
    if not re.search('[가-힣]',text):return text
    blocked={k for m in _MARK.finditer(text) for k in range(m.start(),m.end())}
    targets=[]
    for m in re.finditer(r'(?<=\S) (?=\S)',text):
        i=m.start()
        if i in blocked:continue
        a,b=text[:i],text[i+1:]
        if min(len(a),len(b))<6 or not _MARK.sub('',a).strip(' …') or not _MARK.sub('',b).strip(' …'):continue
        last,first=a.split()[-1],b.split()[0]
        if b[0] in ',.?!…)]}”’' or a[-1] in '([“‘':continue
        if _BOUND.fullmatch(last) and _UNIT.match(b):continue
        wa,wb=size(a),size(b)
        score=abs(wa-wb)+max(0,max(wa,wb)-2*limit)*3
        if last.endswith(('.','?','!','…','”')):score-=20
        elif last.endswith(','):score-=16
        elif _PAUSE.search(last):score-=8
        if last.endswith('기') and first.startswith(('힘들','힘든','쉽','쉬운','어려','어렵','좋','싫','시작','전','때문','위해')):score+=26
        if last.endswith(('둔','두는','두지','둘','둬')) and first.startswith(('게','건','걸','줄','주시','않','거','게요')):score+=20
        if _CHAIN.match(last+' '+first) or first.startswith(('같은','같이요','같아','같은데','같지','같더라','같아요')):score+=28
        if last in _WEAK or _GLUE.match(first):score+=22
        if last.endswith(('라고','다고','냐고','자고')) and first.startswith(('하','한','할','해','했','물','말','들')):score+=24
        if last in ('시','시간','개','명','살','번','원','엔','분','초') and first.startswith(('정도','이상','이하','전','후','쯤','까지')):score+=26
        if _BOUND_AUX.match(first) and re.search(r'(?:지|어|아|여|해|려|도|데|에|고|는|게|고서|보다|면|때|할|될|필요|다고|라고|곤|고자|고만|보기|것|중|시킬|대로|뿐|수|건|줄)$',last):score+=24
        if last in ('수','데','거','라','뿐','줄','적','리가','필요','때','것','이유','때문','할','될'):score+=22
        if last.endswith(('건지','인지')) and first.endswith(('건지','인지')):score+=7
        targets.append((score,max(wa,wb),i))
    if not targets:return text
    _,_,cut=min(targets)
    return text[:cut]+'\n'+text[cut+1:]
