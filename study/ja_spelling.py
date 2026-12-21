"""Korean orthography for subtitle candidates. Only adjust an attested
predicate or a closed form; preserve named terms, digits and register."""
import re

def finish(src,t):
    if (not t or len(t)>180 or t.startswith('[') or
        re.search(r'[「」『』<>【】\n“”‘’"]',src+t)):return t
    # Ordinary Japanese 電車 refers to a train. Preserve trams, tanks,
    # names and compounds; correct only a word with an unambiguous particle.
    if ('電車' in src and '전차' in t and not re.search('路面|市電|電車道|電車通り|軌道|戦車|車両名|トラム|チンチン|市街|都電|貨物|装甲',src)):
        particles={'를':'을','가':'이','는':'은','와':'과','랑':'이랑','야':'이야','라':'이라','로':'로'}
        t=re.sub(r'(?<![가-힣])전차(를|가|는|와|랑|야|라|로)(?=$|[요,.?!…\s]|고\s|서\s|도\s|만\s|의\s)',
                 lambda m:'전철'+particles[m[1]],t)
        t=re.sub(r'(?<![가-힣])전차(?=에(?:서|서는|도|만|는)?(?:$|[\s,.?!…])|로부터|때문에|도\s|만\s|의\s|부터|까지|입니다|[.,!?\s…]|$)','전철',t)
    if re.search('みたい|らしい|ようだ|ようです|かもしれ|と思|感じ|そう[でだ]',src):
        t=re.sub(r'(인가|는가|은가|한가|었던가|건가|았나|었나|했나|렸나|됐나|싶나|있나|없나|하나|가나|오나)(?=봐(?:요|서|[.,! …?]|$))',r'\1 ',t)
        t=re.sub(r'(인|하는|같은|있을|없는|했던|아닌|갈|오는|걸릴) ?거 ?(?=같(?:은|아|네|다|더|진|으|지))',r'\1 거 ',t)
    t=re.sub('아니였(?=[다어죠지나네고더던구잖기습으을었])','아니었',t)
    t=re.sub(r'(?<![가-힣])아니예(?=[요욧!?.])','아니에',t)
    t=re.sub(r'(?:할|올|갈|볼|줄|했을|뒀을|놨을|줬을|일|있을|줬을|왔을|봤을|샀을|됐을|갔을|없을|놓을|좋을|않을|알았을|몰랐을|잊었을|없었을|있었을|좋았을|같을|바쁠|싶을|되었을|떠날|남을|이었을|였을)(?=텐데(?:요|도|[. ,?!…]|$))',lambda m:m[0]+' ',t)
    t=re.sub(r'((?:하는|받은|보는|준|먹는|했던|오는|없던|내린|있는|보던|묻는|싶은|가져온|좋은|그런|이런|그랬던|했던|없을|거라는|샀던|알던|살던|그랬을|아닌|만든|해준|확인한|부탁한|다른|같은))(?=거(?:예요|였|라고|지|야|든|이|잖|랑|에|도|만|[.!?, …]|$)|걸로(?:[.!?, …]|$)|건데(?:요|[.!?, …]|$))',r'\1 ',t)
    t=re.sub(r'(어쩔|갈|할|먹을|올|볼|줄|읽을|들을|있을|없을|살|풀|믿을|만날|쓸|보낼|바꿀|있었을|올라갈|허락할)수(?= ?(?:있|없|있었|없었|있다|없다))',r'\1 수',t)
    t=re.sub(r'([가-힣] )수(?=있|없(?!이|는 사람들))',r'\1수 ',t)
    t=re.sub(r'(?:어쩔|먹을|볼|올|할|갈|줄|있을|없을|막을|고칠|말릴|바꿀|버릴|알|이길|들을|놓칠|믿을) 수(?=없이(?:[.!,? …]|$))',lambda m:m[0]+' ',t)
    t=re.sub(r'(?<=[가-힣])긴(?=한데(?:요|도|[.!? …,]|$)|하(?:지|네|죠|지만)|해(?:요|도|[.!? …,]|$))','긴 ',t)
    t=re.sub(r'(?<![가-힣])안(?=될까|된다는|되잖|된다니|된다고|되는데|될 것|된 게)', '안 ',t)
    t=re.sub(r'(봤던|했던|었던|았던|됐던|렸던|였던|없던|있던|갔던|랐던|샀던|물어본|들어본|말한|보내준|말했던|했을|있는|없는)(?=게 (?:아니|맞|낫|더|사실)|거(?:잖|였|라|지|겠|예|야|든|죠|같))',r'\1 ',t)
    t=re.sub(r'(?<![가-힣])(안|못)(?=(?:들리|들려|들렸|들었|끝났|끝나|끝내|잊어|잊었|믿겠|믿어|믿었|먹겠|먹어|먹었|했어|하겠|하면|해도|해요|했다고|가도|간다고|왔어|온대|보여|보였|보이|봐도|읽어|읽었|참겠|참아|참았|찾았|찾겠|해 봤|하던|받았|받겠|가겠|가요|온다|봤어|할게|알아듣|알아들|하네|하니|했지|갈게|올게|찾아))',r'\1 ',t)
    t=re.sub(r'(?<![가-힣])(금방|곧|다시|바로)(?=(?:갈게|올게|가요|와요|쓸게|줘요|전화|연락|왔어|돌아|볼게|볼까|오겠|가겠|해도|해요))',r'\1 ',t)
    t=re.sub(r'(?<![가-힣])(했다고|먹었다고|끝났다고|없다고|있다고|해달라고|했다고요|가라고|온다고)(?=(?:했|하|말|들|해))',r'\1 ',t)
    if re.search('行って|いって|行っ|いっ|買っ|かって|見て|みて|取って|もらって',src):
        t=re.sub(r'(?<![가-힣])(갔다|다녀|사|보고|받아|가지고)(?=올게|올까|왔어|왔지|왔다|와야|와요|온다|올래|왔는|오겠|왔습|오면)',r'\1 ',t)
    if re.search('明後日|あさって',src):t=t.replace('내일 모레','내일모레')
    if re.search('話|しゃべ|言っ',src):
        t=re.sub(r'(?<![가-힣])(이야기|얘기) (?=하(?:려고|면|는|세요|고|죠|기|러|자|자고|던|지만|신|지|듯)|할 |했(?:어|죠|거|다|던|잖|지)|해(?:요|도|야|서))',r'\1',t)
    # 하려던 참 and 할 뻔 mark an unrealised event. Space the bound
    # noun without turning a near miss into an event that took place.
    if re.search('ところ|そうにな|かけた|かけて|そうだっ|危うく',src):
        t=re.sub(r'(?<=[가-힣])뻔(?=했|하|한|할|해)',' 뻔',t)
    return t

def foreign_script(text):
    """Catch unrelated generated writing systems. Names/brands using
    ASCII, Latin and Hangul are allowed. No English prose generation."""
    if not text:return False
    import unicodedata as ud
    for ch in text:
        if ch.isascii() or '가'<=ch<='힣':continue
        if ud.category(ch).startswith('L'):
            title=ud.name(ch,'')
            if not title.startswith(('HANGUL ','LATIN ','FULLWIDTH LATIN ','MODIFIER LETTER ')):return True
        elif ud.category(ch) in ('Cf','Cs','Co') and ch not in '\u200d':return True
    return False
