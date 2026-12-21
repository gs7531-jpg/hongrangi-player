"""Do not confuse regret (なきゃよかった) with an obligation (なきゃ),
relief with an unnecessary action, or a quoted refusal with an invitation."""
import re
from ja_verbs import root_and_prefix,NEG,LINK,COND,past

def resolve(src):
    t=re.sub(r'[\s、,]','',src)
    if (not 3<=len(t)<=52 or re.search(r'[「」『』／【】…<>\\\[\]|\da-zA-Z]',t)
        or not re.search('よかった|良かった|なくて|ないで|ほしかった|欲しかった|ばな[あぁ]',t)):return ''
    punct=re.search('[。.!?！？]+$',t)
    end=punct[0] if punct else ''
    q=bool(re.search('[?？]',end))
    if punct:t=t[:punct.start()]
    if re.search('[。.!?！？]',t):return ''
    t=t.replace('良かった','よかった').replace('欲しかった','ほしかった').replace('無理をし','無理し')
    m=re.fullmatch(r'(.{1,30}?)(なきゃ|なけりゃ|なければ|なかったら|ないほうが|ない方が)よかった(な|なあ|ぁ|なぁ|よ|よね|のに|んです|です|ですね|ですよ|んだけど)?',t)
    if m and not q:
        r=root_and_prefix(m[1],NEG)
        if not r:return ''
        lead,(_,_,_,_,stem,pl,fut)=r
        if '아무것도' in lead and stem!='하':return ''
        phrase=lead+stem+'지 말 걸 그랬'
        tail=m[3]
        if tail in ('よね','ですね'):return phrase+('지?' if tail=='よね' else '죠?')
        if tail=='のに':return lead+stem+'지 않는 게 나았을 텐데.'
        if tail in ('です','んです','ですよ'):return phrase+'어요.'
        if tail in ('な','なあ','なぁ','ぁ','んだけど'):return phrase+'는데…' if tail=='んだけど' else lead+stem+'지 말걸…'
        return phrase+'어.'
    m=re.fullmatch(r'(.{1,30}?)(なくても|なくて)(よかった|いい|良い)(のに|んだよ|んだからね|んだから|んですから|んだ|んですよ|です|ですよ|よ|ね|よね|から|ですから|ですよね|んです|でしょう|って|ってば)?',t)
    if m and not q:
        r=root_and_prefix(m[1],NEG)
        if not r:return ''
        lead,(base,_,_,_,stem,pl,fut)=r
        past_tense=m[3]=='よかった'
        tail=m[4] or ''
        polite=bool(re.search('です|でしょう',tail))
        if m[2]=='なくて' and past_tense and tail!='のに':
            if tail not in ('','よ','よね','です','ですよ','ね'):return ''
            neg='안 '+pl
            if stem.endswith('하') and len(stem)>1:neg=stem[:-1]+' 안 해'
            if ' ' in stem or base in ('気にする','知る','諦める','信じる','無理する','言う','いる'):neg=stem+'지 않아서'
            else:neg+='서'
            return lead+neg+' 다행'+('이에요.' if polite else '이야.' if tail not in ('ね','よね') else '이네.')
        if tail=='のに':return lead+fut+(' 필요 없었는데.' if past_tense else ' 필요 없는데.')
        if tail in ('って','ってば'):
            return lead+fut+(' 필요 없었다니까.' if past_tense else ' 필요 없다니까.')
        if tail in ('から','んだから','ですから','んですから'):
            return lead+fut+(' 필요 없었으니까' if past_tense else ' 필요 없으니까')+('요.' if polite else '…')
        if tail in ('よね','ですよね','でしょう'):
            return lead+stem+'지 않아도 '+('됐' if past_tense else '되')+('죠?' if polite else '지?')
        return lead+stem+'지 않아도 '+('됐어' if past_tense else '돼')+('요.' if polite else '.')
    m=re.fullmatch(r'(.{1,30}?)(?:ばよかった|ばよかったのに|ばよかったなあ|ばよかったなぁ|ばよかったです|ばよかったな|ばよかったよ|ばよかったんだけど|ばなあ|ばなぁ)',t)
    if m and not q:
        r=root_and_prefix(m[1][:-2],LINK) if m[1].endswith('いれ') else None
        if not r:r=root_and_prefix(m[1],COND)
        if not r:return ''
        lead,(_,_,_,_,stem,pl,fut)=r
        if t.endswith(('ばなあ','ばなぁ')):
            a=past(pl)
            return (lead+a+'더라면…') if a else ''
        if t.endswith('のに'):
            a=past(pl)
            return (lead+a+'으면 좋았을 텐데.') if a else ''
        if t.endswith(('な','なあ','なぁ')):return lead+fut+'걸…'
        return lead+fut+' 걸 그랬'+('어요.' if t.endswith('です') else '는데…' if t.endswith('んだけど') else '어.')
    m=re.fullmatch(r'(.{1,30}?)ないで(ってば|って|って言ったでしょ|って言ってるの|って言ってるんだ|って言ったじゃん|ほしかった|欲しかった|ほしかっただけなのに)',t)
    if m and not q:
        r=root_and_prefix(m[1],NEG)
        if not r:return ''
        lead,(_,_,_,_,stem,pl,fut)=r
        if 'しかった' in m[2]:
            return lead+stem+'지 않았으면 '+('했을 뿐인데…' if 'だけ' in m[2] else '했어.')
        end={'ってば':'라니까.','って':'라고.','って言ったでしょ':'라고 했잖아.','って言ったじゃん':'라고 했잖아.',
             'って言ってるの':'라는 거야.','って言ってるんだ':'란 말이야.'}[m[2]]
        return lead+stem+'지 말'+end
    m=re.fullmatch(r'(.{1,30}?)ほしかった(のに|だけなのに|だけなんです|だけだよ|んだけど|んだよ|んです|です|な|なあ)?',t)
    if m and not q:
        r=root_and_prefix(m[1],LINK)
        if not r:return ''
        lead,(_,_,_,_,stem,pl,fut)=r
        a=past(pl)
        if not a:return ''
        return lead+a+'으면 '+{None:'했어.','んだよ':'했어.','のに':'했는데…','だけなのに':'했을 뿐인데…','だけなんです':'했을 뿐이에요.',
                   'だけだよ':'했을 뿐이야.','んだけど':'했는데…','んです':'했어요.','です':'했어요.','な':'했는데…','なあ':'했는데…'}[m[2]]
    return ''
