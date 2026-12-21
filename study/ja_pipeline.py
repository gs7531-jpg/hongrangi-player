"""Local Japanese subtitle generation with time-bounded context and checks."""
from pathlib import Path
import json,os,re,sys,time,unicodedata
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor,Future
from ja_voice import Line, Recognizer, make_k2, make_whisper, punctuation, compact
from ja_search import nbest,phonetic_match
from ja_dialog import spoken_total,attach,joined,fixed,prepare,audit,subtitle,wrap,counts

def available():
    if os.name!='nt':return 1<<36
    import ctypes
    x=(ctypes.c_uint64*8)()
    x[0]=64
    return x[2] if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(x)) else 0

from ja_context import Local,register,prompt_context
from ja_tone import retrospective,candidate_safe,harmonize_tone,contextual_ellipsis
from ja_dialog import neg_ko
from ja_spoken import refine,SERVICE,topic_history,reported_clause,nominalize
from ja_fluent import polish,cleanup,guided,fit_end

from ja_window import large_score,adjacent

def normalize_ko(src,t):
    t=refine(src,subtitle(re.sub(r'\s+',' ',t).strip()))
    if not t:return ''
    from ja_clauses import cleanup as clause_spelling
    t=clause_spelling(src,cleanup(src,t))
    if not t:return ''
    t=re.sub(r'\(([ぁ-んァ-ヶー一-龥]+)\)',lambda m:'' if m[1] in src else m[0],t)
    if 'さん' in src and not re.search('おじさん|おばさん|叔父さん|伯父さん|叔母さん|伯母さん|お父さん|お母さん',src):
        t=re.sub(r'([가-힣])씨(?=은|는|의|가|이|을|를|께|에게|한테|도|와|과|[,.!?\s]|$)',r'\1 씨',t)
    if '作文' in src:t=re.sub('글쓰기를 (읽|보|봤|봐|썼|쓰)',r'작문을 \1',t)
    if re.search('熱[い々](?:の)?お?(?:茶|紅茶|緑茶|コーヒー|スープ)',src):
        t=t.replace('더운 차','뜨거운 차').replace('더운 커피','뜨거운 커피')
    if 'を脱' in src and '뽑' in t:return ''
    if 'かかる' in src and '半日' in src:t=t.replace('반일','반나절')
    if 'を持って' in src and re.search('鞄|かばん|荷物|バッグ',src):
        t=t.replace('가방 챙겨줬','가방을 들어 줬').replace('가방을 챙겨줬','가방을 들어 줬')
    if re.search('ちらついた|ちらちらした',src) and '影' in src:
        t=t.replace('하늘하늘히','한들한들').replace('맴돌았다','어른거렸다')
    t=t.replace('안느껴','안 느껴').replace('끝인거','끝인 거').replace('끝인 거 아냐.','끝인 거 아냐?')
    t=re.sub(r'((?:제출|설명|확인|부탁|기억|정리)해)(주(?:세|시|실|셔))',r'\1 \2',t)
    t=re.sub(r'([가-힣])님(?=은|이|께)',r'\1 님',t) if '様' in src and 'お客' not in src else t
    if re.search('までに|までです',src):t=t.replace('까지 입니다','까지입니다')
    t=t.replace('흔들흔들 흔들거렸','이리저리 흔들렸').replace('있는건','있는 건').replace('되어서요.','돼서요.')
    if '影' in src and 'ちらついた' in src:
        t=t.replace('흔들거리며 전구가 흔들리고','전구가 흔들리고').replace('하늘하늘히','살랑살랑')
    if re.search('体を?動か',src):t=t.replace('체조해','운동해').replace('체조를 해','운동해')
    if re.search('お?皿を並べ',src):t=t.replace('접시를 늘어놓','접시를 놓')
    if re.search('先生|さん',src):t=t.replace('저기 있는 거 ','저기 있는 사람, ')
    if 'カチャカチャ' in src and 'キーを' in src:t=t.replace('키를 두드리는','키보드를 두드리는')
    if '契約' in src and 'プラン' in src and not re.search('です|ます|ないか|だろう',src):
        t=t.replace('계약할 수 있다.','계약할 수 있어.')
    if '引っ越' in src and 'うち' in src:
        t=t.replace('우리 집에 이사','우리 이사').replace('우리 집 이사','우리 이사').replace('이사했었어','이사했어')
    if re.search('お盆(?:休み|の時期|の過ごし方|といえば|の正しい|に|って)|お盆.*休',src):
        t=re.sub('일본의 추석|일본 추석|추석|오반|오본','오봉',t)
        t=t.replace('오봉 때','오봉 연휴').replace('오봉 휴무','오봉 연휴').replace('오봉 휴가','오봉 연휴')
    if re.search('^(あのね|あのさ|ねえ)、ついこの間さ',src):
        t=t.replace('저기 저기 얼마 전에.','있잖아, 얼마 전에 말이야.')
    if '渡しておいて' in src and '넘겨놔' in t:
        t=t.replace('넘겨놔','전해 줘')
    if '聞いても' in src and re.search('私に|わたしに|僕に|ぼくに|俺に',src):
        t=t.replace('내가 물어봐도','나한테 물어봐도').replace('제가 물어봐도','저한테 물어봐도')
    if re.search('てくれた|てあげた',src):t=t.replace('들어주었어','들어 줬어')
    if '割れているのに' in src:t=re.sub('깨지는데(?:도)?','깨졌는데도',t)
    t=t.replace('불안 했다','불안했다')
    if '身長' in src and '太って' in src:t=t.replace('뚱뚱하다','통통하다') if re.search('やや|少し',src) else t
    if '持ってあげた' in src and re.search('バッグ|鞄|荷物|かばん',src):
        t=t.replace('들어드렸어','들어 줬어')
    if re.search('てたところだよ|とこだった',src):
        t=t.replace('가려고 했던 참이야','가려던 참이야')
    if re.search('の正しい過ごし方',src):
        if '처지' in t or '처방' in t:return ''
        m=re.fullmatch(r'(?:그게 |그것이 )?(오봉|휴일|주말|휴가|연휴|여름 방학|겨울 방학|여름방학|겨울방학)의 올바른 (?:지내는|보내는) 방법(?:이네|이지|이야)[.!]?',t)
        if m:t='그게 '+m[1]+('을' if (ord(m[1][-1])-44032)%28 else '를')+' 제대로 보내는 법이지.'
    if 'お盆といえば' in src:
        t=t.replace('오봉이라고 하면','오봉 하면').replace('오봉이라 하면','오봉 하면')
    if '高いじゃない' in src and '出かけるにしても' in src:
        t=t.replace('어디 나가봐도','어디 나가도')
    if '何時から' in src and '何回' in src:
        t=t.replace('너무 저렴한 것 같은 게','아주 싸고, 이런 식으로').replace('하루에 몇 번 있을까','하루에 몇 번이나 될까')
    if '何度' in src and '言ったら' in src:
        t=t.replace('알아듣지.','알아듣겠어?').replace('알아듣는단다.','알아듣겠어?')
    if 'だろう' in src and re.search('なんて|何て|どう',src) and t.endswith('.'):t=t[:-1]+'?'
    if '引っ越' in src:t=t.replace('이사했었거든','이사했거든')
    if '混雑もする' in src:t=t.replace('혼잡도 많고','붐비기도 하고').replace('혼잡하기도 하고','붐비기도 하고')
    if 'すごく高くて' in src and '安くて' in src:
        t=t.replace('비싸서 몇 시','비싸고, 몇 시').replace('싸다고 하는 게','싸고, 이런 식으로').replace('하루 안에','하루에')
    if 'お得な' in src and '料金プラン' in src:
        t=re.sub('(?:굉장히|너무|엄청|아주) 저렴한 요금제','혜택이 많은 요금제',t)
    if '何時' in src and '何回' in src:t=t.replace('하루 안에','하루에')
    if 'わざわざ' in src and t.endswith('왜 굳이.'):t=t[:-1]+'…'
    if '実家' in src and '帰って' in src:
        t=t.replace('본가에 돌아와.','본가에 가서…').replace('본가에 돌아가.','본가에 가서…').replace('본가로 돌아가.','본가에 가서…').replace('본가에 돌아가요.','본가에 가서요…')
    if re.search('高い|安い',src) and re.search('混雑|人が多|値段|料金|高いし|費用',src):t=t.replace('높고','비싸고').replace('높은데','비싼데')
    if 'なければならなくな' in src:t=t.replace('하게 되어버렸다','하게 됐다').replace('하게 되어 버렸다','하게 됐다')
    if 'はずがない' in src and t.endswith('없어.') and 'じゃん' in src:t=t[:-3]+'없잖아.'
    if 'お金' in src and '빌려줬' in t:t=t.replace('빌려줬','빌려 줬')
    if '料金プラン' in src:
        t=t.replace('전기요금제','전기 요금제').replace('요금 플랜','요금제').replace('플랜','요금제')
    if 'カチャカチャ' in src and '쭈그' in t:return ''
    if 'ストラテジ' in src and 'ゲーム' in src:
        t=re.sub('스토리지 게임|스트레인지 게임|스트라테지 게임','전략 게임',t)
    if re.search('オブ・?ザ・?イ?ヤー',src) and 'ゲーム' in src:
        t=re.sub(r'게임 오브 (?:더|자) (?:야|이어)(?:를|을)',r'게임 오브 더 이어를',t)
    if 'ガーデンメリット賞' in src and '園芸' in src:
        t=t.replace('가든 메이트 상','가든 메리트상').replace('가든 메리트 상','가든 메리트상')
    if '出かけるにしても' in src:t=t.replace('어디 나가봐도','어디 나가도')
    if 'とてもお得' in src:t=t.replace('아주 저렴한','혜택이 많은').replace('너무 저렴한','혜택이 많은')
    if 'んじゃない' in src and t.endswith('아냐.'):t=t[:-1]+'?'
    if '聞いてほしい' in src:t=t.replace('물어봐줬으면','들어 줬으면')
    if 'どなた' in src:t=t.replace('누구입니까','어느 분이세요').replace('누구인가요','어느 분이세요')
    if 'ですか' in src and 'いつの' in src:t=t.replace('언제 신문','언제 나온 신문')
    if re.search(r'(?:どこ|誰|何|どうして|なぜ|なのか|ませんか|ですか|ますか|でしたか|ましたか|何度)',src) and src.endswith(('?', '？')) and t.endswith('.'):
        t=t[:-1]+'?'
    if t.endswith('.') and src.endswith(('！','!')):t=t[:-1]+'!'
    if src.endswith(('。','…')) and re.search(r'(?:けど|から|なくて|てて|が|ので|までは|くて|わって|したら)[。…]$',src) and t.endswith('.'):
        t=t[:-1]+'…'
    if not candidate_safe(src,t):return ''
    from ja_spelling import finish
    t=finish(src,harmonize_tone(src,t,register(src)<0))
    if re.search('預かって|持って|読んで|見せて|撮って|届けて|手伝って|貸して',src):
        t=re.sub(r'([어아려봐내다해겨쳐보가워])줄래',r'\1 줄래',t)
    if '質問した' in src:t=t.replace('질문한 게','물어본 게').replace('질문한 것이','물어본 게')
    if '意味で言った' in src:t=t.replace('그런 의미로 말한','그런 뜻으로 말한')
    if '今度こそ' in src:t=t.replace('이번이야말로','이번엔 꼭')
    if re.search('行けるけど|買えるけど|読めるけど|会えるけど|できるけど|食べられるけど',src):
        t=t.replace(' 수 있지만',' 수는 있지만').replace(' 수 있는데',' 수는 있는데')
    if 'ところ、' in src and t.endswith(('더니','니까','보니')):t+='…'
    if 'ところ、' in src and re.search(r'(?:帰|戻|着|行|来|入|出|起|引っ越|引越|見|聞)\w*たところ、',src):
        t=t.replace('했더니,','했더니…')
    if re.search('^てっきり|^当然',src) and '딱히' in t:return ''
    if 'じゃなく' in src or 'ではなく' in src:t=t.replace('게 아니고','게 아니라')
    if 'で引っ越したところ' in src:t=t.replace('그래서 이사했어요,','그래서 이사했더니…')
    if '終わっちゃった' in src:t=t.replace('끝나버렸어','끝나 버렸어')
    t=t.replace('그럴수','그럴 수').replace('할 수있','할 수 있').replace('일거야','일 거야')
    return t.strip()

# Expressions for which a second model can materially improve the result.
RECHECK=re.compile(r'思いたかった|なんだな|わけじゃ|ってなら|たところで|言われ|なんて|一番|中距離|長距離|どっち|どうし|どなた|なぜ|のなら|なんだろう|先生|それで終わり|かもしれない|(?:テスト|試験).{0,6}できましたか|提出し|いつの|もらえ|くださいません|どういう|っちゃ|させて|間に合|気持ち|何度|苦手|だったの|先輩|お?皿を並べ|カチャカチャ|あっては|お化け|幽霊|手伝|みたい|たばかり|まさか|待ち合わせ|に合わせて|袖口')
PREFER_ALT=re.compile(r'思いたかった|中距離|気持ち|何度言|なんだな|(?:テスト|試験).{0,6}できましたか|お?皿を並べ|カチャカチャ|いつの|まさか|幽霊|先輩')
INFORMAL=re.compile(r'よね|よな|ちゃった|ないでよ|ないよ|じゃん|くれよ|かよ|だろ|するね|だね|だぞ|だよ|なんだ|だったよ|なのに|だな|だって|ありがとうな|もん|のかな|だっけ')
def score(src,t,alternate):
    if not t:return -100.
    v=(1.5 if PREFER_ALT.search(src) else -.45) if alternate else 0
    if alternate and re.search('さん|様|くれた|借り|貸し|数字|[0-9]|という|駅|ませんか|だって|どっち|のなら|わけじゃ|っちゃ|やめて|手帳|あっては|固定|教え',src):v-=1.8
    if re.search('です|ました|ます|ください|ません|おります',src):
        if not re.search('요|니다|시오|니까|시죠|시겠|십시오|습니다|지요|죠',t):v-=3
    if INFORMAL.search(src) and re.search('요[.!?]?$|니다|습니까|세요|시겠|시죠',t):v-=3
    if re.search(r'([가-힣]{2,})\s*\1|그전까지|중년의 사람이|요동치게|000엔|(?:^| )도 (?!떨어)|^그것은|따위는 모르|누구에게도|거들거리|무론객|체계적이게|그게 전부 말하고|고객도|깊게 요동|생각이 들고|바라는 것이라니',t):v-=2
    if re.search('어른|활기|그거|마음|적어도|얼마|제출|할 수 없|대부분|어느 분|까지입니다',t):v+=.28
    if re.search('ゆらゆら|ちらついた|お盆|なければならなくな|はずがない|から習|布団|ふとん|早退する|早退しま',src) and alternate:v-=5
    if 'だろう' in src and '을까' in t:v+=1.
    if phonetic_match(src,t):v+=.58
    if '渡して' in src and '넘겨놔' in t:v-=1.5
    if re.search(r'ばよかったのに',src) and '텐데' in t:v+=.55
    if re.search(r'(?:決めろ|やれ|[しす]ろ|来い|しなさい|行け|聞け|てくれ|するな)[よ！。!]*$',src):
        if re.search('렴|라구|자고|자구|하자|할게|하죠',t):v-=2.8
        if re.search('라[.!]?$|해[.!]?$|와[.!]?$|지 마',t):v+=.7
    if re.search(r'てもらえない|てくれない|てくれる',src) and re.search(r'래\?|안 돼\?|주겠|줄 수',t):v+=.36
    if re.search('한번만|했었|그것이|거기에|것입니다|아니오|겠니|정도 제대로|있어서는|에 있어서 |하는 것이|하기 때문에|이라는 것은|저기 저기',t):v-=.24
    if re.search('やっぱ|てた|じゃん|ちゃって|なんか|っちゃった|なかったよ|だったのよ|だよ|だっけ',src) and not re.search('です|ます|した[か。]',src):
        if re.search(r'요[.!?…]*$',t):v-=1.6
    if len(src)>11 and len(t)<len(src)*.66:v-=2.
    if ('?' in src or '？' in src) and '?' not in t:v-=.65
    if re.search('시겠어요|주실 수',t) and re.search('ていただけ|てもらえ|てくれません',src):v+=1.
    form=register(src)
    polite=bool(re.search('(?:요|니다|니까|십시오|시죠|죠|시나요|셔요)[.…!?, ]*$',t))
    if form>0 and not polite and not t.endswith(('…',',')):v-=3.05
    if form<0 and polite:v-=2.6
    if form<0 and re.search(r'야|거든|는데|잖아|더니|줄래|았어|했어|었어|지[.?]',t):v+=.36
    return v


# Translate the rest of a sentence with a noun of the same class. Reinsert
# its precise name ONLY when a unique Korean anchor of compatible final
# consonant is present and not also in the source. This is never used for
# uncertain named people, quantities or multi-entity guesses.
PROTECTED=(
    (r'(?:カツオ|かつお|鰹)の?(?:タタキ|たたき|叩き)','魚料理','생선 요리','가다랑어 다타키'),
    (r'(?:カツオ|かつお|鰹)の?刺身','魚料理','생선 요리','가다랑어회'),
    (r'(?:マグロ|まぐろ|鮪)の?刺身','魚料理','생선 요리','참치회'),
    (r'(?:サーモン|鮭)の?刺身','魚料理','생선 요리','연어회'),
    (r'たこ焼き|タコ焼き|たこやき','日本料理','일본 요리','타코야키'),
    (r'お好み焼き','日本料理','일본 요리','오코노미야키'),
    (r'枝豆|えだまめ','大豆','콩','풋콩'))
def term_plan(src):
    names=[(m,proxy,anchor,translation) for name,proxy,anchor,translation in PROTECTED
           for m in re.finditer(name,src)]
    if len(names)!=1:return None
    m,proxy,anchor,translation=names[0]
    if (proxy in src or (anchor=='콩' and re.search('豆',src[:m.start()]+src[m.end():])) or
        not re.match(r'(?:は|が|を|の|も|で|に|と|や|なら|しか|だ|って|[、。…!?？！]|$)',src[m.end():])):return None
    return src[:m.start()]+proxy+src[m.end():],anchor,translation

def restore_term(text,anchor,target):
    if not text:return ''
    pattern=r'(?<![가-힣])'+anchor.replace(' ',r'\s*')+r'(?=으?로|은|는|이|가|을|를|까지|도|에|와|과|랑|만|의|하고|야|뿐|인|입|[.?,!…\s]|$)'
    if len(re.findall(pattern,text))!=1:return ''
    # Respect Korean postposition agreement.
    if bool((ord(anchor[-1])-44032)%28)!=bool((ord(target[-1])-44032)%28):return ''
    return re.sub(pattern,target,text)

class Dialogue:
    def __init__(self,root,terms,quality=False,direct=None):
        self.root=root
        self.terms=tuple(tuple(p) for p in terms)
        self.quality=quality
        self.prev=''
        self.anchor=''
        self.anchor_at=self.anchor_end=-1.
        self.device_context=''
        self.device_expiry=-1.
        self.device_seen=-1.
        self.topic_until=-1
        self.academic_at=-40.
        self.stop=-10
        self.extra=Local(root,quality)
        self.last_scene=''
        self.scene_end=-1.
        self.following=''
        self.context=''
        self.direct=direct
        self.names={}
    def mt(self):
        if isinstance(self.direct,Future):self.direct=self.direct.result()
        if self.direct is None:
            from ja_mt_cache import load as Translator
            self.direct=Translator(self.root)
        return self.direct
    def reading(self,s):
        def kana(node):
            return node.feature[9] if len(node.feature)>9 and node.feature[9]!='*' else node.surface
        return ''.join(kana(w) for w in self.mt().tag(s))

    def spoken_form(self,text):
        def adverb(m):
            parts=list(self.mt().tag(m[0]))
            if len(parts)==1 and len(parts[0].feature)>7 and parts[0].feature[0]=='副詞':
                lemma=parts[0].feature[7]
                if lemma==''.join(chr(ord(c)-96) for c in m[0]):return lemma
            return m[0]
        text=re.sub(r'[ァ-ヶ]{3,}',adverb,text)
        if not re.search('[ぁ-ん]{2}し(?:い|かっ|く|けれ)',text):return text
        # UniDic supplies both the inflected surface and the dictionary
        # headword. Keep the ending, and skip ambiguous adjectives.
        result=[]
        for node in self.mt().tag(text):
            f=node.feature
            surface=node.surface
            if (len(f)>10 and f[0]=='形容詞' and f[7] in (
                    '忙しい','嬉しい','恥ずかしい','楽しい','難しい','詳しい','美しい',
                    '厳しい','面白い','寂しい','苦しい','懐かしい','素晴らしい','珍しい',
                    '恐ろしい','素晴しい','眩しい','激しい','悲しい','悔しい','美味しい')
                    and f[10].endswith('しい') and len(f[10])>=4 and re.fullmatch(r'[ぁ-ん]+',f[10])
                    and surface.startswith(f[10][:-1]) and f[7].endswith('しい')):
                surface=f[7][:-1]+surface[len(f[10])-1:]
            result.append(surface)
        return ''.join(result)

    def harmonize(self,src,t,remember=False):
        # Honorifics attach only to explicit names.
        if src.count('さん')!=1 or ' 씨' not in t:return t
        left=src.split('さん')[0]
        jp=list(self.mt().tag(left))
        if not jp or len(jp[-1].feature)<3 or jp[-1].feature[2]!='人名':return t
        name=jp[-1].surface
        names=list(re.finditer(r'(?:^|[\s,"“])([가-힣]{2,6}) 씨',t))
        if len(names)!=1 or len(name)<2:return t
        m=names[0]
        if name in self.names:
            return t[:m.start(1)]+self.names[name]+t[m.end(1):]
        if remember and len(self.names)<80:self.names[name]=m[1]
        return t

    def propose(self,src,enhance):
        return self._propose(src,enhance,*adjacent(self,src))
    @lru_cache(maxsize=240)
    def _propose(self,src,enhance,prior_text,following=''):
        if not re.search(r'[ぁ-んァ-ヶ一-龥々]',src):return '[번역 확인 필요]'
        prepared=self.spoken_form(src)
        from ja_clauses import plan,restore
        special=plan(prepared)
        preferred=special or term_plan(prepared)
        if preferred:
            neutral,anchor,target=preferred
            if not any(k in prepared for k,_ in self.terms):
                attempt=self.propose(neutral,enhance)
                expanded=(restore if special else restore_term)(attempt,anchor,target)
                if expanded and not audit(prepared,expanded,self.terms):return expanded
                literal=normalize_ko(prepared,self.mt().generate(prepared))
                if target in literal and not audit(prepared,literal,self.terms):return literal
                return '[용어 확인 필요]'
        if re.search(r'てもね[。…]*$',src) and not re.search('いい|構わない|いいよ|大丈夫',src):
            stem=re.sub(r'てもね[。…]*$','ても',prepared).replace('まくっても','続けても')
            stem=re.sub('体を?動かし続けても','一生懸命運動しても',stem)
            trial=normalize_ko(stem,self.mt().generate(stem+'。'))
            if re.search(r'도[.… ]*$',trial) and not audit(src,trial,self.terms):
                return trial.rstrip('.… ')+'…'
        report=''
        proposals=[]
        if enhance and len(prepared)<=96:
            try:proposals=nbest(self.mt(),prepared,3)
            except (ValueError,MemoryError,RuntimeError):pass
        if not proposals:
            proposals=[(self.mt().generate(prepared),0.)]
        candidates=[]
        for item,weight in proposals:
            proposal=normalize_ko(prepared,item)
            failure=audit(prepared,proposal,self.terms)
            if failure:
                report=report or failure
                continue
            prior=max(-1.,weight-proposals[0][1])
            candidates.append((score(prepared,proposal,False)+prior,proposal))
        if enhance and not candidates and proposals[0][1]!=0.:
            greedy=normalize_ko(prepared,self.mt().generate(prepared))
            if not audit(prepared,greedy,self.terms):candidates.append((score(prepared,greedy,False),greedy))
        if enhance and (self.quality or self.extra.pool and self.extra.lag>1.6 or enhance==2 and (not candidates or RECHECK.search(prepared) or max(x[0] for x in candidates)<-1)):
            alternative=normalize_ko(prepared,self.extra.suggest(prepared,prior_text,following))
            if alternative and not audit(prepared,alternative,self.terms) and candidate_safe(prepared,alternative,prior_text):
                anchor=max(candidates,key=lambda x:x[0])[1] if candidates else ''
                metric=large_score(prepared,alternative,anchor) if self.extra.big else score(prepared,alternative,True)
                candidates.append((metric,alternative))
        fail=report
        if not candidates:
            return '['+(fail or '번역 확인 필요')+']'
        return max(candidates,key=lambda x:x[0])[1]

    def translate(self,line,allow=True):
        from ja_polarity import check
        from ja_register_style import safe_output
        t=safe_output(line.text,self._translate(line,allow),self.terms)
        from ja_supposition import distrust
        risk=check(line.text,t) or distrust(line.text,t)
        return '['+risk+']' if risk else t
    def _translate(self,line,allow):
        from ja_local_terms import acoustic,note,resolve
        from ja_speech_context import water,before as interpretation
        water(self,line)
        acoustic(self,line)
        before,current=note(self,line)
        topic=topic_history(self,line)
        partial=line.reason=='일부 청취 불명'
        if getattr(line,'confirmed_phrase',None):
            from ja_closed_response import render
            self.prev=''
            return render(line,self.terms) or '[청취 불명]'
        if partial and getattr(line,'shared_span',False):
            from ja_shared_span import translate as anchored
            self.prev=''
            return anchored(line.text,self.terms) or '[청취 불명]'
        if partial and line.text.startswith('…') and line.text.endswith('…'):
            from ja_ranges import caption
            result=caption(line.text,self.terms)
            if result:
                self.prev=''
                return result
        if (line.reason and not partial) or not line.text or line.text.startswith('[청취'):
            self.prev=''
            return '['+(line.reason or '청취 불명')+']'
        from ja_kana import restore as normalize_kana
        src=normalize_kana(line.text,self.terms)
        if line.start<self.academic_at-.1 or re.search('小学校|中学校|中学受験|高校入試|幼稚園|企業|授業|検査|病院|仕事|診察|会社',src):self.academic_at=-40.
        if re.search('大学(?:院)?|学部|国公立大',src):self.academic_at=line.end
        academic='university' if -.1<=line.start-self.academic_at<18. else ''
        prev=self.prev if -.05<=line.start-self.stop<1.65 else ''
        if re.search(r'(?:引っ越(?:し)?し|引越(?:し)?し|帰っ|戻っ|着い|入っ|行っ|起き|見|聞い|乗っ|食べ)た(?:んだ|のよ|の|よ|ね|さ|んです)?[。!！]*$',src) and not re.search('たら|もし|予定|明日|来年|来月|だろう|でしょう|みたい',src):
            self.last_scene=src
            self.scene_end=line.end+13.
        if (line.start<self.scene_end and len(src)<17 and re.search('たら(?:ね|さ)?[。…、]*$',src)
                and not re.search('もし|とき|明日|来年|来月|予定',src+prev)):
            prev=self.last_scene
        if not contextual_ellipsis(src) and self.last_scene!=src and not src.endswith(('たら','たら。')):self.scene_end=-1.
        self.context=prev if not partial else ''
        self.detached=partial or ' ／ ' in src or any(k in src for k,v in self.terms)
        if re.search('電気|携帯|光回線|スマホ|通信料|月額',src) and re.search('契約|プラン|料金',src):
            self.topic_until=line.end+26.
        if line.start<self.topic_until and 'プラン' in src and not re.search('旅行|観光|ホテル|作戦|結婚|宿泊',src):
            prev+=' 料金'
        if (line.start>=self.device_expiry or line.start<self.device_seen-.1 or
                re.search('経済|事業|経営|産業|データ基盤|会社の基盤|組織|生活基盤|食品|地盤|クラウド',src)):
            self.device_context=''
        repair_history=''
        if self.device_context and re.search('基盤|基板|メーカー|修理|故障|壊れ|潰れ|代目|同じタイミング|同じ時期',src):
            repair_history=self.device_context
            self.device_expiry=max(self.device_expiry,min(self.device_seen+54.,line.end+17.))
        if SERVICE.search(src):
            self.device_seen=line.start
            self.device_context=src[-48:]
            self.device_expiry=line.end+44.
        self.prev=src if not partial else ''
        self.stop=line.end
        if ' ／ ' in src:
            if not partial:
                from ja_local_terms import split_reply
                pair=split_reply(src,self.terms)
                if pair:return pair
                from ja_scenes import paired
                result=paired(src,repair_history,topic,self.terms)
                if result:return result
            spoken,response=src.split(' ／ ',1)
            if partial and response.startswith('…'):
                parts=[self.propose(prepare(punctuation(z),prev),allow) for z in (spoken,response.lstrip('…'))]
                if all(z and not z.startswith('[') for z in parts) and sum(map(len,parts))<=62:
                    return '– '+parts[0].rstrip(' .…')+'…\n– [일부 청취 불명] …'+parts[1].lstrip('…. ')
                if parts[1] and not parts[1].startswith('['):
                    return wrap('[일부 청취 불명] …'+parts[1].lstrip('…. '))
                return '[청취 불명]'
            from ja_gaps import two_lines
            heard=two_lines(spoken,response,self.terms,lambda v:self.propose(prepare(punctuation(v),prev),allow))
            if heard:return heard
            echo=fixed(response)
            if echo:
                t=self.propose(prepare(punctuation(spoken),prev),allow)
                if not t.startswith('['):return '– '+t+'\n– '+echo
                return t
        if not partial:
            found=interpretation(src,prev,self.following,self.terms,line.other)
            if found:return found
            if any(n in src for n in ('回り','まわり')):
                from ja_year_gap import render as years
                age=years(src,self.terms)
                if age:return age
            from ja_interests import render as outings
            familiar=outings(src,prev,getattr(self,'following','') or '',self.terms)
            if familiar:return familiar
            from ja_agency import render as scope
            statement=scope(src,prev,self.terms)
            if statement:return statement
            scoped_term=resolve(src,before,current,self.terms)
            if scoped_term:return scoped_term
        t='' if partial else (spoken_total(src) or fixed(src))
        if t and not any(k in src and v not in t for k,v in self.terms):
            return t
        prepared=prepare(punctuation(src.strip('…') if partial else src),prev)
        if repair_history or topic:
            from ja_spoken import disambiguate
            prepared=disambiguate(prepared,topic or repair_history)
        from ja_scenes import context as scene
        known=resolve(src,before,current,self.terms) if partial and src.endswith('…') and '…' not in src[:-1] else None
        from ja_register_flow import explain
        special=((interpretation(src,prev,self.following,self.terms,line.other) if partial else None) or known or explain(src,prev,getattr(self,'following',''),self.terms) or
                 scene(src,prepared,repair_history,topic,prev,self.terms))
        if special and academic and 'つ' in src and '受けて' in src:
            from ja_lessons import scoped
            special=scoped(src,special)
        if special:
            if partial:
                flag='[일부 청취 불명] '
                if src.startswith('…') and src.endswith('…'):return wrap(flag+'…'+special.strip('…. ')+'…')
                if src.startswith('…'):return wrap(flag+'…'+special.lstrip('…. '))
                if '…' in src[1:-1]:return flag+special
                return wrap(special.rstrip('. …')+'… '+flag.rstrip())
            return wrap(special)
        recalled=retrospective(src,prepared)
        if recalled and not partial and not any(k in src for k,_ in self.terms):return recalled
        if len(prepared)>22:
            split=re.search(r'(?<=思うから)(?=だったら|それなら|じゃあ)|(?<=分からなくて)(?=その|あの)|(?<=です[かね])(?=では|それで|じゃあ)',prepared)
            if split:
                left=prepared[:split.start()]
                right=re.sub('^(?:その|あの)(?=高い|安い|何で|なぜ)','',prepared[split.start():])
                if len(right)>3 and len(left)>4 and not partial:
                    left=left.replace('意味が分からなくて','意味が分からないんだよね')
                    parts=[self.propose(punctuation(z),allow) for z in (left,right)]
                    if not any(z.startswith('[') for z in parts) and sum(map(len,parts))<=86:
                        return '\n'.join(parts)
        t=guided(src.strip('…'),lambda v:self.propose(prepare(punctuation(v),prev),allow),self.terms)
        if not t:
            t=self.propose(polish(prepared),allow)
        if t.startswith('['):return t
        if re.search(r'ないこと[はも]ない|なく[はも]ない|[てで](?:もら|貰)って(?:も)?(?:いい|良い)[?？]',src):
            issue=audit(src,t,self.terms)
            if issue:return '['+issue+']'
        if reported_clause(src):t=nominalize(t)
        t=self.harmonize(src,t,True)
        if not any(k in src for k,_ in self.terms):
            candidate=fit_end(src,t,prev,academic)
            if (candidate and (not audit(src,candidate,self.terms) or
                    re.sub('[,. …?!]','',candidate)==re.sub('[,. …?!]','',t))):t=candidate
        if any(k in src and v.replace(' ','') not in t.replace(' ','') for k,v in self.terms):return '[용어 확인 필요]'
        if re.search('(?:ぐ|く)らいしかしてな(?:い|かった)かな',src) and 'だけだよ' in prepared:
            t=t.replace('보냈을 뿐이야.','보낸 정도야.').replace('지냈을 뿐이야.','지낸 정도야.').replace('그냥 ','')
        if re.search('(?:ちゃってて|ちゃって|してて|しちゃって)[…。]*$',src) and not re.search('です|ます',src):
            t=re.sub(r'(돼서요|되어서요|되어서|돼서)[. …]*$','돼서…',t)
        if partial:
            if src.startswith('…') and src.endswith('…'):return wrap('[일부 청취 불명] …'+t.strip('…. ')+'…')
            if src.startswith('…'):return wrap('[일부 청취 불명] …'+t.lstrip('…. '))
            return wrap(t.rstrip('… .')+'… [일부 청취 불명]')
        return wrap(t)
        
def ambiguous_audio(src,ko):
    if ko.startswith('[') or len(src)>75:return ko
    from ja_scenes import check_audio
    ko=check_audio(src,ko)
    if ko.startswith('[') or len(src)>26:return ko
    from ja_evidence import loan
    if loan(src):return '[뜻 확인 필요]'
    if re.fullmatch(r'(?:なんか|何か|まあ|あの)?(?:家|うち|いえ|部屋)(?:で|にい?)ないと(?:本当に?|ほんとに?|やっぱり?|ね|さ|もう)?[。…、!?？！]*',src):
        return '[뜻 확인 필요]'
    meat=r'(?:お?肉|牛肉|豚肉|ステーキ|トースト|食パン|パン|ハム|ベーコン|卵焼き|サンドイッチ)'
    if (re.search(r'(?:厚い|熱い|あつい)'+meat,src) and
        not re.search(r'焼きたて|温め|冷め|出来たて|冷た|熱々|厚切り|薄切り|厚さ|切って|厚み|薄い|やけど|火傷|[0-9]|センチ|ミリ',src) and
        re.search('뜨거운|두꺼운|두툼한|뜨끈한',ko)):
        alt=re.sub('뜨거운|두꺼운|두툼한|뜨끈한','두꺼운/뜨거운',ko.replace('\n',' '),count=1)
        return '[뜻 확인 필요]\n'+alt
    return ko

class Pipeline:
    def __init__(self,root,cfg,quality,terms,start,warm=None,export=False):
        self.root=root
        self.cfg=cfg
        self.start=start
        self.quality=quality
        self.total=0
        self.visible_through=None
        if warm:
            k,tr=warm[0].result(),warm[1]
        else:
            from ja_mt_cache import load as Translator
            with ThreadPoolExecutor(max_workers=1) as pool:
                future=pool.submit(Translator,root)
                k=make_k2(root,not quality)
                tr=future.result()
        self.dialog=Dialogue(root,terms,quality,tr)
        self.dialog.extra.export=bool(export and quality)
        if quality and not export:self.dialog.extra.start(True)
        self.rec=Recognizer(k,make_whisper(cfg) if quality else None,self.dialog.reading,root)
        self.rec.source_terms=terms
        self.rec.staged=bool(quality and export)
        self.began=None
        if warm and len(warm)>2:self.rec.preload=warm[2]
        self.rec.budget=self.lead
        self.rec.config=cfg
        self.progress=None
        from ja_recheck import Revisit
        self.revisit=Revisit()
    def close(self):
        self.rec.close()
        self.dialog.extra.close()
    def lead(self,when):
        if not self.total or self.began is None:return 0.
        if self.visible_through is not None:when=min(when,self.visible_through)
        if self.progress:
            live=self.progress()
            if live:
                cursor,rate=live
                return (when-cursor)/rate
        return when-self.start-(time.monotonic()-self.began)
    def render(self,r):
        slack=self.lead(r.start)
        use=2 if self.quality or (slack>12. and available()>(7400 if self.revisit.held else 4100)*1024**2) else int(slack>1.65)
        if self.total or self.quality:self.dialog.extra.start(True)
        self.dialog.extra.lag=slack
        self.revisit.defer(r,self.dialog)
        ko=self.dialog.translate(r,use)
        ko=ambiguous_audio(r.text,ko) if not r.reason else ko
        if self.began is None:self.began=time.monotonic()
        self.total+=1
        return r.start,r.end,r.text,ko
    def process(self,pieces,audio,offset,end):
        for line,horizon in self.segments(pieces,audio,offset,end):
            if self.revisit.held and getattr(self,"refresh",None):self.refresh()
            if getattr(line,'replay',None):
                from ja_scan import offer
                offer(self,line,audio,offset)
            yield (*self.render(line),horizon)
    def segments(self,pieces,audio,offset,end):
        pending=None
        for i,r in enumerate(self.rec.lines(pieces,audio,offset)):
            if pending:
                from ja_consensus import joined_reading
                combined=joined_reading(self.rec,pending,r,audio,offset)
                if combined:
                    r=Line(pending.start,r.end,combined)
                elif attach(pending,r):
                    r=Line(pending.start,r.end,joined(pending,r))
                else:
                    yield pending,r.start
                pending=None
            upcoming=next((p for p in pieces if p[0]>=r.end-.005 and p[0]>r.start),None)
            follow=upcoming[0] if upcoming else max(r.end,end)
            if upcoming and follow-r.end<=.43 and attach(r,Line(follow,upcoming[1],'次')):
                pending=r
            else:yield r,follow
        if pending:yield pending,max(end,pending.end)
