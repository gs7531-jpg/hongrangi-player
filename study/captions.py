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

def render(rows, which, *, speech_ja=False):
    """Keep recognized guesses distinct from authored Japanese subtitles.
    Mark the display copy only. Late checks still compare the original text."""
    labels={'[수치 확인 필요]':'【数値要確認】','[청취 불명]':'【聞き取り不明】','[뜻 확인 필요]':'【意味要確認】'}
    out=[]
    for i,(a,b,src,ko) in enumerate(rows,1):
        if speech_ja and which!='ko' and ko.startswith('['):
            tag=labels.get(ko.split('\n',1)[0],'')
            if tag and not src.startswith(tag):
                src=tag+(src if not src.startswith('[') else '')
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

def blocks(file, track, start, duration, full=False):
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
        end0=min(duration,start+(16 if full else 10))
        next_sample=round(start*RATE)
        while t0<duration-.01:
            left=round(t0*RATE)
            right=round(min(duration,end0+9.5)*RATE)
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
    def reading(text):
        text=text.translate(str.maketrans('一二三四五六七八九〇','1234567890'))
        return ''.join(x['hira'] for x in converter.convert(re.sub(r'[^\w]','',text)))
    return reading

def english_models(cfg,quality):
    lang='en'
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
    reading=lambda s:re.sub(r'[^\w]','',s.casefold())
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
        prompt=text
        chat=[dict(role='system',content='Translate the English dialogue to a natural Korean movie subtitle. Use common Korean words for ordinary nouns, polite conversational Korean for requests. Keep questions, negation, tense, and numbers. Return only one Korean translation.'),
                  dict(role='user',content='Could you show me the bus stop?'),
                  dict(role='assistant',content='버스 정류장이 어디인지 알려 주시겠어요?'),
                  dict(role='user',content=prompt)]
        matches=[(k,v) for k,v in terms if re.search(r'\b'+re.escape(k)+r'\b',text,re.I)]
        matches=sorted(matches,key=lambda pair:-len(pair[0]))[:4]
        if matches:
            chat[0]['content']+='\nRequired glossary: '+', '.join(k+' = '+v for k,v in matches)
        choice=llm.create_chat_completion(messages=chat,temperature=0,max_tokens=112)['choices'][0]
        line=clean(choice['message']['content'] or '').strip('"')
        if (choice['finish_reason']!='stop' or len(line)>115 or not re.search('[가-힣]',line)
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
            unclear=(unclear or not x or not y or ratio<.90 or
                any(s.avg_logprob<-.84 or s.no_speech_prob>.7 or s.compression_ratio>2.35 for s in parts))
            if other and not unclear and len(y)>=len(x):src=other
        if not src or not re.search('[a-zA-Z]',src):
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
        if stop<=cursor+.06 or (end<duration and (start>=end)):
            continue
        piece=audio[lead:span['end']+1900]
        yield max(offset+lead/RATE,start-.18),stop,piece

def publish(file, rows, lang, stat):
    if file.stat().st_size!=stat.st_size or file.stat().st_mtime_ns!=stat.st_mtime_ns:
        raise ValueError("changed")
    if lang=='ja':
        from ja_sources import matches
        if matches(file):raise FileExistsError()
    targets=[file.with_suffix('.srt'),file.with_suffix('.'+lang+'.srt')]
    if any(p.exists() for p in targets):raise FileExistsError()
    # Each file is an independent exclusive creation.
    for dest,key in zip(targets,['ko','src']):
        write(dest,render(rows,key,speech_ja=lang=='ja'),new=True)
        if dest.read_text(encoding='utf8').count(' --> ')!=len(rows):raise IOError("cues")

def sidecar_source(file):
    from ja_sources import source
    return source(file)

def sidecar_text(lines):
    # Decode ruby once, without appending the reading as extra speech.
    # Keep only an explicit pair of dialogue dashes as a turn boundary.
    # A physical line break alone is usually subtitle wrapping.
    import html
    def row(text):
        text=re.sub(r'<(?:rt|rp)(?:\s[^>]{0,48})?>[^<>]{0,120}</(?:rt|rp)>','',text,flags=re.I)
        text=html.unescape(re.sub(r'<[^<>]{1,60}>|\{[^{}]{1,80}\}','',' '+text))
        text=re.sub(r'[\x00-\x1f\x7f]',' ',text)
        if re.search(r'[\x7f-\x9f\u202a-\u202e\u2066-\u2069\ufffd]',text):raise ValueError('srt')
        return clean(text)
    values=[row(x) for x in lines]
    if len(values)==2 and all(re.match(r'^(?:[-－–—―])\s*[\w「『（(［\[【…♪♫]',t) for t in values):
        # The marker is our own internal delimiter, never interpreter code.
        return '\n'.join('– '+t[1:].lstrip() for t in values)
    return clean(' '.join(values))

def translate_cue(tr,text,start,stop,level):
    from ja_voice import Line
    def one(t):
        from ja_ranges import interval,caption
        terms=getattr(tr,'terms',())
        if t.startswith('【数値要確認】'):
            return caption(t[len('【数値要確認】'):],terms) or '[수치 확인 필요]'
        rough=interval(t,terms)
        if rough:return rough
        for tag,hold in [('【聞き取り不明】','[청취 불명]'),('【意味要確認】','[뜻 확인 필요]')]:
            if t.startswith(tag):return hold
        effect={'笑い':'웃음','笑い声':'웃음소리','笑':'웃음','足音':'발소리','拍手':'박수','音楽':'음악','ドアの音':'문소리',
                'ため息':'한숨','溜息':'한숨','着信音':'전화벨 소리','電話の音':'전화벨 소리','チャイム':'차임벨 소리',
                'ノック':'노크 소리','泣き声':'울음소리','歓声':'환호','雷鳴':'천둥소리','雨音':'빗소리','ざわめき':'웅성거림'}
        found=re.fullmatch(r'[(（［【\[]\s*(.{1,12}?)\s*[)）］】\]]',t)
        if found and found[1] in effect:return '('+effect[found[1]]+')'
        if t in ('♪','♫','♪♪','♪～','♪〜','～♪','〜♪'):return t
        return tr.translate(Line(start,stop,t),level)
    if '\n' in text:
        if not hasattr(tr,'following'):return '\n'.join('– '+one(x[2:]).replace('\n',' ') for x in text.splitlines())
        # These rows contain explicit speaker boundaries. Their neighbors
        # are not a reliable clue for an elided subject.
        try:
            tr.following=''
            parts=[]
            for x in text.splitlines():
                tr.prev=''
                tr.stop=-10
                parts.append('– '+one(x[2:]).replace('\n',' '))
            return '\n'.join(parts)
        finally:
            tr.prev=''
            tr.stop=-10
    return one(text)

def sidecar(file,start,duration,original=None,limit=120):
    src,data=original or sidecar_source(file)
    from ja_sources import decode,read,validate_encoding
    seek=start
    start=0
    raw=data
    data=decode(src,data)
    def select(rows):
        checked=validate_encoding(src,raw,rows)
        kept=[r for r in checked if r[1]>seek*1000]
        if not kept:raise ValueError('srt')
        return kept
    if src.suffix.lower()!='.srt':
        rows=read(src,data,start,duration,bool(original),limit,sidecar_text)
        return select(rows)
    def stamp(v):
        if not re.fullmatch(r'\d{1,2}:[0-5]\d:[0-5]\d[,.]\d{3}',v):raise ValueError('srt')
        h,m,s,ms=map(int,re.split('[:,.]',v))
        return ((h*60+m)*60+s)*1000+ms
    out=[]
    prev=0
    for block in re.split(r'\n[ \t]*\n+',data):
        lines=block.strip().splitlines()
        if len(lines)<3 or not lines[0].isdigit() or len(block)>4096:raise ValueError('srt')
        pair=lines[1].split('-->')
        if len(pair)!=2:raise ValueError('srt')
        a,b=[stamp(x.strip()) for x in pair]
        if a<prev or b<=a:raise ValueError('srt')
        prev=b
        if original and b>round(duration*1000):raise ValueError('srt_time')
        if b<=start*1000 or a>=round(duration*1000):continue
        text=sidecar_text(lines[2:])
        if not text or len(text)>limit:raise ValueError('srt')
        out.append((a,min(b,round(duration*1000)),text))
        if len(out)>20000:raise ValueError('srt')
    if not out:raise ValueError('srt')
    return select(out)

def read_pair(file,duration):
    """Display a matching existing pair only on explicit request.
    Skip model import and never rewrite either original. Fail on drift."""
    src,data=sidecar_source(file)
    ko=file.with_suffix('.srt')
    if ko.is_symlink() or not ko.is_file() or ko.resolve().parent!=file.resolve().parent:
        raise ValueError('pair')
    def read():
        with ko.open('rb') as f:
            value=f.read(4194305)
        if len(value)>4194304:raise ValueError('pair')
        return value
    try:
        translated=read()
        a=sidecar(file,0,duration,(src,data))
        b=sidecar(file,0,duration,(ko,translated),limit=260)
        if len(a)!=len(b) or not any(re.search('[가-힣]',r[2]) for r in b):raise ValueError('pair')
        if read()!=translated or sidecar_source(file)!=(src,data):raise ValueError('changed')
    except ValueError as e:
        if str(e)=='changed':raise
        raise ValueError('pair') from e
    except OSError as e:raise ValueError('pair') from e
    rows=[]
    from ja_dialog import wrap
    for (x,y,t),(m,n,k) in zip(a,b,strict=True):
        if x!=m or y!=n:raise ValueError('pair')
        rows.append([x,y,t,wrap(k)])
    return rows

def needs_review(text):
    return (text.startswith('[') or '[일부 청취 불명]' in text or
            any(t.startswith('– [') for t in text.splitlines()))

def playhead(path,begin,duration):
    """Read a tiny per-run clock from the player. Fall back to monotonic
    wall time on a missing, stale or partially written update."""
    checked=-1.
    last=None
    def sample():
        nonlocal checked,last
        now=time.monotonic()
        if now-checked>=.25:
            checked=now
            last=None
            try:
                age=time.time()-path.stat().st_mtime
                if not -.1<=age<=2.2:return None
                with path.open('rb') as f:b=f.read(97)
                if len(b)>96:return None
                position,speed,paused=map(float,b.split())
                if (not begin-.35<=position<=duration or not .01<=speed<=100
                        or paused not in (0.,1.)):return None
                last=(position,speed,paused,max(0.,age))
            except (FileNotFoundError,ValueError,OSError,OverflowError):return None
        if not last:return None
        pos,rate,paused,age=last
        return pos+(0. if paused else rate*(age+now-checked)),rate
    return sample

def run(a, status):
    begin=time.perf_counter()
    if not math.isfinite(a.duration) or not 0<a.duration<=86400 or not 0<=a.start<a.duration:
        raise ValueError("time")
    if not re.match(r'^[A-Za-z]:[\\/]',a.file) or ':' in a.file[2:]:raise ValueError('path')
    file=Path(a.file)
    if not file.is_file() or str(file.resolve()).startswith('\\\\'):raise ValueError("path")
    before=file.stat()
    if a.lang=='ja':
        # Isolated Python (-I) does not add the script directory. The
        # cached pair also uses the local text wrapper, never the media path.
        library=str(Path(__file__).resolve().parent)
        if library not in sys.path:sys.path.insert(0,library)
        from ja_sources import matches as japanese_sources
    if getattr(a,'reviewed',False) and not getattr(a,'pair',False):raise ValueError('mode')
    if getattr(a,'pair',False):
        if a.save or a.compare or a.sidecar or a.lang!='ja':raise ValueError('mode')
        revised=getattr(a,'reviewed',False)
        if revised:
            from ja_revision import reviewed,needs
            from ja_accel import mark
            rows,details=reviewed(file,a.duration)
            mark('revision',details['edition'])
        else:rows=read_pair(file,a.duration)
        for which in ('src','ko'):
            write(ROOT/(a.job+'.'+which+'.srt'),render(rows,which))
        status('done',a.duration,len(rows),[row[0] for row in rows if (needs(row) if revised else needs_review(row[3]))])
        return
    if a.save:
        if a.start or file.with_suffix('.srt').exists():raise FileExistsError()
        if not a.sidecar and (file.with_suffix('.'+a.lang+'.srt').exists() or
                    (a.lang=='ja' and japanese_sources(file))):raise FileExistsError()
    if a.compare and (a.lang!='ja' or a.save or a.sidecar):raise ValueError('mode')
    thorough=a.save or a.compare
    cfg=json.loads((ROOT/'study.json').read_text(encoding='utf-8-sig'))
    listen=None
    rows=[]
    review=[]
    def record():
        if a.lang=='ja' and len(rows)>1:
            from ja_bridge import adjust
            adjust(rows[-2],rows[-1],terms)
            from ja_register_flow import tail
            tail(rows[-3:],terms)
        ko=rows[-1][-1]
        if needs_review(ko):
            review.append(rows[-1][0])
    cursor=a.start
    published=0
    written=0
    lastflush=0
    if a.lang=='ja':
        if os.name=='nt':
            import ctypes
            ctypes.windll.kernel32.SetErrorMode(0x8003)
        from ja_pipeline import Pipeline,Dialogue
        from ja_voice import detect,Line
        edge=a.start
        terms=[]
        for entry in Path(__file__).with_name('terms.tsv').read_text('utf-8-sig').splitlines():
            parts=entry.split('\t')
            if len(parts)==3 and parts[0]=='ja' and parts[1] and parts[2]:terms.append(parts[1:])
            if len(terms)>=200:break
    def flush(until,corrections=False):
        nonlocal published,lastflush,written
        revised=0
        if listen is not None and a.lang=='ja' and not thorough and listen.revisit.held:
            listen.rec.turns.tick()
            headroom=until>=a.duration or listen.lead(until)>1.25
            if headroom or published:
                revised=listen.revisit.update(rows,0 if headroom else 1)
                if revised:review[:]=[r[0] for r in rows if needs_review(r[-1])]
        if corrections and not revised:return
        if revised or len(rows)>published or (a.save and until>=a.duration and len(rows)>written):
            if a.save and until<a.duration:
                published=len(rows)
                lastflush=time.monotonic()
                status('progress',until,len(rows),review)
                return
            for key in ('src','ko'):
                write(ROOT/(a.job+'.'+key+'.srt'),render(rows,key,speech_ja=a.lang=='ja' and not a.sidecar))
            published=written=len(rows)
            lastflush=time.monotonic()
        status('progress',until,len(rows),review)
    if a.sidecar:
        if a.lang!='ja':raise ValueError('srt')
        import ja_embedded
        internal=(getattr(a,'internal',None) is not None and
            not japanese_sources(file))
        original=None
        if internal:
            lines=ja_embedded.source(file,a.internal,a.start,a.duration,a.save,sidecar_text)
        else:
            original=sidecar_source(file) if a.save else None
            lines=sidecar(file,a.start,a.duration,original)
        tr=Dialogue(ROOT,terms,a.save)
        tr.extra.export=bool(a.save)
        tr.extra.start(False)
        current=playhead(ROOT/(a.job+'.clock'),a.start,a.duration)
        from ja_window import neighbors
        for (start,stop,text),horizon,after in neighbors(lines,a.duration):
            tr.following=after if '\n' not in text else ''
            slack=start/1000-a.start-(time.perf_counter()-begin)
            live=current() if not a.save else None
            if live:slack=(start/1000-live[0])/live[1]
            level=2 if a.save or slack>9. else int(slack>1.8)
            tr.extra.lag=slack
            ko=translate_cue(tr,text,start/1000,stop/1000,level)
            rows.append([start,stop,text,ko])
            record()
            if horizon<a.duration and (not published or time.monotonic()-lastflush>max(.65,len(rows)/900)):
                flush(horizon)
        flush(a.duration)
        if a.save:
            if (before.st_size!=file.stat().st_size or before.st_mtime_ns!=file.stat().st_mtime_ns
                        or internal and japanese_sources(file)
                        or not internal and sidecar_source(file)!=original):raise ValueError('changed')
            write(file.with_suffix('.srt'),render(rows,'ko'),new=True)
        status('saved' if a.save else 'done',a.duration,len(rows),review)
        tr.extra.close()
        return
    if a.save and a.lang=='ja':
        from ja_final import export
        from ja_accel import mark
        rows,review=export(ROOT,cfg,terms,a,file,before,blocks,add,status,needs_review)
        for key in ('src','ko'):
            write(ROOT/(a.job+'.'+key+'.srt'),render(rows,key,speech_ja=a.lang=='ja' and not a.sidecar))
        publish(file,rows,a.lang,before)
        mark('export_pc',100)
        mark('phase','complete')
        status('saved',a.duration,len(rows),review)
        return
    warm=None
    preview_start=None
    if a.lang=='ja' and not thorough:
        from ja_voice import make_k2
        from concurrent.futures import ThreadPoolExecutor
        # The CPU decoder and media prefetch do not depend on each other.
        def load_mt():
            from ja_mt_cache import load as Translator
            return Translator(ROOT)
        from ja_accel import can_listen
        from ja_voice import make_whisper
        from ja_pipeline import available
        pool=ThreadPoolExecutor(max_workers=4)
        warm=(pool.submit(make_k2,ROOT),pool.submit(load_mt))
        from ja_ready import prepare
        ctc=prepare(pool,ROOT,available(),can_listen() and bool(cfg.get('quality')))
        if cfg.get('quality') and available()>4800*1048576 and can_listen():
            warm+=(pool.submit(make_whisper,cfg),)
        pool.shutdown(wait=False)
    for offset,end,audio in blocks(file,a.track,a.start,a.duration,a.lang=='ja'):
        if a.lang=='ja':
            spans=detect(audio,offset,end,a.duration,edge,thorough)
            if spans:
                edge=spans[-1][1]
                if not thorough and not published and spans[0][0]>a.start+2.0:
                    flush(spans[0][0])
                    if preview_start is None:preview_start=time.monotonic()
                if listen is None:
                    listen=Pipeline(ROOT,cfg,thorough,terms,a.start,warm,export=a.save)
                    if preview_start is not None:listen.began=preview_start
                    if not thorough:
                        listen.progress=playhead(ROOT/(a.job+'.clock'),a.start,a.duration)
                        from ja_recheck import live_ready
                        def refresh_live():
                            # A correction may be ready while the next cue
                            # is waiting for a translation. Publish the old
                            # horizon only, never advertise the new cue.
                            if published and published==len(rows) and live_ready(listen):
                                flush(listen.visible_through,True)
                        listen.refresh=refresh_live
                        from ja_recheck import checkpoint
                        listen.rec.refresh=lambda:checkpoint(listen)
                        listen.rec.ctc_warm=ctc
                        listen.rec.turns.prepare(spans,a.start)
                        ctc=None
                    warm=None
                for start,stop,text,ko,horizon in listen.process(spans,audio,offset,end):
                    n=len(rows)
                    add(rows,start,min(max(stop,start+.38),max(horizon,stop)),text,ko,round(a.duration*1000))
                    if len(rows)>n:record()
                    # Until visible, a completed line cannot cover decoder
                    # latency. Flush short leads before waiting on another cue.
                    if (not published or time.monotonic()-lastflush>max(.55,len(rows)/900)
                        or not thorough and listen.lead(horizon)<5.):
                        flush(min(a.duration,horizon))
                        listen.visible_through=min(a.duration,horizon)
            flush(max(end,edge))
            if listen is not None:listen.visible_through=max(end,edge)
            if not a.save and not published and preview_start is None:preview_start=time.monotonic()
            continue
        spans=[s for s in by_voice(audio,offset,cursor,end,a.duration)
               if not rows or s[1]>rows[-1][1]/1000+.2]
        if spans:
            if not a.save and not published and spans[0][0]>a.start+3.5:
                flush(spans[0][0])
            if listen is None:listen=english_models(cfg,a.save)
            results=(listen(p) for _,_,p in spans)
            for i,((start,stop,_),(text,ko)) in enumerate(zip(spans,results,strict=True)):
                n=len(rows)
                add(rows,start,max(start+.38,stop),text,ko,round(a.duration*1000))
                if len(rows)>n:record()
                if i+1<len(spans) and (not published or time.monotonic()-lastflush>.85):
                    flush(spans[i+1][0])
        cursor=end
        flush(max(end,rows[-1][1]/1000 if rows else 0))
    if not rows:raise ValueError('silent')
    if a.save:publish(file,rows,a.lang,before)
    status('saved' if a.save else 'done',a.duration,len(rows),review)
    if a.lang=='ja' and listen is not None:
        if thorough:
            listen.close()
        else:
            # Revisions need not wait for the slowest optional reader.
            from ja_recheck import streaming_finish
            def refresh():
                if listen.revisit.held and listen.revisit.update(rows):
                    review[:]=[r[0] for r in rows if needs_review(r[-1])]
                    for key in ('src','ko'):
                        write(ROOT/(a.job+'.'+key+'.srt'),render(rows,key,speech_ja=True))
                    status('done',a.duration,len(rows),review)
            streaming_finish(listen,refresh)
            # Optional readers can finish without changing the caption count.
            # Publish their final diagnostics too, after releasing their workers.
            status('done',a.duration,len(rows),review)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('file')
    parser.add_argument('job')
    parser.add_argument('lang',choices=['ja','en'])
    parser.add_argument('duration',type=float)
    parser.add_argument('track',type=int)
    parser.add_argument('start',type=float)
    parser.add_argument('--save',action='store_true')
    parser.add_argument('--pair',action='store_true')
    parser.add_argument('--reviewed',action='store_true')
    parser.add_argument('--sidecar',action='store_true')
    parser.add_argument('--compare',action='store_true')
    parser.add_argument('--internal',type=int,help='selected internal subtitle FF index, or -1 for a single Japanese track')
    a=parser.parse_args()
    if not re.fullmatch('study-[0-9-]{3,60}',a.job):sys.exit(2)
    def status(state,end=0,n=0,review=()):
        device={}
        if a.lang=='ja' and 'ja_accel' in sys.modules:
            device=sys.modules['ja_accel'].status()
        stamp={}
        if a.lang=='ja' and (state=='saved' or state=='done' and a.pair):
            try:
                from ja_revision import source_id
                stamp['media']=source_id(Path(a.file),a.duration)
            except (ValueError,ImportError,TypeError,AttributeError,OverflowError,OSError):pass
        write(ROOT/(a.job+'.json'),json.dumps(dict(state=state,end=end,count=n,low=len(review),review=review,device=device,**stamp),
                                               separators=(',',':')))
    try:run(a,status)
    except Exception as ex:
        msg=str(ex)
        reason='exists' if isinstance(ex,FileExistsError) else msg if msg in ('srt','srt_time','silent','changed','audio','track','time','path','no_text','choose_sub','overlap','pair','review','no_review') else 'error'
        status(reason)
        print(type(ex).__name__,file=sys.stderr)
        sys.exit(1)


