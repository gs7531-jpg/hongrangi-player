"""Counters in conversational Japanese and Korean. No glossary updates.
A single 一歩 can be metaphorical. 二三百 means 'two or three hundred'
in conversation, never silently resolve it to 2300."""
import re,unicodedata

FIG='零〇一二三四五六七八九十百千万億'
SEQ=r'[0-9'+FIG+r']{1,13}'
JSTEP=re.compile(r'(?<![0-9.'+FIG+'])('+SEQ+r')\s*歩(?!道|合|兵|行者|調|留|幅|数計)')
NATIVE={'한':1,'두':2,'세':3,'네':4,'다섯':5,'여섯':6,'일곱':7,'여덟':8,'아홉':9,'열':10}
SINO='영일이삼사오육칠팔구십백천만억'
KSTEP=re.compile(r'(?<![0-9.가-힣])([0-9'+SINO+r']{1,13}|'+'|'.join(NATIVE)+r')\s*(걸음|보)(?=가|로|으로|씩|마다|까지|이면|쯤|가량|째|에서|부터|조차|정도|이나|만|에|을|를|은|는|이|나|도|다|야|밖|라|[ .,!?…]|$)')
def canonical(s):
    from ja_dialog import integer
    s=unicodedata.normalize('NFKC',s)
    s=re.sub(r'(?<=\d),(?=\d{3}(?!\d))','',s)
    def sub(m):
        n=m[1]
        if n=='一' or re.search('[一二三四五六七八九]{2}[十百千万]',n):return m[0]
        return str(integer(n))+'歩'
    return JSTEP.sub(sub,s)
def paired(src,ko):
    """Normalize for comparison only. Match quantities next to their own units."""
    from ja_dialog import integer
    src=canonical(src)
    if re.search(r'[一二三四五六七八九]{2}[十百千万]歩',src):return False
    values=[m[1] for m in JSTEP.finditer(src) if m[1].isdigit()]
    if not values:return
    ko=unicodedata.normalize('NFKC',ko).replace('\n',' ')
    ko=re.sub(r'(?<=\d),(?=\d{3}(?!\d))','',ko)
    table=str.maketrans(SINO,'零一二三四五六七八九十百千万億')
    seen=[]
    def sub(m):
        v=m[1]
        if len(v)==1 and v in '영일이삼사오육칠팔구':return m[0]
        n=NATIVE[v] if v in NATIVE else integer(v.translate(table))
        seen.append(str(n))
        return str(n)+'걸음'
    ko=KSTEP.sub(sub,ko)
    if seen!=values:return False
    return src,ko

def number_phrase(n):
    if n=='1000':return '천'
    if n=='10000':return '만'
    if n.endswith('000') and len(n)==4:return n[0]+'천'
    if n.endswith('0000') and len(n)==5:return n[0]+'만'
    return format(int(n),',')
def activity(t):
    """Produce short, fully matched activity goals, including both alternatives."""
    s=canonical(t)
    m=re.fullmatch(r'(\d{2,6})歩(?:も|まで)?(?:届|行|い)かない(?:んだ)?(?:よね|ね|よ)?(?:[。、 ]?(日々の生活|普段の生活|日常生活|普段|毎日)(?:の中)?(?:だと|で|では|だとね|なんて)?)?',s)
    if m:
        return ('평소에는 ' if m[2] else '')+number_phrase(m[1])+' 걸음도 안 돼.'
    s=re.sub('(?<=歩)(?:とか|や|か|、)(?=\\d+歩)','、',s)
    m=re.fullmatch(r'(毎日|一日に|1日に|毎朝|毎晩|今日も|今日は)?(?:目指せ|目標は)(\d{1,6})歩(?:、(\d{1,6})歩)?(?:とか)?((?:とか|っ)?て(?:言う|いう)じゃない(?:ですか)?|だよ|です|だ|だね|だな|にしよう)?[!！?？]*',s)
    if m:
        when={'毎日':'매일 ','一日に':'하루에 ','1日に':'하루에 ','毎朝':'매일 아침 ','毎晩':'매일 저녁 ','今日も':'오늘도 ','今日は':'오늘은 '}.get(m[1],'')
        amount=number_phrase(m[2])+' 보'
        if m[3]:amount+='나 '+number_phrase(m[3])+' 보'
        goal=when+amount
        if m[4] and re.search('じゃない',m[4]):
            return goal+'를 목표로 하라고들 하잖'+('아요.' if 'ですか' in m[4] else '아.')
        if m[4]=='にしよう':return goal+'를 목표로 하자.'
        if '目指せ' in s:return goal+'를 목표로!'
        return goal+'가 목표'+{'です':'예요.','だね':'네.','だな':'구나.'}.get(m[4],'야.')
    m=re.fullmatch(r'(?:で)?(?:何か|なんか)?(?:(\d{1,6})歩歩くと(?:何か|なんか)?)?(\d{1,6})歩(?:ごと|毎)に(?:こう)?(ポイント|コイン|マイル)(?:が|を)?(?:もらえる|貰える|たまる|貯まる)(?:みたいな|ような)?(?:(?:の|アプリ)(?:を)?(入れてるけど|入れているけど|入れてるんだけど|入れた|使ってる|使っています))?',s)
    if m:
        obj={'ポイント':'포인트','コイン':'코인','マイル':'마일리지'}[m[3]]
        accrued=re.search('たまる|貯まる',s)
        what=obj+('이' if obj=='코인' else '가') if accrued else obj+('을' if obj=='코인' else '를')
        lead=(number_phrase(m[1])+' 걸음을 걸으면, ') if m[1] else ''
        step=number_phrase(m[2])+' 걸음마다 '+what+' '
        if not m[4]:return lead+step+('쌓여.' if accrued else '받을 수 있어.')
        final={'入れた':'깔았어.','使ってる':'쓰고 있어.','使っています':'쓰고 있어요.'}.get(m[4],'깔아 뒀는데…')
        return lead+step+('쌓이는' if accrued else '받는')+' 앱을 '+final
    m=re.fullmatch(r'(?:で|それで)?(?:何か|なんか)?(スマホ|スマートフォン|携帯|携帯電話|パソコン|iPhone|アイフォン|タブレット)に(?:ね|は|あの)?(歩数計|万歩計|家計簿|辞書|翻訳|地図|天気予報|カレンダー|音楽|乗換案内|英会話)(?:の)?(?:アプリ)?(?:を)?(入れてる|入れている|入れた|入れました|入れてます|入れてある)(んだけど|けど|んだよ|よ|んですけど|んです)?(?:アプリで)?(?:あるよね)?',t)
    if m:
        device={'パソコン':'컴퓨터','iPhone':'아이폰','アイフォン':'아이폰','タブレット':'태블릿'}.get(m[1],'스마트폰' if 'スマ' in m[1] else '휴대폰')
        app={'歩数計':'만보기','万歩計':'만보기','家計簿':'가계부','辞書':'사전','翻訳':'번역','地図':'지도','天気予報':'날씨','カレンダー':'달력','音楽':'음악','乗換案内':'대중교통','英会話':'영어 회화'}[m[2]]
        tail={'んだけど':'깔아 뒀는데…','けど':'깔아 뒀는데…','んですけど':'깔아 뒀는데요…','んだよ':'깔아 뒀거든.','んです':'깔아 뒀어요.'}.get(m[4])
        tail=tail or ('깔았어요.' if m[3].endswith(('ます','ました')) else '깔았어.' if m[3]=='入れた' else '깔아 뒀어.')
        if t.endswith('あるよね'):tail='깔아 뒀는데, 그런 거 있잖아.'
        return device+'에 '+app+' 앱을 '+tail
    return ''
