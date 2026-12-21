"""Live-only, reversible partial captions while independent readers run.

Both acoustic transcriptions must already support every word displayed.
Show neither the disputed noun nor its rank. Later results can replace
this exact row only; they cannot write another row or any exported file.
"""
import re
from ja_attest import amounts,plain
from ja_overlap import ACTIONS,_CORRECT,_BAD,_RANK,_NOUN,ordinal
from ja_variants import edge_form
from ja_alignment import valid,grammatical

_SKIP=re.compile('たぶん|おそらく|もしか|例えば|仮に|まさか|否定|つもり|わけじゃ|わけでは|はずが|せいで|かどうか|と思ってない|ふりを|したくない|とは限ら|やめ|なくていい|いらない|違う|たらしい|しないで|言っちゃ|という意味')
_FLAG='[일부 청취 불명] …'
_PAY=re.compile(r'((?:合格|抽選|選考|審査|試験)?結果が)(先に)?出(?:ちゃったら|てしまったら|たら)(それも|そこにも|そこも)?(?:保険|念のため)(?:として|で|に)?(入学金|手付金|お金|会費|参加費|申込金|料金)?(?:を)?払わな(?:きゃ|くちゃ)いけない(?:でしょ|でしょう|よね)$')
_WHAT={'合格':'합격','抽選':'추첨','選考':'전형','審査':'심사','試験':'시험'}
_FEE={'入学金':'입학금','手付金':'계약금','お金':'돈','会費':'회비','参加費':'참가비','申込金':'신청금','料金':'요금'}

def safe_core(line,sense,timed='',turn=None,extra='',terms=()):
    if (line.reason!='청취 불명' or not -.258<=line.score<=0 or not 3.4<=line.end-line.start<=11.4
        or not sense or not line.text or ' ／ ' in line.text or any(key in line.text+sense for key,_ in terms)):return
    texts=[line.text,sense]+[s for s in (timed,turn.text if turn else '',extra) if s]
    if any(_BAD.search(t) or _CORRECT.search(t) or _SKIP.search(t) or not grammatical(t)
           or not valid(t,line.end-line.start) or len(t)>98 for t in texts):return
    k,s,*other=map(edge_form,texts)
    if min(len(k),len(s))<17 or k==s:return
    # The spelling of the object is uncertain but a whole final predicate
    # may already match. Keep its tense, benefactive and negation together.
    if 'あげる' in k and 'できなかった' in k:
        for tail,ko in ACTIONS.items():
            if len(tail)<14 or not k.endswith('を'+tail):continue
            if any(t.count(tail)!=1 or not t.endswith('を'+tail) or amounts(t)
                   or re.search('もし|なければ|できたら|できたよ|しなくて|かも|ずに|なかったら',t) for t in (k,s,*other)):return
            if not k.endswith(tail) or len(k)-len(tail)<5:return
            return ('…'+tail,_FLAG+ko.replace('도와 주','도와주'))
    m=_PAY.search(k)
    if not m or m.start()<2 or not k.count('結果')==1:return
    body=m[0]
    # A price, count or ordinal in the excerpt is never previewed.
    # In the omitted introduction the same ordinal can have competing
    # Sino-Japanese spellings. Retain only the common conditional clause.
    if amounts(body) or re.search('[0-9十百千万]',body):return
    if _RANK.match(k):
        if _RANK.match(k)[2]!='志望':return
        k,s,*other=map(ordinal,(k,s,*other))
    if (amounts(k) or k.count('第')>1 or not s.startswith(k)
            or not re.fullmatch(_NOUN,s[len(k):])):return
    for t in other:
        if not t.startswith(k):return
        suffix=t[len(k):]
        if suffix and not re.fullmatch(_NOUN,suffix):return
    kind=_WHAT.get(m[1][:-3],'')
    result=(kind+' ' if kind else '')+'결과가 '+('먼저 ' if m[2] else '')+'나오면 '
    also={'それも':'그것도 ','そこにも':'거기에도 ','そこも':'거기도 ',None:''}[m[3]]
    fee=_FEE.get(m[4],'')
    pay=(fee+('을' if (ord(fee[-1])-44032)%28 else '를')+' ' if fee else '')
    # With no stated object, leave it out in Korean too.
    return ('…'+body+'…',_FLAG+result.rstrip()+'\n혹시 모르니 '+also+pay+'내야 하잖아…')

def seen(line,future,sense,terms):
    from ja_recheck import finished
    extra,wh,prob,case=getattr(line,'supplement',(None,'',0.,''))
    if case and case!='temperature_quote':return
    answers=finished(future) or {}
    words=answers.get((line.start,line.end))
    if words and words[0] and words[1]>=prob:wh,prob=words
    turn=finished(getattr(line,'turn',None))
    q=finished(extra) or ''
    from ja_ordinals import conflict
    if conflict(line.text,sense,wh if prob>=.74 else '',getattr(turn,'text',''),q):return
    from ja_ahead import extract
    scene=extract(line,sense,wh if .76<=prob<=1. else '',turn,q,terms,case)
    if scene or case:return scene
    if turn and extra and not extra.done() and 'けど' in line.text and '感じ' in line.text:
        from ja_turn_scope import early
        candidate=early(line,future,sense,terms)
        if candidate:return candidate
    mask=safe_core(line,sense,wh if .76<=prob<=1. else '',turn,q,terms)
    if (not mask and wh and .76<=prob<=1. and words and words[0]==wh
            and after_boundary(line,answers,wh)):
        # Retain the explicitly partial, number-free view only.
        # Do not let this clipped reading promote the number.
        return safe_core(line,sense,'',turn,q,terms)
    if mask and turn and '結果' in line.text:
        from ja_overlap import compare
        from ja_scenes import context
        supported=compare(line,sense,wh,prob,turn,q)
        if supported and supported[1]=='일부 청취 불명' and supported[0]==line.text+'…':
            ko=context(line.text,line.text,False,'','',terms)
            if ko:return (supported[0],ko.rstrip('… .')+'… [일부 청취 불명]')
    return mask

def withdraw(change,rows):
    row,before,visible=change
    if tuple(row[:4])==visible and any(x is row for x in rows[-200:]):
        if before[:2]!=visible[:2] and not space(rows,row,*before[:2]):
            row[2:4]=['[청취 불명]','[청취 불명]']
            return 1
        row[:4]=before
        return 1
    return 0

def space(rows,row,start,stop):
    j=next((i for i in range(len(rows)-1,max(-1,len(rows)-201),-1) if rows[i] is row),None)
    if j is None:return False
    return (not j or rows[j-1][1]<=start) and (j+1==len(rows) or rows[j+1][0]>=stop)

def stage(line,rows,shown,pick=None):
    """No provisional pair survives a conflicting result or a stale match.
    Represent visible times and words together. A text-only edit, a new
    row object or a one-ms retiming all invalidate the original ticket."""
    prior=getattr(line,'shown',None)
    if not prior and not shown:return 0
    if prior:
        row,before,visible=prior
        if tuple(row[:4])!=visible or not any(row is x for x in rows[-200:]):
            line.shown=None
            return 0
        if before[:2]!=visible[:2] and not space(rows,row,*before[:2]):
            line.shown=None
            return withdraw(prior,rows)
    else:
        row=next((z for z in reversed(rows[-200:]) if z[0]==round(line.start*1000)
                  and tuple(z[2:4])==(line.text,'[청취 불명]') and abs(z[1]-round(line.end*1000))<=1),None)
        if row is None:return 0
        before=visible=tuple(row[:4])
    next_stamp=before[:2]
    if shown and pick:
        from ja_scan import adjust
        # A change to the latest cue might affect add() on the next
        # iteration. Wait for the following row to exist before shortening.
        if row is rows[-1] or shown[0]!=pick.text or '[일부 청취 불명]' not in shown[1]:
            shown=None
        else:
            clone=list(before)
            peers=[clone if v is row else v for v in rows[-201:]]
            if adjust(pick,line,clone,peers):next_stamp=tuple(clone[:2])
            else:shown=None
    change=next_stamp+tuple(shown) if shown else before
    if change==visible:return 0
    row[:4]=change
    line.shown=(row,before,change) if shown else None
    return 1

def after_boundary(line,readings,word_text):
    """A timed reader may have crossed into another reply. Never ignore
    a difference inside the clause or a clearly spoken correction after it.
    A clipped timed vote is usable only for the two-reader masked preview."""
    import math
    from ja_boundaries import Review
    if not isinstance(readings,Review):return False
    k=ordinal(edge_form(line.text))
    if not _PAY.search(k) or not _RANK.match(k) or len(k)<20:return False
    h=ordinal(edge_form(word_text))
    if not h.startswith(k):return False
    rest=h[len(k):]
    if (_CORRECT.search(rest) or _SKIP.search(rest) or re.search('払|必要|大丈夫|取消|駄目|だめ|無理|不要|訂正|金額|違|逆|本当|本気|番号',rest)
        or not re.fullmatch(r'(?:[一-龥]{1,3})?(?:いい|良い|それ|あれ)ん?じゃない(?:けど|ですけど)(?:そう){2,4}',rest)):return False
    words=readings.words.get((line.start,line.end),())
    if not 10<=len(words)<=112:return False
    piece=''
    edge=None
    for i,(a,b,text,confidence,seq) in enumerate(words):
        if not (math.isfinite(a) and math.isfinite(b) and line.start-.15<=a<=b<=line.end+.15
                and 0.<=confidence<=1. and (not i or a>=words[i-1][0])):return False
        if edge is not None:continue
        piece+=text
        if piece.endswith(('しょ','しょう','ね')) and ordinal(edge_form(piece))==k:
            edge=i
    if edge is None or edge<6 or len(words)-edge<6:return False
    if not 1.1<line.end-words[edge][1]<4.:return False
    tail=[x[3] for x in words[edge+1:edge+4]]
    main=[x[3] for x in words[edge-6:edge+1]]
    return min(main)>=.40 and sum(main)/len(main)>=.86 and max(tail)<.5 and sum(tail)<1.
