"""Short spoken turns with explicit cues for disbelief, resignation or
correction. Japanese discourse particles need not become Korean nouns."""
import re

def question(t,q):
    m=re.fullmatch(r'(えっ|え|いや|でも|だって|まさか|本当に|ほんとに|マジで)?(そんな|こんな|そういう|あんな|こういう|ああいう)(?:こと|事)(?:が|って|も)?(?:ある|あん)(の|のか|ん|んか|んですか|のかな|か|かな|かも|のかも|なんて)?(って|と思う|って思う|って思った|って思って|って思ってた|と思った|と思って|と思ってた|って言って|って言った|って言われて|って言われた|みたいな)?(けど|けどね|んだけど|んだよ|んだよね|んですけど|よ|ね)?',t)
    if m:
        intro,kind,ending,quote,tail=m.groups()
        if tail and (not quote or quote.endswith('って') or quote.endswith('て')):return ''
        if quote=='みたいな' or ending in ('かも','のかも','なんて'):return ''
        if intro and intro in ('だって','でも') and not quote:return ''
        if not ending and not q and not quote:return ''
        if not q and not quote and ending in ('の','ん','か'):return ''
        if not quote and tail:return ''
        if 'もある' in t and not quote and not q:return ''
        a={'そんな':'그런','こんな':'이런','そういう':'그런','あんな':'저런','こういう':'이런','ああいう':'저런'}[kind]
        emph='정말 ' if intro in ('ほんとに','本当に','マジで') else '설마 ' if intro=='まさか' else ''
        core=emph+a+(' 일도 ' if 'もある' in t else ' 일이 ')
        if quote and '思' in quote:
            old=quote.endswith('思ってた')
            action='있구나 ' if 'もある' in t and ending is None else '있을까 '
            if ending not in ('のかな','かな') and 'もある' in t:action='있나 '
            say=core+action+('생각하' if old else '싶')
            if old:
                ending='했는데요…' if tail=='んですけど' else '했는데…' if tail and 'けど' in tail else '했어.'
                return core+action.rstrip()+' '+ending
            if tail and 'けど' in tail:return say+('었는데요…' if 'です' in tail else '었는데…')
            if quote.endswith('って'):return say+'어서…'
            if quote.endswith('う'):return say+'어.'
            return say+('었지.' if tail in ('んだよね','ね') else '었어.')
        if quote:
            if ending not in ('のか','ん','んか','か','んですか','のかな','かな'):return ''
            if quote=='って':return core+'있냐고…'
            if '言' not in quote:return ''
            verb='있냐고 '
            if '言われ' in quote:
                return core+verb+('묻길래…' if quote.endswith('て') else '묻더라.')
            return core+verb+('했는데…' if quote.endswith('て') else '했어.')
        return core+('있을까요?' if ending=='んですか' else '있을까?' if ending in ('かな','のかな') else '있어?')
    m=re.fullmatch(r'(?:やっぱり|やっぱ|でも|それって|これって)(?:さ|さあ|ね)?(違う|ちがう|おかしい|変な|無理な|難しい|まずい|早い|遅い)(んじゃない|のではない)(の|か|ですか|かな|かしら)?',t)
    if m and (q or m[3] in ('か','ですか','かな','かしら')):
        a='역시 ' if t.startswith('やっぱ') else '근데 ' if t.startswith('でも') else '그건 ' if t.startswith('それ') else '이건 '
        word={'違う':'아닌','ちがう':'아닌','おかしい':'이상한','変な':'이상한','無理な':'무리인','難しい':'어려운','まずい':'곤란한','早い':'이른','遅い':'늦은'}[m[1]]
        if m[1] in ('違う','ちがう'):word='다른'
        return a+word+' 거 '+('아닌가요?' if m[3]=='ですか' else '아닐까?' if m[3] in ('かな','かしら') else '아니야?')
    return ''

def stance(t,q):
    m=re.fullmatch(r'(?:それが|これが|それで|これで|あれが)?(最後|本当に最後|今度こそ最後|最初で最後|最後の最後|秘密|内緒)(?:だ)?(?:って|と)約束した(じゃない|じゃん|よね|でしょ|でしょう|じゃないですか|んじゃない|んじゃなかったの|はずだよね)',t)
    if m:
        lead='이게 ' if t.startswith(('これで','これが')) else '그게 ' if t.startswith(('それが','それで','あれ')) else ''
        key=m[1]
        if key in ('内緒','秘密'):lead+='비밀로 하기로 '
        else:lead+={'最後':'마지막이라고 ','本当に最後':'정말 마지막이라고 ','今度こそ最後':'이번이 정말 마지막이라고 ',
                    '最初で最後':'처음이자 마지막이라고 ','最後の最後':'정말 마지막이라고 '}[key]
        other=m[2] in ('んじゃない','んじゃなかったの')
        return lead+'약속했'+('던 거 아니야?' if other else '잖아요.' if m[2].endswith('ですか') else '지?' if m[2] in ('よね','はずだよね') else '잖아.')
    m=re.fullmatch(r'(?:そんなに|そこまで|そんなこと|あそこまで|わざわざ)(言わ|やら|し|頑張ら|がんばら|怒ら|泣か|謝ら|心配し|急が|気にし|我慢し|考え|無理し)なくても(?:よく|良く|いいんじゃ|良いんじゃ)ない(ですか|の|か)?',t)
    if m and (q or m[2] in ('か','ですか')):
        start='굳이 ' if t.startswith('わざわざ') else '그런 말까지 ' if t.startswith('そんなこと') and m[1]=='言わ' else '그렇게까지 '
        verb={'言わ':'말할','やら':'할','し':'할','頑張ら':'애쓸','がんばら':'애쓸','怒ら':'화낼','泣か':'울','謝ら':'사과할','心配し':'걱정할',
              '急が':'서두를','気にし':'신경 쓸','我慢し':'참을','考え':'생각할','無理し':'무리할'}[m[1]]
        if t.startswith('そんなこと'):
            if m[1] not in ('言わ','し','やら'):return ''
            start='그런 말까지 ' if m[1]=='言わ' else '그런 것까지 '
            verb='할'
        return start+verb+' 필요는 없'+('지 않아요?' if m[2]=='ですか' else '잖아?')
    m=re.fullmatch(r'(いや|いえ|ううん|まあ|うん)?(別に|べつに)?(そういう|そうゆう|そんな|そういった)(わけ|訳|意味|こと)(じゃ|では|じゃない|ではない|じゃないよ|ではありません|じゃないんです|じゃなくて|じゃないけど)',t)
    if m and not q:
        polite=m[5].endswith(('です','ません')) or m[1]=='いえ'
        a='아니요, ' if polite and m[1] in ('いえ','いや') else '아니, ' if m[1] in ('いや','ううん') else ''
        n='그런 뜻은 ' if m[4]=='意味' else '그런 건 '
        if m[5] in ('じゃ','では'):return a+n+('아닌데요…' if polite else '아닌데…')
        if m[5] in ('じゃなくて','じゃないけど'):return a+n+('아니라…' if m[5]=='じゃなくて' else '아닌데…')
        return a+n+('아니에요.' if polite else '아니야.')
    if re.fullmatch(r'(?:もう|ちょっと)?(?:ふざけ|ふざけてい?|遊んでい?|のんびりしてい?|休んでい?|泣いてい?|笑ってい?|油を売ってい?|ぼーっとしてい?)る場合じゃない(?:でしょ|じゃん|んだよ|よ|だろ|ですよ|って)?',t):
        stem=next((w for k,w in [('ふざけ','장난칠'),('遊んで','놀고 있을'),('のんびり','한가하게 있을'),('休んで','쉬고 있을'),('泣いて','울고 있을'),('笑って','웃고 있을'),('油','농땡이 칠'),('ぼーっと','멍하니 있을')] if k in t),None)
        return '지금 '+stem+' 때가 '+('아니잖아.' if t.endswith(('でしょ','だろ','じゃん')) else '아니에요.' if t.endswith('ですよ') else '아니야.')
    return ''

def resolve(src):
    if not src or len(src)>58 or re.search(r'[{}\[\]「」『』【】／<>\dA-Za-z]',src):return ''
    puncted=src.strip()
    q=bool(re.search(r'[？?][。．!！]*$',puncted))
    t=re.sub(r'[、,\s]','',puncted).rstrip('。．!！?？…')
    if '…' in t:return ''
    if re.fullmatch(r'(?:まあ)?(?:いい|良い)ん?じゃない[?？](別に|べつに)',t):
        return '뭐, 괜찮지 않아?'
    if re.search(r'[。．!！?？]',t):return ''
    a=stance(t,q) or question(t,q)
    if a:return a
    if re.fullmatch(r'(?:もう|ちょっと)?(?:何|なに)(?:を)?(?:言って|いって|言うて)(?:い)?る(?:の|んだ|んだよ|のよ|んですか|のさ|のか|か)(?:さっぱり|全然|ぜんぜん|もう|よく)?(?:分かんない|わかんない|わからない|分からない|分かりません|わかりません)(?:よ|ね|わ)?',t):
        head='이젠 ' if t.startswith('もう') else ''
        degree='도통 ' if re.search('さっぱり|全然|ぜんぜん',t) else '잘 ' if 'よく' in t else ''
        return head+'무슨 말인지 '+degree+('모르겠어요.' if 'ません' in t else '모르겠어.')
    if re.fullmatch(r'(?:もう)?(?:何|なに)(?:を)?(?:やって|して)(?:る|ん)(?:んだよ|だよ|んだ|の|だ|のよ)(?:もう|まったく)',t):
        return '아, 뭐 하는 거야?'
    if re.fullmatch(r'(?:いいから|だから)?(?:ちょっと|少し|もう少し|もうちょっと)?考えさせて(?:ください|ほしい|よ|くださいね)?',t) and not q:
        a='조금 더 ' if 'もう' in t else '좀 '
        return a+'생각해 볼 시간을 '+('주세요.' if 'ください' in t else '줘.')
    return ''
