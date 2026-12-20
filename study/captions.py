"""Teureum Study - local, file-only, progressive Korean captions."""
import argparse, sys, time, os, re, json, math, hashlib
from pathlib import Path
from difflib import SequenceMatcher
os.environ.update(HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
                  OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="3")
ROOT = Path(os.environ["LOCALAPPDATA"]) / "Teureum"
RATE = 16000

def write(path, data, new=False):
    b = data.encode('utf-8')
    tmp = path.with_name(path.name+'.'+os.urandom(6).hex()+'.part')
    with tmp.open('xb') as f:
        f.write(b)
    try:
        if tmp.read_bytes()!=b:
            raise IOError("check")
        for attempt in range(8):
            try:
                if new:
                    # Atomic no-clobber on Windows, never replace existing subtitles.
                    if os.name != 'nt':
                        os.link(tmp, path)
                    else:
                        tmp.rename(path)
                else:
                    tmp.replace(path)
                break
            except PermissionError:
                if attempt==7: raise
                time.sleep(.035)
    finally:
        tmp.unlink(missing_ok=True)
    if hashlib.sha256(path.read_bytes()).digest()!=hashlib.sha256(b).digest():
        raise IOError("verify")

def clock(ms):
    s, f=divmod(ms,1000)
    m, s=divmod(s,60)
    h, m=divmod(m,60)
    return f'{h:02}:{m:02}:{s:02},{f:03}'

def clean(s):
    return re.sub(r'\s+', ' ', s.translate(str.maketrans('<>{}\\','＜＞｛｝＼'))).strip()

def render(rows, which):
    out=[]
    for i,(a,b,src,ko) in enumerate(rows,1):
        body={'ko':ko,'src':src,'both':src+'\n'+ko}[which]
        out.append(f'{i}\n{clock(a)} --> {clock(b)}\n{body}\n\n')
    return ''.join(out)

def add(rows, a, b, src, ko, limit):
    a=max(0,round(a*1000))
    b=min(limit,round(b*1000))
    if rows:
        last=rows[-1]
        if last[1]>a and SequenceMatcher(None,last[2].casefold(),src.casefold()).ratio()>.81:
            last[1]=max(b,last[1])
            return
        a=max(a,last[1])
    if b-a>=120:
        rows.append([a,b,src,ko])

def blocks(file, track, start, duration):
    import numpy as np, av
    def deny(*args): raise ValueError('external resource')
    # Use only a local file object. Reject playlists and external media references.
    formats='matroska,webm,mov,mp4,m4a,3gp,3g2,mj2,avi,wav,mp3,flac,ogg,mpeg,mpegts,asf,aac'
    with file.open('rb') as f, av.open(f,io_open=deny,options={'format_whitelist':formats,'protocol_whitelist':'file'}) as media:
        if not media.streams.audio:
            raise ValueError('audio')
        if track<0: stream=media.streams.audio[0]
        else:
            stream=next((s for s in media.streams.audio if s.index==track),None)
            if stream is None: raise ValueError('track')
        base=(media.start_time or 0)/av.time_base
        if start>2:
            media.seek(int((base+start-1.8)*av.time_base),backward=True)
        conv=av.AudioResampler(format='s16',layout='mono',rate=RATE)
        def pcm():
            for frame in media.decode(stream):
                yield from conv.resample(frame)
            yield from conv.resample(None)
        it=iter(pcm())
        pending=None
        t0=start
        end0=min(duration,start+10)
        next_sample=round(start*RATE)
        while t0<duration-.01:
            left=round(t0*RATE)
            right=round(min(duration,end0+1.6)*RATE)
            if t0==start:
                data=np.zeros(right-left,dtype=np.float32)
            else:
                prior=data
                data=np.zeros(right-left,dtype=np.float32)
                n=min(len(prior),len(data),prev_right-left)
                if n: data[:n]=prior[-n:]
            while True:
                if pending is None:
                    frame=next(it,None)
                    if frame is None: break
                    pos=round((float(frame.pts*frame.time_base)-base)*RATE) if frame.pts is not None else next_sample
                    samples=frame.to_ndarray().reshape(-1)
                    pending=(pos,samples)
                    next_sample=pos+len(samples)
                pos,samples=pending
                if pos>=right:break
                lo=max(0,left-pos)
                hi=min(len(samples),right-pos)
                if hi>lo:data[pos+lo-left:pos+hi-left]=samples[lo:hi]/32768.
                if next_sample>right:
                    pending=(right,samples[hi:]);break
                pending=None
            yield t0,end0,data
            prev_right=right
            if end0>=duration-.01:break
            t0,end0=end0-1.6,min(duration,end0+18)

def phonetic():
    import pykakasi
    converter=pykakasi.kakasi()
    kana='アイウエオカキクケコガギグゲゴサシスセソザジズゼゾタチツテトダヂヅデドナニヌネノハヒフヘホバビブベボパピプペポマミムメモヤユヨラリルレロワヲン'
    hangul='아이우에오카키쿠케코가기구게고사시스세소자지즈제조타치츠테토다지즈데도나니누네노하히후헤호바비부베보파피푸페포마미무메모야유요라리루레로와오ㄴ'
    lookup=dict(zip(kana,hangul))
    def trans(text):
        def name(m):
            if m[1] in ('皆','皆々','奥','客','医者','店員','父','母','兄','姉','爺','婆','子','子供','赤','隣','旦那','神','運転手','友達','患者','学生','看護師','先生'):
                return m[0]
            reading=''.join(x['kana'] for x in converter.convert(m[1]))
            if not all(c in lookup for c in reading):return m[0]
            out=''
            for c in reading:
                if c=='ン' and out and (ord(out[-1])-44032)%28==0:
                    out=out[:-1]+chr(ord(out[-1])+4)
                else:out+=lookup[c]
            return out+(' 씨' if m[2]=='さん' else ' 님')
        return re.sub(r'([一-龥]{2,4})(さん|様)',name,text)
    def reading(text):
        text=text.translate(str.maketrans('一二三四五六七八九〇','1234567890'))
        return ''.join(x['hira'] for x in converter.convert(re.sub(r'[^\w]','',text)))
    return trans,reading

def models(cfg,quality,lang):
    import sherpa_onnx
    from llama_cpp import Llama
    sv=ROOT/'models'/'sense'
    sense=sherpa_onnx.OfflineRecognizer.from_sense_voice(model=str(sv/'model.int8.onnx'),
             tokens=str(sv/'tokens.txt'),language=lang,num_threads=3,use_itn=True)
    asr=None
    if quality:
        from faster_whisper import WhisperModel
        asr=WhisperModel(cfg['quality'],device='cpu',compute_type='int8',
                         cpu_threads=min(os.cpu_count() or 4,6),local_files_only=True)
    names,reading=phonetic() if lang=='ja' else (lambda x:x,lambda s:re.sub(r'[^\w]','',s.casefold()))
    llm=Llama(model_path=str(ROOT/'models/study-q4.gguf'),n_threads=6,n_ctx=1536,n_batch=256,verbose=False)
    terms=[]
    table=Path(__file__).with_name('terms.tsv')
    if table.exists():
        for entry in table.read_text('utf-8-sig').splitlines():
            cols=entry.split('\t')
            if len(cols)==3 and cols[0]==lang and 0<len(cols[1])<=40 and re.fullmatch('[가-힣 ]{1,25}',cols[2]):
                terms.append((cols[1],cols[2]))
                if len(terms)>=200:break
    def translate(text):
        prompt=names(text)
        chat=[dict(role='system',content='당신은 전문 영상 자막 번역가입니다. 일본어나 영어 대사를 자연스러운 한국어 구어체로 번역하세요. 이미 한글로 적힌 인명은 그대로 유지하고 시제, 부정, 수치, 주어와 목적어를 바꾸지 마세요. 공손한 말투는 해요체를 사용하세요. 해설이나 원문 없이 한국어 번역 한 줄만 출력하세요.'),
           dict(role='user',content='스즈키 씨が私に本をくれました。'),
           dict(role='assistant',content='스즈키 씨가 저에게 책을 줬어요.'),
           dict(role='user',content='先週はたくさん歩きました。'),
           dict(role='assistant',content='지난주에는 많이 걸었어요.'),
           dict(role='user',content=prompt)]
        if lang=='en':
            chat=[dict(role='system',content='Translate the English dialogue to a natural Korean movie subtitle. Use common Korean words for ordinary nouns, polite conversational Korean for requests. Keep questions, negation, tense, and numbers. Return only one Korean translation.'),
                  dict(role='user',content='Could you show me the bus stop?'),
                  dict(role='assistant',content='버스 정류장이 어디인지 알려 주시겠어요?'),
                  dict(role='user',content=prompt)]
        matches=[(k,v) for k,v in terms if (k in text if lang=='ja' else re.search(r'\b'+re.escape(k)+r'\b',text,re.I))]
        matches=sorted(matches,key=lambda pair:-len(pair[0]))[:4]
        if matches:
            chat[0]['content']+='\nRequired glossary: '+', '.join(k+' = '+v for k,v in matches)
        if lang=='ja' and (len(text)>36 or re.search(r'^[一-龥](さん|様)',text)):
            return '[번역 확인 필요]'
        choice=llm.create_chat_completion(messages=chat,temperature=0,max_tokens=112)['choices'][0]
        line=clean(choice['message']['content'] or '').strip('"')
        past_ending=lang=='ja' and re.search(r'ました[。！! ]*$',text)
        has_past=any('가'<=c<='힣' and (ord(c)-0xac00)%28==20 for c in line)
        if past_ending and not has_past:
            chat=[dict(role='system',content='Translate from Japanese to Korean. Use the PAST TENSE, polite form. Output only Korean.'),
                  dict(role='user',content='昨日は三時間働きました。'),dict(role='assistant',content='어제는 세 시간 일했어요.'),
                  dict(role='user',content=prompt)]
            choice=llm.create_chat_completion(messages=chat,temperature=0,max_tokens=112)['choices'][0]
            line=clean(choice['message']['content'] or '').strip('"')
            has_past=any('가'<=c<='힣' and (ord(c)-0xac00)%28==20 for c in line)
        if (choice['finish_reason']!='stop' or len(line)>115 or not re.search('[가-힣]',line)
           or (past_ending and not has_past)
           or any(v.replace(' ','') not in line.replace(' ','') for _,v in matches)
           or re.search('[ぁ-んァ-ヶ一-龥]',line) or any(s not in line for s in re.findall(r'([가-힣]+) (?:씨|님)',prompt))):
            return '[번역 확인 필요]'
        return line
    def listen(audio):
        stream=sense.create_stream()
        stream.accept_waveform(RATE,audio)
        sense.decode_stream(stream)
        src=clean(stream.result.text)
        unclear=not src or len(src)>120
        if asr is not None:
            parts,_=asr.transcribe(audio,language=lang,beam_size=4,word_timestamps=False,
                condition_on_previous_text=False,no_speech_threshold=.55)
            parts=list(parts)
            other=clean(' '.join(s.text for s in parts))
            x,y=reading(src),reading(other)
            ratio=SequenceMatcher(None,x,y).ratio()
            unclear=(unclear or not x or not y or ratio<(.955 if lang=='ja' else .90) or
                any(s.avg_logprob<-.84 or s.no_speech_prob>.7 or s.compression_ratio>2.35 for s in parts))
            if other and not unclear and len(y)>=len(x):src=other
        if not src or (lang=='ja' and not re.search('[ぁ-んァ-ヶ一-龥]',src)) or (lang=='en' and not re.search('[a-zA-Z]',src)):
            unclear=True
        return src or '[청취 불명]',('[청취 불명]' if unclear else translate(src))
    return listen

def by_voice(audio,offset,cursor,end,duration):
    from faster_whisper.vad import get_speech_timestamps, VadOptions
    spans=get_speech_timestamps(audio,VadOptions(min_silence_duration_ms=410,
        min_speech_duration_ms=160,speech_pad_ms=120,max_speech_duration_s=9))
    prev=0
    for span in spans:
        lead=max(prev,span['start']-7200)
        prev=span['end']
        start=offset+span['start']/RATE
        stop=offset+span['end']/RATE
        if stop<=cursor+.06 or (end<duration and (start>=end or (start>end-1.25 and stop>end+.35))):
            continue
        piece=audio[lead:span['end']+1900]
        yield max(offset+lead/RATE,start-.18),stop,piece

def publish(file, rows, lang, stat):
    if file.stat().st_size!=stat.st_size or file.stat().st_mtime_ns!=stat.st_mtime_ns:
        raise ValueError("changed")
    targets=[file.with_suffix('.srt'),file.with_suffix('.'+lang+'.srt')]
    if any(p.exists() for p in targets):raise FileExistsError()
    # Each file is an independent exclusive creation.
    for dest,key in zip(targets,['ko','src']):
        write(dest,render(rows,key),new=True)
        if dest.read_text(encoding='utf8').count(' --> ')!=len(rows):raise IOError("cues")

def run(a, status):
    begin=time.perf_counter()
    if not math.isfinite(a.duration) or not 0<a.duration<=86400 or not 0<=a.start<a.duration:
        raise ValueError("time")
    if not re.match(r'^[A-Za-z]:[\\/]',a.file) or ':' in a.file[2:]:raise ValueError('path')
    file=Path(a.file)
    if not file.is_file() or str(file.resolve()).startswith('\\\\'):raise ValueError("path")
    before=file.stat()
    if a.save and (a.start or file.with_suffix('.srt').exists() or file.with_suffix('.'+a.lang+'.srt').exists()):
        raise FileExistsError()
    cfg=json.loads((ROOT/'study.json').read_text(encoding='utf-8-sig'))
    listen=None
    rows=[]
    low=0
    cursor=a.start
    for offset,end,audio in blocks(file,a.track,a.start,a.duration):
        n=len(rows)
        for start,stop,piece in by_voice(audio,offset,cursor,end,a.duration):
            if rows and stop<=rows[-1][1]/1000+.2: continue
            if listen is None: listen=models(cfg,a.save,a.lang)
            text,ko=listen(piece)
            add(rows,start,max(start+.38,stop),text,ko,round(a.duration*1000))
            if len(rows)>n and ko.startswith('['):low+=1
        if len(rows)>n:
            write(ROOT/(a.job+'.src.srt'),render(rows,'src'))
            write(ROOT/(a.job+'.ko.srt'),render(rows,'ko'))
        cursor=end
        status('progress',end,len(rows),low)
        if sys.stdout is not None:print(round(time.perf_counter()-begin,2),round(end,2),len(rows),low,flush=True)
    if not rows:raise ValueError('silent')
    if a.save:publish(file,rows,a.lang,before)
    status('saved' if a.save else 'done',a.duration,len(rows),low)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('file')
    parser.add_argument('job')
    parser.add_argument('lang',choices=['ja','en'])
    parser.add_argument('duration',type=float)
    parser.add_argument('track',type=int)
    parser.add_argument('start',type=float)
    parser.add_argument('--save',action='store_true')
    a=parser.parse_args()
    if not re.fullmatch('study-[0-9-]{3,60}',a.job):sys.exit(2)
    def status(state,end=0,n=0,low=0):
        write(ROOT/(a.job+'.json'),json.dumps(dict(state=state,end=end,count=n,low=low)))
    try:run(a,status)
    except Exception as ex:
        msg=str(ex)
        reason='exists' if isinstance(ex,FileExistsError) else msg if msg in ('silent','changed','audio','track','time','path') else 'error'
        status(reason)
        print(type(ex).__name__,file=sys.stderr)
        sys.exit(1)


