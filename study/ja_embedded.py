"""Stream internal Japanese text subtitles as millisecond cues, without OCR,
decoding audio/video or creating an extracted subtitle file."""
import re

ACCEPT={'ass','ssa','subrip','srt','mov_text'}
def language(tag):
    return (tag or 'und').strip().lower().replace('_','-').split('-')[0] or 'und'

def choose(streams,selected):
    supported=[x for x in streams if x.codec_context.name in ACCEPT]
    choices=[x for x in supported if language(x.metadata.get('language')) in ('ja','jpn')]
    for x in choices:
        if x.index==selected:return x
    if len(choices)==1:return choices[0]
    if choices:raise ValueError('choose_sub')
    explicit=next((x for x in supported if x.index==selected),None)
    if explicit is not None and language(explicit.metadata.get('language')) in ('und','unk'):
        return explicit
    if streams:raise ValueError('no_text')
    raise ValueError('srt')

def decode_packets(media,stream,clean,start,duration,saving):
    base=(media.start_time or 0)/1_000_000
    if start>30:
        # Leave a margin for an already visible subtitle. A non-seekable
        # local container can still be read from its beginning.
        try:media.seek(max(0,round((base+start-24)*1_000_000)),backward=True)
        except (ValueError,OSError):pass
    maximum=round(duration*1000)
    prev=-1
    count=0
    for packet in media.demux(stream):
        if not packet.size:continue
        if packet.size>65536:raise ValueError('no_text')
        if packet.pts is None or packet.duration is None or packet.duration<=0:raise ValueError('srt_time')
        a=round((float(packet.pts*packet.time_base)-base)*1000)
        b=round((float((packet.pts+packet.duration)*packet.time_base)-base)*1000)
        if b<=start*1000:continue
        # mov_text may contain an explicit blank/clear sample in the gaps.
        raw=[]
        for sub in packet.decode():
            buf=getattr(sub,'dialogue',None) or getattr(sub,'text',None) or b''
            if isinstance(buf,bytes):buf=buf.decode('utf-8')
            if '\ufffd' in buf or re.search(r'\\p[1-9]',buf):raise ValueError('no_text')
            raw.extend(buf.replace('\\N','\n').replace('\\n','\n').replace('\\h',' ').splitlines())
        if not raw:continue
        text=clean(raw)
        if not text:continue
        if len(text)>120:raise ValueError('no_text')
        if saving and (a<0 or b>maximum):raise ValueError('srt_time')
        if a>=maximum:break
        a,b=max(0,a),min(b,maximum)
        if a<prev:raise ValueError('overlap')
        if b<=a:raise ValueError('srt_time')
        prev=b
        count+=1
        if count>20000:raise ValueError('no_text')
        yield a,b,text

def source(file,selected,start,duration,saving,clean):
    import av
    def deny(*args):raise ValueError('path')
    opts={'format_whitelist':'matroska,webm,mov,mp4,m4a,3gp,3g2,mj2','protocol_whitelist':'file'}
    try:
        with file.open('rb') as fp,av.open(fp,io_open=deny,options=opts) as media:
            stream=choose(media.streams.subtitles,selected)
            lines=decode_packets(media,stream,clean,start,duration,saving)
            # When an untagged track was selected, require evidence of
            # Japanese before making any subtitles available.
            unknown=language(stream.metadata.get('language')) not in ('ja','jpn')
            prefix=[]
            for line in lines:
                prefix.append(line)
                if not unknown or re.search('[ぁ-ゖァ-ヶ]',line[2]):break
                if len(prefix)==6:raise ValueError('no_text')
            else:raise ValueError('no_text')
            yield from prefix
            yield from lines
    except (av.error.FFmpegError,UnicodeError):raise ValueError('no_text') from None

def horizon(lines,duration):
    it=iter(lines)
    current=next(it,None)
    if current is None:raise ValueError('srt')
    for following in it:
        yield current,following[0]/1000
        current=following
    yield current,duration
