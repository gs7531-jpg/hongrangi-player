"""A second hearing can supply evidence, not an invented continuation.
Speech path only. All proposed surface forms must be present in an actual
model output. Never apply ASR corrections to a supplied Japanese subtitle."""
from difflib import SequenceMatcher
import re
from ja_alignment import compact,neg,valid,grammatical,sensitive,similar,pivot_dispute,spoken_compare
from ja_dialog import counts,numeric,fixed

_APPOINT=re.compile(r'公[認任]の?(?:新しい|次の)?(?:監督|指導者|責任者|コーチ|校長|部長|社長|会長|大臣|担当者|委員長|編集長|代表者)(?:の)?(?:選び|人選|選任|選定|探し|を探|が決ま|が決まら|を決め|の候補)')
_CANDIDATES=r'[ァ-ヴー]{3,13}'
_GUARD=re.compile('さん|くん|様|先生|ちゃん|名前|住所|生年月日|電話番号|番号|病名|薬品|飲んでくだ|住所')
_NEG=re.compile('ません|ない|なかった|なくて|なくな|[見来行食出す歩なる読書思言考]ずに|無理|だめ|ダメ|嫌だ|やめ')
_REPLIES=re.compile(r'(?:(?:ああ|ええ|うん|はい|そうそう|なるほど|そうだね|あー|えー){1,4})')

def base(s):
    t=compact(s.replace('…',''))
    t=re.sub('くっだらない|くったらない|クッタらない','くだらない',t)
    # Orthography and fillers only, never opposites or uncertain kanji.
    t=re.sub('チャット(?:ジー?ピー?ティー?|[Gg][Pp][Tt])','ChatGPT',t)
    t=re.sub('ユーチューブ|YouTube','YouTube',t,flags=re.I)
    t=re.sub('ジェミニ|Gemini','ジェミニ',t,flags=re.I)
    t=t.replace('何か','なんか').replace('何て言','なんて言')
    t=t.replace('わかる','分かる').replace('嘘','ウソ')
    t=re.sub('ヶ(?=月)','か',t)
    t=re.sub('(?<=[てで])頂(?=[くきかけいこ])','いただ',t)
    t=re.sub(r'って言う(?=[一-龥])','っていう',t)
    return numeric(t)

def norm(t):
    t=spoken_compare(base(t))
    t=re.sub(r'^(?:いや[ぁー]?|うんうん|えー?|まあ|あー?|あの|そのー?|さほら|こう)(?=やっぱ|なんか|すご|それ|そんな|まあ|こう|あの|もう|[一-龥ァ-ヶA-Z])','',t)
    t=re.sub('(?<=[ていをでにとさるのがも])(?:うんうん|あのー?|えっと|なんか|そのー|こう)(?=[一-龥ァ-ヶA-Z])','',t)
    t=re.sub('なんていうのか(?:な|ね)?(?=[一-龥])','',t)
    t=re.sub('なんて言うのか(?:な|ね)?(?=[一-龥])','',t)
    t=re.sub('(?<=[いてしっ])ているみたい','てるみたい',t)
    t=t.replace('ほんとそう','本当そう').replace('ってんの','ってるの')
    return re.sub('なんか$','',t)

def check_foreign(p,s):
    # Hold a disputed loanword only when both audio readings disagree
    # at the same position inside the same sentence.
    a,b=norm(p),norm(s)
    if len(a)<7 or not b or a==b:return None
    for m in re.finditer(_CANDIDATES,a):
        if m.group().startswith(('スーパー','コンピュータ')):continue
        left,right=a[:m.start()],a[m.end():]
        if len(right)<4 or not re.match('(?:とか|みたい|なんか|って|を|が|に|へ|の|は|で|も|と)',right):continue
        if m.group() in b:continue
        alt=re.fullmatch(re.escape(left)+'('+_CANDIDATES+')'+re.escape(right),b)
        if not alt or alt[1].replace('ー','')==m.group().replace('ー',''):continue
        return left,m.group(),right
    return None


# Unlikely counterpart read as a squadron, ship, iteration, or hull.
# Never change written Japanese, and never substitute a person's identity
# by plausibility alone. If the sound is weak, retain the object + action.
def loan(t,suspect=True):
    from ja_turns import NOUN,spelling
    if not re.search('貸し|かし|借り|かり',t):return
    s=spelling(compact(t))
    who=r'戦隊|先隊|船隊|船体|先回|戦敗|戦体|戦前|仙台|洗剤' if suspect else r'先輩|先生|先代|先方|後輩|友達|同僚|上司'
    return re.fullmatch(r'((?:さっき|今朝|昨日|一昨日|この前|今日)?)('+who+r')(から|に)('+NOUN+r'を(?:貸して(?:もら|貰)(?:った|いました)|借りた|借りました))',s)

def hear_party(rec,line,pcm,sense):
    from ja_voice import Line
    import numpy as np
    m=loan(line.text)
    if not m:return line,sense
    # A rate change explores ambiguity in one model. It never constitutes
    # a second independent vote, even if both runs give the same answer.
    s=loan(sense) or loan(sense,False)
    if not s or s.groups()[2:]!=m.groups()[2:] or s[1]!=m[1]:return line,sense
    if loan(sense):
        sample=np.interp(np.arange(0,len(pcm)-1,1.04),np.arange(len(pcm)),pcm).astype(np.float32)
        extra=rec.witness(sample)
        alt=loan(extra,False)
        if alt and alt.groups()[2:]==m.groups()[2:] and alt[1]==m[1]:sense=extra
    if not m[1] and line.score>=-.42:
        part=Line(line.start,line.end,'…'+m[4],'일부 청취 불명',line.other,line.score)
        part.party=line.text
        return part,sense
    return line,sense

def agree_party(raw,sense,timed,question,prob,score):
    m=loan(raw)
    if not m or score<-.42:return
    readings=[]
    for v in (sense,timed if prob>=.80 else '',question):
        term=loan(v,False)
        if term and term[1]==m[1] and term.groups()[2:]==m.groups()[2:]:
            readings.append(term[0])
    if len(set(readings))==1 and len(readings)>=2:return readings[0]

def ask_again(line,sense):
    from ja_variants import conflict
    test=conflict(line.text,sense)
    if test:return test
    if loan(line.text):return 'loan_party'
    if _APPOINT.search(compact(line.text)):return 'job'
    if check_foreign(line.text,sense):return 'loan'
    from ja_homophones import proposal
    if proposal(line.text,sense):return 'kana_word'
    return ''

def risk(t):
    return bool(sensitive(t) or _GUARD.search(t))

def safe_numbers(k,t):
    return counts(k)==counts(t) and re.findall('[0-9]+(?:[.][0-9]+)?',numeric(k))==re.findall('[0-9]+(?:[.][0-9]+)?',numeric(t))

def known_intent(a,b):
    if neg(a)!=neg(b) or risk(a)!=risk(b) or not safe_numbers(a,b):return False
    if _NEG.findall(a)!=_NEG.findall(b):return False
    cols=r'ですか|でしょうか|ますか|ますよ|かった|ました|だった|なかった|ずっと|だけ|しか|ちゃんと|早く|遅く|以外|以上|以下|以降|より|ならば|たら|全然|絶対'
    return re.findall(cols,a)==re.findall(cols,b)

def common_pass(raw,score,k,s,w,x,a,b,reason,prob):
    # A common edge may be missing in P after a speaker interruption.
    # Require independent timed words, a second local read and a strong
    # match with the CTC recognizer, including any adjacent negation.
    if not (w and x and s and prob>=.77):return
    if not all(grammatical(t) for t in (k,s,w,x)):return
    if len(k)<=3 and score<-.59 and len(w)>=6 and w in s and w in x:
        if (len(s)<=len(w)+4 and len(x)<=len(w)+6 and not any(risk(r) or counts(r) or neg(r) for r in (s,x,w))
            and re.search(r'[一-龥]',w) and not re.search(r'[ァ-ヶ]{2}|[0-9a-zA-Z]',w)
            and re.search('ので|から|のに|だった|ですね|でした|だよ|ます|なんです|なんだ',w)):
            # Only non-lexical edges may differ, never a sentence ending.
            sides=s.replace(w,'',1)+x.replace(w,'',1)
            if re.fullmatch(r'(?:が|で|こう|うん|え|あ|その|まあ|あの|ね|な|そう)*',sides):
                return w+'…','일부 청취 불명'
    if score<-.34 or len(k)<5:return
    if (reason=='일부 청취 불명' and x==w and len(x)>len(k) and
            x.startswith(k) and s.startswith(k) and len(x)-len(k)<=14
            and not any(counts(v) or neg(v) or risk(v) for v in (s,x,k))
            and similar(x,s)>=.71 and re.search('[一-龥]',x[len(k):])
            and re.match(r'^(?:今年|今度|これから|それから|春|夏|秋|冬|その時|最近|当時|しばらく)',x[len(k):])):
        return x,''
    if min(len(k),len(w),len(x),len(s))<10:return
    if (min(similar(x,w),similar(x,s))>=.77 and risk(k)==risk(x)
            and len(k)>=14 and len(x)>len(k) and score>=-.27):
        if x.endswith(k) and known_intent(k,x):
            head=x[:-len(k)]
            core=re.sub('(?:やっぱり?|でも|なんか|ちょっと|まあ)$','',head)
            if (6<=len(core)<=23 and s.startswith(core) and core[-7:] in w and
                    not risk(head) and not counts(head) and not _NEG.search(head)
                    and re.search('いて|あって|です|それで|だけど|と思って|なんで|ですけど|けどね|だって|ですよね|からね|たので|したら$',core)
                    and similar(x,s)>=.86 and similar(x,w)>=.81):
                return x,''
        if (k.endswith('くて') and x.endswith(k[:-2]+'い') and
                x[-9:]==s[-9:] and len(k)>=19 and len(x)<=len(k)+5 and
                similar(s,x)>.81 and k[-14:-2] in w and not risk(x) and known_intent(k,x)):
            return k[:-2]+'い',''
    return None

def span_vote(raw,score,k,s,w,x,prob):
    if len(k)<12 or score<-.33 or not x:return
    # Strong direct support by an independent full transcript. A
    # repeated noun from the overlapping onset is not a new speaker.
    if (len(k)>=13 and x.endswith(k) and len(x)-len(k)<=3 and
            known_intent(k,x) and not risk(k) and not counts(k)
            and (len(k)==len(x) or x[:-len(k)] in k[:5])
            and ((w and prob>=.73 and similar(w,k)>.78) or similar(s,k)>.77)):
        return raw,''
    # The short representations of the same idea must not conflict
    # about any value or action. Require every local 4-symbol context.
    if score<-.29 or min(len(s),len(x))<10:return
    if min(similar(k,x),max(similar(k,w),similar(k,s)))<.8:return
    if (pivot_dispute(k,s,x) or not known_intent(k,x) or not known_intent(k,s) or
            (w and not known_intent(k,w)) or len(k)>1.22*len(x)):return
    if risk(k) or counts(k):
        if min(similar(k,x),similar(k,s))<.92 or _GUARD.search(k) or not w or prob<.84:return
        if any(pivot_dispute(k,u) for u in (s,w,x)):return
    if len(x)>len(k)*1.23:return
    if any(not any(k[i:i+4] in h for h in (s,w,x)) for i in range(len(k)-3)):return
    # An intrusion supported by two decoders in the same place
    # needs review even if a third omitted it just as P did.
    insertions=set()
    for h in (s,w,x):
        for op,i,j,u,v in SequenceMatcher(None,k,h,autojunk=False).get_opcodes():
            if op=='insert' and 0<i<len(k) and re.search('[一-龥ァ-ヶ0-9A-Za-z]',h[u:v]):
                if i in insertions:return
                insertions.add(i)
    return raw,''

def product_match(old,sense,new):
    # A context-matching registered product is different from an
    # unsupported guess at a proper name. Both full decodes must agree;
    # independently check acoustic proximity to the CTC spelling.
    from ja_fluent import KNOWN
    if new not in KNOWN or len(new)<4:return False
    if len(new)!=len(sense) or new[0]!=sense[0]:return False
    if len(old)!=len(new):return False
    differences=sum(a!=b for a,b in zip(new,sense))
    if differences==1:return old[-1]==sense[-1]
    # For two consonant differences, both syllable nuclei in the
    # disputed suffix must still agree in all three acoustic forms.
    vowels=('アカガサザタダナハバパマヤラワァャ','イキギシジチヂニヒビピミリィ',
            'ウクグスズツヅヌフブプムユルゥュヴ','エケゲセゼテデネヘベペメレェ',
            'オコゴソゾトドノホボポモヨロヲォョ')
    def same_vowel(a,b,c):
        return any(a in row and b in row and c in row for row in vowels)
    return (differences==2 and len(new)>=4 and old[:-3]==new[:-3] and
            sense[:-2]==new[:-2] and old[-2:]==sense[-2:] and
            all(same_vowel(*v) for v in zip(old[-2:],sense[-2:],new[-2:])))

def omission(t,ctc):
    # A strong leading agreement followed by an inserted predicate or
    # noun is not full agreement. Preserve only the supported open clause.
    p,s=map(base,(t,ctc))
    if len(p)<14 or len(s)<len(p)+3 or neg(p) or neg(s) or counts(s) or risk(s):return
    # Count the predicate as part of the supported prefix.
    m=re.fullmatch('(.+(?:である|をする|にする|する|した|であって|でした|ていた|いた|っている))((?:と|って)いう|とのこと|そうだ|そうです)',p)
    if not m or len(m[1])<12 or not s.startswith(m[1]) or not s.endswith(m[2]):return
    middle=s[len(m[1]):-len(m[2])]
    if not (3<=len(middle)<=14 and re.search('[一-龥ァ-ヶ]{2}',middle)):return
    if not re.fullmatch('[一-龥ぁ-んァ-ヶー]{2,10}(?:である|だ|から|と|という|との|だった)',middle):return
    return m[1]+'…'

def same_endorsement(p,s,w,x,confidence,score):
    # Two independent decoders recovered a whole verb phrase after
    # a noun cut short by P. Allow a dropped connective, not an argument.
    if not x or not s or not w or score<-.26 or confidence<.8:return
    if min(map(len,(p,s,w,x)))<12:return
    if any(risk(v) or neg(v) or counts(v) for v in (p,s,w,x)):return
    if len(x)<len(p)+3 or len(x)>len(p)+16:return
    if not re.search('[一-龥]{2,}$',p) or not re.search('を(?:ただ)?|けど|ので|し|たら|と言って|っていう|んです|ました|ている|だった$',x[-8:]):return
    strip=lambda t:re.sub('で(?:すが|す|して|あり)(?=今|さっき|先|あれ|これ|それ|次|今日|昨日|私|実は|最近|以前)','で',t)
    k,h,u,v=map(strip,(p,s,w,x))
    if not v.startswith(k) or not u.endswith(v[-min(len(v),12):]):return
    if not (similar(h,v)>=.78 and similar(u,v)>=.77):return
    added=v[len(k):]
    if re.search('[一-龥ァ-ヴA-Za-z0-9]',added):return
    if not re.fullmatch(r'(?:してた|していた|やっていた|して|した|だった|していく|してる|している)(?:のを|から|けど|ので|って|のが|のに|ことを)?(?:ただ|あの|んです|し|けど)?',added):return
    shared=re.sub('(?:ただ|あの)$','',added)
    if not h.startswith(k[:2]) and similar(h[:len(k)],k)<.81:return
    if k[-5:]+shared not in h:return
    return v,''

def select(line,sense,wh,prob,q='',case=''):
    """Return a surface string and a review reason, or retain the hold.
    p = first acoustic model, s = multilingual CTC, w = timed words,
    q = independent transformer. Never count speed changes as witnesses."""
    raw=line.text
    a,b=line.start,line.end
    score=line.score
    if not sense or not raw or ' ／ ' in raw or b<=a:return
    if not wh or prob<.70:wh=''
    from ja_ordinals import conflict
    if conflict(raw,sense,wh,q):return
    if q and (not valid(compact(q),b-a) or not re.search('[ぁ-ゖァ-ヶ]',q)):q=''
    k,s,w,x=map(norm,(raw,sense,wh,q))
    def good(t):return valid(t,b-a) and grammatical(t) and not re.search('[<>\\{}\n]',t)
    if not k or not s:return
    if case in ('temperature_quote','reported_claim'):return
    if case=='kana_word':
        from ja_homophones import vote
        return vote(line,sense,wh,prob,q)
    if case=='loan_party':
        target=agree_party(getattr(line,'party',raw),sense,wh,q,prob,score)
        if target and good(target):return target,''
        return
    if case=='job':
        # A hiring context disambiguates a reading only when its
        # kanji are also present in a separate transcription.
        if score<-.36:return
        fixed_form=_APPOINT.sub(lambda m:'後任'+m[0][2:],compact(raw),count=1)
        if (norm(fixed_form) in (s,w,x) and good(fixed_form)
                and re.sub('後任|公任|公認','',s)==re.sub('後任|公任|公認','',k)):
            return fixed_form,''
        return
    if case=='loan':
        slot=check_foreign(raw,sense)
        if not slot or not w:return
        left,old,right=slot
        if w==k and prob>=.79 and score>=-.38:return raw,''
        # The replacement term must occur in two independent readings
        # and the surrounding words must already be supported.
        if w not in (x,s):return
        m=re.fullmatch(re.escape(left)+'('+_CANDIDATES+')'+re.escape(right),w)
        if not m or compact(raw).count(old)!=1 or not good(w):return
        if prob<.79 or score<-.38:
            # Low K2 probability argues against its own OOV term. Its
            # entire context and the two independent alternatives still
            # have to be identical for a known product to be substituted.
            c=s[len(left):len(s)-len(right)]
            if (prob<.75 or score<-.52 or w!=x or len(right)<6 or
                    not re.match('(?:とか|みたい|にして|を使|って|のよう)',right)
                    or not product_match(old,c,m[1])):return
        return raw.replace(old,m[1],1),''
    if line.reason not in ('청취 불명','일부 청취 불명'):return
    if k.startswith('['):return
    if wh and not q:
        from ja_variants import timed_edge
        clipped=timed_edge(line,sense,wh,prob)
        if clipped:return clipped
        if line.reason=='청취 불명':
            from ja_fragments import quick_reply
            recovered=quick_reply(line,sense,wh,prob)
            if recovered:return recovered
    if q and line.reason=='청취 불명':
        from ja_gaps import independently_supported,same_content,device_boundary
        extra=(same_content(raw,sense,wh,q,prob,score) or
               device_boundary(raw,sense,wh,q,prob,score) or
               independently_supported(k,s,w,x,prob,score))
        if extra and good(extra[0]):return extra
        from ja_edges import edges
        heard=edges(k,s,w,x,score,prob,b-a)
        if heard and good(heard[0]):return heard
    if q:
        extended=same_endorsement(k,s,w,x,prob,score)
        if extended and good(extended[0]):return extended
    common=common_pass(raw,score,k,s,w,x,a,b,line.reason,prob)
    if common and good(common[0]):return common
    if not good(k) or score<-.94:return
    if line.reason=='청취 불명':
        shared=span_vote(raw,score,k,s,w,x,prob)
        if shared and good(shared[0]):return shared
    direct=[z for z in (s,w,x) if z]
    if not direct:return
    if line.reason=='일부 청취 불명' and not q:return
    # The lowest-risk recovery is agreement on every content word.
    # Ignore unrelated Chinese, English and empty model outputs.
    if score>=-.52 and (len(k)>=4 or len(k)>=2 and fixed(raw)) and not _REPLIES.fullmatch(k):
        if k in (x,w) and k==s and not pivot_dispute(k,s,w):
            if line.reason=='청취 불명':return raw,''
        if (q and k==x and score>=-.32 and len(k)>=7 and
                max(similar(k,s),similar(k,w))>=.72 and not risk(k)
                and any(known_intent(k,y) for y in [s,w] if y)
                and line.reason=='청취 불명'):
            return raw,''
    if risk(k) or len(k)<3 or score<-.42:return
    # A small prior reply was dropped by P. Only extend its beginning
    # from matching S and Q (or matching S and timed W). Preserve tense,
    # quantities and direction. Do not invent an addressee.
    if (s in (x,w) and len(s)>=6 and s.endswith(k) and 1<=len(s)-len(k)<=9 and
            _REPLIES.fullmatch(s[:-len(k)]) is None and not risk(s) and known_intent(k,s)
            and re.fullmatch('分かる|そうだよ|そうだね|そうですね|なるほどね|そうなんだ|すごいね|ほんとだ|本当だ',s[:-len(k)])):
        t=s[:-len(k)]+'、'+raw
        if good(t):return t,''
    # P heard a complete sentence. A longer audio window may include a
    # neighbouring speaker. Never copy an unshared edge from that window.
    if len(k)>=8 and score>=-.34 and line.reason=='청취 불명':
        for u,v in ((x,s),(x,w),(w,s)):
            if not u or not v or k not in u:continue
            if len(u)>len(k)+16:continue
            if not known_intent(k,u) or not known_intent(k,v):continue
            if k in v or (len(k)>=13 and similar(k,v)>=.8 and (u==k or similar(k,u)>=.87)):
                if not re.search(r'(?:無理|だめ|では|じゃ|も|ない|ず|かった|たく|ないと|なかっ)$',u.split(k,1)[0]):
                    if len(u)-len(k)<=3 or re.fullmatch(r'(?:なんか|いや|あの|うん|はい|でも|けど|そう|まあ|あー|えー|ああ|だもん|さ|ほら|よく)+',u[:-len(k)] if u.endswith(k) else '_'):
                        return raw,''
                    if k in v and u.index(k)>=3 and v.index(k)>=3:
                        return '…'+raw,'일부 청취 불명'
    if not x or not good(x) or risk(x):return
    # Agreement on all lexical words after a single splice at a speech
    # boundary. It may restore a prefix, never a missing inner noun.
    if len(x)>=12 and len(s)>=10 and 5<=len(k)<len(x) and x.endswith(k):
        prefix=x[:-len(k)]
        if (len(k)>=.35*len(x) and len(prefix)<=26 and not risk(prefix)
            and len(prefix)>=4 and s.startswith(prefix) and not counts(prefix)
            and not _NEG.search(prefix) and similar(s,x)>=.84
            and w and similar(w,x)>=.78 and known_intent(k,x)):
            return compact(q),''
    return None
