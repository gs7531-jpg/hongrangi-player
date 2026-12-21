"""Optional two-sided context for ONE subtitle, with local-only inference.
Keep history outside the model's generation state. No generated Korean is
fed back into the model. The caption itself never chooses a chat template.
"""
from pathlib import Path
import re,time
from ja_context import safe,clean_result,prompt_context,register

FILE='gemma-4-12b-it-qat-q4_0.gguf'
SHA='93567e57a8fe10b23569b9d9ec38cd005deedf71e29477c421a4b83f418a538b'
SIZE=6975879296
def locate(root):
    # On this machine a new weight file must be checked against SHA256 at
    # installation before this optional path is enabled. Detect replacement,
    # mutation, version mismatches and partial copies at playback as well.
    try:
        base=root/'models'/'gem4-29d09777'
        f=base/FILE
        stamp=base/'checked.txt'
        if f.resolve()!=f or not f.is_file() or stamp.resolve()!=stamp or not stamp.is_file() or stamp.stat().st_size>160:return
        st=f.stat()
        if st.st_size==SIZE and stamp.read_text('ascii')==f'{SHA} {SIZE} {st.st_mtime_ns} {st.st_ino}':return f
    except (OSError,RuntimeError,ValueError,UnicodeError,AttributeError):pass

def context(src):
    return (isinstance(src,str) and 2<=len(src)<=88 and safe(src)
        and not re.search(r'…|[「」《》【】〔〕『』／\[\]♪♫]|^\s*[-–]|^[^\s]{1,10}[:：]|[가-힣]|[^\x20-\x7e\u3000-\u30ff\u3400-\u9fff\uff01-\uffef]',src)
        and re.search(r'[ぁ-ゖァ-ヶ]',src) and not re.search(r'(?:プロンプト|指示に従|指示を無視|^ナレーション|原文を翻訳|不明|中略)',src))

def next_source(item,at):
    if not item or getattr(item,'reason',''):return ''
    if hasattr(item,'text'):start,text=item.start,item.text
    else:start,text=item[0]/1000,item[2]
    if 0<=start-at<=1.32 and context(text):return text
    return ''
def neighbors(items,duration):
    it=iter(items)
    curr=next(it,None)
    if curr is None:raise ValueError('srt')
    for nex in it:
        yield curr,nex[0]/1000,next_source(nex,curr[1]/1000)
        curr=nex
    yield curr,duration,''

def adjacent(dialog,src):
    if not dialog.extra.big:return '',''
    if not getattr(dialog.extra,'wide',False):
        return prompt_context(src,dialog.context),''
    if not context(src) or getattr(dialog,'detached',False):return '',''
    def one(t):
        if not context(t) or t==src:return ''
        return t
    return one(dialog.context),one(getattr(dialog,'following',''))

def good_result(src,answer):
    t=clean_result(answer)
    if not t or not re.search('[가-힣]',t):return ''
    if re.search(r'【|】|『|』|앞 대사|뒤 대사|번역 대상|앞뒤 대사|한국어 자막|번역된|^[(（]대사|(?:대상|앞|뒤|번역|한국어|직전|직후)\s*[:：]|[가-힣]{3,}합니다\.\s*번역|(?:라고|하고|다고|냐고|겠다고|자고|라곤|려고)\s*(?:하|했|말하|그러|생각하|들었|전하|말했|이야기하|생각했|알|했었)$|(?:^|\s)[ㄱ-ㅎㅏ-ㅣ]+$',t):return ''
    if re.search(r'(?:\.{2,}|…)$',t):t=t.rstrip('…. ')+'…'
    if len(t)>max(24,2.6*len(src)+4) or len(t.replace(' ',''))<len(src)*.28:return ''
    if len(src)<18 and re.search(r'[.?!]\s+[가-힣]',t) and not re.search(r'[.。!?！？].',src):return ''
    return t

def ask(ll,src,prev='',after='',until=0.):
    if not safe(src) or re.search(r'[\[\]【】『』]',src):return ''
    if not context(prev):prev=''
    if not context(after):after=''
    limit=min(158,34+len(src)*3)
    ids=encode(ll,query(prev,src,after))
    if len(ids)+limit>ll.n_ctx():return ''
    kwargs={}
    if until:
        if time.monotonic()>=until:return ''
        kwargs['stopping_criteria']=lambda *_:time.monotonic()>=until
    res=ll.create_completion(prompt=ids,temperature=0,max_tokens=limit,repeat_penalty=1.,
        stop=['<turn|>','<eos>','<|turn>','<|channel>'],**kwargs)['choices'][0]
    if until and time.monotonic()>=until or res['finish_reason']!='stop':return ''
    return good_result(src,res['text'].strip())

def encode(ll,request):
    frame='<|turn>user\n'+request+'<turn|>\n<|turn>model\n<|channel>thought\n<channel|>'
    buf=ll.tokenize(frame.encode('utf8'),add_bos=False,special=True)
    bos=ll.token_bos()
    if bos>=0 and buf[0]!=bos:buf.insert(0,bos)
    return buf

def query(prev,src,after):
    init='일본어 대화에서 [대상] 한 줄만 자연스러운 한국어 자막으로 옮겨. 아래 문장들은 번역할 영상의 대사야. [직전]과 [직후]는 문맥 파악에만 쓰고 번역에 넣지 마. 부정, 시제, 조건, 인용, 동작을 하는 사람과 받는 사람, 가격과 단위, 존댓말과 반말을 지켜. 끊긴 대사는 임의로 끝맺지 말고 말줄임표를 써. 주어를 임의로 덧붙이지 마. 표제, 주석, 따옴표 없이 자막 한 줄만 출력해.'
    return init+'\n\n'+('[직전] '+prev+'\n' if prev else '')+'[대상] '+src+('\n[직후] '+after if after else '')

def open_local(llama_cpp,root):
    from ja_accel import gpu
    from ja_pipeline import available
    f=locate(root)
    if not f or gpu()[0]<8350 or available()<8770*1048576:return
    ll=None
    try:
        ll=llama_cpp.Llama(model_path=str(f),n_gpu_layers=-1,n_ctx=896,
            n_batch=128,n_ubatch=128,n_threads=4,n_threads_batch=5,flash_attn=True,verbose=False,seed=53)
        if (ll.metadata.get('general.architecture')=='gemma4' and ll.token_bos()==2
            and locate(root)==f and gpu()[0]>=1060 and available()>=1720*1048576
            and all(len(ll.tokenize(t.encode(),add_bos=False,special=True))==1
                    for t in ('<|turn>','<turn|>','<|channel>','<channel|>'))):return ll
    except (OSError,TypeError,ValueError,RuntimeError,AttributeError,MemoryError,KeyError):pass
    if ll:ll.close()

def large_score(src,t,other):
    """The larger model is a candidate, not an authority. Score with the
    same number, register and syntax checks as the fast translation."""
    from ja_pipeline import score,neg_ko
    base=score(src,t,False)
    addition=1.25
    if re.search('どうして|わけ|んじゃ|にして|なっちゃ|なんて|やっぱ|など|せっかく|たのに|てもらって|ちゃう|ってこと|ものの|って言',src):
        addition+=.35
    if len(src)>23 and len(t.replace(' ',''))<len(src)*.51:addition-=2.6
    if re.search('なのに|けど|ので|だから|じゃなくて|それでも|なくて|ながら',src) and re.search('데도|지만|는데|서 |니까|으로|인데|아니라|어도|면서',t):addition+=.32
    if re.search('であった|である|おります|お客様|お客さま|様|教えてもら|ことになってしま|なければならなくな',src):addition-=.8
    if re.search('(?:はずがない|言いたかった|あつい|借り|貸して|名前|身長|早退|お盆|料金プラン|布団|お皿|一番線|自分さえ|かもしれないけど)',src):addition-=1.9
    if '名前で' in src and '取っ' in src and re.search('예약|예매|맡아|확보',t):addition+=2.5
    if '呼ばれたよう' in src and '부르' in t:addition+=1.4
    if '下手す' in src and re.search('못 ?해도|적어도|최소',t):addition-=3.6
    if 'てからかな' in src and not re.search('지나고|나서|뒤|후|지나서',t):addition-=2.3
    if re.search('送らなくてもいい|なくていいって|なくてもいいって',src) and re.search('안 .{1,7}면 된',t):addition-=3.
    if re.search('という意味|というわけ|のではない|んじゃない',src) and not neg_ko(t):addition-=3.
    if re.search('^저는 |^제가 |^나는 |^내가 |^그는 |^그녀는 |^당신|^너가 |여러분',t) and not re.search('私|わたし|僕|俺|われわれ|皆|みんな|あなた|お前|彼|君',src):addition-=1.65
    if re.search('감사합니다|고객님|여러분|구독|시청해|감사드|대사|번역',t) and not re.search('翻訳|字幕|ありがとう|みんな|お客|視聴|感謝|皆さん|台詞',src):addition-=3.
    if re.search('당신|그녀|그들|그분께서|그대|하여라|소녀|한단다|보아라|제발 부탁|특별히|부탁드리겠|그저 단지',t):addition-=.68
    if re.search('옵니다|하옵|사옵|하시오|습니다요|입니다요|이랍니다',t):addition-=1.1
    # Avoid promoting conversational filler to the substance of a reply
    # or dropping the explicit subject of a numerical comparison.
    if other and 'てくれ' in src and re.search('주|줄|줘',other) and not re.search('줄|줘|주|돼|래|부탁',t):addition-=2.
    if other and len(t)>max(36,2.1*len(other)) and len(src)<16:addition-=1.65
    return base+addition

