"""Short topic memory for Japanese home devices, billing and events.
No classifier may rewrite the spelling in an authored subtitle.
"""
import re,unicodedata
from ja_dialog import audit,wrap,numeric,counts
_WIFI=re.compile(r'wi[\s‐―‑−ー–—-]?fi|ワイファイ|わいふぁい',re.I)
_NETWORK=re.compile('ルーター?|無線LAN|ネット回線|ネット環境|光回線|回線速度|有線LAN|無線接続|電波が届|WiFi|中継機|中継器|ネットに繋|ネットが繋|モデム|アクセスポイント')
_PHONE=re.compile('携帯|固定電話|電話機|親機|受話器|通話|留守電')
_PARTY=re.compile('結婚式|婚礼|新郎|新婦|披露宴|二次会|挙式|ご祝儀|ウェディング')
_CANCEL=re.compile('ところで|話は?変わ|それはそうと|別の話|そういえば|病院|会議|空港|病気|食事|大学|音楽の|人の名前|飛行機|泊まり|スポーツ|交通|転勤|留学')
_PRICE=re.compile('有料|料金|月額|課金|割引|利用料|契約|サブスク|毎月|円ずつ')
_SPOKEN=re.compile(r'(?:(?:だから|それで|で|あの|あっ|なんか|何か|えっと|まあ|そのう|その|えーと){0,4})')
_ROOM={'屋内':'실내','家の中':'집 안','室内':'실내','部屋':'방 안','リビング':'거실','二階':'2층','台所':'주방','寝室':'침실','外':'밖','屋外':'실외'}
_ITEM={'台':'대','個':'개','人':'명','回':'회','件':'건','枚':'장','本':'개','つ':'개'}
_NAT={'1':'한','2':'두','3':'세','4':'네','5':'다섯','6':'여섯','7':'일곱','8':'여덟','9':'아홉','10':'열'}
def flat(t):
    s=unicodedata.normalize('NFKC',t.strip(' 。…'))
    s=_WIFI.sub('WiFi',s)
    return re.sub(r'[､、，, \t]','',s)
def note(obj,line):
    """Use only prior, accepted speech. A rewind invalidates every clue."""
    t=flat(line.text)
    old,end,seen=getattr(obj,'domain',('',-1.,-1.))
    if not -.07<=line.start-end<=8.5 or line.start-seen>25 or _CANCEL.search(t):
        old,seen='',-1.
    prev=old
    if not line.reason:
        topics=[key for key,r in (('wifi',_NETWORK),('phone',_PHONE),('event',_PARTY)) if r.search(t)]
        if len(topics)==1:old,seen=topics[0],line.end
        elif topics:old,seen='',-1.
        elif _PRICE.search(t):old,seen='price',line.end
    obj.domain=(old,line.end,seen)
    return prev,old

_MISHEARD=re.compile('有泉|優先|郵船|ゆうせん|ユーセン|優線')
def acoustic(obj,line):
    """Two readings for a homophone. Require the written sense in the
    independent ASR and a LAN-specific construction, never just a name."""
    if line.reason or not line.other or not _MISHEARD.search(line.text):return
    if any(a in line.text or a=='有線' for a,_ in obj.terms):return
    if any(c in line.text for c in ('[','【','「','…',' ／ ','さん','様','君','氏')):return
    def compact(t):
        return numeric(re.sub(r'^(?:(?:あの|その|で|えっと|なんか|なんとなく)){0,3}','',flat(t)))
    raw=compact(line.text)
    witness=compact(line.other)
    if not re.fullmatch(r'(?:(?:屋内|室内|家の中|部屋|リビング|オフィス)(?:は|の|で|では)?)?有線(?:LAN(?:で|を)?|で|だと|なら)(?:[1-9](?:台|個)(?:を)?)?(?:(?:接続|つなぐ|繋ぐ|繋がる|つながる|つながらない|繋がらない|つないで|繋いで)(?:んだ|じゃん|です|けど|から|よね|よ)?)?',witness):return
    if _MISHEARD.sub('有線',raw,count=1)!=witness:return
    domain,stop,seen=getattr(obj,'domain',('',-1.,-1.))
    if 'LAN' not in witness and not (domain=='wifi' and -.06<=line.start-stop<=9. and line.start-seen<=24.):return
    line.text=_MISHEARD.sub('有線',line.text,count=1)

def cash(t,domain):
    # 何か月 can be なんか、月. The monthly interpretation requires a
    # complete unit-rate construction. Never rewrite 何か月間/何ヶ月 or a question.
    if '月' not in t or not re.search('円|ドル|ウォン',t) or re.search('[?？]|何ヶ|何カ|何箇|何か月間|何か月も|何か月分|何か月か',t):return
    v=re.sub(r'一(?=人|枚|件)', '1',numeric(t))
    m=re.fullmatch(r'(これ|それ|あれ)?(?:は|が|って)?(?:だと)?(なんか|何か)?(月|ひと月|毎月|月々|月額|一か月|1ヶ月|1か月)(?:に|で|あたり)?(1)(台|個|人|件|本|枚)(?:につき|当たり|あたり|で)?(約|大体|だいたい)?([0-9]{1,8})(円|ドル|ウォン)(ずつ|づつ)?((?:ぐ|く)らい|ほど)?(かかる|かかってる|掛かってる|掛かる|かかっている|かかってた|かかった|だった|だ|です|かかります|かかっています)?(から|ので|からさ|んだよ|んだよね|なの|で|だけど|のよ|のよね|なんだ|って|なんです)?',v)
    if not m:return
    head,filler,month,n,counter,rough,price,money,each,approx,verb,tail=m.groups()
    if filler=='何か' and month=='月' and not head and domain not in ('price','wifi','phone'):return
    if month.startswith('1'):return
    if verb and verb.startswith('だ') and tail in ('なの','なんだ','なんです'):return
    unit={'台':'한 대','個':'한 대' if domain=='wifi' else '한 개','人':'한 명','本':'하나','件':'한 건','枚':'한 장'}[counter]
    topic={'これ':'이게 ','それ':'그게 ','あれ':'저게 ',None:''}[head]
    plain=topic+unit+'당 매달 '+format(int(price),',')+{'円':'엔','ドル':'달러','ウォン':'원'}[money]
    if approx or rough:plain+=' 정도'
    elif each:plain+='씩'
    verb=verb or ''
    cost='かか' in verb or '掛か' in verb
    past=verb.endswith(('た','った'))
    polite=verb.endswith(('ます','です')) or tail=='なんです'
    if tail=='って':return plain+(' 들었대.' if past else ' 든대.' if cost else '래.')
    if tail in ('から','ので','からさ','のよ','のよね','なんだ','なの','んだよ','んだよね','なんです'):
        return plain+(' 들었' if cost and past else ' 들' if cost else '였' if past else '' if plain.endswith('도') else '이')+'거든'+('요' if polite else '')+'.'
    if tail in ('だけど','で'):return plain+(' 들었는데…' if past else ' 드는데…' if cost else '인데…')
    if not verb and not tail:return plain+'…'
    if cost:return plain+(' 들었어' if past else ' 들어')+('요' if polite else '')+'.'
    tail='도'==plain[-1]
    return plain+('였어' if tail else '이었어')+('요' if polite else '')+'.' if past else plain+(('예요.' if tail else '이에요.') if polite else ('야.' if tail else '이야.'))

def internet(t,old,current):
    room='|'.join(_ROOM)
    t=numeric(t)
    m=re.fullmatch(r'(?:で|その|あの|あっ|あ|この){0,3}(?:メッシュ)?WiFi(の)?(ルーター?|中継器|子機|電波|回線|エリア|信号|親機)?(を|が|の|とかが|って|は)?(ね|さ)?',t)
    if m:
        device={'ルータ':'공유기','ルーター':'공유기','電波':'신호','回線':'회선','中継器':'중계기','信号':'신호','親機':'주 기기','子機':'보조 기기','エリア':'신호가 닿는 범위'}
        ko=('메시 ' if 'メッシュ' in t else '')+'와이파이'+(' '+device[m[2]] if m[2] else '')
        particle=m[3] or ('の' if m[1] and not m[2] else None)
        jong=bool((ord(ko[-1])-44032)%28)
        return ko+{'を':'을' if jong else '를','は':'은' if jong else '는','が':'이' if jong else '가','の':'','って':' 말이야','とかが':' 같은 게',None:''}[particle]+('…' if particle or t.startswith(('で','あ','そこ','そっ')) else '.')
    m=re.fullmatch(r'(?:で)?(?:そこから|そっから|ここから|こっから)?(?:WiFi|電波|信号)(?:を|が)?(?:そこから|そっから|ここから|こっから)?飛ばし(?:て|たんだけど|た|ています|てる|てるんだけど|てさ|ます)(.*)',t)
    if m and ('WiFi' in t or old=='wifi'):
        place='거기서 ' if re.search('そ[っこ]から',t) else '여기서 ' if re.search('こ[っこ]から',t) else ''
        signal=('와이파이 신호' if 'WiFi' in t else '신호')
        if not m[1]:
            end=re.search('飛ばし(.*)',t)[1]
            return place+signal+'를 '+{'て':'보내고…','てさ':'보내고 말이야.','た':'보냈어.','たんだけど':'보냈는데…','ています':'보내고 있어요.','てる':'보내고 있어.','てるんだけど':'보내고 있는데…','ます':'보내요.'}[end]
        part=re.fullmatch(r'(?:でも)?(?:電波が|WiFiが|それが)?(?:飛ばない|届かない|届いてない|入らない)(エリア|所|ところ|場所|部屋)が(?:ある|出る)(可能性がある|かもしれない|かも)(?:から|ので)(?:もう)([1-9])(個|台|つ)(WiFi|ルーター?|子機|中継器)(の|を)?',m[1])
        if part and '飛ばして' in t and part[3]=='1':
            area='방' if part[1]=='部屋' else '곳'
            device={'WiFi':'와이파이','ルータ':'공유기','ルーター':'공유기','子機':'보조 기기','中継器':'중계기'}[part[5]]
            return place+signal+'를 보내도 안 닿는 '+area+'이 있을 수 있어서, '+device+' '+'한 대'+'를 더…'
    if old=='wifi' or current=='wifi' or '有線' in t:
        m=re.fullmatch(r'(?:で|それで)?(?:屋外の|外の)?(隣の|向かいの|お隣の|隣りの)?(家|事務所|公園|駐車場|部屋|店|建物|会社|マンション|アパート|オフィス)まで(うち|家|自宅|会社)の(ネット回線|ネット|WiFi)(?:が|を)?(?:使えます|使える)(みたいな|みたい|んだ|んです|みたいです|から|でしょ|よ|なんて)?',t)
        if m:
            surrounding='맞은편 ' if m[1]=='向かいの' else '옆 ' if m[1] else ''
            where={'家':'집','事務所':'사무실','公園':'공원','駐車場':'주차장','部屋':'방','店':'가게','建物':'건물','会社':'회사','マンション':'아파트','アパート':'빌라','オフィス':'사무실'}[m[2]]
            service=('회사 ' if m[3]=='会社' else '우리 집 ')+('와이파이' if m[4]=='WiFi' else '인터넷')
            verb={'みたいな':'쓸 수 있을 정도로…','みたい':'쓸 수 있나 봐.','んだ':'쓸 수 있거든.','んです':'쓸 수 있거든요.','みたいです':'쓸 수 있나 봐요.','から':'쓸 수 있어서…','でしょ':'쓸 수 있잖아.','よ':'쓸 수 있어.','なんて':'쓸 수 있다니…',None:'쓸 수 있어요.' if 'ます' in t else '쓸 수 있어.'}[m[5]]
            return surrounding+where+'에서도 '+service+'을 '+verb if service.endswith('넷') else surrounding+where+'에서도 '+service+'를 '+verb
        m=re.fullmatch(r'(?:そんな|感じの|ああいう|そういう)?(?:スカスカ|すかすか|ぼろぼろ|ボロボロ|おんぼろ|オンボロ)(?:な|の)(家|建物|部屋|アパート)だったから(?:よかった|良かった)(?:んだけど|けど)(?:今|今回は|今度)(?:の)?(?:新しい|新築の)(家|建物|部屋|アパート)は(?:結構|かなり|割と|すごく)?(?:しっかり|頑丈に)(?:建ってる|建てられてる|建っている|できてる|造られてる)(から|んで|ので|んだよね)?',t)
        if m:
            words={'家':'집','建物':'건물','部屋':'방','アパート':'빌라'}
            adj='허술해서' if re.search('スカスカ|すかすか',t) else '낡아서'
            return '예전 '+words[m[1]]+'은 '+adj+' 괜찮았는데, 새 '+words[m[2]]+'은 꽤 튼튼하게 '+('지었거든.' if not m[3] or m[3]=='んだよね' else '지어서…')
        m=re.fullmatch(r'(?:でも|だけど)?(有線|無線|WiFi)(LAN)?(?:だと|なら)(?:いける|行ける|大丈夫|繋がる|つながる|使える)(?:んだけど|けど|んですけど|んだよね|んだよ|のに)',t)
        if m:
            return ('유선' if m[1]=='有線' else '와이파이' if m[1]=='WiFi' else '무선')+(' 랜' if m[2] else '')+('로는 ' if m[1]=='WiFi' else '으로는 ')+('되는데요…' if 'です' in t else '되거든.' if t.endswith(('よ','ね')) else '되는데…')
        m=re.fullmatch(r'(?:で|あの|た)?(?:('+room+r')(の|で|では|は)?)?(有線|無線)(LAN)?で([1-9])(台|個)(?:を)?(繋ぐ|つなぐ|繋いで|つないで)?(じゃん|よね|んだ|んです)?',t)
        if m:
            place=(_ROOM[m[1]]+'에서 ') if m[1] else ''
            op={'有線':'유선','無線':'무선'}[m[3]]+(' 랜' if m[4] else '')+'으로 '
            noun=_NAT[m[5]]+(' 대' if m[6]=='台' or old=='wifi' else ' 개')
            end='연결하잖아.' if m[8]=='じゃん' else '연결하지.' if m[8]=='よね' else '연결해요.' if m[8]=='んです' else '연결하고…' if m[7] in ('繋いで','つないで') else '연결해.' if m[7] else ''
            return place+op+noun+('를 '+end if end else '를…')
    m=re.fullmatch(r'(?:で|その|あの)?(?:不安(?:がいっぱい)?だった|心配だった)(?:から|んで|ので)(?:なんか|何か)?(?:すごい|すごく|めっちゃ|とても)?(?:ちっちゃい|小さい|小っちゃい|狭い)(家|部屋|マンション|アパート)なのに(?:ちょっと|一応)?(メッシュWiFi|WiFi|中継器)(?:とか|なんか)?(?:に|を)?(?:した|つけた|付けた|入れた|導入した|設置した)(のよね|んだ|んだよ|んです|の|んだよね|よ|よね)?',t)
    if m:
        place={'家':'집','部屋':'방','マンション':'아파트','アパート':'빌라'}[m[1]]
        device={'メッシュWiFi':'메시 와이파이','WiFi':'와이파이','中継器':'중계기'}[m[2]]
        due='걱정이 돼서 ' if '心配' in t else '마음이 안 놓여서 '
        how='아주 ' if re.search('すご|とても|めっちゃ',t) else ''
        ending='달았거든요.' if m[3]=='んです' else '달았거든.'
        return due+how+'작은 '+place+'인데도 '+device+'를 '+ending
    if (old in ('wifi','phone') and t.endswith(('置いて','おいて')) and current!=old and current in ('wifi','phone')):return
    if old in ('wifi','phone') and re.fullmatch(r'(?:で|その|あの|この)?(子機|親機|ルーター?|中継器|中継機|モデム)を(?:置いて|おいて|設置して|買い足して|並べて|増やして|取り付けて|買い足したの|買い足したんだ)',t):
        names={'子機':('무선 수화기' if old=='phone' else '보조 기기'),'親機':'주 기기','ルーター':'공유기','ルータ':'공유기','中継器':'중계기','中継機':'중계기','モデム':'모뎀'}
        noun=next(v for k,v in names.items() if k+'を' in t)
        end={'置いて':'놓고…','おいて':'놓고…','設置して':'설치하고…','買い足して':'더 사서…','並べて':'나란히 놓고…','増やして':'더 늘리고…','取り付けて':'달고…','買い足したの':'더 샀어.','買い足したんだ':'더 샀어.'}
        return noun+('을 ' if noun=='모뎀' else '를 ')+end[t.split('を')[-1]]
    if old=='wifi':
        pair=re.fullmatch(r'(?:その|あの)?(子機|中継器|中継機|ルーター?)を(置いて|設置して|おいて)(?:その)?WiFiとWiFiの間で(?:こう|ツーッと|つ|通)?',t)
        if pair:
            noun={'子機':'보조 기기','中継器':'중계기','中継機':'중계기','ルータ':'공유기','ルーター':'공유기'}[pair[1]]
            return noun+'를 '+('설치하고' if pair[2]=='設置して' else '놓고')+' 와이파이 기기끼리…'
        if re.fullmatch(r'(?:その|で|あの)?WiFiとWiFiの間で(?:こう|ツーッと|つ|通)?',t):return '와이파이 기기끼리…'
        if re.fullmatch(r'(?:その|で|あの)?(?:WiFiとWiFiの間で)?(?:お互いに|こう)?通信して(?:こう)?(?:その|WiFiの)?エリアを(?:ね|さ)?',t):
            return ('와이파이 기기끼리 ' if 'WiFiと' in t else '서로 ')+'통신해서 신호가 닿는 범위를…'
        if t in ('つなぐじゃん','繋ぐじゃん'):return '연결하잖아.'
        if re.fullmatch(r'(?:で)?(?:あの|その)?(?:奥|隣|向こう|二階)の?部屋まで(?:飛ば|届か)なくて(?:さ|ね)?',t):
            s={'隣':'옆방','向こう':'저쪽 방','奥':'안쪽 방','二階':'2층 방'}
            return next(v for k,v in s.items() if k in t)+'까지 신호가 안 닿아서…'
        if re.fullmatch(r'(?:でも)?(?:繋が|つなが)(?:んない|らない)かも(?:しれない)?(?:とか|と|って)?思って',t):return '혹시 연결이 안 될까 봐…'
    return None

def resolve(t,old,current,terms):
    if len(t)>116 or any(key in t for key,_ in terms) or any(c in t for c in ('？','?','「','」',' ／ ','『','』')):return
    v=flat(t)
    value=cash(v,old)
    if not value and (current=='wifi' or 'WiFi' in v or '有線' in v or '無線' in v or old in ('wifi','phone')):
        value=internet(v,old,current)
    if not value:
        from ja_postposed import tell
        value=tell(v,old,current)
    if value and not audit(t,value,terms):return wrap(value)

def split_reply(s,terms):
    if ' ／ ' not in s or any(k in s for k,_ in terms):return
    l,r=s.split(' ／ ',1)
    if not re.fullmatch('[ぁ-ん]{2,8}',l) or not r.endswith('？'):return
    left={'そしたら':'그랬더니…','それで':'그래서…','でもね':'근데 있잖아…','そうしたら':'그랬더니…','それから':'그러고 나서…','だからね':'그러니까…','そこで':'거기서…','あのね':'있잖아…'}
    right={'何それ':'그게 뭐야?','どうしたの':'왜 그래?','そうなの':'그래?','どういうこと':'무슨 뜻이야?','何が':'뭐가?','なんで':'왜?','何で':'왜?','どうして':'왜?','どこで':'어디서?','誰が':'누가?'}
    if l in left and r[:-1] in right:return '– '+left[l]+'\n– '+right[r[:-1]]
