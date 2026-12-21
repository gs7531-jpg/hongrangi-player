"""Small, auditable Japanese dialogue rules shared by both translation routes."""
from pathlib import Path
import re,unicodedata
from functools import lru_cache

_DIGITS='零一二三四五六七八九'
_FIGURES='〇零一二三四五六七八九十百千万億'
_UNITS={'十':10,'百':100,'千':1000,'万':10000,'億':100000000}
_MEASURES={
    'センチメートル|センチ|[cC][mM]':r'센티(?:미터)?|[cC][mM]',
    'ミリメートル|ミリ(?!リットル)|[mM][mM]':r'밀리(?:미터)?|[mM][mM]',
    'キロメートル|[kK][mM]':r'(?:킬로|키로)(?:미터)?|[kK][mM]',
    'キログラム|[kK][gG]':r'(?:킬로|키로)(?:그램)?|[kK][gG]',
    'メートル|[mM](?![a-zA-Z])':r'미터|[mM](?![a-zA-Z])',
    'グラム|[gG](?![a-zA-Z])':r'그램|[gG](?![a-zA-Z])',
    'ミリリットル|[mM][lL]':r'밀리리터|[mM][lL]',
    'リットル|[lL](?![a-zA-Z])':r'리터|[lL](?![a-zA-Z])',
    'パーセント|%':r'퍼센트|프로|%',
    'ページ':r'쪽|페이지',
    '円':r'엔','ウォン':r'원','ドル':r'달러|불','ユーロ':r'유로',
}
_COUNTERS='|'.join(_MEASURES)+'|時間|分間|年間|ヶ月|か月|カ月|時半|番線|キロ|メートル|種類|ウォン|ドル|ユーロ|円|時|分|秒|歳|年|月|日|階|個|人|名|回|枚|冊|件|本|台|泊|週間|万円|億円|割|度|番|匹|杯|つ|着|章|％|%'
_NUM_RE=re.compile(r'(?<![0-9.])([0-9'+_FIGURES+r']+(?:\.[0-9]+)?)('+_COUNTERS+r')')
def integer(s):
    s=s.replace('〇','零')
    block=count=total=0
    for c in s:
        if c in _DIGITS or c.isdecimal():
            count=10*count+(_DIGITS.index(c) if c in _DIGITS else int(c))
        elif c in _UNITS:
            factor=_UNITS[c]
            if factor>=10000:
                total+=(block+count or 1)*factor
                block=count=0
            else:
                block+=(count or 1)*factor
                count=0
        else:return None
    return total+block+count

def numeric(t):
    t=unicodedata.normalize('NFKC',t)
    if '歩' in t:
        from ja_units import canonical
        t=canonical(t)
    t=re.sub(r'(?<=\d),(?=\d{3}\b|\d{3}(?!\d))','',t)
    def convert(m):
        n,unit=m.groups()
        if m.start():
            before=m.string[m.start()-1]
            if n=='一' and unit=='杯' and before=='精':return m[0]
            if n in ('十','百','千') and before in '何数':return m[0]
        tail=m.string[m.end():]
        # Counter-like spellings in names and fixed idioms are not quantities.
        if (unit in ('歳','階','日','本','年','番','名') and re.match('[一-龥々]',tail)
            and not re.match(r'(?:間|後|前|以上|以下|未満|以内|半|目|生|建|程|頃|以降|足|連続|分|当|[〇一二三四五六七八九十])',tail)):
            return m[0]
        if n=='十' and unit=='分' and re.search('(?:で|でも|なら|は|もう|だけで)$',m.string[:m.start()]) and re.fullmatch('[。!?！？]*',tail) and not re.search('あと|残り|たった|約|駅から|分前|時間は|乗車|徒歩|歩いて|電車で|車で|バスで|自転車で',m.string[:m.start()]):return m[0]
        if n=='十' and unit=='分' and (re.match(r'な|に|だ|です|すぎ|でしょ|では(?:ない|ありません)|じゃ|間に合|確保',tail) or re.search('これで|それで|もうそれで',m.string[:m.start()])) and not re.search('あと|残り|約|後|前|[時間]|たった|もう$',m.string[:m.start()]):return m[0]
        if n in ('一','二') and unit=='人' and re.match(r'前|称|者|暮らし|歩き|っ子|息子|娘|一人',tail):return m[0]
        if n=='千' and unit=='歳' and not re.match('です|の時|を|に',tail):return m[0]
        if unit=='日' and m.start()>0 and m.string[m.start()-1]=='月':return str(integer(n))+unit
        if '.' in n or n.isdigit() or not n or len(n)>13:return m[0]
        if unit in ('つ','人','番','日','分','本') and n in ('一','二','三','四','五','六','七','八','九'):return m[0]
        if n in ('一','万') and unit in ('回','度','年'):return m[0]
        return str(integer(n))+unit
    t=re.sub(r'([一二三四五六七八九])分(?=待|掛か|かか|休|遅|経|走|歩|寝|煮|茹|焼|冷|温)',lambda m:str(_DIGITS.index(m[1]))+'分',t)
    return _NUM_RE.sub(convert,t)
def counts(s):
    v=numeric(s)
    v=re.sub(r"一日(?=の中|のうち|あたり|当たり|中|につき|以内|ごと|だけ|で)","1日",v)
    v=re.sub(r'([一二三四五六七八九])(?=(?:分(?:間|後|前|[でしはをだも]|です|$)|人(?!前|称|者|暮らし|歩き|っ子|息子|娘|一人|で|きり)|本(?:ずつ|目|まで|の|だけ)|日(?:間|目|後|前|まで)))',lambda m:str(_DIGITS.index(m[0])),v)
    return re.findall(r'\d+(?:\.\d+)?',v)
def money(t):
    return [int(x) for x in re.findall(r'(\d+)円',numeric(t))]
def ko_numbers(t):
    t=unicodedata.normalize('NFKC',t)
    t=t.replace('하루','1일').replace('이틀','2일').replace('사흘','3일')
    t=re.sub(r'(?<=\d),(?=\d{3}(?!\d))','',t)
    t=re.sub(r'(\d+)만\s*(\d{1,4})(?=\s*(?:엔|원|달러|명|개|장|유로|킬로|미터))',lambda m:str(int(m[1])*10000+int(m[2])),t)
    digits='영일이삼사오육칠팔구십백천만억'
    table=str.maketrans(digits,_DIGITS+'十百千万億')
    def sino(m):
        v=m[1].strip()
        if len(v)==1 and v not in '십백천만억':return m[0]
        return str(integer(v.translate(table)))
    t=re.sub(r'(?<![가-힣])([0-9영일이삼사오육칠팔구십백천만억]*[십백천만억][영일이삼사오육칠팔구십백천만억]*)(?=\s*(?:엔|원|달러|명|시간|시|분|초|년|월|일|개|층|번|권|장|살))',sino,t)
    native=_native()
    t=re.sub(r'(?<![가-힣])('+'|'.join(sorted(native,key=len,reverse=True))+r')\s*(?=시간|시(?:간|[를에가부인]| |$)|살|명|사람|개|권|잔|대|번|마리|장|종류|달(?=[.?!…, ]|$|[에전후쯤이만째여간마을은도부치정로밖동지]))',lambda m:str(native[m[1]]),t)
    return re.findall(r'\d+(?:\.\d+)?',t)
@lru_cache(maxsize=1)
def _native():
    native={'한':1,'하나':1,'두':2,'둘':2,'세':3,'셋':3,'네':4,'넷':4,'다섯':5,'여섯':6,'일곱':7,'여덟':8,'아홉':9,'열':10,'스무':20,'서른':30}
    for prefix,v in [('열',10),('스물',20),('서른',30),('마흔',40),('쉰',50),('예순',60),('일흔',70),('여든',80),('아흔',90)]:
        for s,w in list(native.items()):
            if 0<w<10:native[prefix+s]=v+w
        native[prefix]=v
    return native
def number_ok(src,ko):
    if re.search('[何数][十百千]',src):
        from ja_open_clause import estimate
        if not estimate(src,ko):return False
    if '第' in src:
        from ja_ordinals import equivalent
        normalized=equivalent(src,ko)
        if not normalized:return False
        src,ko=normalized
    if '歩' in src:
        from ja_units import paired
        step=paired(src,ko)
        if step is False:return False
        if step:src,ko=step
    if '週間' in src:
        from ja_bridge import weeks
        ko=weeks(src,ko.replace('\n',' '))
        if not ko:return False
    if '人' in src:
        from ja_bridge import people
        paired=people(src,ko)
        if paired is False:return False
        if paired:src,ko=paired
    a=counts(src)
    if not a:return True
    # is present, especially for exchanges like yen versus won.
    ko_comp=re.sub(r'(?<=\d),(?=\d{3}(?!\d))','',ko)
    for unit,expect in [('円',r'엔'),('ドル',r'달러|불'),('階',r'층'),('時間',r'시간'),('歳',r'살|세'),('秒','초'),('枚','장'),('種類','종류|가지'),('キロ','킬로|키로|[kK][mMgG]')]:
        if re.search(r'\d+'+unit,numeric(src)) and not re.search(expect,ko_comp):
            return False
    # A number alone does not validate its dimension. Check the unit next
    # to each Arabic value, including a minus sign or a sub-zero qualifier.
    normalized=numeric(src)
    # A duration of one month is not January or one dollar.
    if re.search(r'\d+[ヶかカ]月',normalized) and not re.search(r'개월|달(?=[.?!…, ]|$|[에전후쯤이만째여간마을은도부치정로밖동지])',ko_comp):return False
    decimal=r'\d+(?:\.\d+)?'
    for unit,expected in _MEASURES.items():
        for m in re.finditer(r'(?<![\d.])('+decimal+r')\s*(?:'+unit+r')',normalized):
            if re.search(r'(?<![\d.])'+re.escape(m[1])+r'(?![\d.])',ko_comp):
                if not re.search(r'(?<![\d.])'+re.escape(m[1])+r'\s*(?:'+expected+r')',ko_comp):return False
            elif not re.search(expected,ko_comp):
                return False
    for m in re.finditer(r'(?:マイナス|氷点下|(?<![\d.])[−-])\s*('+decimal+r')\s*(?:°?C|度)',normalized):
        if not re.search(r'(?:영하|마이너스|[−-])\s*'+re.escape(m[1])+r'(?!\d)',ko_comp):return False
    # Keep the order, not merely the set. Reversing two dates changes meaning.
    return a==re.findall(r'\d+(?:\.\d+)?',re.sub(r'(?<=\d),(?=\d{3}(?!\d))','',ko)) or a==ko_numbers(ko)

@lru_cache(maxsize=1)
def expressions():
    rows={}
    for l in Path(__file__).with_name('expressions.tsv').read_text('utf-8-sig').splitlines():
        if not l or l.startswith('#'):continue
        ja,ko=l.split('\t')
        if ja in rows or len(ja)>44 or not re.fullmatch('[가-힣 .,!?…]{1,64}',ko):raise ValueError('expression')
        rows[ja]=ko
    return rows
def fixed(src):
    key=re.sub(r'[\s。！？?!、,.]','',src)
    k=expressions().get(key)
    if not k:return ''
    if src.endswith(('?','？')) and not k.endswith('?'):return ''
    if src.endswith(('!','！')) and k.endswith('.'):return k[:-1]+'!'
    return k

def orthography(src):
    from ja_turns import spelling
    src=spelling(src)
    # Resolve only well-constrained object/verb combinations. Keep the original
    # subtitles byte-for-byte intact when translating an existing file.
    src=re.sub(r'(?<=[を])脱き(?=ま|な|た|て)','脱ぎ',src)
    src=re.sub(r'機密式(?=の?(?:電動|容器|扉|ドア|バルブ|装置|ドリル|ポンプ|タンク|窓))','気密式',src)
    src=re.sub(r'(?<=[らと])木を(?:たた|叩)(?=く音)','キーを叩',src) if re.search('カチャカチャ|カタカタ|キーボード',src) else src
    src=re.sub('暑い(?=お?(?:湯|茶|紅茶|緑茶|コーヒー|スープ|ミルク|飲み物|料理))','熱い',src)
    src=re.sub(r'((?:靴下|靴|服|上着|コート|シャツ|セーター|ズボン|帽子|ジャケット|下着|サンダル|ブーツ)を)抜(きま|い[ただて]|く)',r'\1脱\2',src).replace('を脱きま','を脱ぎま')
    src=re.sub(r'みそじ(?=ぐらい|くらい|を過ぎ|前後|にな|の人)','三十路',src)
    src=re.sub(r'午前中(?=学校|病院|会社|図書館|部屋|公園|仕事|自宅)','午前中、',src)
    return src

def dialogue(src):
    """Resolve colloquial constructions without changing agent or force."""
    t=re.sub('てもらって(?:も)?(?:いい|良い)ですか','ていただけますか',src)
    t=re.sub('で(?:もら|貰)って(?:も)?(?:いい|良い)ですか','でいただけますか',t)
    t=t.replace('て貰ってもいいですか','ていただけますか').replace('て貰っていいですか','ていただけますか')
    t=re.sub(r'(私|わたし|僕|ぼく|俺)に聞かれても(?=困|分か|わか|知|答え)',r'\1に聞いても',t)
    t=re.sub(r'(?:どうしても|絶対に)(.{1,12})なきゃ(?:だめ|ダメ|駄目)([?？])$',r'どうしても\1なきゃいけないの？',t)
    t=re.sub(r'([一-龥ぁ-ん])に言われて(来た|やった|行った)だけです',r'\1に言われたから\2だけです',t)
    t=re.sub(r'((?:あ|そ|こ)こ)[、,](?=座って)',r'\1に',t)
    t=re.sub(r'(?:って|と)思っていたかった','と思いたかった',t)
    t=t.replace('ってなら、','のなら、')
    t=re.sub('それまでなんじゃない(?=[。？?!！…]|$)','それで終わりなんじゃない',t)
    t=re.sub('^今日で(.{1,12}も)(中学生|高校生|小学生|大学生|社会人|新入生|大人)か(?=[。！!]|$)',r'今日から\1\2なんだな',t)
    t=re.sub(r'^([あそこ]れ)、?(?!は|が|を|も|に|から|で|だ|ほど|って)([^。？!、]{2,16}の[^。？!、]{1,12}です(?:よ|ね)?[。？！?!]?)$',r'\1は\2',t)
    t=t.replace('言われたって、困る','言われても困る').replace('聞いてほしいことがあるんだけど','私の話を聞いてほしいんだけど') if not re.search('に聞いて|から聞いて|の話を',t) else t
    t=re.sub(r'^聞いてない([よぞ]?)、(そんなの|そんな話|そんなこと)([。？！!]*)$',r'\2聞いてない\1\3',t)
    t=re.sub(r'(お?皿|食器|本|椅子|いす|品物|商品|カード)(?:を)?(?:ならべ|並べ)(?=ま|て|た|な|る)',r'\1を並べ',t)
    t=re.sub('だけの苦労(?=が.{0,8}注がれ)','ほどの努力',t) if re.search(r'[くるす]だけの苦労',t) else t
    t=re.sub('ゆらゆら(?!と)(?=[ァ-ヶ一-龥])','ゆらゆらと',t)
    t=re.sub(r'((?:影|光|灯り)が[^。！？]{1,16})(?:を|で)ちらちらした',r'\1にちらついた',t)
    t=re.sub(r'^一人(?=[0-9一二三四五六七八九十]+(?:枚|個|本|冊|杯|点))','一人につき',t)
    return t


def lexical(t):
    """Make unambiguous semantic distinctions before the model decodes."""
    if re.search('朝食|昼食|夕食|食事|刺身|おでん|寿司|鉄板焼き|おかず|晩ご飯|すき焼き|鍋料理|ご馳走',t):
        # A person picking at shared food, not a bird pecking or an
        # object being prodded with a stick.
        if not re.search('指で|フォークで|棒で|鳥が|鼻を|背中|脇腹|くちばし',t):
            t=re.sub(r'(を)つつ(く|いた)(?=[。！!]|$)',lambda m:'を食べ'+('る' if m[2]=='く' else 'た'),t)
    if re.search('実家|結婚|嫁い|夫の|妻の|婚姻',t):
        t=re.sub('^コンカ(?=は実家|と実家|から実家|の近くに実家)','婚家',t)
    t=re.sub(r'(?:焼け出され|やけだされ)(る|た)',lambda m:'火事で家を失'+('う' if m[1]=='る' else 'った'),t)
    t=re.sub('いつまでも(.{0,20})でぐずぐずしていれば',r'いつまでも\1で何もせずにいたら、',t)
    t=re.sub('いずれは(?=火事で家を失う)','いつか',t)
    t=t.replace('火事で家を失うのではないかという不安は常にあった','火事で家を失うのではないかとずっと不安だった')
    if re.search('写真|テレビ|パソコン|スマホ|スマートフォン|タブレット|液晶|カメラ|携帯',t):
        t=re.sub('画面(?:が)?割れてるのに','画面が割れているのに',t)
    t=re.sub(r'([一-龥]{2,8}委員会)員の委員(?=だ|です|であ|[。、])',r'\1の委員',t)
    if re.search('欲望|心|願望|身勝手|他人|自分勝手|わがまま|自分本位',t):
        t=re.sub('自分さえ(?:受ければ|よければ)いい(?=という|と思|なんて|わけ)','自分さえ良ければいい',t)
    if '食べ' in t and re.search('買ってきた|料理|注文した|魚|刺身|たたき|タタキ|弁当|お菓子|おかず',t):
        t=re.sub('が(?:外れ|ハズレ|はずれ)で(?=仕方なく|しかたなく|結局|残し|全部|食べ|がっかり)','がおいしくなかったので、',t)
    if re.search('枝豆|野菜|果物|トマト|りんご|とうもろこし|イチゴ|みかん|キュウリ',t):
        t=re.sub('採れたて|とれたて|穫れたて','収穫したばかりのもの',t)
        t=t.replace('最高にうまい','一番おいしい')
    t=re.sub('目の前だけをにらみ(?=一歩|ひたすら|足|汗)','前だけをじっと見て、',t)
    return t

def nuance(t,prev):
    # A negative inside a potential or conditional can reverse who is
    # asking whom. Only simplify an entire construction, not a substring
    # in an unrelated word (e.g. 行わない).
    t=re.sub(r'([てで])(?:もら|貰)って(?:も)?(?:いい|良い)(?:かな|かしら)?[？?]$',r'\1くれる？',t)
    if re.search(r'てっきり.+(?:と思|って思|とばかり)',t):
        t=re.sub(r'^てっきり[、 ]?','当然',t)
    if re.search(r'(?:くれ|知ら|言|教え|答え|向こう|先方|そっち|話して)',t):
        t=re.sub('((?:私|わたし|僕|ぼく|俺|あたし)が)聞いた(?:んじゃ|のでは)なくて?[、,]?(?=向こう|先方|あっち|そっち|あの人|相手)',r'\1質問したのではなく、',t)
    t=re.sub('((?:そう|こう|ああ|どう)いう)つもりで言った(?:んじゃ|のでは)ない([よんだぞね]*[。!！]*)$',r'\1意味で言ったわけではない\2',t)
    t=re.sub('(やれ|しろ|行け|来い|待て|出せ|帰れ|やめろ|やれよ|払え|言え)って(?:いう)?こと([?？])$',r'\1と言うこと\2',t)

    # Retrospective たら (when / once) and hypothetical たら (if)
    # diverge only with clear evidence. A request or future condition
    # must remain conditional. A short backchannel is handled by Dialogue.
    past=r'帰|戻|着|行|来|入|出|開|閉|起|引っ越|引越|見|聞|調べ|試|食べ|買|乗|降り|着替え'
    if prev and re.search(r'(?:った|した|来た|いた|えた|ました|だった|きた|たの)[のんだよねさわか?？。!！]*$',prev):
        m=re.fullmatch(r'((?:それ)?で[、 ]?)?((?:'+past+r')[ぁ-んっ]{0,5}た)ら(?:ね|さ)?[。…、]*',t)
        if m and re.search(re.match(past,m[2])[0],prev) and not re.search('もし|たら|予定|これから|明日|来年|来月',prev):
            t=(m[1] or '')+m[2]+'ところ、'
    # Weak affirmatives: "it's possible, though ..." and "I might ..."
    # must not be inverted to "I cannot" or "I might not".
    possible={'行け':'行ける','でき':'できる','出来':'できる','会え':'会える','見られ':'見られる',
              '買え':'買える','使え':'使える','食べられ':'食べられる','言え':'言える',
              '払え':'払える','間に合わ':'間に合う','読め':'読める','来られ':'来られる',
              '話せ':'話せる','貸せ':'貸せる','飲め':'飲める','呼べ':'呼べる','取れ':'取れる',
              '歩け':'歩ける','書け':'書ける','頼め':'頼める','待て':'待てる','直せ':'直せる'}
    tentative={'行か':'行く','食べ':'食べる','見':'見る','会わ':'会う','飲ま':'飲む','し':'する',
               '買わ':'買う','やら':'やる','読ま':'読む','話さ':'話す','帰ら':'帰る'}
    m=re.match(r'^(?:まあ[、 ]?)?('+('|'.join(sorted([*possible,*tentative],key=len,reverse=True)))+
               r')(ないこと[もは]|なく[もは])ない(?:んだ)?(けれども|けれど|けど|が)(.*)$',t)
    if m and (m[1] in possible or m[2] in ('ないことも','なくも')):
        t=(possible[m[1]] if m[1] in possible else tentative[m[1]]+'かもしれない')+m[3]+m[4]
    if 'に払わせて' in t and re.search('今度|今日|次は|今回は|次回',t):
        t=re.sub(r'(今度|今日|今回|次回|次)(?:は|こそ|も)?[、 ]?(私|僕|俺)に払わせて(?:ね|よ)?[。!！]*$',lambda m:m[1]+('こそ' if 'こそ' in m[0] else 'は')+m[2]+'が払うよ。',t)
    return t

def prepare(src,prev=''):
    t=lexical(numeric(dialogue(orthography(src)))).replace('下さい','ください')
    t=re.sub(r'背の高さは(?=\d{2,3}(?:cm|センチ))','身長は',t)
    t=re.sub(r'(?<=\d)センチ(?:メートル)?(?=ほど|くらい|ぐらい|です|ある|で|以上|以下|[、。]|$)','cm',t)
    t=conversational(oral(benefactive(nuance(t,prev)),prev),prev)
    # Permission not to act, never a completed event or a reason.
    t=re.sub(r'(帰|戻)らなくても?(?:いい|良い)(よ|です|ですよ|よね)?[。]?$',r'\1る必要はない\2。',t)
    # Granting and receiving are opposite actions.
    t=re.sub(r'貸して(?:もら|貰)い(ます|ました|ません)',r'借り\1',t)
    t=re.sub(r'貸して(?:もら|貰)った',r'借りた',t)
    t=re.sub(r'貸して(?:もら|貰)う(?=[。！？、]|$)','借りる',t)
    t=re.sub(r'貸して(?:もら|貰)えなかった','借りられなかった',t)
    t=re.sub(r'電話を借り(?=た|て|ました|ます|る|なく)','電話機を借り',t)
    t=re.sub(r'(?:ご)?留守中の(?=郵便物|手紙|荷物|宅配便|郵便|小包)','不在中に届いた',t)
    t=re.sub('^(.{1,15})って[、]?思いたかった([。？！!?]*)$',r'\1と思いたかった\2',t)
    t=t.replace('ゆうに半日','少なくとも半日').replace('優に半日','少なくとも半日')
    t=t.replace('三十路','30歳')
    t=re.sub(r'(お化け|オバケ|おばけ)(?!屋敷)','幽霊',t)
    t=re.sub('のっぺらぼう|ノッペラボウ|のっぺら坊','顔のない妖怪',t)
    t=re.sub('日本一の長距離(?=バス|路線|列車|電車)','日本最長の長距離',t)
    t=t.replace('走り書きした','急いで書いた')
    t=t.replace('ってなら、','のなら、')
    if re.search('テスト|試験|問題|用紙|宿題|レポート|課題|プリント|答案|申込書|書類|作文|履歴書',prev):
        t=re.sub(r'^((?:それでは|では|じゃあ?|それじゃあ?)?[\s、]*)出して(ください|くれますか|いただけますか|ね|くれ)([。？！?!]*)$',r'\1提出して\2\3',t)
    if '言います' in t or '言って' in t:
        t=re.sub(r'(おはようございます|いただきます|こんにちは|おやすみなさい|ごちそうさまでした|さようなら)(?=と言)',r'「\1」',t)
    from ja_spoken import disambiguate
    return disambiguate(t,prev)

def attach(prev,following):
    # Join dependent clauses only across short acoustic breaks, never a
    # completed question and its reply or two separate subtitle-file cues.
    if fixed(prev.text):return False
    from ja_pause import terminal_at_pause
    if terminal_at_pause(prev.text,following.text,following.start-prev.end):return False
    if re.fullmatch('分かる|わかる|そうなんだ|なるほど|そうだね',following.text) and re.search('(?:生活|話|会話|家族|仕事|日常|仕事場|会社)の中で$',prev.text):return False
    if prev.text.endswith(('なんか','何か','なんていうか')) and len(prev.text)>5:return False
    if prev.text.endswith(('てて','ちゃって','けどね','てね','だけどね','てさ')) and following.text.startswith(('もう','でも','で','なんか','そう','みたい','ちょっと','それ')):return False
    if prev.reason or following.reason or following.start-prev.end>.43 or following.end-prev.start>7.2:return False
    if len(prev.text)+len(following.text)>47 or prev.text.endswith(('？','?','!','！')):return False
    if (re.fullmatch('(?:で|それも|しかも|そして)?(?:なんと|なんとまあ)?(?:先月|昨年|去年|先週|この間|この前|昨日|今朝|先日)',prev.text)
            and (following.text=='次' or re.match('^(?:[0-9一二三四五六七八九十]+(?:回目|度目|台目)|(?:また|とうとう|ついに))',following.text))):
        return True
    from ja_consensus import dependent
    if dependent(prev.text) and following.text=='次':return True
    if re.match(r'^(はい|うん|いや|えっと|そうですね|いいえ|ううん|そしたら|ところで|別に|でも[、。])',following.text):return False
    if prev.text.endswith(('ください','してよ','でしょ','待って','やめて','助けて','見て','ですよ','だって','って？')):return False
    return bool(re.search(r'(?:は|が|も|ので|から|のに|けど|けれど|たら|れば|なら|って|っていう|って言う|という|的に|くて|[ぁ-ん一-龥]て|で|を|の|、)$',prev.text)
                or prev.text in ('普通','例えば','たとえば','つまり','実は','でも','あの','その','あれ','これ','それ','やっぱり'))
def joined(a,b):
    first=a.text.rstrip('。')
    sep='' if first.endswith(('、','の','って','という','っていう','って言う','を')) else '、'
    if first.endswith('って') and b.text.startswith(('思','考','言')):sep=''
    return first+sep+b.text

def is_past(t):
    return bool(re.search(r'(?:ました|でした)[。!！]*$',t))
def has_past(t):
    return any('가'<=c<='힣' and (ord(c)-0xac00)%28==20 for c in t) or bool(re.search('더군|더라|던 |고 말았',t))
def negative(src):
    if 'ません' in src:
        from ja_register import apology
        if apology(src):return False
        other=re.sub(r'^(?:あの[、, ]*)?(?:すみません|すいません)(?:が[、, ]*|[、,。!！ ]+)','',src,count=1)
        if other!=src and other:return negative(other)
    if re.search(r'(?:少|危|幼|つまら|くだら|もったい|切|汚|情け|だらし|たわい|とんでも|仕方が|しょうが)ない(?:です|んです|の)?[。？！?!]*$',src):return False
    if re.search(r'(?:って|と)言うじゃない(?:ですか)?[。？！?!]*$',src):return False
    if re.search(r'(?:くれ|もらえ|いただけ|くん)ない(?:[?？]|$)|かもしれない|なきゃ|なんじゃない|んじゃないか|(?:高い|安い|大変|面倒|難しい|面白い|楽しい|多い|おいしい|おかしい|すごい|忙しい)じゃない|ないと間に合わない|ませんか|ませんでしょうか|なければなら|ないといけ|なくてはなら|じゃないか|ではないですか|ないですか[？?]',src):return False
    return bool(re.search(r'ません(?:でした)?|なかった|ないで(?:下さい|ください)|ない(?:です|んです)?[。？！?!]*$',src))
def neg_ko(t):
    return bool(re.search('없|않|못|안 |아니|아닌|마세|말아|말고|마요|말라|마십|마세요|마십시오|마[. !]|아닌데|불가|금지|안돼|아닙|아냐|몰라|모르|모른|모릅|힘들|어렵|싫|말자|아님|아닐|마라|말아요',t))
def audit(src,t,terms):
    from ja_spelling import foreign_script
    from ja_register_style import borrowed
    if foreign_script(t) or borrowed(src,t,terms):return '번역 확인 필요'
    if not t or len(t)>max(42,min(160,len(src)*4)) or not re.search('[가-힣]',t):return '번역 확인 필요'
    if re.search(r'[ぁ-んァ-ヶ一-龥]|(.{5,})\1\1|<\||#|https?://|원문[:：]|번역[:：]|설명[:：]',t):return '번역 확인 필요'
    if not number_ok(src,t):return '수치 확인 필요'
    from ja_quoted_wish import protect
    from ja_supposition import distrust
    error=protect(src,t) or distrust(src,t)
    if error:return error
    from ja_polarity import check
    unsafe=check(src,t)
    if unsafe:return unsafe
    from ja_turns import check_roles
    role=check_roles(src,t)
    if role:return role
    if re.search(r'[てで](?:もら|貰)って(?:も)?(?:いい|良い)(?:かな|かしら)?[?？]$',src):
        if not re.search('주|줄|줘|주시|줄래|부탁|해줄|시겠|드릴|실래',t) or re.search('(?:아|어|해|해도|아도|어도) ?(?:돼|될까|괜찮)',t):
            return '부탁 확인 필요'
    if re.search(r'^(?:まあ[、 ]?)?(?:行け|でき|出来|使え|買え|来られ|会え|食べられ|待て|払え|行か|やら|見)(?:ないこと[もは]|なく[もは])ない',src):
        clause=re.split(r'지만|는데|기는|[,.…!?]',t)[0]
        if re.search('(?:없|않|못|안 |불가)',clause) and not re.search(r'(?:건|게|것은|것도|건만은) ?(?:아니|아닌|아냐|아닙)',clause):
            return '부정 표현 확인 필요'
    if re.search(r'[てで]くれる[?？]$',src):
        if re.search(r'(?:내가|제가|나는|저는).{0,10}(?:줄까|할게|하겠습니다)|(?:해|어|아)도 ?(?:돼|될까|되나)',t):
            return '부탁 확인 필요'
    if re.search(r'(?:ったら|したら|たら).{1,33}(?:った|でした|ました|なかった|いなかった|たのよ)[。!！]*$',src):
        if re.search(r'(?:라면|하면|가면|오면|으면) .{0,35}(?:거야|거예요|겁니다|될 거|해요|돼요|거든)[. …]*$',t) and not has_past(t):
            return '시제 확인 필요'

    if re.search(r'はずがない|わけがない|わけね[ぇえー]',src) and not re.search('없|아니|못하|못 해|안 돼|불가능',t):return '부정 표현 확인 필요'
    if re.search('なければならなくな|ことになってしま',src) and re.search('뻔했|뻔 했다|할 뻔|수도 있',t):return '결과 확인 필요'
    if '嫌な' in src and re.search('기분 좋은|유쾌한|즐거운|좋은 상황',t):return '의미 확인 필요'
    if re.search(r'(?:なかった|ない)(?:という)?わけ(?:じゃ|では)ない',src):
        inside=re.split(r'(?:건|것은|게|건만은|건데|건지도) (?:아니|아냐|아닌|아닙|아닐|아녔)',t)
        if len(inside)<2 or not neg_ko(inside[0]):return '부정 표현 확인 필요'
    if re.search(r'(?:私|わたし|俺|僕|ぼく)に聞かれても',src) and re.search(r'(?:내가|제가|나는|저는) (?:물|묻|질문)',t):
        return '방향 확인 필요'
    if re.search('(?:てもらえ|でくれ|てくれ)ない[？?]',src) and not re.search('주|줄|줘|줄래|드릴|달라|해줄|줄까|줄게|해도|시키|주겠',t):
        return '부탁 확인 필요'
    from ja_bridge import intention
    intent,valid=intention(src,t)
    if intent and not valid:return intent+' 표현 확인 필요'
    if not intent and negative(src) and not neg_ko(t):
        if 'んじゃなかった' not in src or not re.search(r'지 말(?:걸| 걸|았어야)',t):return '부정 표현 확인 필요'
    if is_past(src) and not has_past(t):return '시제 확인 필요'
    if re.search('(?:もら|貰)っ?た|(?:もら|貰)いました',src) and re.search('달라고 했|부탁했|요청했',t):
        return '방향 확인 필요'
    from ja_pragmatics import mismatch
    if mismatch(src,t):return '방향 확인 필요'
    if re.search(r'貸し(?:ました|ます)|貸してあげ',src) and '빌렸' in t:return '방향 확인 필요'
    if re.search('ていただけますか|でいただけますか',src) and not re.search('주|줄|주시|부탁|실 수|실래|시겠',t):return '부탁 확인 필요'
    if re.search('たかった',src) and not re.search('싶|바랐|원했',t):return '의미 확인 필요'
    if '提出して' in src and not re.search('제출|(?:^| )내(?:[세어주놓]| )|걷어',t):return '문맥 확인 필요'
    if 'を脱' in src and '뽑' in t:return '번역 확인 필요'
    if re.search('忙し|いそがし',src) and re.search('서투|서툴|서툰',t):return '의미 확인 필요'
    if '忙し' in src and not re.search('바[쁘빠쁜빴뻐뿌쁠쁨]|분주|쉴 틈|정신없|정신 없|한창',t):return '의미 확인 필요'
    if any(k in src and v.replace(' ','') not in t.replace(' ','') for k,v in terms):return '용어 확인 필요'
    if re.search(r'[0-9]서[는를]|(?<![0-9])00[엔원]|(?:년|월|일) 전후 전후',t):return '번역 확인 필요'
    return ''

def subtitle(t):
    t=t.strip().replace('네네 그렇','네, 그렇')
    if t.startswith('"') and t.endswith('"') and t.count('"')==2:t=t[1:-1].strip()
    elif t.count('"')==2:
        left,quoted,right=t.split('"')
        t=left+'“'+quoted+'”'+right
    elif t.count('"')==1 and re.search(r'"(?:라|이?고|이라|냐고|며)',t):
        t='“'+t.replace('"','”')
    elif t.count('"')==1:t=t.replace('"','')
    t=re.sub(r'(몇)(시|분|초|명|개|권|층|살)',r'\1 \2',t)
    t=re.sub(r'([가-힣])는거([야냐지])',r'\1는 거\2',t)
    t=t.replace('할수 있','할 수 있').replace('할수 없','할 수 없').replace('할수도','할 수도')
    t=t.replace('다음주','다음 주').replace('신경쓰','신경 쓰').replace('말해줬으면','말해 줬으면').replace('안해도','안 해도').replace('맡아줄래','맡아 줄래').replace('줄수 있','줄 수 있')
    t=t.replace('그럴리가','그럴 리가').replace('까지 입니다','까지입니다').replace('안될까요','안 될까요').replace('해주시겠','해 주시겠').replace('해주시면','해 주시면').replace('제 시간에','제시간에')
    t=re.sub(r'([가-힣])리가 (없|있)',lambda m:m[1]+' 리가 '+m[2] if (ord(m[1])-0xac00)%28==8 else m[0],t)
    t=re.sub(r'(\d+(?:\.\d+)?(?:cm|mm|km|kg|m|g|ml|%))(?=정도|가량)',r'\1 ',t)
    t=re.sub('사온(?= )','사 온',t)
    t=t.replace('안가져','안 가져').replace('안된다는건','안 된다는 건').replace('안되는건','안 되는 건')
    t=re.sub(r'(한|두|세|네|[0-9]+)명(분)? 입니다',r'\1 명\2입니다',t)
    t=re.sub('([가-힣])는 것 뿐',r'\1는 것뿐',t)
    t=t.replace('온 것 뿐','온 것뿐').replace('지난 번','지난번')
    t=t.replace('안갈래','안 갈래').replace('안했','안 했').replace('안돼.','안 돼.').replace('안돼?','안 돼?')
    t=re.sub(r'([해봐어려여워켜쳐])주(실|시|면|셔|겠|세|셨|려|는|라고)',r'\1 주\2',t)
    t=t.replace('해야해서','해야 해서').replace('안되서','안 돼서').replace('바꾼거','바꾼 거')
    return re.sub(r'\s+([,.!?])',r'\1',t)

def wrap(text,limit=27):
    from ja_layout import balanced
    return balanced(text,limit)

def numeric_split(previous,current,segment_change):
    """Preserve the spoken boundary of a number at an ASR segment break."""
    number=r'0-9０-９零〇一二三四五六七八九十百千万億'
    return bool(segment_change and re.search('['+number+']$',previous.strip()) and
                re.match('['+number+']',current.strip()))

def enumeration(src):
    # Require explicit delimiters, a regular counting sequence and a final
    # repeated count followed by a Japanese classifier. Never guess from
    # the surface digits alone (e.g. the amount 12,344 yen).
    t=unicodedata.normalize('NFKC',src)
    m=re.fullmatch(r'([1-9](?:\s*[,、]\s*[1-9]){2,8})\s*[,、]\s*([1-9])(種類|個|枚|冊|本|人|つ|杯|台)(?:ある|いる|あるん|いるん|だ|だっ|です|あります|います)(のよ|よ|ね|の|んです|んだ)?[。!?！？]*',t)
    if not m:return None
    digs=[int(c) for c in re.findall('[1-9]',m[1])]
    if digs!=list(range(1,len(digs)+1)) or digs[-1]!=int(m[2]):return None
    return digs,m[3]

def spoken_total(src):
    result=enumeration(src)
    if not result:return ''
    digs,measure=result
    unit={'種類':'종류','個':'개','枚':'장','冊':'권','本':'개','人':'명','つ':'개','杯':'잔','台':'대'}[measure]
    numbers=['','하나','둘','셋','넷','다섯','여섯','일곱','여덟','아홉']
    line=', '.join(numbers[i] for i in digs)
    n=len(digs)
    form=['','한','두','세','네'][n] if n<5 else numbers[n]
    polite=bool(re.search('です|ます',src))
    end=('이에요.' if polite else '이야.') if unit in ('명','장','권','잔') else ('예요.' if polite else '야.')
    return line+'… '+form+' '+unit+end

def benefactive(t):
    # When the beneficiary is the speaker and the other participant is
    # explicit, Japanese 〜てもらった describes a favour actually received.
    # Do not change hypothetical/negative requests or third-person subjects.
    prefixes=r'((?:(?:今朝|昨日|きのう|さっき|今日|この前|先週|先日|昨夜|去年)[は、 ]*)?)'
    speaker=r'(?:(?:私|わたし|僕|ぼく|俺|あたし)[はが][、 ]*)?'
    who=r'((?:[一-龥ぁ-んァ-ヶー]{1,8}(?:さん|ちゃん|様|くん|君|先生)|父|母|弟|妹|姉|兄|両親|友達|友人|先輩|後輩|先生|彼女|彼|上司|同僚))'
    what=r'([^、。!！？?はがにへ]{0,14}?(?:送って|見せて|届けて|渡して|返して|教えて|書いて|作って|買って|手伝って|直して|払って|読んで|探して|運んで|持って|撮って|選んで|予約して))'
    m=re.fullmatch(prefixes+speaker+who+'(?:に|から)'+what+r'(?:もら|貰)(った|いました)([。!！]*)',t)
    if not m:
        # With an explicit giver the Japanese てもらったの? construction
        # asks about a favour received. Keep the hearer implicit.
        query=re.fullmatch(r'((?:(?:昨日|今日|今朝|さっき|今度|去年|一昨日|この前|先日|先週|先月|昨夜)[もは、 ]*)?)'
            +r'((?:お兄さん|お姉さん|お父さん|お母さん|おばあさん|おじいさん|友人|親戚|友達|両親|先輩|後輩|先生|彼女|兄|姉|弟|妹|母|父|同僚|[ァ-ヶ一-龥]{2,6}(?:さん|ちゃん|くん|先生)))に'
            +r'([^？?。はがに]{0,12}?(?:送って|見せて|届けて|教えて|書いて|作って|買って|手伝って|直して|払って|読んで|探して|運んで|持って|撮って|選んで|予約して))(?:もら|貰)った(の|んですか)[？?。]?',t)
        if query:
            when,actor,action,ending=query.groups()
            return when+actor+'が'+action+('くれたの？' if ending=='の' else 'くれたんですか？')
        return t
    when,actor,act,end,punct=m.groups()
    if act.endswith('返して'):return t
    target='私に' if act.endswith(('送って','見せて','届けて','渡して','教えて')) else '私のために'
    if act.endswith('手伝って'):target=''
    return when+actor+'が'+target+act+('くれました' if end=='いました' else 'くれた')+punct

def conversational(t,prev):
    # Only use an adjacent topic to narrow common polysemous words.
    # Never copy a sentence from a previous cue into the translation.
    if 'プラン' in t and re.search('携帯|電気|水道|料金|通信|光回線|スマホ|月額|データ容量|値上げ|割引|サブスク|割安|安いプラン',prev+t):
        t=re.sub('電気の?(?:契約|料金)?プラン','電気料金プラン',t)
        t=re.sub('(?<!料金)(?<!ご利用)プラン','料金プラン',t)
        t=re.sub('(?:現状|今|現在)(?:を)?(?:募集|補修)してい?る(?=料金プラン)','今申し込める',t)
    if re.search('プラン|契約|登録|入会',prev):
        t=re.sub(r'^もうできなくなっちゃってて','もう契約できなくなっちゃって',t) if '契約' in prev else t
    t=re.sub('([ぁ-ん一-龥ァ-ヶ]+料金プラン)っていうのが(?:もともと|元々)契約してたのが','もともと契約していた\\1が',t)
    t=re.sub('すごいお得感がすごいある','とてもお得な',t)
    t=re.sub('^(?:あっ)?(?:ねえ|ねぇ)あのさ','あのね',t)
    t=re.sub('^それ[がを](?=引っ越すと)','',t)
    t=t.replace('時間制限があるじゃないけど','時間制限があるわけじゃないけど')
    t=re.sub('何て言うのかな(?=[何一-龥])','何て言うのかな、',t)
    t=re.sub('^それが何だろ(?:う)?(?=[一-龥])','えっと、',t)
    t=re.sub('何時から何時は','何時から何時までは',t)
    t=re.sub('みたいな(?:もの|こと|の|この)が一日の中に','みたいなのが、一日の中に',t)
    t=re.sub('一日の中に','一日のうちに',t)
    t=re.sub(r'^この前(?:ね|さ)[、 ]?(?=(?:うち|引っ越|引越|結婚|買っ|新し|友達|駅|帰っ|病院|家族))','この前、',t)
    t=re.sub('お引っ越ししたの[。]','引っ越したの。',t)
    t=t.replace('めっちゃ','すごく')
    t=re.sub(r'^(高い|安い|暑い|寒い|遠い|近い)(混んでる|混んでいる|人が多い|時間がない|疲れる)(し|よね|ね)',r'\1し、\2\3',t)
    t=re.sub(r'ゆらゆらと([^。！？、]{1,8})が揺れて',r'\1がゆらゆら揺れて',t)
    t=re.sub('(?:カチャカチャ|カタカタ)と(?:キー|キーボード)を(?:叩|たた)く音','キーボードを打つ音',t)
    t=re.sub('^もう何か(?=安い|高い|本当|すごい|全然)','なんか',t)
    return t

def oral(t,prev):
    # Negative colloquial endings can easily turn into an affirmative
    # rhetorical question. Keep がない and ではない distinct.
    t=re.sub(r'わけ(?:が)?(?:ねえ|ねぇ|ねー|ない)(じゃん|じゃねえか|んだよ|よ|だろ|でしょう)?(?=[!！。?？、]|$)',
             lambda m:'はずがない'+('じゃん' if m[1] in ('じゃん','じゃねえか') else m[1] or 'よ'),t)
    t=re.sub(r'わけ(?:は)?[な無]い(?:んだ|だろう)', 'はずがないんだ',t)
    t=re.sub('じゃね[えぇー]か','じゃないか',t)
    t=re.sub('分かんない|わかんない','分からない',t)
    t=re.sub('分かんなくて|わかんなくて','分からなくて',t)
    t=re.sub(r'する(?:羽目|はめ|ハメ)にな(った|りました)',r'しなければならなくな\1',t)
    t=re.sub(r'(?:羽目|はめ|ハメ)にな(った|りました)',lambda m:'ことになってしま'+('いました' if m[1]=='りました' else 'った'),t)
    if re.search('就職|働き|働い|就く|仕事を|になりたい|になるつもり|進学',t):
        t=re.sub('(学校|高校|大学|中学|専門学校|小学校)を出たら',r'\1を卒業したら',t)
    t=re.sub('ふとん|フトン','布団',t)
    t=re.sub(r'布団で(?:寝|ね)ながら(?=つか|使|見|読|ゲーム|スマホ|話|操作)','ふとんの中で横になって',t)
    t=re.sub(r'つかって(?=る|い[るま])','使って',t) if re.search('横になって|アプリ|道具|端末|機械|パソコン|ベッド',t) else t
    t=re.sub('早退しますね[。!]?$','早退します。',t)
    t=re.sub(r'冷え(?:過|す)ぎが問題','冷えすぎるのが問題',t)
    t=re.sub('^冷房では冷えすぎるのが問題','冷房の場合、冷やしすぎるのが問題',t)
    t=re.sub(r'^((?:[^、。]{1,7}(?:さん|先生)|弟|妹|母|父|兄|姉|彼女|彼))は([^、。]{2,12}が(?:上手|得意))なので、?教えてもら(いました|った)',
             r'\1は\2なので、\1から習\3',t)
    # Suppress fillers only in unambiguous grammatical positions, with
    # the raw recognition retained in the Japanese track.
    if re.search('お盆|連休|休日|休み|休暇|年末年始|夏休み|冬休み',t+prev):
        if prev.endswith(('前','昨日','先週','この間','先月')) and re.match('^ま[でだ]',t):
            t=re.sub('^ま[でだ]','この前まで' if prev.endswith('この前') else 'まで',t)
    # The tentative かな at the end of an answer is often a hedge.
    # Only expand the limiting construction with a clear preceding activity.
    t=re.sub(r'((?:家族|親戚|友達|仲間|みんな|皆|子供|子ども|友人|両親|彼女|彼)と(?:一緒に)?|家で|自宅で)(?:ゆっくり|のんびり)(?:過ごす|する)(?:ぐ|く)らいしかしてな(?:い|かった)かな[。…]?$',
             r'\1のんびり過ごしただけだよ。',t)
    t=re.sub('^(?:あのさ|あのね|ねえ)[、 ]?(?:この前|この間)(?:ね|さ)?[。…]?$','あのね、ついこの間さ。',t)
    t=re.sub(r'^(?:おっ?|あっ?)?(?:でも)?(お盆|お正月|夏休み|冬休み|休日|休み|連休|週末|休暇)の正しい過ごし方[。…]?$',
             r'それが\1の正しい過ごし方だね。',t)
    t=re.sub(r'^(?:あれか|そうか)?(?:なんか|何か)?(?:やっぱり?)?(高い|安い|大変|面倒|難しい)じゃない[。、]?(?:その|なんか)*(出かける|行く|旅行する)にしてもさ[。…]?$',
             r'どこかに\2にしてもやっぱり\1じゃない。',t)
    t=re.sub(r'^(?:何か|なんか)?どっか行ったりとか(?:何か|なんか)?こうやってた[。？?]?$','どこかに行ったり、何かした？',t)
    t=re.sub(r'混雑もするし(?:なんか|何か)?[。…]?$','混雑もするし…',t)
    t=re.sub(r'([ぁ-ん一-龥])なかったわけ(?:じゃ|では)ない',r'\1なかったというわけではない',t)
    t=re.sub(r'([ぁ-ん一-龥])ないわけ(?:じゃ|では)ない',r'\1ないというわけではない',t)
    t=re.sub(r'^(?:家で|自宅で)ゆっくりしてた(?:ほう|方)がいいかなみたいな[。…]?$','家でのんびりしていた方がいい気がする。',t)
    t=re.sub(r'(だったら|それなら)(家|自宅)でゆっくりしてた(?:ほう|方)がいいかなみたいな[。…]?$',r'\1\2でのんびりしていたほうがいい気がする。',t)
    t=re.sub(r'^(.{1,24}たのは)(今日|昨日|一昨日|先週|先月|今年|去年|一昨年)じゃなくて(今日|昨日|一昨日|先週|先月|今年|去年|一昨年)[。]?$',r'\1\2ではなく\3だ。',t)
    t=re.sub(r'出来ないことはないけど','出来ないというわけではないけど',t)
    t=re.sub('^いや普通になんか','いや、いつも通り',t)
    t=re.sub(r'実家(?:に)?帰って','実家に帰って',t)
    t=re.sub('^(なんか|何か)?どっか','どこか',t)
    t=re.sub('行ったりとか(?:なんか|何か)こうやってた[。？?]?$','行ったり、何かしたりした？',t)
    t=re.sub('(?:こう|その)?なんか[。…]?$','…',t) if len(t)>8 and re.search('するし|だけど|なので',t) else t
    t=re.sub('^お盆(?:と)?(?:言ったら|いったら)','お盆といえば、',t)
    t=re.sub('何でわざわざ','なぜわざわざ',t)
    t=t.replace('嫌なコンディション','嫌な状況').replace('でいかなきゃ','で行かなきゃ')
    t=re.sub('^((?:洋服|服|本|靴|肉|魚|花|酒|文房具|八百|パン|ケーキ|お菓子|おもちゃ|雑貨|果物|電気|自転車|米|うどん|そば|寿司|ラーメン)屋)さんは','\\1の人は',t)
    t=re.sub('に半々に言った','の両方に向かって言った',t) if re.search('と[^、。]{1,6}に半々に言った',t) else t
    t=re.sub('^(.{1,9})ということではない[。]$',r'\1という意味ではない。',t)
    return t
