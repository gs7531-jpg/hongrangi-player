"""Restore only an independently supported edge of a disputed utterance.
All times refer to the original cue. The ellipsis resolves an edge,
never a word substituted in the middle of the speech."""
import re
from ja_alignment import grammatical,compact
from ja_dialog import counts

YES=re.compile(r'(?:うん){1,4}|(?:はい){1,4}|(?:そう){2,4}')
def nod(t):
    return bool(YES.fullmatch(t))
def short_case(line,sense):
    if not .38<=line.end-line.start<=1.62 or not -.34<=line.score<=0:return False
    k=compact(line.text)
    v=compact(sense)
    if not (nod(k) or k in ('ねえ','ああ','ええ','あ','え')):return False
    return nod(v) or bool(re.fullmatch('(?:うん){2,4}で',v))

def reply(k,s,w,x,score,duration):
    # Only a positive backchannel, never ううん (no), a question,
    # a hollow vowel by itself or a new noun.
    if not .38<=duration<=1.62 or not -.34<=score<=0 or not nod(x):return
    if w and w!='で' and not nod(w):return
    if not (nod(k) or k in ('ねえ','ああ','ええ','あ','え')):return
    if s==x and nod(k) and (s[:2]==k[:2] or {s[:2],k[:2]}=={'うん','はい'}):return x,''
    if s.endswith('で') and s[:-1]==x and len(x)>=4 and nod(k):return x,''
    if (len(x)>=4 and s.startswith(x[:4]) and
            re.fullmatch('(?:うん){2,4}で?',s) and re.fullmatch('(?:うん){2,4}',x)):
        return 'うんうん',''

def edges(k,s,w,x,score,prob,duration):
    from ja_evidence import risk
    if not x or not s or not k:return
    result=reply(k,s,w,x,score,duration)
    if result:return result
    if min(len(k),len(s),len(x))<8 or score<-.325 or duration<2.5:return
    if any(counts(z) or not grammatical(z) for z in (k,s,w,x)):return
    # A different interjection may begin after a confirmed connector.
    # Discard that unresolved ending and preserve the review label.
    if any(risk(z) for z in (k,s,w)):return
    if risk(x) and not (k in x and not risk(x.split(k,1)[0]+k)
            and re.fullmatch('(?:ああ|あー|うん|えー).{1,8}',x.split(k,1)[1])
            and re.fullmatch('(?:という|みたいな|っていう)(?:話|提案|意見)が出てきて',k)):return
    # A phrase beginning in K also heard in Q, plus a long, exact
    # word sequence from S, and an untrusted ending. Preserve the
    # clause boundary even if the next verb is missing in both.
    for m in reversed(list(re.finditer(r'けど(?:も)?|だし|ですし|んですが|ましたが|ませんが|てるから|だから|なので|たので|だったので|てまして|なんですけど|たからね',k))):
        part=k[:m.end()]
        tail=k[m.end():]
        if len(part)<13 or len(part)<.35*len(k) or len(part)>duration*10:continue
        if (re.fullmatch(r'(?:なに|何|あの|うん|まあ|その|ね|え|もう|それで|えー)*',tail)
             and x.startswith(part) and w and prob>=.78 and w.startswith(part)
             and s.startswith(part[:9]) and part[-10:] in s
             and len(x)>len(part)+3 and len(w)>len(part)+3):
            sk=s.find(part[-10:])
            if (abs(sk+10-len(part))<4 and not re.search('ない|ません|なかった|なければ|べき|なかった',tail)
                    and not re.match('じゃない|ではない|っていうのは|なんて言わ',x[len(part):])):
                return part+'…','일부 청취 불명'
        # Agreement up to a connective plus an unresolved predicate.
        if (len(tail)>=7 and k[:-6] in x and part in x and
                part[-5:] in s and part[:3] in s and len(x)>=max(len(k)-6,26) and score>=-.20 and not w and
                not re.search('ない|なかった|だめ|べき',part) and not k.endswith(x[-3:])):
            head=x.split(part,1)[0]
            if (re.fullmatch('(?:だもん|まあ|うん|ええ|ああ|あの|それで)*',head)
                    and x[len(head):] == k[:len(x)-len(head)] and len(x)-len(head)>=len(k)-6
                    and x[-8:] in s and x.endswith(('を','が','で','から'))):
                return part+'…','일부 청취 불명'
    if not w or prob<.765 or len(w)<8:return
    # A resumed thought after a different unresolved phrase. All four
    # readings must agree to the end of the sentence including the noun.
    for m in re.finditer(r'(?:そこ|ここ|あそこ|あれ|それ|これ|私|僕|あの人|うち|親|会社|学校|家族)(?:が|は|の|で|を|に)',k):
        part=k[m.start():]
        if m.start()<6 or len(part)<9 or len(part)<.29*len(k):continue
        if not re.search(r'(?:んだけど|だよね|ですけど|なんだよ|からね|だと思う|なのよ|でした|なんです|なんだ|なんですよ|だった|ってた)$',part):continue
        if not re.search(r'[一-龥]',part):continue
        if all(re.search(re.escape(part)+r'(?:うん|あの|その|えー|まあ|あー|さ|ね){0,4}$',v) for v in (s,w,x)):
            return '…'+part,'일부 청취 불명'
    # A primary recognizer dropped the first words of a proposal when
    # another person interjected. S and Q share the beginning and W
    # supports the condition and predicate. Do not attach the reply.
    if re.fullmatch(r'(?:みたいな|っていう|という)(?:話|意見|提案)(?:が出てきて|があって|になって|が出た|が出て)',k):
        if k not in x:return
        lead,tail=x.split(k,1)
        full=lead+k
        if (8<=len(lead)<=27 and len(full)<=duration*9 and s.startswith(full[:-1])
                and len(s)<=len(full)+3 and (full in w or full[1:] in w)
                and re.fullmatch(r'.{1,15}たら(?:いい|良い)んじゃない(?:の|か|かな)?',lead)
                and not re.search(r'ないと|なくて|嫌|やめ|なくても|必要|べき|だめ|[0-9]',lead[:-7])
                and re.fullmatch(r'(?:ああ|あー|うん|えー).{0,8}|',tail)):
            return full+('…' if tail else ''),'일부 청취 불명' if tail else ''
    # Preserve a matched negative conditional and a complete
    # consequence. Exclude the disputed beginning. Never repair a
    # negative by splicing syllables from different alternatives.
    if (score>=-.23 and len(k)>=19 and k.startswith('で') and 'ないと' in k
            and re.search(r'からね$|からさ$|んだよ$|んです$|ことになる$',k)):
        left,right=k[1:].split('ないと',1)
        if len(left)>=7 and len(right)>=7 and len(right)<=22 and len(left)<=28:
            def aligns(t,whole):
                if not t.endswith(right):return False
                start=t[:-len(right)]
                if start.endswith('と思い'):
                    if not (whole and all(re.search(re.escape(left[-6:])+r'ないと(?:ま|まあ)?'+re.escape(right)+r'$',v) for v in (x,s))):return False
                    start=start[:-2]
                verified=re.sub('(?:ま|まあ)$','',start)
                return verified.endswith((left if whole else left[-6:])+'ないと')
            if (aligns(w,True) and aligns(x,False) and aligns(s,False)
                    and len(x)>len(k)+3 and len(s)>len(k)+3 and len(w)>len(k)+3):
                return '…'+k[1:],'일부 청취 불명'
