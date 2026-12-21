"""Optional local dialogue cross-check for Japanese speech.
The independent decoder never supplies text without acoustic corroboration.
NVIDIA parakeet-tdt_ctc-0.6b-ja, DeNA dialogue tuning, ktat ONNX int8
conversion, CC BY 4.0. Sources and exact revision in Study-4.md.
"""
from pathlib import Path
from ja_pending import Deferred,priority
from dataclasses import dataclass,field
import os,re,hashlib,math
from ja_accel import mark

FOLDER='parakeet-4ea9783'
FILES={
    'decoder.int8.onnx':(8568472,'68cfa74088f217f964a06caef4e29c73ae8cc19959cda7439326a68a978a040a'),
    'encoder.int8.onnx':(652467723,'d72b735fc915629ac64a7a34865d8b84a8bccb64404940ebdecb1d48dc911358'),
    'joiner.int8.onnx':(3057993,'5ccafc4643b4fe667abcbc790ff91f8719d616718336765a72fcbab270ba2ac0'),
    'tokens.txt':(28557,'732f64c53909f2620c713f4106b487d92e6f54a6915b3cd3d1dbd32f9f4f392a')
}

def model_directory(root):
    d=Path(root)/'models'/FOLDER
    try:
        if not d.is_dir() or d.is_symlink() or d.resolve()!=d:return
        for name,(size,sha) in FILES.items():
            p=d/name
            if not p.is_file() or p.is_symlink() or p.resolve()!=p or p.stat().st_size!=size:return
            with p.open('rb') as handle:
                if hashlib.file_digest(handle,'sha256').hexdigest()!=sha:return
    except (ValueError,OSError,RuntimeError):return
    return d

def model(d,precise):
    import sherpa_onnx
    if sherpa_onnx.__version__!='2.0.4' or str(sherpa_onnx.onnxruntime_version)!='1.28.2':return
    return sherpa_onnx.OfflineRecognizer.from_transducer(
        encoder=str(d/'encoder.int8.onnx'),decoder=str(d/'decoder.int8.onnx'),
        joiner=str(d/'joiner.int8.onnx'),tokens=str(d/'tokens.txt'),
        model_type='nemo_transducer',num_threads=4 if precise else 3,
        provider='cpu',decoding_method='greedy_search')

@dataclass(frozen=True)
class Reading:
    text:str
    score:float
    first:float=0.
    stop:float=0.
    trace:object=field(default=None,compare=False,repr=False)

def reading(result,seconds,sound=None):
    from ja_voice import tidy
    from ja_alignment import compact,valid,grammatical
    if (not isinstance(result.text,str) or len(result.text)>144 or not math.isfinite(seconds) or seconds<=0 or
            re.search(r'https?://|www[.]|[\x00-\x1f<>\\{}\[\]＜＞｛｝［］]',result.text,re.I)):return
    t=tidy(result.text)
    z=compact(t)
    if not re.search('[ぁ-ゖァ-ヶ]',z) or re.search(r'[\x00-\x1f<>\\{}\[\]]|[가-힣]|(.{5,})\1\1',t):return
    if not valid(z,seconds) or not grammatical(z):return
    scores=result.ys_log_probs
    times=result.timestamps
    if (not times or len(scores)!=len(times) or len(scores)!=len(result.tokens)
        or any(not math.isfinite(x) or x<0 or x>seconds+.18 for x in times)
        or any(x>y for x,y in zip(times,times[1:]))):return
    avg=sum(scores)/len(scores)
    if not math.isfinite(avg) or avg<-.22 or avg>.0001:return
    content=[tm for tm,token in zip(times,result.tokens) if str(token).strip(' ।、。 !?！？…▁')]
    from ja_tape import bound
    trace=bound('d',sound,result) if sound is not None else None
    return Reading(t,avg,content[0],content[-1],trace) if content else Reading(t,avg)

class DialogueReader:
    """One session, one owner, bounded copies. No new requests after close."""
    def __init__(self,root,precise):
        self.root=root
        self.precise=precise
        self.enabled=bool(root and os.environ.get('TEUREUM_DIALOGUE_ASR')!='0')
        self.decoder=None
        self.backlog=Deferred(self) if not precise else None
        self.waiting=False
        self.verified=None
        self.count=self.resolved=0
        self.mapped=None
        self.attempted=False
        self.confirmations=0
        self.early=None

    def prepare(self,pieces,start):
        from ja_listen import mb
        if self.precise or not self.enabled or len(pieces)<2 or mb()<6450:return
        if os.environ.get('TEUREUM_FAST_CONFIRM')=='0' or (os.cpu_count() or 1)<6:return
        if (pieces[0][1]-start<=4.15 and pieces[1][0]-start<=4.4 and
                2.20<=pieces[1][1]-pieces[1][0]<=10.25):
            self.long_open=(pieces[1][0]-start<=4.15 and pieces[1][1]-pieces[1][0]>=5.70 and mb()>=9900)
            self.backlog.prepare()

    def prime(self,text,sound):
        if (not self.enabled or self.precise or self.decoder is not None or
                os.environ.get('TEUREUM_FAST_CONFIRM')=='0'):return
        try:
            from ja_quick import useful
            if useful(text):self.backlog.prime(sound)
        except Exception:pass

    def warm(self):
        # This method runs on the same single worker as both decoders.
        if self.precise or self.attempted or self.decoder is not None or not self.enabled:return
        try:
            from ja_listen import mb
            if mb()<3650:return
            self.attempted=True
            # A long opening sentence needs the general reader. Prepare it on
            # the same serial worker, never decode or wait on the player thread.
            if getattr(self,'long_open',False) and mb()>=7500:
                if not self.verified:self.verified=model_directory(self.root)
                if self.verified and mb()>=5850:
                    self.decoder=model(self.verified,self.precise)
                    if self.decoder is not None:return
            from ja_quick import load
            self.mapped=load(self.root)
        except Exception:self.mapped=None

    def preread(self,sound):
        # Only once, on the same worker as focused()/once(). Exact array
        # equality is required, never a match by transcript or length.
        try:
            self.warm()
            from ja_listen import mb
            if self.mapped is not None and mb()>=2980:
                self.early=(sound,reading(self.mapped.decode(sound),len(sound)/16000))
        except Exception:
            self.mapped=None
            self.early=None

    def focused(self,sound,hint):
        early,self.early=self.early,None
        if hint and not self.precise and self.decoder is None and self.enabled:
            try:
                self.warm()
                if self.mapped is not None:
                    from ja_listen import mb
                    from ja_quick import verify
                    if mb()>=1650:
                        duration=len(sound)/16000
                        import numpy as np
                        if early is not None and early[0].dtype==sound.dtype and np.array_equal(early[0],sound):
                            candidate=early[1]
                        else:candidate=reading(self.mapped.decode(sound),duration)
                        if verify(candidate,hint,duration):
                            self.count+=1
                            self.confirmations+=1
                            mark('conversation',self.count)
                            mark('fast_confirm',self.confirmations)
                            return candidate
            except Exception:pass
        return self.once(sound)

    def consult(self,sound,text,case,sense):
        if not self.precise and self.decoder is None and self.enabled and os.environ.get('TEUREUM_FAST_CONFIRM')!='0':
            try:
                from ja_quick import hint
                expected=hint(text,sense,case)
                if expected:return self.backlog.ask(sound,priority(text,case),expected)
            except Exception:pass
        return self.schedule(sound,text,case)

    def once(self,sound):
        self.early=None
        self.mapped=None
        from ja_listen import mb
        if not self.enabled:return
        try:
            if self.decoder is None:
                if mb()<(3630 if self.precise else 3650):
                    self.waiting=True
                    return
                if not self.verified:self.verified=model_directory(self.root)
                if self.verified is None:
                    self.enabled=False
                    return
                if mb()<3370:
                    self.waiting=True
                    return
                self.decoder=model(self.verified,self.precise)
                if self.decoder is None:
                    self.enabled=False
                    return
            if mb()<1080:
                self.waiting=True
                self.decoder=None
                return
            s=self.decoder.create_stream()
            s.accept_waveform(16000,sound)
            self.decoder.decode_stream(s)
            self.count+=1
            mark('conversation',self.count)
            return reading(s.result,len(sound)/16000,sound)
        except (ImportError,RuntimeError,OSError,ValueError,MemoryError,AttributeError,TypeError,IndexError,KeyError,OverflowError):
            self.enabled=False
            self.decoder=None

    def ask(self,sound):
        if not self.enabled or not 8500<=len(sound)<=176000:return
        if self.precise:
            self.waiting=False
            return self.once(sound)
        return self.backlog.ask(sound,0)

    def schedule(self,sound,text,case=''):
        if self.precise:return self.ask(sound)
        return self.backlog.ask(sound,priority(text,case))

    def tick(self):
        if self.backlog:self.backlog.tick()

    def close(self):
        if self.backlog:self.backlog.close()
        self.early=None
        self.mapped=None
        self.decoder=None
        self.enabled=False


def normalized(t):
    from ja_evidence import base
    # Only spelling and discourse particles. Do not equate 人/日, a
    # quantity with a list, nor words at opposite ends of a scale.
    t=base(t)
    t=re.sub(r'(?:アイフォン|アイフォーン|iphone)','iPhone',t,flags=re.I)
    t=t.replace('ふだん','普段').replace('子ども','子供').replace('色々','いろいろ')
    t=re.sub(r'^(?:でその|まあ|あの|なんか|その){1,3}(?=私|僕|たまに|普段|本家|そもそも|何だろ|日々|本当|家|やっぱり|この|あれ)','',t)
    t=re.sub(r'(?:その|まあ)(?=iPhone|携帯|今後|パソコン|スマホ|たまに)','',t)
    t=t.replace('とま今後','と今後').replace('何だろう','なんだろう')
    return t

def decide(line,sense,w,prob,proposal,case=''):
    """Only exact independent support may restore a disputed argument.
    Do not turn a single new decode into a confident translation."""
    from ja_evidence import select,known_intent,risk
    from ja_alignment import compact,neg,valid,grammatical,similar
    from ja_dialog import counts
    if not proposal or not sense or line.reason not in ('청취 불명','일부 청취 불명'):return
    text=proposal.text
    from ja_ordinals import conflict
    if conflict(line.text,sense,w if prob>=.74 else '',text):return
    if not text or ' ／ ' in line.text or not -.22<=proposal.score<=0:return
    if not case:
        from ja_participle import restore as discourse
        short=discourse(line,sense,w,prob,proposal)
        if short:return short
    if not w or prob<.73:w=''
    raw=line.text
    k,s,h,x=map(normalized,(raw,sense,w,text))
    if not s or not x or not k or not valid(x,line.end-line.start) or not grammatical(x):return
    if case:
        if case in ('temperature_quote','reported_claim'):
            from ja_variants import heard
            return heard(case,line,sense,w,prob,proposal)
        if proposal.score<-.15:return
        return select(line,sense,w,prob,text,case)
    if line.score<-.56 or len(x)<4:return
    from ja_repairs import support
    repair=support(line,sense,w,prob,proposal)
    if repair:return repair
    from ja_attest import attest
    candidate=attest(line,sense,w,prob,proposal)
    if candidate:return candidate
    if risk(x):
        # A category, never a free-form brand or proper name. Only two
        # readers support the speaker and two support a listener reply.
        if (k==x and line.score>=-.25 and proposal.score>=-.09 and
                re.fullmatch(r'(?:スマホ|パソコン|タブレット|携帯|スマートフォン)に(?:ね|は|あの)?(?:歩数計|家計簿|辞書|万歩計|乗換案内)を入れて(?:る|いる)んだけどアプリで',k)):
            if h and prob>=.82:
                from ja_gaps import device_boundary
                r=re.search(r'(あるよね|そうだよね|そうだね|なるほど|わかる|分かる|ありますね|そうですね)$',h)
                if r and s.endswith(r[1]):
                    agreed=device_boundary(raw,sense,w,text,prob,line.score)
                    if agreed:return agreed
            if not h and len(s)>=len(k) and s.startswith(k[:4]) and s[len(k)-8:len(k)]==k[-8:] and known_intent(k,s):
                return raw,''
        return
    # An independently timed decoder may confirm the same measurement as
    # CTC and the isolated transducer crop. The fourth model has a veto.
    head=getattr(line,'onset_candidate','')
    if head and proposal.score>=-.15 and s==normalized(head) and head.endswith('、'+raw):
        # 日常生活。その中で and 日常生活の中で differ only in whether
        # the same topic was restated. Permit no variation inside the
        # measurement, verb, negation or time at the start of the clause.
        tail_form=re.sub(r'((?:生活|仕事|家庭|授業|学校|時間|会話|予定))その中で$',r'\1の中で',x)
        if (tail_form==s and known_intent(s,x) and (not h or h==s) and
                valid(head,line.end-line.start) and grammatical(head)):return head,''
    if any(counts(y) for y in (s,x,k,h)):
        # Two independent decoders must agree on *both* daily goals
        # and counters. A side reading saying 個 on one goal must still
        # agree on every digit, the other 歩, the verb and its polarity.
        if (not h and line.score>=-.3 and proposal.score>=-.09 and k==x and
                re.fullmatch(r'(?:毎日|一日|毎朝)?目指せ\d{3,5}歩(?:とか|や)\d{3,5}歩(?:とか)?(?:って|と)(?:いう|言う)じゃない',k)
                and s.count('個')==1 and s.replace('個','歩')==k and s.count('歩')==1):
            return raw,''
        if not (k==x and h==k and prob>=.83 and proposal.score>=-.12 and not risk(k)):
            return
        # A dropped counter is only permitted on the corroborating track;
        # a conflicting value, a list or a different negation is not.
        if counts(s)!=counts(k) or neg(s)!=neg(k) or '、' in raw or re.search(r'\d{4,}(?:個|枚|戸|冊|種類)',k):return
    if not case and proposal.score>=-.14 and line.score>=-.34:
        # Preserve a short reply if the witness and word-timed pass
        # agree on the reply itself; the longer clause must have
        # separate support in the primary and the dialogue model.
        if k==x and len(k)>=13 and h and prob>=.82 and not neg(k) and not counts(k):
            r=re.search(r'(あるよね|そうだよね|そうだね|なるほど|わかる|分かる|ありますね|そうですね)$',h)
            if r and s.endswith(r[1]) and k.endswith(('アプリで','なんだけど','んだけど','してて','ていて','てた','いた')):
                if (len(s)==len(h)==len(x)+len(r[1]) and not k.endswith(r[1]) and
                        all(similar(x,z[:-len(r[1])])>=.79 and z[:-len(r[1])].endswith(x[-7:]) and
                            known_intent(x,z[:-len(r[1])]) for z in (s,h))):
                    return raw+' ／ '+r[1],''
        # Recover a suggestion before a reported-speech frame only if
        # CTC heard it from its first syllable; the main model also needs
        # to contain the sentence ending. Never supply an inferred subject.
        if (8<=len(k)<=20 and x.endswith(k) and len(x)>=len(k)+5 and
                re.fullmatch(r'(?:みたいな|という|っていう|ような)(?:話|話題|意見|提案|こと|相談)が(?:出てきて|あって|出た)',k)):
            front=x[:-len(k)]
            if (re.fullmatch(r'[一-龥ぁ-ん]{1,12}(?:ったら|したら|いたら|みたら|けば)(?:いい|良い)んじゃない(?:の|か)?',front)
                and s.startswith(x[:-1]) and len(s)==len(x) and s[-1] in (x[-1],'ね','で') and known_intent(x,s)
                and not re.search('私|彼|誰|人|僕|君|俺|あなた|しか|なく|やめ|禁止|だめ',front)
                and (not h or x[1:] in h)):
                return x,''
        # Restore only the portion present as a single continuous sequence
        # in the new reading. The left ellipsis keeps the missing topic
        # audible as a gap, instead of inventing a possessive pronoun.
        tail=k.removeprefix('で')
        if (len(tail)>=13 and x.endswith(tail) and 5<=len(x)-len(tail)<=17 and not counts(x)
                and re.fullmatch(r'(?:子供|家族|親|両親|息子|娘|兄弟|姉妹|友達|仲間|仕事|用事|予定)が(?:いる|ある)(?:から|ので)',x[:-len(tail)])):
            opening=x[:-len(tail)]
            if opening in s and (not h or opening in h) and not risk(tail) and not neg(opening):
                rem=s.split(opening,1)[1].removeprefix('で')
                if len(rem)==len(tail) and rem[-9:]==tail[-9:] and similar(rem,tail)>=.87 and known_intent(rem,tail):
                    return '…'+opening+'、'+tail,'일부 청취 불명'
        if len(k)>=5 and x.endswith(k) and s.endswith(k) and 9<=len(x)-len(k)<=30 and len(x)==len(s):
            front=x[:-len(k)]
            # 〜ない/〜ないよ repeated in two recognizers with only い/え
            # variation at the same verb. Do not turn positives into negatives.
            if (not counts(x) and not risk(s) and known_intent(s,x) and
                    re.sub('間違えない','間違いない',s)==x and
                    re.fullmatch(r'(?:絶対|絶対に)?間違いない(?:よ)?(?:それは|これは|本当に)?間違いないよ',front)
                    and (not h or x==h or x[1:]==h)):
                return front+'。'+k,''
        # A trailing topic can survive contradictory homophones in the
        # first half. Neither new history nor a subject is copied across it.
        if not counts(x) and not risk(k) and len(k)>=15 and len(x)>=15:
            tail=re.search(r'((?:そこ|ここ|あそこ|それ|これ|あれ)(?:が|は)[一-龥ぁ-ゖ]{2,9}(?:なんだけど|なんですけど|なんだよね|なんですよね))$',x)
            if tail and k.endswith(tail[1]) and (not h or tail[1] in h) and tail[1] in s:
                if not re.search(r'(?:ない|なかった|ません|なくて|駄目|だめ|そうじゃ|別に|さん|僕|本人|私|俺|彼|君|人|名前|様|先生)',tail[1]):
                    return '…'+tail[1],'일부 청취 불명'
        if not counts(x) and not risk(k) and k==x==s and len(x)>=5 and (not h or h==k):
            if line.reason=='청취 불명' and '…' not in raw:return raw,''
        if (not counts(x) and not risk(k) and len(x)>=16 and k==x==s and h and
                len(h)>=len(k)-2 and similar(h,k)>.9 and known_intent(x,h) and not neg(x)):
            return raw,''
        if not counts(x) and x==s and not risk(s) and x.endswith(k) and 4<=len(k)<len(x)<=38:
            lead=x[:-len(k)]
            if (re.fullmatch(r'(?:(?:普段|いつも|日々|毎日)の|なんだろう|何ていうか|そもそも|やっぱり|本当に|確かに|だから|それで|それでも)',lead)
                and not neg(x) and (not h or x[1:-2] in h)):
                return x,''
    if proposal.score<-.16:return
    return select(line,sense,w,prob,text,'')
