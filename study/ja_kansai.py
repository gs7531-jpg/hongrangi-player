"""Kansai conversational endings. Preserve their speech act in ordinary
informal Korean. Only convert complete, unambiguous forms. Do not infer
the gender of うち, change speaker roles or invent a regional Korean accent."""
import re
from ja_verbs import NEG,root_and_prefix

def ending(stem):
    if stem.endswith('하'):return stem[:-1]+'한'
    last=ord(stem[-1])-44032
    if last<0 or last>11171:return ''
    if last%28==0:return stem[:-1]+chr(ord(stem[-1])+4)
    if last%28==8:return stem[:-1]+chr(ord(stem[-1])-4)
    return stem+'는'

def quoted(row,negative=True):
    jp,_,_,_,stem,pl,fut=row
    if jp=='知る' and negative:return '모른다고'
    if jp=='いる' and negative:return '없다고'
    if ' ' in stem:
        prefix,stem=stem.rsplit(' ',1)
        return prefix+(' 안 ' if negative else ' ')+ending(stem)+'다고'
    if jp=='行く' and negative:return '안 간다고'
    if stem.endswith('하'):
        return stem[:-1]+(' 안 한다고' if len(stem)>1 else '안 한다고') if negative else stem[:-1]+'한다고'
    return ('안 ' if negative else '')+ending(stem)+'다고'

def no(t):
    for k,z in (('けえ','来'),('来え','来'),('こう','来'),('こー','来'),('せえ','し'),('せ','し'),
                ('見い','見'),('せぇ','し')):
        if not t.endswith(k):continue
        r=root_and_prefix(t[:-len(k)]+z,NEG)
        if r:return r
    return root_and_prefix(t,NEG)

def resolve(src):
    if not src or len(src)>57 or re.search(r'[「」／…<>\n\d]',src):return ''
    t=re.sub(r'[\s、,]','',src)
    q=bool(re.search(r'[?？][!！]*$',t))
    t=t.rstrip('。?!！？.')
    if re.search(r'[?!？。！]',t):return ''
    m=re.fullmatch(r'(?:まあ|ま|そら)?(?:もう)?(?:しゃあ|しゃー|しょうが|仕方|しゃ)(ない|あらへん)(なあ|なぁ|ねん|な|やん|わ|で|やろ)?',t)
    if m and not q:
        return ('뭐, ' if t.startswith(('まあ','ま')) else '')+('어쩔 수 없잖아.' if m[2] in ('やん','やろ') else '어쩔 수 없네.' if m[2] in ('な','なぁ','なあ') else '어쩔 수 없어.')
    m=re.fullmatch(r'(?:いや|ううん)?(?:ちゃう(?:ねん|んや|で|わ|って)?|違うねん)(?:そういう(?:こと|事|意味)(?:やない|ちゃう|とちゃう|違う|じゃない)(?:ねん|んや|んやで|で|って|わ)?|そんなん(?:やない|ちゃう)(?:ねん|で|わ)?)?',t)
    if m and not q:return '아니, 그런 뜻이 아니야.' if '意味' in t else '아니, 그런 게 아니야.' if 'そういう' in t or 'そんなん' in t else '아니라니까.' if t.endswith('って') else '그게 아니야.'
    m=re.fullmatch(r'(?:ほんま|ホンマ|本当)(?:に)?(それ|これ|そんなん|そんなの|このまま|あれ)で(ええ|いい)(の|ん|んか|のか|のん|んや|んやろ|んですか|んやろか|んかい)?',t)
    if m and (q or m[3] in ('の','んか','のか','のん','んですか','んやろか','んかい')):
        a={'それ':'그래도','これ':'이래도','そんなん':'그래도','そんなの':'그래도','このまま':'이대로도','あれ':'저래도'}[m[1]]
        return '정말 '+a+(' 괜찮아요?' if m[3]=='んですか' else ' 괜찮아?')
    m=re.fullmatch(r'(そんなん|そんなこと|それ|そんな話|こんなの|こんなん|あんな話)(?:は)?(?:まだ)?(聞いて|きいて|教えてもらって|聞いとら|聞かされて)(へん|ない|ん)(?:かった|かったん)?(で|わ|けど|やん|ねん|よ|やろ)?',t)
    if m and not q and ((m[3]=='ん')==(m[2]=='聞いとら')):
        start='이런 얘긴 ' if m[1].startswith('こ') else '그런 얘긴 '
        time='아직 ' if 'まだ' in t else ''
        return start+time+('못 들었는데…' if m[4]=='けど' else '못 들었잖아.' if m[4] in ('やん','やろ') else '못 들었어.')
    m=re.fullmatch(r'(なんで|何で|どうして)(うち|わたし|私|僕|ぼく|俺|おれ|あんた|自分|こっち|そっち|お前)が(.+?)(?:なあかん|なアカン|なあかへん|んとあかん|なければあかん|なきゃあかん)(?:ねん|の|ねんやろ|のよ|のん|ねんて)?',t)
    if m:
        a={'うち':'내가','わたし':'내가','私':'내가','僕':'내가','ぼく':'내가','俺':'내가','おれ':'내가','あんた':'네가',
           'こっち':'이쪽이','そっち':'그쪽이','お前':'네가'}.get(m[2])
        r=no(m[3])
        if not a or not r:return ''
        lead,row=r
        if lead and '내가' in a and '나한테' in lead:return ''
        return '왜 '+a+' '+lead+row[5]+'야 해?'
    m=re.fullmatch(r'(.{1,19}?)(せんでも|んでも|なくても|んで)(?:ええ|ええねん|いい)(やん|やろ|んやで|で|ねん|やんか|わ|よ|んよ)?',t)
    if m and (not q or m[3] in ('やん','やろ','やんか')):
        if m[1].endswith('し') and m[2] in ('んでも','んで'):return ''
        r=no(m[1]+('せ' if m[2]=='せんでも' else ''))
        if not r:return ''
        lead,row=r
        return lead+row[4]+'지 않아도 '+('되잖아.' if m[3] in ('やん','やろ','やんか') else '돼.')
    m=re.fullmatch(r'(.{1,24}?)(?:へん|ひん)(?:って|と)(?:言うて|言っ|ゆうて|いって|言う|ゆう|いうて|言って)(?:た|たん|たんだ)(やん|やんか|やろ|やないか|で|わ|のに|けど|よな|やんね)',t)
    if m and not q:
        r=no(m[1])
        if not r:return ''
        lead,row=r
        end={'のに':' 했는데도…','けど':' 했는데…','わ':' 했어.','で':' 했어.','よな':' 했지?','やんね':' 했지?'}.get(m[2],' 했잖아.')
        return lead+quoted(row)+end
    m=re.fullmatch(r'(もう|まだ|どうしても)?(でき|出来|見え|聞こえ|行け|帰れ|会え|言え|食べられ|食べれ|払え|使え|読め|書け|買え|飲め|動け|寝られ|信じられ|起きられ)(?:へん|ひん)(かった)?(ねん|で|わ|の|けど|ねんけど|やん|やんか|んや)?',t)
    if m:
        p={'もう':'이제 ','まだ':'아직 ','どうしても':'아무리 해도 ',None:''}[m[1]]
        x={'でき':'못 하','出来':'못 하','見え':'안 보이','聞こえ':'안 들리','行け':'못 가','帰れ':'못 돌아가','会え':'못 만나',
           '言え':'말 못 하','食べられ':'못 먹','食べれ':'못 먹','払え':'못 내','使え':'못 쓰','読め':'못 읽','書け':'못 쓰',
           '買え':'못 사','飲め':'못 마시','動け':'못 움직이','寝られ':'잠이 안 오','信じられ':'믿을 수 없','起きられ':'못 일어나'}[m[2]]
        plain=next((x[:-len(k)]+v for k,v in [('하','해'),('이','여'),('리','려'),('먹','먹어'),('쓰','써'),('읽','읽어'),('시','셔'),('오','와'),('없','없어')] if x.endswith(k)),x)
        from ja_verbs import past
        if m[3]:x=past(plain);plain=x+'어'
        if m[4] in ('けど','ねんけど') and not q:return p+x+'는데…'
        if m[4] in ('やん','やんか') and not q:return p+x+'잖아.'
        return p+plain+('?' if q or m[4]=='の' else '.')
    m=re.fullmatch(r'(.{1,25}?)(へん|ひん)(?:ねん|で|かった|かったんや|かったわ|わ|よ|の|けど|ねんけど|やん|やんか)?',t)
    if m:
        r=no(m[1])
        if not r:return ''
        lead,row=r
        if row[0]=='知る':x='몰랐어' if 'かった' in t else '몰라'
        else:x=row[4]+('지 않았어' if 'かった' in t else '지 않아')
        if not q and t.endswith(('やん','やんか')):x='모르잖아' if x=='몰라' else x[:-1]+'잖아'
        if t.endswith('けど'):return lead+('모르는데…' if row[0]=='知る' else row[4]+'지 않는데…')
        return lead+x+('?' if q or t.endswith('の') else '.')
    return ''
