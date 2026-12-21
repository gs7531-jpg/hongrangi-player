"""Transportation and favours. The direction in 迎えに行く and 迎えに来る
is distinct from the verb for taking a person home. Do not apply the ride
interpretation to a file, a parcel or an ungrounded 送る."""
import re
from ja_quotation import _PERSON
from ja_embedded_modal import full,relay
from ja_verbs import LINK,root_and_prefix

_SELF=('私','僕','俺','わたし','ぼく')
_PEOPLE={**_PERSON,'母':('엄마','어머니'),'父':('아빠','아버지'),'友達':('친구','친구'),
         '友人':('친구','친구'),'彼':('그 사람','그 사람'),'あの人':('그 사람','그 사람'),
         '夫':('남편','남편'),'旦那':('남편','남편'),'旦那さん':('남편','남편'),
         '主人':('남편','남편'),'妻':('아내','아내'),'奥さん':('아내','아내'),
         '弟':('남동생','남동생'),'妹':('여동생','여동생'),'家族':('가족','가족')}
def keys(items):return '(?:'+'|'.join(re.escape(k) for k in sorted(items,key=len,reverse=True))+')'
_WHO=keys((*_SELF,*_PEOPLE))
_DEST={'家まで':'집까지','うちまで':'집까지','駅まで':'역까지','空港まで':'공항까지',
       'ホテルまで':'호텔까지','学校まで':'학교까지','会社まで':'회사까지','そこまで':'거기까지',
       'バス停まで':'버스 정류장까지','近くまで':'근처까지','駅前まで':'역 앞까지'}
_TRIP={'帰りは':'돌아갈 땐','帰りに':'돌아가는 길에','帰りも':'돌아갈 때도',
       '行きは':'갈 땐','行きも':'갈 때도','行きと帰りは':'갈 때랑 올 때는',
       '行き帰りは':'오갈 땐','行き帰りも':'오갈 때도','行きも帰りも':'갈 때도 올 때도',
       '行きも帰りもずっと':'갈 때도 올 때도 내내'}
_SPATIAL='お迎え|迎えに|送り迎え|車で|送迎|運転|タクシー|駅まで|帰りは|まで送(?:って|る|ろ)|徒歩で|歩いて帰'
_MAIL='荷物|送金|メール|メッセージ|写真|ファイル|宅配|郵送|配送|データ|手紙|画像|資料|動画|添付|リンク|小包|番号|アドレス|パスワード|コード|LINE|ライン|文字|はがき|葉書|封筒|お金|連絡先|返信|サイト|送り状|書類|送信'
def role(who,polite=False):
    if not who:return ''
    if who in _SELF:return '제가 ' if polite else '내가 '
    ko=_PEOPLE[who][int(polite)]
    return ko+('이 ' if (ord(ko[-1])-44032)%28 else '가 ')

# A particle marking a person as the source of the favour must not
# turn that person into the one making the request.
def pickup(t,punct):
    m=re.fullmatch('('+keys(_PEOPLE)+r')(に|にもう一度|にまた)(迎えに|迎え)(来て|きて|行って|いって)(もらおうか|貰おうか|もらいましょうか|もらおうかな|もらった|もらったよ|もらいました|もらう|もらうよ|もらいます|もらえばいい|もらったらどう|もらったらどうですか)',t)
    if m:
        who,link,_,direction,end=m.groups()
        formal=end.endswith(('ですか','した','ます','ましょうか'))
        parent=_PEOPLE[who][int(formal)]
        stem='데리러 '+('와' if direction in ('来て','きて') else '가')
        again={'にまた':'또 ','にもう一度':'한 번 더 ','に':''}[link]
        if end in ('もらった','もらったよ','もらいました'):
            return role(who,formal)+again+stem+' 줬'+('어요' if formal else '어')+('?' if punct=='?' else '.')
        if end in ('もらおうか','貰おうか','もらいましょうか','もらおうかな'):
            part='할까요' if formal else '할까'
            return parent+'한테 '+again+stem+' 달라고 '+part+'?'
        if end.startswith('もらったらどう'):return parent+'한테 '+again+stem+' 달라고 하는 게 어때'+('요?' if formal else '?')
        if end=='もらえばいい':return parent+'한테 '+again+stem+' 달라고 하면 돼'+('?' if punct=='?' else '.')
        if punct=='?':return ''
        return role(who,formal)+again+stem+' 줄 거'+('예요.' if formal else '야.')
    m=re.fullmatch(r'(いや|違う|あの|でも)?(迎えに)(行く|いく|来る|くる)のは(こっち|こっちの方|私|僕|俺|そっち)(だって|なんだって|だよ|だよね|でしょ|だろ|です|ですよ)',t)
    if not m:return ''
    opening,_,verb,who,ending=m.groups()
    if punct=='?' and ending not in ('でしょ','だよね','だろ'):return ''
    if ending in ('なんだって','だって') and not opening:return ''
    action='데리러 '+('가는' if verb in ('行く','いく') else '오는')+' 건 '
    lead={None:'','いや':'아니, ','でも':'근데 ','あの':'저기, ','違う':'아니, '}[opening]
    formal=ending in ('です','ですよ')
    noun='우리 쪽' if who.startswith('こっち') else '그쪽' if who=='そっち' else '저' if formal else '나'
    if noun=='우리 쪽' and formal:noun='저희 쪽'
    quote=ending in ('だって','なんだって')
    has_jong=noun.endswith('쪽')
    copula='이' if has_jong else ''
    if quote:tail=copula+'라고.'
    elif ending in ('だよね','でしょ','だろ'):tail=copula+'지?'
    elif formal:tail='이에요.' if has_jong else '예요.'
    else:tail=copula+'야.'
    return lead+action+noun+tail

def receiving(t,punct):
    m=re.fullmatch(r'(.{1,28}?)(て|で)(くれなきゃ|くれないと|くれなければ|もらわないと|もらえないと)(困る|困ります)(よ|んだよ|ね|んです|よね|んだけど|けど|んですけど)?',t)
    if not m or punct=='?':return ''
    base=root_and_prefix(m[1]+m[2],LINK)
    if not base:return ''
    pre,(jp,_,_,_,stem,k,_)=base
    if jp in ('いる','知る','始まる','終わる','気づく','聞く','送る','入れる','怒る','気にする') or '아무것도' in pre:return ''
    polite='です' in t or 'ます' in t
    if polite and '나한테' in pre:pre=pre.replace('나한테','저한테')
    tail='곤란해요' if polite else '곤란해'
    if m[5] and m[5].endswith('けど'):tail='곤란한데요' if polite else '곤란한데'
    elif m[5] in ('ね','よね'):tail='곤란하죠' if polite else '곤란하지'
    action=stem+'지 않으면 ' if k.endswith('줘') else k+('주지 않으면 ' if k=='도와' else ' 주지 않으면 ')
    return pre+action+tail+('!' if punct=='!' else '.')

def ride(t,p,prior):
    m=re.fullmatch(r'(あ|え)?(じゃあ|じゃ|それなら|なら|でも|その代わり)?('+keys(_TRIP)+r')?('+_WHO+r'が)?('+keys(_DEST)+r')?(車で|歩いて)?(送.+)',t)
    if not m:return ''
    oh,start,when,who,dest,by,verb=m.groups()
    if re.search(_MAIL,t) or re.search(_MAIL,prior):return ''
    if not (when or by or dest not in (None,'そこまで','近くまで') or re.search(_SPATIAL,prior)):return ''
    if not dest and verb.startswith('送ら') and not when and not by and not prior:return ''
    formally=bool(re.search('です|ます|ました|ません',verb))
    prefix={None:'','あ':'아, ','え':'어, '}[oh]+{None:'','じゃあ':'그럼 ','じゃ':'그럼 ','でも':'근데 ','それなら':'그럼 ','なら':'그럼 ','その代わり':'대신 '}[start]
    if when:prefix+=_TRIP[when]+' '
    if who:prefix+=role(who[:-1],formally)
    if dest:prefix+=_DEST[dest]+' '
    if by:prefix+=('차로 ' if by=='車で' else '걸어서 ')
    if not who:
        report=relay(verb,p,True)
        if report:return prefix+report
    me=bool(who and who[:-1] in _SELF)
    if me or not who:
        if verb in ('送るよ','送るね','送りますね','送りますよ','送ってあげるね','送っていくよ','送っていくね') and p!='?':
            return prefix+'데려다줄게'+('요.' if formally else '.')
        if verb in ('送ろうか','送りましょうか'):return prefix+'데려다줄까'+('요?' if formally else '?')
    if verb in ('送ってくれる','送ってくれますか','送ってもらえる','送ってもらえますか','送ってくれない') and not who:
        if p!='?' and not verb.endswith('か'):return ''
        if 'もら' in verb:return prefix+'데려다줄 수 있어'+('요?' if formally else '?')
        return prefix+('데려다주시겠어요?' if formally else '데려다줄래?')
    if verb in ('送らなくていい','送らなくてもいい','送らなくていいよ','送らなくてもいいよ','送らなくていいの','送らなくてもいいの','送らなくていいです','送らなくてもいいです'):
        return prefix+'데려다주지 않아도 돼'+('요' if formally else '')+('?' if p=='?' or verb.endswith('の') else '.')
    if verb in ('送った','送ったよ','送りました','送ってくれた','送ってくれたよ','送ってくれました') and not (me and 'くれ' in verb):
        return prefix+'데려다줬'+('어요' if formally else '어')+('?' if p=='?' else '.')
    return ''

_DRIVE_END={
 'した':'운전했어.','したよ':'운전했어.','しました':'운전했어요.',
 'してた':'운전하고 있었어.','してる':'운전하고 있어.','する':'운전해.',
 'してくれた':'운전해 줬어.','してくれたよ':'운전해 줬어.',
 'してくれました':'운전해 줬어요.','してくれるよ':'운전해 줘.',
 'してくれてる':'운전해 주고 있어.','してくれている':'운전해 주고 있어.',
 'してくれていて':'운전해 주고 있어서…','してくれてて':'운전해 주고 있어서…',
 'してくれて':'운전해 줘서…','してくれたから':'운전해 줘서…',
 'してくれるから':'운전해 주니까…','してくれてた':'운전해 주고 있었어.',
 'してくれてました':'운전해 주고 있었어요.','してたよ':'운전하고 있었어.'}
_DRIVE=re.compile(r'(?:('+_WHO+r')が)?('+keys(_TRIP)+r')(?:('+_WHO+r')が)?運転(?:を)?(.+)')
def drive(t,p):
    m=_DRIVE.fullmatch(t)
    if not m:return ''
    before,trip,after,ending=m.groups()
    if before and after:return ''
    who=before or after
    if who in _SELF and 'くれ' in ending:return ''
    pre=role(who,ending.endswith(('ました','ます')))+_TRIP[trip]+' '
    if p=='?':
        if ending=='してくれる' and not who:return pre+'운전해 줄래?'
        if ending in ('した','しました','してくれた','してくれました'):return pre+_DRIVE_END[ending][:-1]+'?'
        return ''
    if ending not in _DRIVE_END:return ''
    if ending.endswith(('てて','ていて','れて','から')) and p=='!':return ''
    return pre+_DRIVE_END[ending]

def compare(t,p,prior):
    # 実録 can refer to an actual recording, a non-fiction account,
    # or the title of a chronicle. Do not global-replace this word.
    m=re.fullmatch(r'(動画(?:とか)?(?:を)?見てても(?:さ)?|動画(?:とか)?(?:を)?見てると|動画(?:を)?見てるとき|動画(?:を)?見てる時|写真(?:を)?見てると|写真(?:を)?見てても|映像(?:を)?見てると|音声(?:を)?聞いてても)?(?:あの[ーう]?)?(AI|ai|本物|実写|実録|本当|偽物|合成|CG|フェイク)(?:なの)?か(本物|実写|実録|本当|偽物|合成|CG|フェイク|AI|ai)(?:なの)?か(ちょっと|全然|たまに|時々|もう)?(?:区別がつかない|区別できない|分からない|わからない|わかんない|分かんない|見分けがつかない)(?:とき|時|こと)?(ない|ありますよね|あるよね|ある|よね|ですね|です|よ|な|ですよね|ないですか|ありませんか)?',t)
    if not m:return ''
    lead,x,y,adverb,end=m.groups()
    x,y=x.upper(),y.upper()
    if x==y:return ''
    context=(lead or prior)[-57:]
    if re.search(r'歴史|古文|漫画|時代劇|文献|実録映画|犯罪|小説|書物|本屋|自伝|タイトル|という本|ドラマ|史書|実録もの',context):return ''
    if x=='実録' or y=='実録':
        if re.search('写真|動画|撮影|ビデオ|映像',context):real='직접 찍은 건지'
        elif re.search('声|音声|録音|マイク',context):real='실제 녹음인지'
        else:return ''
    else:real=''
    lex={'AI':'AI가 만든 건지','CG':'CG인지','本物':'진짜인지','本当':'진짜인지','実写':'실사인지','実録':real,'偽物':'가짜인지','合成':'합성인지','フェイク':'가짜인지'}
    if 'AI' in (x,y) and not (re.search(r'動画|写真|音声|映像|録音|イラスト|絵を|ビデオ|作品',context) or '実写' in (x,y)):
        lex['AI']='AI인지'
    if lex[x]==lex[y]:return ''
    if lead:
        medium='영상' if lead.startswith(('動画','映像')) else '사진' if lead.startswith('写真') else '음성'
        intro=medium+('을 들어 봐도 ' if medium=='음성' else '을 보다가도 ' if 'ても' in lead else '을 보다 보면 ')
    else:intro=''
    at=bool(re.search(r'(?:ない|ないです|ないんだ)(?:とき|時|こと)',t))
    if end in ('ない','ないですか','ありませんか','あるよね','ありますよね','ある') and not at:return ''
    if not end and at:return ''
    unsure={'全然':'도무지 ','時々':'가끔 ','たまに':'가끔 ','ちょっと':'좀 ','もう':'이젠 ',None:''}[adverb]
    if at and end in ('ない','ないですか','ありませんか'):
        tail='구분이 안 될 때 '+('없어?' if end=='ない' else '없으세요?')
    elif at and end in ('あるよね','ありますよね','ある'):
        tail='구분이 안 될 때'+{'あるよね':'도 있지?','ありますよね':'도 있죠?','ある':'가 있어.'}[end]
    elif at:return ''
    else:
        tail='구분이 안 '+{None:'돼.','よね':'되지?','ですね':'되네요.','です':'돼요.','よ':'돼.','な':'되네.','ですよね':'되죠?'}.get(end,'')
        if tail.endswith(' '):return ''
    if p=='?' and not tail.endswith('?'):return ''
    if adverb=='ちょっと' and at:unsure=''
    return intro+lex[x]+' '+lex[y]+' '+unsure+tail

def resolve(src,prior='',terms=()):
    if any(k in src for k,_ in terms):return ''
    clean=full(src)
    if not clean:return ''
    if not prior or len(prior)>100 or re.search(r'[…「」／<>【】\n]',prior) or any(k in prior for k,_ in terms):prior=''
    t,p=clean
    if not 3<=len(t)<=68:return ''
    if not re.search('送|迎|運転|分から|わか|見分|区別|困|言|って|という|っていう',t):return ''
    return relay(t,p) or pickup(t,p) or receiving(t,p) or ride(t,p,prior) or drive(t,p) or compare(t,p,prior)
