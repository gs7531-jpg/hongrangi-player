"""Read explicitly named local Japanese text tracks without executing styles.
SRT, WebVTT, ASS and SSA in a single, bounded, non-overlapping dialogue lane.
No URLs, scripts, font attachments, external resources or cue positions are used.
"""
import re
SUFFIXES=tuple('.'+lang+'.'+kind for lang in ('ja','jpn') for kind in ('srt','vtt','ass','ssa'))
MAX_BYTES=4*1024*1024
MAX_CUES=20000

def matches(movie):
    """Even a broken link is a conflict, never a cue to silently switch tracks."""
    paths=[movie.with_suffix(suffix) for suffix in SUFFIXES]
    return [p for p in paths if p.exists() or p.is_symlink()]

def source(movie):
    choices=matches(movie)
    if len(choices)!=1:raise ValueError('srt')
    p=choices[0]
    if (p.is_symlink() or not p.is_file() or p.resolve().parent!=movie.resolve().parent or
        p.stat().st_size>MAX_BYTES):raise ValueError('srt')
    with p.open('rb') as f:data=f.read(MAX_BYTES+1)
    if not data or len(data)>MAX_BYTES:raise ValueError('srt')
    return p,data

def decode(path,data):
    if not (0<len(data)<=MAX_BYTES):raise ValueError('srt')
    japanese=path.name.lower().endswith(SUFFIXES)
    try:
        if japanese and path.suffix.lower()!='.vtt' and data[:2] in (b'\xff\xfe',b'\xfe\xff'):
            text=data.decode('utf-16')
        else:text=data.decode('utf-8-sig')
    except UnicodeError:
        # Only Japanese-labelled legacy files are eligible for CP932.
        # Require lossless bytes, kana evidence and no private glyphs.
        if (not japanese or path.suffix.lower()=='.vtt' or
                data.startswith((b'\xef\xbb\xbf',b'\xff\xfe',b'\xfe\xff'))):raise ValueError('srt') from None
        try:
            text=data.decode('cp932')
            if (text.encode('cp932')!=data or len(re.findall('[ぁ-ゖァ-ヶ]',text))<4
                or re.search('[\ue000-\uf8ff\uff61-\uff9f]',text)):raise ValueError('srt')
        except UnicodeError:raise ValueError('srt') from None
    if re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069\ufffd]',text):raise ValueError('srt')
    return text.replace('\r\n','\n').replace('\r','\n').strip()

def stamp(s,kind):
    if kind=='vtt':
        z=re.fullmatch(r'(?:(\d{2}):)?([0-5]\d):([0-5]\d)\.(\d{3})',s,re.ASCII)
    elif kind=='ass':
        z=re.fullmatch(r'(\d{1,2}):([0-5]\d):([0-5]\d)\.(\d{2})',s,re.ASCII)
    else:raise ValueError('srt')
    if not z:raise ValueError('srt')
    h,m,sec,part=map(int,z.groups('0'))
    return ((h*60+m)*60+sec)*1000+part*(10 if kind=='ass' else 1)

def mark_turns(lines):
    # Cues may change speakers mid-line or wrap one voice over several
    # lines. Only explicit, named voices can introduce new turns.
    raw='\n'.join(lines).strip()
    if not re.search(r'</?v(?:[.\s>]|$)',raw):return lines
    voices=list(re.finditer(r'<v(?:\.[^\s<>]{1,20})?[ \t]+([^<>\n]{1,48})>',raw))
    if not voices or voices[0].start()!=0 or len(voices)>16:raise ValueError('srt')
    turns=[]
    for i,v in enumerate(voices):
        who=v[1].strip()
        body=raw[v.end():voices[i+1].start() if i+1<len(voices) else len(raw)].strip()
        if body.endswith('</v>'):body=body[:-4].strip()
        if (not who or not body or re.search(r'</?v(?:[.\s>]|$)',body)
                or not re.sub(r'<[^<>]*>','',body).strip()):raise ValueError('srt')
        body=' '.join(x.strip() for x in body.splitlines())
        if turns and turns[-1][0]==who:turns[-1][1]+=' '+body
        else:turns.append([who,body])
    if len(turns)>2:raise ValueError('overlap')
    if len(turns)==1:return [turns[0][1]]
    return ['– '+re.sub(r'^[-－–—―]\s*','',s) for _,s in turns]

def validate_encoding(src,data,rows):
    """Require actual subtitle text, never metadata, for legacy decodes."""
    if src.suffix.lower()!='.vtt' and not data.startswith((b'\xff\xfe',b'\xfe\xff')):
        try:data.decode('utf-8')
        except UnicodeError:
            if sum(len(re.findall('[ぁ-ゖァ-ヶ]',row[2])) for row in rows)<4:
                raise ValueError('srt')
    return rows

def vtt(raw):
    blocks=re.split(r'\n[ \t]*\n+',raw)
    top=blocks[0].splitlines()
    if not top or not re.fullmatch(r'WEBVTT(?:[ \t][^\n]*)?',top[0]):raise ValueError('srt')
    if any('-->' in t or 'X-TIMESTAMP-MAP' in t.upper() for t in top):raise ValueError('srt_time')
    begun=False
    for block in blocks[1:]:
        if not block.strip():continue
        if len(block)>65536:raise ValueError('srt')
        lines=block.strip().splitlines()
        first=lines[0].strip()
        if re.match(r'^NOTE(?:[ \t]|$)',first):
            if '-->' in block:raise ValueError('srt')
            continue
        if not begun and first in ('STYLE','REGION'):
            if '-->' in block:raise ValueError('srt')
            continue
        if len(block)>4096:raise ValueError('srt')
        if '-->' not in first:lines=lines[1:]
        if len(lines)<2 or any('-->' in s for s in lines[1:]):raise ValueError('srt')
        pts=re.fullmatch(r'(\S+)[ \t]+-->[ \t]+(\S+)(?:[ \t]+(.+))?',lines[0].strip())
        if not pts or '-->' in (pts[3] or ''):raise ValueError('srt')
        if pts[3] and not all(re.fullmatch(r'(?:vertical|line|position|size|align|region):[^<>\s]{1,80}',tag)
                              for tag in pts[3].split()):raise ValueError('srt')
        start,end=(stamp(pts[key],'vtt') for key in (1,2))
        if any('<script' in s.lower() or '<style' in s.lower() for s in lines[1:]):raise ValueError('srt')
        begun=True
        yield start,end,mark_turns(lines[1:])

def ass(raw):
    # Parse by the declared Format. Last field must contain text, since
    # that is the only field permitted to include unescaped commas.
    section=''
    format_=None
    for line in raw.split('\n'):
        line=line.strip()
        if not line or line.startswith(';'):continue
        if len(line)>65536:raise ValueError('srt')
        if re.fullmatch(r'\[[^\[\]]{1,96}\]',line):
            section=line.lower()
            if section=='[events]':format_=None
            continue
        name,colon,rest=line.partition(':')
        name=name.strip().lower()
        if section=='[script info]' and name=='timer':
            if not re.fullmatch(r'100(?:[.,]0+)?',rest.strip()):raise ValueError('srt_time')
        if section!='[events]':continue
        if not colon:raise ValueError('srt')
        if name=='format':
            spec=[s.strip().casefold() for s in rest.split(',')]
            if (not 3<=len(spec)<=20 or
                not all(s in spec for s in ('start','end','text')) or
                len(set(spec))!=len(spec) or '' in spec or spec[-1]!='text'):raise ValueError('srt')
            format_=spec
            continue
        if name=='comment':continue
        if name!='dialogue' or not format_ or len(line)>8192:raise ValueError('srt')
        cells=rest.lstrip().split(',',len(format_)-1)
        if len(cells)!=len(format_):raise ValueError('srt')
        row={k:v.strip() for k,v in zip(format_,cells,strict=True)}
        if row.get('effect'):raise ValueError('no_text')
        start,end=stamp(row['start'],'ass'),stamp(row['end'],'ass')
        text=row['text']
        if not text or len(text)>4096 or re.search(r'\\p\s*[+\-]?0*[1-9]',text,re.I):raise ValueError('no_text')
        text=re.sub(r'\{[^{}\n]{0,1024}\}','',text)
        if not text.strip() or '{' in text or '}' in text:raise ValueError('no_text')
        yield start,end,re.split(r'\\[nN]',text.replace(r'\h',' '))

def read(path,raw,start,duration,saving,limit,clean):
    kind=path.suffix.lower()
    if kind not in ('.vtt','.ass','.ssa'):raise ValueError('srt')
    parser=vtt if kind=='.vtt' else ass
    maximum=round(duration*1000)
    last=0
    out=[]
    for i,(a,b,lines) in enumerate(parser(raw)):
        if i>=MAX_CUES or b<=a or a<0:raise ValueError('srt')
        if a<last:raise ValueError('overlap')
        last=b
        if saving and b>maximum:raise ValueError('srt_time')
        text=clean(lines)
        if not text or len(text)>limit:raise ValueError('srt')
        if b<=start*1000 or a>=maximum:continue
        out.append((a,min(maximum,b),text))
    if not out:raise ValueError('srt')
    return out
