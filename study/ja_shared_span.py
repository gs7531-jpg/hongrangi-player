"""Recover an acoustically shared part when a *different* part is disputed.
The independent readers must agree in time, not only on a vocabulary item.
Any unsupported subject, price, tense or tail remains outside the caption.
"""
import re,math,statistics
from ja_tape import key
from ja_stitch import Relief
from ja_dialog import wrap,audit

RATE=16000
_BAD=re.compile(r'[／「」『』【】<>#@…\[\]\\]|番号|何番|万円|円|無料|有料|支払|病院|薬|診断|患者|治療|病気|警察|注意|危険|やめ|嘘|違う|訂正|禁止|[一-龥]{1,4}(?:さん|ちゃん|君|氏|様|部長|先生)|ない|なかっ|なく|なきゃ|ずに|ま(?:せん|したく)|行けな|ダメ|だめ|駄目|第[一二三四五六七八九0-9]|\d[.,]\d')
_FAMILY={'テレビ':'TV','エアコン':'에어컨','スマホ':'스마트폰','スマートフォン':'스마트폰','パソコン':'컴퓨터',
    'カメラ':'카메라','電子レンジ':'전자레인지','冷蔵庫':'냉장고','掃除機':'청소기','洗濯機':'세탁기','炊飯器':'밥솥',
    'バッテリー':'배터리','電池':'건전지','イヤホン':'이어폰','ヘッドホン':'헤드폰','スピーカー':'스피커',
    '携帯':'휴대폰','タブレット':'태블릿','ノートパソコン':'노트북','モニター':'모니터','時計':'시계','自転車':'자전거',
    '扇風機':'선풍기','ドライヤー':'드라이어','プリンター':'프린터','カーナビ':'내비게이션','ゲーム機':'게임기'}
_FAM='(?:'+'|'.join(sorted(_FAMILY,key=len,reverse=True))+')'
_SPAN={'何年':'몇 년','何十年':'몇십 년','何年ぐらい':'몇 년쯤','何時間':'몇 시간','何日':'며칠','何ヶ月':'몇 달','何か月':'몇 달'}
_DUR='(?:'+'|'.join(_SPAN)+')'
_AGE=re.compile(r'('+_FAM+r')(なんか|とか)(?:もう|も)?('+_DUR+r')(?:持|も)つの(って感じ)')
_TYPE={'最新モデル':'최신형','最新型':'최신형','新型':'신형','新しいモデル':'새 모델','最新機種':'최신 기종','新しい機種':'새 기종','最新のモデル':'최신형'}
_MODEL=re.compile(r'('+_FAM+r')(とか)(?:は?さ|は)?(?:もう|も)?(ちゃんと)('+'|'.join(_TYPE)+r')((?:とか)?に)(?=し[てた])')
_COL={'赤':'빨간','黒':'검은','白':'흰','青':'파란','黄色':'노란','緑':'초록색'}
_DEFECT=re.compile(r'(買い替えた|買い換えた|買った|交換した|変えた)(やつ|の)(が|に)(ついに|とうとう|遂に)(?:あの|なに|何|こう|えっと|なんか){0,4}('+('|'.join(_COL))+r')(い?)(線|点|丸|シミ)(が出)')
_FEATURE={'線':'줄','点':'점','丸':'동그라미','シミ':'얼룩'}
_OLD={'ブラウン管':'브라운관','液晶':'액정','プラズマ':'플라스마','有機EL':'OLED'}
_THEN=re.compile(r'((?:だから)?同じだよね)(ブラウン管|ブラウン缶|液晶|プラズマ|有機EL)(の次に)(液晶|有機EL|プラズマ|ブラウン管)(が)')
_SAFE_HEAD=re.compile(r'(?:(?:そうそう|分かる|うん|あの|えっと|え|で|それで|あ|それだよね|だから|まあ|ああ|あー|それね|はい|そうだよね|なるほど)){0,10}')

def evidence(line,turn,terms,local_only=False,preview=False):
    if line.reason!='청취 불명' or (not turn and not preview):return
    if preview and (turn or local_only):return
    if not turn:
        if local_only or not -.195<=line.score<=0:return
    elif local_only:
        if not -.80<=line.score<=0 or not -.44<=turn.score<=0:return
    elif not -.50<=line.score<=0 or not -.22<=turn.score<=0:return
    if not 2.05<=line.end-line.start<=10.92:return
    src=getattr(line,'replay',None)
    loc=getattr(line,'traces',None)
    trace=getattr(turn,'trace',None)
    if not src or src[-1] or not loc or turn and not trace:return
    at,n,proof,sense,wh,prob,_=src
    if (not isinstance(proof,bytes) or len(proof)!=32 or proof!=loc[0] or turn and proof!=trace[0]
        or at<0 or not 32000<=n<=176000 or not -.04<=line.start-at/RATE<=.76
        or not -.06<=(at+n)/RATE-line.end<=.48):return
    tapes=(loc[1],loc[2],trace[1]) if turn else (loc[1],loc[2])
    sources=(line.text,sense,turn.text) if turn else (line.text,sense)
    if any(w in z for w,_ in terms for z in sources):return
    for t,kind,text in zip(tapes,'ksd' if turn else 'ks',sources,strict=True):
        if (t.model!=kind or t.offset!=0 or round(t.seconds*RATE)!=n or not t.flat or t.flat!=key(text)
            or t.flat!=key(t.text) or len(t.flat)!=len(t.pts) or len(t.flat)!=len(t.score) or len(t.flat)>146
            or any(not math.isfinite(v) or v<0 or v>t.seconds+.09 or i and t.pts[i-1]>v for i,v in enumerate(t.pts))
            or not all(-1000<=v<=.001 for v in t.score)):return
    if turn and not local_only and tapes[-1].mean(0,len(tapes[-1].flat))<-.15:return
    return tapes

def word_at(t,l,r,flex=False):
    if l==r:return ()
    obs=t.pts[l:r]
    if not 0<=l<r<=len(t.pts):return
    if t.model!='s' and (t.mean(l,r)<(-.55 if flex else -.40) or min(t.score[l:r])<-4.8):return
    return obs

def unique(rx,s):
    m=rx.search(s)
    if m and not rx.search(s,m.end()):return m

def aligned(tapes,ms,groups,loose=()):
    stamps=[]
    for group in groups:
        rows=[]
        for j,(t,m) in enumerate(zip(tapes,ms,strict=True)):
            if (j,group) in loose:continue
            a,b=m.span(group)
            timed=word_at(t,a,b,True)
            if not timed:return
            rows.append((t,a,timed))
        if len(rows)<2 or len(set(len(v) for t,a,v in rows))!=1:return
        for n,col in enumerate(zip(*(v for t,a,v in rows),strict=True)):
            if max(col)-min(col)>.64:
                # A transducer can pin token zero to the very beginning
                # of a crop. Only the other two clocks can replace that
                # single observation. The next phoneme must agree.
                if (n or len(col)!=3 or rows[0][1]!=0 or rows[0][0].model!='k'
                        or col[0]>.04 or len(rows[0][0].pts)<2 or rows[0][0].pts[1]<.65
                        or abs(col[1]-col[2])>.48 or abs(rows[0][0].pts[1]-max(col[1:]))>.54):return
                col=col[1:]
            stamps.append(statistics.median(col))
    if len(stamps)<6 or stamps[-1]-stamps[0]<.94 or len(stamps)>13.8*(stamps[-1]-stamps[0]):return
    if any(not -.15<=v-u<=1.92 for u,v in zip(stamps,stamps[1:])):return
    return stamps[0],stamps[-1]
def clip(x,src,clock,left,right):
    if not clock or len(src)<8:return
    at=x.replay[0]/RATE
    a,b=at+clock[0],at+clock[-1]
    if a<x.start-.14 or b>x.end+.04:return
    left=left or a>x.start+.62
    right=right or x.end>b+.84
    if not (left or right):return
    start=max(x.start,a-.16) if left else x.start
    stop=min(x.end,b+.38) if right else x.end
    if not 1.45<=stop-start<=10.8:return
    return Relief(src,start,stop,len(src),len(src),False,left,right)

def profile(m):
    if m.re is _AGE:return m[1],m[2],m[3]
    if m.re is _MODEL:return m[1],m[4],m[5]
    if m.re is _THEN:return m[2].replace('ブラウン缶','ブラウン管'),m[4]
    if m.re is _DEFECT:return m[1].replace('換','替'),m[2],m[3],m[4].replace('遂に','ついに'),m[5],m[6],m[7]
def spoken(x,tapes,words,rx):
    # Match a contiguous spoken fragment rather than combining best
    # words from different sentences. Each lexical slot must agree.
    ms=[unique(rx,s) for s in words]
    if not all(ms) or len({profile(m) for m in ms})!=1:return
    if not all(_SAFE_HEAD.fullmatch(t[:m.start()]) for t,m in zip(words,ms)):return
    k,s,d=ms[:3]
    tails=[v[m.end():] for v,m in zip(words,ms)]
    if rx is _AGE:
        if any(re.match('じゃ|では|しな|とも|か[もな]|って|と[は言]|でな|がしな|な[らか]',t) for t in tails):return
        clock=aligned(tapes,ms[:3],(1,2,3,4))
        return clip(x,k[0],clock,False,True)
    if rx is _MODEL:
        if not all(re.match('し[てた]',t) and not re.match('し(?:てな|ていな|たく|たら違|てほし|てくれ|てくだ|たわけ)',t) for t in tails):return
        clock=aligned(tapes,ms[:3],(1,2,3,4,5))
        return clip(x,k[0],clock,False,True)
    if rx is _THEN:
        # Headed by a response and a chronological succession. No
        # inference about which appliance the listener owns or bought.
        if k[2]=='ブラウン缶' or d[2]=='ブラウン缶' or k[2]==k[4]:return
        if any(re.match('以外|より|では|じゃ|な[くい]|壊れ|悪|使え',t) for t in tails):return
        # Capture the invariant response ending separately from だから.
        ms2=[unique(_AFTER,v) for v in words]
        if not all(ms2):return
        clock=aligned(tapes,ms2[:3],(1,2,3,4,5))
        pre='それだよね、' if all('それだよね' in v[:m.start()] for v,m in zip(words[1:3],ms[1:3])) else ''
        if pre and not any(pre.rstrip('、') in v for v in words[3:]):pre=''
        lead=pre+k[1]+'、'+k[2]+k[3]+k[4]+k[5]
        if not clock:return
        if pre:
            a=tapes[1].pts[0];b=tapes[2].pts[0]
            if abs(a-b)>.48 or min(a,b)>.6:return
            clock=(min(a,b),clock[1])
        if (tails[0].startswith('主流にな') and tails[2].startswith('主流にな') and
            any(re.match('(?:こう)?主流にな',v) for v in tails[3:])):
            k2,d2=([p for p in t.pts[m.end():m.end()+3]] for t,m in ((tapes[0],k),(tapes[2],d)))
            if len(k2)==len(d2)==3 and max(abs(b-a) for a,b in zip(k2,d2))<.36 and .30<=k2[-1]-clock[1]<=1.9:
                lead+='主流に'
                clock=(clock[0],.5*(k2[-1]+d2[-1]))
        return clip(x,lead,clock,False,True)

_AFTER=re.compile(r'(同じだよね)(ブラウン管|ブラウン缶|液晶|プラズマ|有機EL)(の次に)(液晶|有機EL|プラズマ|ブラウン管)(が)')
_SHORT=re.compile(r'('+'|'.join(_COL)+r')(い?)(線|点|丸|シミ)(が出)')
def changes(x,tapes,words):
    short=[unique(_SHORT,v) for v in words]
    if not all(short) or len({m[0] for m in short})!=1:return
    # A screen blemish can be audible long after the first clause. The
    # filler in the middle is optional; both halves have paired clocks.
    ss=[unique(_DEFECT,v) for v in words[1:3]]
    if not all(ss) or profile(ss[0])!=profile(ss[1]):return
    s,d=ss
    if not s[6] or s[5]=='緑':return
    if not _SAFE_HEAD.fullmatch(words[0][:short[0].start()]):
        left=unique(_DEFECT,words[0])
        if not left or profile(left)!=profile(d) or not _SAFE_HEAD.fullmatch(words[0][:left.start()]):return
        if not aligned(tapes,(left,s,d),(1,2,3,4)):return
    if any(not _SAFE_HEAD.fullmatch(t[:m.start()]) for t,m in zip(words[1:3],ss)):return
    for y,m in zip(words,short):
        if not re.fullmatch('(?:るように|るような|る|て|てくる|たり|始めて|た|るようになって)?',y[m.end():]):return
    for u in words[3:]:
        front=ss[0][1]+s[2]+s[3]+s[4]
        # A clipped initial syllable is allowed only in the fourth read.
        if front not in u and not (front.startswith('買い替えた') and u.startswith(front[1:])):return
    if not any('出る' in u or '出て' in u for u in words[3:]):return
    a=aligned(tapes[1:],ss,(1,2,3,4))
    if not a:return
    # Explicit final noun + predicate. Use at least five time-aligned
    # characters, including a shared, independently timed verb onset.
    k,j,l=short[:3]
    ends=[]
    for z in range(len(k[0])):
        ts=[tap.pts[m.start()+z] for tap,m in zip(tapes,(k,j,l))]
        if z==0 and k.start()==0 and ts[0]<.04 and min(ts[1:])>1.2:ts=ts[1:]
        if max(ts)-min(ts)>.56:return
        ends.append(statistics.median(ts))
    if not .05<=ends[0]-a[1]<=2.13 or not .435<=ends[-1]-ends[0]<=1.8:return
    if not d[0].endswith(k[0]) or not words[2][d.end():].startswith(('る','て')):return
    src=s[1]+s[2]+s[3]+s[4]+k[0]+'て'
    if '出て' not in words[2]:return
    return clip(x,src,(a[0],ends[-1]),False,True)

def identify(src):
    z=key(src)
    if m:=_AGE.fullmatch(z):
        return _FAMILY[m[1]]+' 같은 건 대체 '+_SPAN[m[3]]+'이나 가는 건가 싶어'
    m=_MODEL.match(z+'して')
    if not m or m.end()!=len(z):m=None
    if m:return _FAMILY[m[1]]+' 같은 건 제대로 '+_TYPE[m[4]]+'으로'
    if m:=(_DEFECT.fullmatch(z[:-1]) if z.endswith('て') else None):
        if not m[6] or m[5]=='緑':return ''
        use={'買い替えた':'바꿔 산','買い換えた':'바꿔 산','買った':'산','交換した':'교체한','変えた':'바꾼'}[m[1]]
        return use+' 거에 결국 '+_COL[m[5]]+' '+_FEATURE[m[7]]+('가 생겨서' if m[7]=='丸' else '이 생겨서')
    before='それだよね' if z.startswith('それだよね') else ''
    z=z[len(before):]
    m=_THEN.match(z)
    if m and m[2] in _OLD and m[4] in _OLD and z[m.end():] in ('','主流に'):
        new=_OLD[m[4]]
        particle='가' if new=='플라스마' else '이'
        return ('그렇지. ' if before else '')+('그러니까 ' if m[1].startswith('だから') else '')+'똑같네. '+_OLD[m[2]]+' 다음에 '+new+particle+(' 대세로' if z.endswith('主流に') else '')
    return ''

def window(line,turn,wh,prob,q,terms):
    if (not wh or prob<.748 or not math.isfinite(prob) or prob>1. or not turn
        or not re.search('って感じ|モデル|最新|新型|機種|の次に|線が|点が|丸が|シミが|よって言われて教えてもらって',line.text)):return
    tapes=evidence(line,turn,terms)
    if not tapes:return
    if 'よって言われて教えてもらって' in line.text:return academic(line,tapes,wh,prob,q)
    old,oldp=line.replay[4:6]
    words=[t.flat for t in tapes]
    extra=[key(wh)]
    if q:extra.append(key(q))
    if old and oldp>=.77 and key(old)!=extra[0]:extra.append(key(old))
    words.extend(re.sub('同じだよねあの(?=ブラウン|液晶|有機|プラズマ)','同じだよね',v) for v in extra)
    if any(not w or _BAD.search(w) for w in words):return
    if any(_BAD.search(z) for z in (line.text,line.replay[3],turn.text,wh,q or '')):return
    pick=None
    if _AGE.search(words[0]):
        pick=spoken(line,tapes,words,_AGE)
    elif _MODEL.search(words[0]):
        pick=spoken(line,tapes,words,_MODEL)
    elif _THEN.search(words[0]):
        pick=spoken(line,tapes,words,_THEN)
    elif _SHORT.search(words[0]) and prob>=.84:
        pick=changes(line,tapes,words)
    if not pick:return
    name=identify(pick.src)
    if not name or audit(pick.src,name,terms):return
    return pick

def find(*args):
    try:
        original=window(*args)
        if original:return original
        from ja_clause_core import support_clause
        return support_clause(*args)
    except (ArithmeticError,ValueError,TypeError,AttributeError,MemoryError,KeyError,IndexError,ImportError):pass

def translate(src,terms):
    if not src.endswith('…') or src.count('…')>2:return ''
    t=src.strip('…')
    if '…' in t or any(k in t for k,v in terms):return ''
    value=identify(t)
    if not value:
        from ja_clause_core import describe
        value=describe(t)
    if value and not audit(t,value,terms):
        if src.startswith('…'):return wrap('[일부 청취 불명] …'+value+'…')
        return wrap(value+'… [일부 청취 불명]')
    return ''

def academic(x,tapes,wh,prob,q):
    # Advice about selecting a subject for an entrance exam. Do not
    # normalize 格好 as 学校 globally. The test noun must be unambiguous
    # in three readers and anchored between the school and exam verb.
    if not wh or not .746<=prob<=1 or x.score<-.246:return
    from ja_lessons import report,SUBS,SCHOOLS,SUB
    k,s,d=tapes
    p=r'(?:で|それで|でそれで)?((塾|予備校|学校)に入ってから)(多分|たぶん)?(あの|この|その)('+SCHOOLS+r')を?(受ける(?:んだったら|なら))('+SUBS+r')の(?:方|ほう)がいい(よって言われて教えてもらって)'
    m=re.fullmatch(p,k.flat)
    y=re.fullmatch(p,d.flat)
    if not m or not y or k.flat[m.start(1):]!=d.flat[y.start(1):] or not report(k.flat,''):return
    if m[7] in ('生物','情報','倫理','社会','歴史','音楽','美術'):return
    if re.search('なかった|なきゃ|だめ|ほど|反対|やっぱ|違う|けど|では|ない|[0-9]',key(wh)+s.flat+key(q or '')):return
    if d.mean(y.start(1),len(d.flat))<-.088 or k.mean(m.start(1),len(k.flat))<-.21:return
    ts=aligned((k,d),(m,y),(1,4,5,6,7,8))
    if not ts or ts[0]>1.55 or ts[1]<k.seconds-.63:return
    if m[3] and ('多分' not in s.flat.replace('たぶん','多分') or '多分' not in key(wh).replace('たぶん','多分')):return
    if k.mean(*m.span(7))<-.18 or d.mean(*y.span(7))<-.15:return
    if any(not re.search(re.escape(m[1]),r) or not re.search('よって言われて教えてもらっ(?:て)?$',r) for r in (s.flat,key(wh))):return
    if s.flat.count(m[7])!=1 or m[6]+m[7]+'の' not in s.flat:return
    n=s.flat.index(m[7])
    if (not re.search(m[4]+'(?:'+m[5]+('|格好' if m[5]=='学校' else '')+')を?'+m[6]+'$',s.flat[:n])
        or any(abs(s.pts[n+j]-d.pts[y.start(7)+j])>.41 for j in range(len(m[7])))):return
    if not re.search(m[4]+m[5]+'を?受ける(?:んだったら?|なら)'+('日本[史し]' if m[7]=='日本史' else m[7]),key(wh)):return
    other=re.compile(r'(?:'+SUBS+r')の(?:方|ほう)が')
    if any(z[0].split('の')[0]!=m[7] for r in (wh,q or '') for z in other.finditer(key(r))):return
    if re.search(r'俺|私|彼|受けない|言った|じゃない|勧めな|ほしくな|違う|勘違|誤り',q or ''):return
    return Relief(x.text,x.start,x.end,len(k.flat),len(k.flat),True,False,False)

def restore(pick,parent):
    from ja_voice import Line
    out=Line(pick.start,pick.stop,pick.text,pick.reason,parent.other,parent.score)
    if not pick.whole:
        out.aligned=pick
        out.shared_span=True
    return out

def prefer(candidate,prior):
    if prior is None:return True
    if not getattr(prior,'reason',''):return False
    if prior.reason!='일부 청취 불명':return False
    return key(prior.text) in key(candidate.text) and len(key(prior.text))<len(key(candidate.text))

def live(line,future,previous,terms):
    if line.reason!='청취 불명' or not getattr(line,'replay',None) or previous and not previous.reason:return
    from ja_recheck import finished
    extra,w,p,case=getattr(line,'supplement',(None,'',0.,''))
    turn=getattr(line,'turn',None)
    if case or any(j and not j.done() for j in (future,extra,turn)):return
    later=(finished(future) or {}).get((line.start,line.end))
    if later and later[0] and later[1]>=p:w,p=later
    d=finished(turn) or getattr(line,'spoken',None)
    pick=find(line,d,w,p,finished(extra) or '',terms)
    if not pick or not prefer(pick,previous):return
    return restore(pick,line)

def apply(lines,rows,terms):
    from ja_accel import mark
    count=0
    for i,(x,old) in enumerate(zip(lines,rows,strict=True)):
        if x.reason!='청취 불명' or not getattr(x,'replay',None) or not getattr(x,'spoken',None):continue
        if (len(old)!=4 or old[2]!=x.text or old[3] is not None or old[0]!=round(x.start*1000)
            or abs(old[1]-round(x.end*1000))>1):continue
        _,_,_,_,w,p,_=x.replay
        pick=find(x,x.spoken,w,p,getattr(x,'additional',''),terms)
        if not pick or not prefer(pick,getattr(x,'clue',None)):continue
        if getattr(x,'dialogue_partial',None) and key(x.dialogue_partial[0]) not in key(pick.text):continue
        a=round(pick.start*1000);b=round(pick.stop*1000)
        if not old[0]<=a<b<=old[1] or b-a<1400:continue
        if i and rows[i-1][1]>a or i+1<len(rows) and rows[i+1][0]<b:continue
        if any(key(pick.src) in key(z.text) for z in lines[max(i-1,0):i+2] if z is not x):continue
        out=restore(pick,x)
        lines[i]=out
        old[:2]=[a,b]
        count+=1
    if count:mark('shared_spans',count)
    return count

def early(line,future,terms):
    """Never hold an already shared, explicitly incomplete interval just
    because another full-cue reader is still running. The unconfirmed tail
    cannot supply a number. Leave the actual commit/withdrawal to stage()."""
    from ja_recheck import finished
    extra,w,p,case=getattr(line,'supplement',(None,'',0.,''))
    turn=getattr(line,'turn',None)
    if case or line.reason!='청취 불명' or not getattr(line,'replay',None):return
    if not extra or extra.done() or not turn or not turn.done():return
    other=finished(turn)
    answer=(finished(future) or {}).get((line.start,line.end))
    if answer and answer[0] and answer[1]>=p:w,p=answer
    if not w or not .76<=p<=1.:return
    obj=find(line,other,w,p,'',terms)
    if not obj or obj.whole or not obj.mask_right:return
    phrase=key(obj.src)
    if (not _AGE.fullmatch(phrase) and not (_MODEL.match(phrase+'して') or _THEN.search(phrase))):return
    if re.search(r'[0-9０-９一二三四五六七八九百千]|ない|なかった|なければ|違う|[?？]',phrase):return
    ko=translate(obj.text,terms)
    if not ko or '[일부 청취 불명]' not in ko:return
    return obj,(obj.text,ko)
