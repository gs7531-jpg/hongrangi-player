"""Causatives, indirect requests and overt transfers. Match an entire
utterance; never use a nearby noun to infer the participant. A source
with an extra clause, name, double negation or quote falls through."""
import re
from ja_verbs import ALL

def end_particle(t,a='이',b='가'):
    return t+(a if (ord(t[-1])-44032)%28 else b)
def obj(t):
    return end_particle(t,'을','를')

# Speaker asks permission to do something. Do not interchange てくれ
# (do it for me) with させてくれ (let me do it).
def stem(row):
    base,neg,conditional,te,*_=row
    if base.endswith('する'):return base[:-2]+'させて'
    if base in ('来る','くる'):return base[:-1]+'させて'
    return neg+('させて' if te==neg+'て' else 'せて')
_GRANTED='話す 言う 行く 帰る 戻る 待つ 見る 読む 書く 使う 渡す 返す 払う 呼ぶ 出る 休む 出かける 決める 助ける 誘う 断る 伝える 謝る 始める 続ける 手伝う やる する 撮る 考える 遊ぶ 迎えに行く 迎えに来る'.split()
_ACTION='説明 確認 連絡 質問 相談 電話 準備 予約 練習 勉強 運転 修理 参加 登録 反対 仕事 注文 掃除 返事'.split()
PERMIT={stem(row):row for row in ALL if row[0] in _GRANTED or row[0].removesuffix('する').removesuffix('を') in _ACTION}
_ADVERBS={None:'','ちょっと':'잠깐 ','少し':'조금 ','もう少し':'조금 더 ','もうちょっと':'좀 더 ',
          '先に':'먼저 ','自分で':'직접 ','一度':'한 번 ','一回':'한 번 ','一度だけ':'한 번만 ',
          'もう一回':'한 번 더 ','もう一度':'다시 한번 ','最後まで':'끝까지 ','今度は':'이번엔 ',
          '今だけ':'지금만 ','今日は':'오늘은 ','明日は':'내일은 ','たまには':'가끔은 ','ゆっくり':'천천히 '}
def permit(t,q):
    m=re.fullmatch(r'(私にも|僕にも|俺にも|私に|僕に|俺に|私が|僕が|俺が)?(ちょっと|少し|もう少し|もうちょっと|先に|自分で|一度だけ|一度|一回|もう一回|もう一度|最後まで|今度は|今だけ|今日は|明日は|たまには|ゆっくり)?(.{1,16}?せて)(くれない|くれないかな|くれませんか|くれる|くれますか|もらえない|もらえないかな|もらえませんか|もらってもいい|もらってもいいかな|もらってもいいですか|いただいてもいいですか|いただけませんか|ください|下さい|くださいませんか|ほしい|ほしいです)',t)
    if not m:return ''
    who,when,verb,tail=m.groups()
    if verb not in PERMIT:return ''
    if not q and tail in ('くれる','くれない','もらえない','もらってもいい'):return ''
    if q and tail in ('ください','下さい','ほしい','ほしいです'):return ''
    _,_,_,_,ko,plain,_=PERMIT[verb]
    explicit=who or ''
    formal=bool(re.search('です|ます|ません|くださ|下さ',tail))
    me=('저도 ' if formal else '나도 ') if explicit.endswith('にも') else ('제가 ' if formal else '내가 ')
    if not who and verb in ('させて','やらせて') and tail.startswith('くれ'):return ''
    adverb=_ADVERBS[when]
    if tail in ('ください','下さい','ほしい','ほしいです'):
        # '私にやらせて' is not an order directed at the listener.
        if not who and verb in ('やらせて','させて'):return ''
        suffix='해 주세요.' if formal and tail!='ほしいです' else '해 주셨으면 해요.' if formal else '해 줬으면 해.'
        return me+adverb+ko+'게 '+suffix
    if verb=='手伝わせて' and not adverb:adverb='좀 '
    if verb=='助けさせて':plain='도와'
    return me+adverb+plain+'도 '+('될까요?' if formal else '될까?')

_HUMAN={'私':'나','僕':'나','俺':'나','あなた':'너','君':'너','彼':'그 사람','彼女':'그 사람','彼氏':'남자 친구',
        '父':'아빠','母':'엄마','お母さん':'엄마','お父さん':'아빠','祖母':'할머니','祖父':'할아버지',
        '妹':'여동생','弟':'남동생','友達':'친구','友だち':'친구','同僚':'동료','後輩':'후배',
        '先輩':'선배','店長':'점장님','上司':'상사','先生':'선생님','部長':'부장님','課長':'과장님','社長':'사장님',
        '担当者':'담당자','受付':'접수처','係の人':'담당자','スタッフ':'직원','店員':'점원','本人':'본인'}
_SENIOR={'先生','店長','部長','課長','社長','お母さん','お父さん','祖父','祖母','上司','先輩','父','母'}
_PERSON='(?:'+'|'.join(sorted(_HUMAN,key=len,reverse=True))+')'
_TASK={'説明':'설명','確認':'확인','連絡':'연락','電話':'전화','手続き':'수속','予約':'예약','修理':'수리',
       '交換':'교환','案内':'안내','登録':'등록','準備':'준비','対応':'처리','相談':'상담','再確認':'재확인',
       '報告':'보고','返事':'답변','紹介':'소개','注文':'주문','署名':'서명','記入':'기입','翻訳':'번역','点検':'점검'}
def indirect(t,q):
    m=re.fullmatch('('+_PERSON+r')に(もう一度|もう一回|一度|一回|直接|先に|あとで|後で|すぐ|ちゃんと)?([一-龥ぁ-ん]{2,5}?)(?:を)?して(?:もらって|貰って)(ください|下さい|ね|くれる|くれますか|くれませんか|ほしい|ほしいです)?',t)
    if m and m[3] in _TASK:
        if m[1] in ('私','僕','俺','あなた','君'):return ''
        who=_HUMAN[m[1]]+('께 ' if m[1] in _SENIOR else '에 ' if m[1]=='受付' else '한테 ')
        if m[4] in ('くれる','くれますか','くれませんか') or q:return ''
        when={'直接':'직접 ','後で':'나중에 ','あとで':'나중에 ','すぐ':'바로 ','ちゃんと':'제대로 '}.get(m[2],_ADVERBS.get(m[2],''))
        if not m[4]:return ''
        end={'ね':'부탁해.','ほしい':'부탁했으면 해.','ほしいです':'부탁해 주셨으면 해요.'}.get(m[4],'부탁하세요.')
        return who+when+_TASK[m[3]]+'해 달라고 '+end
    m=re.fullmatch('('+_PERSON+r')(?:に|から)(だまってて|黙ってて|黙っていて|秘密にして|内緒にして|何も言わないで|誰にも言わないで|言わないで|言わないでくれ|待ってて|待っていて|手伝って|残って|先に帰って)(?:って|と)(頼まれた|頼まれました|頼まれたんです|頼まれたんだ|頼まれちゃった|頼まれたんだよ|頼まれたの)',t)
    if m and not q and m[1] not in ('私','僕','俺','受付'):
        who=end_particle(_HUMAN[m[1]])
        verb={'秘密にして':'비밀로 해','内緒にして':'비밀로 해','誰にも言わないで':'아무한테도 말하지 말아',
              '言わないで':'말하지 말아','言わないでくれ':'말하지 말아','待ってて':'기다려','待っていて':'기다려',
              '手伝って':'도와','残って':'남아','先に帰って':'먼저 돌아가'}.get(m[2],'아무 말도 하지 말아')
        end=('하셨어' if m[1] in _SENIOR else '했어')+('요' if m[3].endswith(('ました','です')) else '')
        return who+' '+verb+' 달라고 '+end+'.'
    return ''

_THINGS={'本':'책','車':'차','傘':'우산','時計':'시계','鍵':'열쇠','お金':'돈','ノート':'노트','漫画':'만화책',
         'ペン':'펜','財布':'지갑','携帯':'휴대폰','スマホ':'스마트폰','携帯電話':'휴대폰','教科書':'교과서',
         '充電器':'충전기','パソコン':'컴퓨터','自転車':'자전거','辞書':'사전','カメラ':'카메라','カード':'카드'}
def transfer(t,q):
    m=re.fullmatch('('+_PERSON+r')(?:に|から)借りた([一-龥ぁ-ヶー]{1,7})を('+_PERSON+r')に(貸した|貸しちゃった|貸してあげた|貸しました|貸したんです|貸したよ|貸したの)',t)
    if not m or m[2] not in _THINGS or m[1]==m[3] or q:return ''
    a,b=m[1],m[3]
    if a in ('私','僕','俺','受付') or b in ('私','僕','俺','受付') or _HUMAN[a]==_HUMAN[b]:return ''
    src=_HUMAN[a]+('께' if a in _SENIOR else '한테')
    dst=_HUMAN[b]+('께' if b in _SENIOR else '한테')
    end='빌려드렸' if b in _SENIOR else '빌려줬'
    if m[4]=='貸しちゃった':end='빌려드려 버렸' if b in _SENIOR else '빌려줘 버렸'
    return src+' 빌린 '+obj(_THINGS[m[2]])+' '+dst+' '+end+('어요.' if m[4] in ('貸しました','貸したんです') else '어.')

def wanted(t,q):
    m=re.fullmatch(r'(ただ|ただただ)?(私の|僕の|俺の)?(話|はなし|言い分|説明|気持ち|相談|お願い|悩み|意見)(?:を|は)?(ちゃんと|少し|最後まで|一度|一度だけ|もう一度|もう一回|ちょっと)?(聞いて|聞いといて|分かって|わかって|理解して|受け止めて|信じて)(?:もらいたかった|貰いたかった|ほしかった|欲しかった)(だけ|だけだ|だけだよ|だけなんだ|だけなんです|だけです|だけだった|だけなの|だけなのに|んだけど|んです|です)?',t)
    if not m or q:return ''
    if m[3] in ('気持ち','お願い') and m[5].startswith('聞'):return ''
    if m[3]=='お願い' and m[5] in ('分かって','わかって','信じて'):return ''
    polite=bool(m[6] and m[6].endswith('です'))
    owner=('제 ' if polite else '내 ') if m[2] else ''
    name={'話':'얘기','はなし':'얘기','言い分':'입장','説明':'설명','気持ち':'마음','相談':'고민','お願い':'부탁',
          '悩み':'고민','意見':'의견'}[m[3]]
    how='제대로 ' if m[4]=='ちゃんと' else _ADVERBS[m[4]]
    verb={'聞いて':'들어','聞いといて':'들어 둬','分かって':'알아','わかって':'알아','理解して':'이해해','受け止めて':'받아들여','信じて':'믿어'}[m[5]]
    just=(m[6] or '').startswith('だけ')
    end='했을 뿐' + ('인데…' if m[6]=='だけなのに' else '이에요.' if polite else '이야.') if just else '했는데…' if m[6]=='んだけど' else '했어요.' if polite else '했어.'
    return ('그냥 ' if m[1] or just else '')+owner+obj(name)+' '+how+verb+' 줬으면 '+end

def resolve(src):
    if not src or len(src)>56 or re.search(r'[\dA-Za-z「」『』<>【】…／\n\[\]\\]',src):return ''
    t=re.sub(r'[、, \t]','',src)
    q=bool(re.search(r'[?？][!！]*$',t))
    t=t.rstrip('。?.!？！')
    if re.search(r'[。?.!？！]',t):return ''
    return permit(t,q) or indirect(t,q) or transfer(t,q) or wanted(t,q)
