"""Retain only cross-checked clauses with a defensible audible clock.
Discard all conflicting complements; a clipped phrase carries a flag.
"""
import math,re
from ja_tape import key
from ja_shared_span import evidence,aligned,clip
from ja_dialog import audit
_DANGER=re.compile('訂正|間違|ではなく|じゃなく|ではない|じゃないと|そうじゃない|とは限ら|わけじゃ|言ってない|つもりはない|かどうか|なかった|はずがない|ことはない|人じゃ|なんかじゃ|禁止|言わない|しなかった|ないから|さえ|[0-9０-９%％／「」『』【】<>\n]')
_LANG={'英語':'영어','日本語':'일본어','韓国語':'한국어','フランス語':'프랑스어','中国語':'중국어',
       'タイ語':'태국어','スペイン語':'스페인어','イタリア語':'이탈리아어','アラビア語':'아랍어','ドイツ語':'독일어'}
_FIELD={'語学':'외국어','外国語':'외국어','言葉':'언어','勉強':'공부'}
_GOAL={'節約する':'절약하려고','貯金する':'저축하려고','貯める':'모으려고','準備する':'준비하려고','勉強する':'공부하려고'}
_PEOPLE={'夫婦':'부부','家族':'가족','子供':'아이','子ども':'아이','両親':'부모님','自分':'자기 자신','将来':'미래'}
_ACT={'やれたら':'해 볼 수 있으면','できたら':'할 수 있으면','出来たら':'할 수 있으면',
     '分かったら':'알게 되면','わかったら':'알게 되면','知ってたら':'알고 있으면','学べたら':'배울 수 있으면'}
_RESULT={'面白い':'재미있','おもしろい':'재미있','楽しい':'즐겁','嬉しい':'기쁘','うれしい':'기쁘','便利':'편하','助かる':'도움이 되'}
_AREA={'幅':'폭','世界':'세상','視野':'시야','可能性':'가능성','選択肢':'선택의 폭'}
def alt(d):return '(?:'+'|'.join(map(re.escape,sorted(d,key=len,reverse=True)))+')'
# Groups used for the time check must have identical normalized glyphs.
# Optional discourse markers are excluded from the evidence, never the predicate.
_PURPOSE=re.compile(r'(お互い)?('+alt(_PEOPLE)+r')(のために)('+alt(_GOAL)+r')(ために)')
_HOPE=re.compile('('+alt(_ACT)+')(もっと)('+alt(_RESULT)+r')(んじゃないかな)')
_SUBJECT=re.compile(r'(だって)('+alt(_FIELD)+r')(とかも)(?:そうよ?|そうね)?(?:もう)?('+alt(_LANG)+r')(とか)')
_SCOPE=re.compile('('+alt(_AREA)+r')(が広がる)(な)?(と)(?:は)?(思うけども?)')
_WISH=re.compile(r'(でも)(知りたがり|負けず嫌い|人見知り|怖がり|寂しがり)(かも)')
_GROUPS=((_PURPOSE,(2,3,4,5)),(_SUBJECT,(1,2,3,4,5)),(_SCOPE,(1,2,4,5)),(_HOPE,(1,2,3,4)),(_WISH,(1,2,3)))
def describe(t):
    m=_PURPOSE.fullmatch(t)
    if m:
        whose=('우리 ' if m[1] and m[2] in ('家族','夫婦') else '서로 ' if m[1] else '')
        return whose+_PEOPLE[m[2]]+('을' if (ord(_PEOPLE[m[2]][-1])-44032)%28 else '를')+' 위해 '+_GOAL[m[4]]
    m=_SUBJECT.fullmatch(t)
    if m:return _FIELD[m[2]]+'도 그렇잖아. '+_LANG[m[4]]+' 같은 거'
    m=_SCOPE.fullmatch(t)
    if m:
        sub=_AREA[m[1]]
        return sub+('이' if (ord(sub[-1])-44032)%28 else '가')+' 넓어질 것 같긴 한데'
    m=_HOPE.fullmatch(t)
    if m:return _ACT[m[1]]+' 더 '+_RESULT[m[3]]+'지 않을까'
    m=_WISH.fullmatch(t)
    if m:return '근데 '+{'知りたがり':'호기심이 많은 편일','負けず嫌い':'지기 싫어하는 편일','人見知り':'낯을 가리는 편일','怖がり':'겁이 많은 편일','寂しがり':'외로움을 타는 편일'}[m[2]]+'지도 몰라'
    return ''
def once(regex,s):
    hits=list(regex.finditer(s))
    if len(hits)!=1:return
    m=hits[0]
    if re.match('で(?:は|も)|のでは|ない|わけ|なら|なんか|と言われ|なんて言わ|ないと|って言わ|って聞|と思わ|と思ってな|と思わな|とは思わ|って言った|という|ってこと|ではなく|かどうか|しな|すぎ|と思ったら',s[m.end():]):return
    return m
def support_clause(line,turn,w,p,q,terms):
    if not w or not .737<=p<=1 or not math.isfinite(p) or not turn:return
    clocks=evidence(line,turn,terms,local_only=True)
    if not clocks:return
    prompts=[line.text,line.replay[3],turn.text,w]
    if q:prompts.append(q)
    previous,prob=line.replay[4:6]
    if previous and previous!=w and prob>=.77:prompts.append(previous)
    if any(not z or len(z)>150 or _DANGER.search(z) or any(term in z for term,_ in terms) for z in prompts):return
    base=[key(z) for z in prompts]
    found=[]
    for regex,ids in _GROUPS:
        ms=[once(regex,s) for s in base]
        subset=clocks
        if not ms[0]:
            # Cannot count the K decoder as agreeing when it heard only a
            # filler. In that case require four other complete readings.
            if not (q and p>=.845 and len(base[0])<=6 and re.fullmatch(r'(?:そう|うん|ああ?|ええ?|はい|そうね){1,3}',base[0])
                and regex in (_HOPE,_WISH)):continue
            ms=ms[1:];subset=clocks[1:]
        if any(m is None for m in ms):continue
        if len({tuple(m[k] for k in ids) for m in ms})!=1:continue
        if regex==_PURPOSE and len({m[1] for m in ms})!=1:continue
        if regex==_PURPOSE and ms[0][1]:ids=(1,)+ids
        # Match the actual words. The beginning or tail outside the
        # candidate may be weak; it must never be rendered as confirmed.
        if len(subset)==2 and not -.16<=turn.score<=0:continue
        if len(subset)==3 and line.score<-.50:continue
        if any(t.model in ('k','d') and (t.mean(m.start(),m.end())<(-.32 if t.model=='k' else -.15)
              or min(t.score[m.start():m.end()])<-1.35)
              for t,m in zip(subset,ms)):continue
        if turn.score<-.22 and (not q or len(subset)<3 or len(ms[0][0])<12):continue
        end=aligned(subset,ms[:len(subset)],ids)
        if not end:continue
        src=ms[0][0]
        if regex==_SCOPE and not all('とは' in m[0] for m in ms):src=src.replace('とは','と')
        if regex==_SUBJECT:src=''.join(ms[0][k] for k in ids)
        ko=describe(src)
        if not ko or audit(src,ko,terms):continue
        left=any(m.start()>0 for m in ms)
        right=any(m.end()<len(m.string) for m in ms)
        out=clip(line,src,end,left,right)
        if not out or not out.mask_right or out.stop-out.start<1.55:continue
        found.append(out)
    if not found:return
    # Select one intact phrase. Never join two different speakers.
    return max(found,key=lambda x:x.width)

def early_title(line,future,terms):
    """Display only the title and the question that were already heard.
    Never fill the uncertain introduction or name a new person."""
    if not getattr(line,'replay',None) or line.reason!='청취 불명' or '番組' not in line.text:return
    if line.score<-.23 or not getattr(line,'traces',None):return
    from ja_recheck import finished
    from ja_broadcast import _TITLES,titles
    from ja_dialog import wrap
    turn=finished(getattr(line,'turn',None)) or getattr(line,'spoken',None)
    pending=getattr(line,'turn',None)
    if not turn and (not pending or pending.done()):return
    try:
        data=evidence(line,turn,terms,preview=not turn)
        if not data:return
        ms=[]
        patt=re.compile('('+alt(_TITLES)+')(って)(ニュース番組|番組|情報番組)(あるの)(知らない|知ってる)')
        more,w,p,case=getattr(line,'supplement',(None,'',0.,''))
        if case:return
        late=(finished(future) or {}).get((line.start,line.end))
        samples=[x.flat for x in data]
        raw_wh,raw_prob=line.replay[4:6]
        if raw_wh and raw_prob>=.736:samples.append(key(raw_wh))
        if w and p>=.736:samples.append(key(w))
        if late and late[0] and late[1]>=.736:samples.append(key(late[0]))
        if finished(more):samples.append(key(finished(more)))
        for raw in samples:
            if _DANGER.search(raw) or len(raw)>104 or any(k in raw for k,_ in terms):return
            m=once(patt,raw)
            if not m or len(m[1])<6 or raw[m.end():] not in ('','深夜に','深夜で','深夜でなんか','深夜になんか','なんか','夜に','朝に','夜中に'):return
            if re.search('名前は|違|誤り|変え|反対|言った|紹介しない|否定',raw[:m.start()]):return
            ms.append(m)
        if len({m[0] for m in ms})!=1:return
        if not turn:
            # Temporary, retractable. Two independent acoustic clocks must
            # agree throughout the title and the complete predicate. A third
            # timed transcription can only veto, never overrule a disagreement.
            if not (len(ms[0][0])>=19 and ms[0].start() and ms[1].start()):return
            u,v=ms[0].span()
            if data[0].mean(u,v)<-.22 or min(data[0].score[u:v])<-1.55:return
            if any(abs(a-b)>.52 for a,b in zip(data[0].pts[u:v],data[1].pts[ms[1].start():ms[1].end()],strict=True)):return
        stamps=aligned(data,ms[:len(data)],(1,2,3,4,5))
        if not stamps:return
        obj=clip(line,ms[0][0],stamps,True,True)
        if not obj:return
        text=titles(obj.src+'?')
        if not text or audit(obj.src+'?',text,terms):return
        return obj,(obj.text,wrap('[일부 청취 불명] …'+text+'…'))
    except (ValueError,TypeError,ArithmeticError,AttributeError,IndexError,KeyError):return
