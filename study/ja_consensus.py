"""Recover a verified piece of overlapping speech. Never use these
transformations to change an authored file or to complete a guessed word."""
import re
from difflib import SequenceMatcher
from ja_alignment import compact,similar,neg,grammatical,pivot_dispute
from ja_dialog import counts
def comparable(t):
    t=re.sub(r'(?<=[てで])頂(?=[きいくけかこ])','いただ',compact(t))
    t=re.sub(r'(?<=[てで])貰(?=[わいうえおっ])','もら',t)
    t=t.replace('無償でも交換','無償で交換').replace('無料でも交換','無料で交換')
    t=t.replace('出来な','できな').replace('何か','なんか')
    return t

def recover_clause(main,second,third,score,confidence):
    """Return a supported clause and a marker. Neither fillers nor
    speculation about a speaker count as a second transcript."""
    if not third or not second or score<-.43 or confidence<.76:return None
    if any(counts(t) for t in (main,second,third)):return None
    k,s,w=[comparable(t) for t in (main,second,third)]
    if len({neg(t) for t in (k,s,w)})!=1 or pivot_dispute(k,s,w):return None
    if len(s)<4 or len(w)<4 or not grammatical(k):return None
    reason='일부 청취 불명'

    # Replies from a different voice at either edge of this cue can make
    # full-string similarity low. Demand that two recognizers agree on a
    # complete interior clause, and that a third heard almost all of it.
    # Do not add the third recognizer's neighbouring words.
    if len(k)>=14 and score>=-.24 and confidence>=.79 and not neg(k):
        def inner(m):
            return re.sub(r'ええと|そのう|えっと|まあ|その(?=[一-龥]{2,})','',m)
        n,u,v=map(inner,(k,s,w))
        if len(n)>=14 and n in u and len(u)-len(n)>=3:
            blocks=SequenceMatcher(None,n,v,autojunk=False).get_matching_blocks()
            coverage=sum(t.size for t in blocks)
            if (coverage>=len(n)*.91 and blocks[0].a==0 and
                    blocks[-2].a+blocks[-2].size==len(n) and
                    not re.search(r'さん|先生|様|氏|くん|ちゃん|名前|左右|住所|日にち',n)):
                return ('…' if u.index(n)>0 else '')+k+('…' if not u.endswith(n) else ''),reason
    # Independent support for a long K2 sentence preceded by an
    # overlapping response. Nothing is inferred about that response.
    if len(k)>=11 and score>=-.32:
        core=re.sub(r'なんか$','',k)
        if (len(core)>=11 and w.endswith(core) and len(w)-len(core)<=12 and
                similar(core,s)>=.49 and (core in s or len(core)>=13)):
            if w==k:return main,''
            prefix=w[:-len(core)]
            if len(prefix)<=2 and re.fullmatch(r'あー?|うん|はい|えー?',prefix):
                return main,''
            if prefix and not neg(prefix):return '…'+core,reason
        # Only one sentence-final particle may differ. Require full
        # support for the object, predicate, negative and register.
        stem=re.sub('(?:んだ|んが|のが|んだけど|のよ|んです)$','',k)
        if len(stem)>=21 and len(stem)<len(k) and confidence>=.84:
            if (re.search(re.escape(stem)+r'(?:んだ|んが|のが|んだけど|のよ|んです)$',w)
                    and similar(stem,s)>=.63 and not neg(stem)):
                return '…'+stem,reason
    # K2 may have stopped early. Preserve a shared, grammatically
    # complete opening clause, and declare the missing tail.
    if 3<=len(k)<=15 and w.startswith(k) and s.startswith(k) and confidence>=.83:
        n=0
        for x,y in zip(s,w):
            if x!=y:break
            n+=1
        if (n>=max(5,len(k)) and max(len(s),len(w))>n and n>=.35*max(len(s),len(w))
                and not neg(w)):
            for j in range(n,max(4,len(k)-1),-1):
                head=w[:j]
                if re.search(r'(?:たよね|だったよ|あるのよ|だったの|でした|だよね|んだけど|ですよね|なんだよ|ってこと|だね|だよ|ですね|だったんだ|ですよ|のよ)$',head):
                    return head+'…',reason
    # A short answer in the middle of two simultaneous remarks frequently
    # obscures a following statement. Keep the exact agreed suffix.
    if (len(w)>=14 and len(s)>=14 and confidence>=.83 and score>=-.33
            and len(k)>=5 and not neg(w)):
        best=SequenceMatcher(None,s,w,autojunk=False).find_longest_match()
        if (best.size>=12 and best.a+best.size==len(s) and best.b+best.size==len(w)
                and best.size>=.41*len(w) and best.a>2 and best.b>2):
            tail=w[best.b:]
            if (re.match(r'(?:だから|だったら|それで|けど|でも|じゃあ|で[違本毎他今新次前])',tail)
                    and similar(k,w[:best.b])>=.41 and similar(k,s[:best.a])>=.38
                    and re.search(r'(?:たら|だよ|たよ|たの|でした|いった|だから|から|んです)$',tail)):
                return '…'+tail,reason
    return None

def dependent(text):
    """A quotative requires the following nominal, not a speculative verb."""
    return bool(re.search('(?:っていう|って言う|という|と言う|ような|とは限ら|というわけ|ってわけ|はずが|わけが|ことは)$',text)
        and not re.search('何て|なんて|何と|誰が|そういう$',text))

def joined_reading(rec,prev,line,pcm,offset):
    # Re-decode the original samples across a suspected grammatical cut.
    # Never join based on the timing alone. Both isolated strings must be
    # retained, and a second decoder must independently confirm the whole.
    if (not prev or prev.reason or line.reason!='청취 불명' or
            not dependent(prev.text) or not 0<=line.start-prev.end<=.36 or
            line.end-prev.start>7.2 or prev.start<offset-.01):return
    if not 3<=len(line.text)<=22 or not re.search(
            '^(?:感覚|意識|考え|印象|感じ|実感|気持ち|経験|可能性|習慣|こと|もの|記憶|自信|必要|意味|理由|話|問題|わけ|人|つもり|予定|はず|決まり|ない|なかった|ありません|じゃない|ではない|なくて|ありえない|限らない|できない)',line.text):
        return
    expected=compact(prev.text+line.text)
    if len(expected)>46 or counts(expected) or not grammatical(expected):return
    a=max(0,round((prev.start-offset-.29)*16000))
    b=min(len(pcm),round((line.end-offset+.18)*16000))
    if b-a<16000:return
    sound=pcm[a:b]
    k,score=rec.hear(sound)
    if score<-.3 or compact(k)!=expected:return
    if compact(rec.witness(sound))!=expected:return
    return prev.text+line.text

def combine_stubs(rec,pieces,idx,audio,offset):
    """If two adjacent snippets were too short to form a word, check
    the uncut PCM once. No full-cue delay just to try a longer reading.
    Semantic changes, digits and attribution require a separate check."""
    if idx+2>=len(pieces):return
    a,b,c=pieces[idx:idx+3]
    if not (b[0]-a[1]<.075 and c[0]-b[1]<.075 and
            .34<=a[1]-a[0]<=1.22 and .34<=b[1]-b[0]<=1.22 and
            .54<=c[1]-c[0]<=2.7 and 1.8<=c[1]-a[0]<=4.6):
        return
    low=max(0,round((a[0]-offset-.29)*16000))
    high=min(len(audio),round((c[1]-offset+.18)*16000))
    if high-low<27200:return
    sound=audio[low:high]
    k,score=rec.hear(sound)
    if score<-.36 or not 9<=len(k)<=32 or counts(k) or neg(k) or not grammatical(k):return
    if not re.search('なんだね|なんだよ|なのか|のって|みたい|だから|なんだ|だよね|だった|のこと|それって|てこと|という|っていう',k):return
    if compact(k)!=compact(rec.witness(sound)):return
    # Preserve each independent decoder's clear evidence of actual words.
    small=[rec.hear(x[2]) for x in (a,b,c)]
    if (len(k)<sum(len(compact(t)) for t,q in small)+2 or
        not any(len(compact(t))>=3 and compact(t) in compact(k) for t,q in small)):return
    for t,q in small:
        if (counts(t) or neg(t)!=neg(k) or
           q>-.28 and len(compact(t))>=3 and compact(t) not in compact(k)):return
    from ja_voice import Span
    return Span(a[0],c[1],sound,offset+low/16000),(k,score)
