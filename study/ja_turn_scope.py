"""Boundary-safe transitions between speakers and tentative reactions."""
import re,statistics
from ja_tape import key
from ja_dialog import audit,wrap
from ja_closed_response import locate
from ja_shared_span import evidence

_POV={'親戚':'친척','家族':'가족','両親':'부모','親':'부모','父親':'아버지','母親':'어머니','子供':'아이',
 '大人':'어른','友達':'친구','友人':'친구','相手':'상대방','本人':'본인','会社':'회사','学校':'학교',
 '生徒':'학생','学生':'학생','先生':'선생님','教師':'교사','保護者':'학부모','店':'가게','店員':'점원',
 'お客さん':'손님','客':'손님','私':'나','僕':'나','俺':'나','私たち':'우리','僕たち':'우리','こちら':'우리 쪽','向こう':'그쪽'}
_SHIFT={'だから':'그러니까','ですから':'그러니까','ただ':'다만','でも':'근데','けど':'근데','だけど':'그렇지만','そうすると':'그러면',
    'それで':'그래서','そういう意味で':'그런 의미에서','なので':'그래서','そうなると':'그렇게 되면'}
_PERSPECTIVE=re.compile('('+'|'.join(_SHIFT)+')('+'|'.join(_POV)+')としては$')
def transition(tx,v):
    """A confirmed new clause following a held reply. A question mark
    earlier in the SAME tape is legal only for this delimited ending."""
    from ja_matched_clause import Proposal,markers
    k,s,d=tx
    if not d or not d.text.strip().endswith(('。','！')):return
    ks,ss,ds,w,q=v
    m=_PERSPECTIVE.search(ds)
    if not m or m.start()<5:return
    phrase=m[0]
    if not re.search(r'(?:[。！?？、])\s*'+re.escape(m[1])+'、?'+re.escape(m[2])+r'としては[。！]$',d.text.strip().replace(' ','')):return
    if len(phrase)<7:return
    # The fourth and fifth readers have no clock here, so they must
    # supply the exact full wording without adding a limiting particle.
    for j,z in enumerate((ds,ss,q,w)):
        if z.count(phrase)!=1:return
        before,_,after=z.partition(phrase)
        if before.endswith('じゃないで') and re.search('じゃない[?？]'+m[1],d.text):before=before[:-1]
        if re.search(r'君|誰|言うなら|言うと|とか言|という|らしい|ないで|嫌だ|といえば|これは|本当は|はず',before[-7:]):return
        if after and not (j==3 and after in ('それ','あの','この','これ','その')):return
        if re.search(r'(?:と見せかけて|どうかな|こそ|ないこと|違う|つまり|もしかして|っていう|間違|たら)$',before):return
    if phrase not in ks and (re.search('として|立場|からすれば|からして|から見る|とすれば',ks)
        or not any(y in ks for y in ('なの','じゃない','だよね','そうそう','ですよね'))):return
    if any(word in ks and word!=m[2] for word in _POV if word not in m[2]):return
    anchors=markers([locate(t,phrase) for t in (s,d)])
    if (not anchors or anchors[0]<1.12 or not .13<=s.seconds-anchors[-1]<=.99
        or not .92<=anchors[-1]-anchors[0]<=3.75):return
    # Do not manufacture a full stop after a topic particle.
    return Proposal(phrase,anchors,phrase,_SHIFT[m[1]]+' '+_POV[m[2]]+' 입장에서는',True,False)

def early(line,future,sense,terms):
    from ja_recheck import finished
    from ja_implication import _REPORT,resolve
    more,wh,p,case=getattr(line,'supplement',(None,'',0.,''))
    if (not more or more.done() or case or not getattr(line,'replay',None)
        or line.reason!='청취 불명' or not getattr(line,'traces',None)):return
    if not -.23<=line.score<=0 or not 4.0<=line.end-line.start<=10.90:return
    turn=finished(getattr(line,'turn',None))
    if not turn or not -.11<=turn.score<=0:return
    tx=evidence(line,turn,terms)
    if not tx or key(sense)!=tx[1].flat:return
    active=(finished(future) or {}).get((line.start,line.end))
    if active and active[0] and active[1]>=p:wh,p=active
    if not wh or not .765<=p<=1.:return
    k,s,d=tx
    texts=(line.text,sense,d.text,wh)
    if any(x in t for t in texts for x,y in terms):return
    if any(re.search(r'[\[\]【】『』「」<>／#@\n0-9一二三四五六七八九百千万]|訂正|間違|違う|ではな|良くな|よくな|じゃなく|くれ|嘘|誤解|危険|医師|薬|治療|病院|宣伝|商品|勧め|とは限ら|たらしい|なんて言わ|かどうか|と言った|って言われ|だめ|駄目|なくて|やめ|絶対',z) for z in texts):return
    def normalize(z):
        return key(z).replace('何て言う','なんていう').replace('何ていう','なんていう').replace('良い','いい').replace('良さそう','よさそう').replace('凄','すご')
    k0,s0,d0,w0=map(normalize,texts)
    m=_REPORT.fullmatch(d0)
    if not m or not all(m.groups()) or not d.text.strip().endswith('。'):return
    intro,word,qual,adv,adj,form,tag=m.groups()
    if adj.endswith('な') and form.startswith('感じ'):
        adj,form=adj[:-1],'な'+form
    if not intro.endswith('んだろう') or tag!='よね' or form not in ('な感じする','な感じがする','感じがする','感じする'):return
    if qual not in ('じゃないけど','ってほどじゃないけど','とまでは言わないけど'):return
    if word not in ('健康にいい','体にいい','身体にいい','美容にいい','肌にいい','楽しい','嬉しい','美味しい','おいしい','面白い'):return
    if adj not in ('よさそう','楽しそう','面白そう','美味しそう','おいしそう'):return
    if k0!=d0[len(intro):] or not w0.startswith(d0) or w0.count(d0)!=1:return
    if not s0.removeprefix('うん').startswith(intro+word+qual):return
    if any(re.match(r'って|と聞|わけ|じゃ|でも|だけど|とは|とはいえ|みたいな|だなんて|と見|かと',z) for z in (w0[len(d0):],s0.partition(form+tag)[2])):return
    if s0.count(form+tag)!=1 or s0.count(qual)!=1:return
    if re.search(r'つまらな|苦し|まず|不味|危な|よくない|しない|なかっ|悲し|嫌い|悪い|悪そう|悪く|そうにない|楽しめな',s0+w0):return
    if re.search(r'[?？]',line.text+d.text) or any(re.search(r'[?？]',u.split(word[:1])[-1]) for u in (sense,wh)):return
    # Compare raw glyph positions, not a duration ratio.
    swap={'良い':'いい','良さそう':'よさそう','凄':'すご'}
    a=locate(k,k0,swap);b=locate(d,k0,swap)
    if not a or not b:return
    if a[2][0]>.05 and abs(a[2][0]-b[2][0])>.52:return
    if any(abs(i-j)>.49 for i,j in zip(a[2][1:],b[2][1:],strict=True)):return
    if d.pts[0]>.66 or not .53<=d.seconds-d.pts[-1]<=2.85:return
    for part in (word+qual,form+tag):
        i=locate(s,part,swap);j=locate(d,part,swap)
        if not i or not j or any(abs(x-y)>.52 for x,y in zip(i[2],j[2],strict=True)):return
    ko=resolve(d.text.strip())
    if not ko or audit(d.text,ko,terms) or '지만' not in ko:return
    return d.text.strip(' 。')+'…',wrap(ko.rstrip(' .…')+'… [일부 청취 불명]')

def words(x,snap):
    """Bind a word clock to one immutable completed transcript."""
    if not snap or not getattr(x,'replay',None):return
    a,b=x.start,x.end
    data=snap.get((a,b))
    if not data or len(data)>120:return
    if not x.replay[4] or not .60<=x.replay[5]<.67:return
    try:
        from ja_boundaries import Review
        w,p=Review.summarize(data)
        if w!=x.replay[4] or abs(p-x.replay[5])>.0002:return
        x.word_proof=(a,b,x.text,x.replay,tuple(tuple(v) for v in data))
    except (ValueError,TypeError,IndexError,AttributeError):pass

def supported(x,proposal):
    """A low *whole-cue* probability does not imply a weak last phrase.
    Check the actual tokens in the suffix and compare with both clocks.
    This cannot approve any alternative wording or change the transcript."""
    import math
    proof=getattr(x,'word_proof',None)
    if (not proof or proof[:4]!=(x.start,x.end,x.text,x.replay)
        or not x.replay or not .60<=x.replay[5]<.67 or proposal.right
        or not proposal.left or not _PERSPECTIVE.fullmatch(proposal.focus)):return False
    prior=-1.;observed='';tokens=[]
    for a,b,t,p,g in proof[4]:
        if (not all(math.isfinite(k) for k in (a,b,p)) or not 0<=p<=1. or not x.start-.31<=a<=b<=x.end+.21
            or a<prior-.035 or not isinstance(t,str) or len(t)>32):return False
        prior=b
        if not key(t):continue
        observed+=key(t)
        tokens.append((a,b,key(t),p))
    if observed!=key(x.replay[4]) or not observed.endswith(proposal.focus):return False
    hit=''
    chosen=[]
    for item in reversed(tokens):
        hit=item[2]+hit
        chosen.insert(0,item)
        if len(hit)>=len(proposal.focus):break
    if (len(chosen)<4 or hit!=proposal.focus or min(z[3] for z in chosen)<.54
        or statistics.mean(z[3] for z in chosen)<.865 or chosen[-1][1]-chosen[0][0]<.8):return False
    base=x.replay[0]/16000
    i=0
    for start,end,z,p in chosen:
        if end-start>1.23:return False
        clocks=proposal.anchor[i:i+len(z)]
        if not clocks or any(not start-.41<=base+t<=end+.41 for t in clocks):return False
        i+=len(z)
    return i==len(proposal.focus)
