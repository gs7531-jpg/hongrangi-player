"""Short conversational turns, understood as units rather than a series
of literal word substitutions. Do not attribute the turn to a new speaker."""
import re

def topic(t):
    # A purpose fragment has no predicate of its own. ほら in a lead-in
    # is not the visual command 'look', and 何か is not an object here.
    m=re.fullmatch(r'(だから|それで|そんで|だって|でも|まあ|それに)?(?:さあ?|ねえ?)?(?:何か|なんか|なんていうか|あの|あのさ)?(?:ほら|ホラ)?(健康|家族|自分|子供|子ども|仕事|勉強|親|母|父|生活|将来|未来|安全|みんな|会社|お金|練習|彼女|彼|君|あなた|友達|家|趣味)の(?:ため|為)(には|に|にさ|にはさ|にね|にはね|というか|だって|なんだって|とか言ってたじゃん|だって言ってたじゃん|にってことで始めたんだけどね|に始めたんですけど|に始めたんだけど|に始めたけど|に始めたんだけどね)',t)
    if not m:return ''
    a={None:'','それで':'그래서 ','そんで':'그래서 ','だから':'그러니까 ','でも':'근데 ','それに':'게다가 ','だって':'그게 ','まあ':'뭐, '}[m[1]]
    who={'健康':'건강','家族':'가족','自分':'자신','子供':'아이','子ども':'아이','仕事':'일','勉強':'공부','親':'부모님','母':'어머니',
        '父':'아버지','生活':'생활','将来':'장래','未来':'미래','安全':'안전','みんな':'다들','会社':'회사','お金':'돈','練習':'연습',
        '彼女':'그녀','彼':'그 사람','君':'너','あなた':'당신','友達':'친구','家':'집','趣味':'취미'}[m[2]]
    if who=='다들':who='모두'
    obj=who+('을' if (ord(who[-1])-44032)%28 else '를')
    end=m[3]
    if end.startswith('には'):return a+obj+' 위해서는…'
    if end in ('に','にさ','にね'):return a+obj+' 위해서'+(' 말이야…' if end!='に' else '…')
    if end=='というか':return a+obj+' 위해서랄까…'
    if end.endswith('言ってたじゃん'):return a+obj+' 위해서라고 했잖아.'
    if end.endswith('だって'):return a+obj+' 위해서라니까.'
    if '始めた' in end:return a+obj+' 위해 시작했'+('는데요…' if 'です' in end else '는데…')
    return ''

_CHANGE={'眠':'졸리','ねむ':'졸리','寒':'추워지','暑':'더워지','涼し':'시원해지','暖か':'따뜻해지','あったか':'따뜻해지',
         '明る':'밝아지','暗':'어두워지','痛':'아파지','苦し':'괴로워지','寂し':'외로워지',
         'さみし':'외로워지','悲し':'슬퍼지','嬉し':'기뻐지','怖':'무서워지','こわ':'무서워지','難し':'어려워지',
         'おかし':'이상해지','うるさ':'시끄러워지','忙し':'바빠지','楽し':'재밌어지','強':'세지'}
def change(t,q):
    m=re.fullmatch(r'(あのさあ?|あのね|ねえ|なんか|何か|あれ|もう|少し|そろそろ|だんだん|ちょっと|急に|食べすぎて|食べ過ぎて|飲みすぎて|飲み過ぎて|夜になって|外が)?('+'|'.join(_CHANGE)+r')くなって(?:来|き)(た|ちゃった|ました|ちゃいました|たよ|たよね|たね|たの|たんだよね|たんです|たんだけど|ちゃったよ|たから|ましたね|ましたよ|ましたか)',t)
    if not m:return ''
    a={None:'','あのさ':'있잖아, ','あのさあ':'있잖아, ','あのね':'있잖아, ','ねえ':'있잖아, ','何か':'왠지 ','なんか':'왠지 ',
       'あれ':'어, ','もう':'벌써 ','少し':'조금 ','そろそろ':'슬슬 ','だんだん':'점점 ','ちょっと':'좀 ','急に':'갑자기 ',
       '食べすぎて':'너무 많이 먹어서 ','食べ過ぎて':'너무 많이 먹어서 ','飲みすぎて':'너무 많이 마셔서 ',
       '飲み過ぎて':'너무 많이 마셔서 ','夜になって':'밤이 되니 ','外が':'밖이 '}[m[1]]
    stem=_CHANGE[m[2]]
    if m[1] in ('夜になって','外が') and stem not in ('밝아지','어두워지','시원해지','추워지','더워지','따뜻해지','시끄러워지'):return ''
    if stem=='졸리':
        form='졸려'
        if m[1] in (None,'あのさ','あのさあ','あのね','ねえ'):a+='슬슬 '
    else:form=stem[:-1]+'졌어'
    end=m[3]
    polite='まし' in end or 'です' in end
    if end.endswith('ね'):
        if q or 'よね' in end:return a+('졸리' if stem=='졸리' else form[:-1])+('죠?' if polite else '지?')
        return a+('졸리' if stem=='졸리' else form[:-1])+('네요.' if polite else '네.')
    if end.endswith('けど'):return a+('졸린' if stem=='졸리' else form[:-1]+'는')+'데…'
    if end.endswith('から'):return a+('졸려서…' if stem=='졸리' else form[:-1]+'으니까…')
    return a+form+('요' if polite else '')+('?' if q or end.endswith('か') else '.')

def arrival(t,q):
    m=re.fullmatch(r'(今からでも|いまからでも|まだ|今なら|今から|もう|これからでも|今からなら|今から行けば|今から出れば|これなら|明日でも|急げば|走れば)?(?:間に合|まにあ)(う|います|わない|いません|った|いました|わなかった)(かな|かなあ|かなぁ|かしら|んですか|のかな|のか|の|よ|よね|ね|か|でしょうか|だろうか|でしょ|よな)?',t)
    if not m:return ''
    a={None:'','今からでも':'지금이라도 ','いまからでも':'지금이라도 ','まだ':'아직 ','今なら':'지금이면 ','今から':'지금부터 ',
       'もう':'이젠 ','これからでも':'지금이라도 ','今からなら':'지금부터라면 ','今から行けば':'지금 가면 ',
       '今から出れば':'지금 출발하면 ','これなら':'이 정도면 ','明日でも':'내일이라도 ','急げば':'서두르면 ','走れば':'뛰면 '}[m[1]]
    if m[1]=='まだ' and not q and m[2] in ('う','います') and m[3] in (None,'よ','ね'):
        return '아직 늦지 않았'+('어요.' if m[2]=='います' else '어.')
    if m[1]=='もう' and not m[2].startswith('わ') and 'ません' not in m[2]:return ''
    if m[2].endswith('た') and m[1] not in (None,'もう'):return ''
    if m[2] in ('った','いました'):
        return a+('제시간에 맞췄어요' if m[2]=='いました' else '제시간에 맞췄어')+('?' if q or m[3] in ('の','か','のか') else '.') if m[3] in (None,'よ','の','か','のか') else ''
    if m[2]=='わなかった':return '제시간에 못 맞췄어'+('?' if q else '.') if not m[3] else ''
    n=m[2] in ('わない','いません')
    if m[3] in ('よね','よな','でしょ','ね') or (m[2]=='います' and m[3] not in (None,'か','よ')):return ''
    polite=m[2] in ('います','いません') or m[3] in ('んですか','でしょうか')
    if m[3] in ('かな','かなあ','かなぁ','のかな','かしら','だろうか','でしょうか'):
        return a+'제시간에 '+('못 맞추려나' if n else '맞출 수 있을까')+('요' if polite else '')+'?'
    stem='제시간에 '+('못 맞춰' if n else '맞출 수 있어')
    return a+stem+('요' if polite else '')+('?' if q or m[3] in ('の','のか','か','んですか') else '.')

def aim(t,q):
    m=re.fullmatch(r'(?:その|あの|この)?(?:ねらい|狙い)(?:を)?(分かってる|わかってる|わかっている|分かってるの|把握してる|把握してるの|分かりますか|わかりますか)',t)
    if m and (q or m[1].endswith('か')):
        left='그 ' if t.startswith(('あの','その')) else '이 ' if t.startswith('この') else ''
        return left+'의도가 '+('뭔지 아세요?' if m[1].endswith('か') else '뭔지 알아?')
    m=re.fullmatch(r'(本当の|今回の|相手の|彼の|会社の|政府の|その|この)?(?:狙い|ねらい)(?:は|って)(何|なに|なん)(だと思う|だと思いますか|ですか|なんだろう|なの|なんですか)?',t)
    if not m:return ''
    left={None:'','本当の':'진짜 ','今回の':'이번 ','相手の':'상대방의 ','彼の':'그 사람의 ','会社の':'회사의 ','政府の':'정부의 ','その':'그 ','この':'이 '}[m[1]]
    if m[3]=='なんだろう':return left+'의도가 뭘까?'
    if m[3] and '思' in m[3]:return left+'의도가 뭐라고 생각'+('하세요?' if 'ますか' in m[3] else '해?')
    return left+'의도가 '+('뭐예요?' if 'です' in t else '뭐야?')

def resolve(src):
    if not src or len(src)>65 or re.search('[「」『』／…<>【】0-9A-Za-z]',src):return ''
    q=bool(re.search(r'[?？][。!.！\s]*$',src))
    t=re.sub(r'[\t 、,]','',src).rstrip('。．.!！?？')
    if re.search(r'[。．.!！?？]',t):return ''
    if 'ため' in t or '為' in t:
        if not q:return topic(t)
    if 'くなって' in t:return change(t,q)
    if '間に合' in t or 'まにあ' in t:return arrival(t,q)
    if '狙い' in t or 'ねらい' in t:return aim(t,q)
    return ''
