"""Direction and polarity in clipped informal Kansai requests."""
import re
from ja_verbs import LINK,root_and_prefix
from ja_kansai import no

def native_request(t,q):
    # The recognizers differ in script and punctuation. Map only a
    # complete Kansai negative request, not an isolated kana word.
    t=re.sub('^たのむ(?=から|し)','頼む',t)
    t=re.sub('^おねがい(?=だから|やから)','お願い',t)
    m=re.fullmatch(r'(やっぱり|ほんまに|お願いやから|お願いだから|頼むから|頼むし|ちょっと)?(.{1,21}?)(?:んといて|んといてや)(?:くれへん|くれん|もらえへん|くれへんかな|ほしい|ください|くれる|な|ね|や|よ|くれんか|くれへんか)?',t)
    if m:
        what={'いか':'行か','かえら':'帰ら','いわ':'言わ','ゆわ':'言わ','おこら':'怒ら',
              'なか':'泣か','わらわ':'笑わ','み':'見','みい':'見い','さわら':'触ら','こ':'来','し':'し','せ':'せ',
              'にげ':'逃げ','すて':'捨て','やめ':'やめ','わすれ':'忘れ','おしえ':'教え',
              'あやまら':'謝ら','かってにきめ':'勝手に決め','かってにいか':'勝手に行か','いそが':'急が'}
        form=no(what.get(m[2],m[2]))
        if not form:return ''
        lead,row=form
        if row[0] in ('知る','いる','始まる','終わる','気づく','気付く'):return ''
        front={None:'','やっぱり':'역시 ','ほんまに':'정말 ','お願いやから':'제발 ','お願いだから':'제발 ','頼むから':'부탁이니까 ','頼むし':'부탁이니까 ','ちょっと':'좀 '}[m[1]]
        add=front+lead+row[4]
        if t.endswith(('くれへん','くれん','くれる','くれへんか','くれんか','もらえへん','くれへんかな')):
            return add+'지 말아 줄래?'
        if t.endswith('ください'):return add+'지 말아 주세요.'
        if t.endswith('ほしい'):return add+'지 않았으면 좋겠어.'
        return '' if q else add+'지 마.'
    m=re.fullmatch(r'(?:なんで|何で|どうして)(.{1,24}?)くれ(?:へん|ひん|ん)(かった|かったん|かったの|かったんや|かったんやろ|かったんやろう|ねん|の|のん|ん|んや|ねんや|のや)?',t)
    if m:
        j=re.sub(r'(?:言うて|ゆうて|いうて)$','言って',m[1])
        j=re.sub(r'買うて$','買って',j)
        form=root_and_prefix(j,LINK)
        if not form:return ''
        lead,row=form
        if row[0] in ('知る','いる','終わる','始まる','飲む','寝る','遊ぶ','食べる','泣く','気づく','気付く','気にする'):return ''
        plain=row[5]
        if row[0] in ('助ける','手伝う','貸す','返す','教える'):plain=plain.removesuffix('줘')
        if re.search(r'아무것도 |다시는 ',lead) and not m[2]:return ''
        suffix='줬어?' if 'かった' in (m[2] or '') else '줘?'
        if plain.endswith('해') and len(plain)>1 and ' ' not in plain:
            return '왜 '+lead+plain[:-1]+' 안 해 '+suffix
        return '왜 '+lead+'안 '+plain+' '+suffix
    m=re.fullmatch(r'(?:なんで|何で|どうして)(?:わざわざ)?(こんなこと|あんなこと|そんなこと|そんなん|こんなん|あんなん|それ|これ|あれ)(?:を|まで)?(?:せな|せんと|しな|やらな|やらんと)(?:あかん|アカン)(?:ねん|の|のよ|ん|のや|ねんやろ)?',t)
    if m:
        what={'こ':'이런 걸','そ':'그런 걸','あ':'저런 걸'}[m[1][0]]
        if m[1] in ('それ','これ','あれ'):what={'それ':'그걸','これ':'이걸','あれ':'저걸'}[m[1]]
        if 'まで' in t:what=what.replace(' 걸',' 것').replace('걸','것')+'까지'
        return '왜 '+('굳이 ' if 'わざわざ' in t else '')+what+' 해야 해?'
    m=re.fullmatch(r'(?:いや|ちゃう|ほんま|ほんまに)?(こんなん|そんなん|あんなん|そういうん|そういう意味|そういうこと)(?:と)?(?:ちゃう|ちがう|違う|やない)(?:って|んやって|ねんて|ねん|ねんで|で|よ|わ|やん|わよ)?',t)
    if m and not q:
        theme='그런 뜻이 ' if '意味' in t else '이런 게 ' if m[1].startswith('こ') else '저런 게 ' if m[1].startswith('あ') else '그런 게 '
        return theme+('아니라니까.' if t.endswith(('って','ねんて')) else '아니잖아.' if t.endswith('やん') else '아니야.')
    if re.fullmatch(r'(?:何|なに)(?:を)?(?:しとん|しとる|してる|やっとん|やっとる|やってる)(?:ねん|んや|んやねん|んやろ|んやろう)',t):
        return '뭐 하는 거지?' if t.endswith(('やろ','やろう')) else '뭐 하는 거야?'
    m=re.fullmatch(r'(どうせ|まだ|きっと|絶対|誰にも|そんな簡単に|そんなん)?(ばれ|バレ|見つから|気づか|気付か|分から|わから|伝わら|間に合わ|困ら|怒ら|来え|行か|知ら)(?:へん|ひん)(やろ|やろう|で|ねん|わ|かった|かったやろ|やん|かったやん|かも)?',t)
    if m:
        front={None:'','どうせ':'어차피 ','まだ':'아직 ','きっと':'분명 ','絶対':'절대 ','誰にも':'아무한테도 ',
               'そんな簡単に':'그렇게 쉽게 ','そんなん':'그런 건 '}[m[1]]
        if m[1]=='誰にも' and m[2] not in ('ばれ','バレ','見つから','伝わら'):return ''
        roots={'ばれ':('안 들키','안 들켰','안 들켜'),'バレ':('안 들키','안 들켰','안 들켜'),
            '見つから':('발견되지 않','발견되지 않았','발견되지 않아'),'気づか':('눈치 못 채','눈치 못 챘','눈치 못 채'),
            '気付か':('눈치 못 채','눈치 못 챘','눈치 못 채'),'分から':('모르','몰랐','몰라'),
            'わから':('모르','몰랐','몰라'),'伝わら':('안 전해지','안 전해졌','안 전해져'),
            '間に合わ':('늦','늦었','늦어'),'困ら':('곤란하지 않','곤란하지 않았','곤란하지 않아'),
            '怒ら':('화 안 내','화 안 냈','화 안 내'),'来え':('안 오','안 왔','안 와'),
            '行か':('안 가','안 갔','안 가'),'知ら':('모르','몰랐','몰라')}
        base,past,plain=roots[m[2]]
        if m[1]=='誰にも' and m[2]=='見つから':base,past,plain=roots['バレ']
        tag=m[3] or ''
        if m[1]=='絶対' and m[2]=='間に合わ':
            base,past,plain='절대 제시간에 못 맞추','절대 제시간에 못 맞췄','절대 제시간에 못 맞춰'
            front=''
            if tag=='かも':return ''
        x=past if 'かった' in tag else base
        if 'やろ' in tag:return front+x+'겠지'+('?' if q else '.')
        if 'やん' in tag:return front+x+'잖아'+('?' if q else '.')
        if tag=='かも':
            maybe={'ばれ':'안 들킬','バレ':'안 들킬','間に合わ':'늦을','行か':'안 갈','来え':'안 올',
                   '分から':'모를','わから':'모를','伝わら':'안 전해질','気づか':'눈치 못 챌','気付か':'눈치 못 챌'}
            return front+maybe[m[2]]+'지도 몰라.' if m[2] in maybe else ''
        return front+(past+'어' if 'かった' in tag else plain)+('?' if q else '.')
    if not q and re.fullmatch(r'(?:あかん|アカン)(?:って|て|で|よ)(?:もう|今さら)?(?:遅い|遅すぎる)(?:わ|ねん|で|し|よ)?',t):
        return '안 된다니까. '+('이제 ' if '今さら' in t else '이미 ')+('너무 ' if 'すぎ' in t else '')+'늦었어.'
    return ''
