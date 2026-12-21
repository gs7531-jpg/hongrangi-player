"""No player, network, models or private media are needed for these checks."""
def run(ok):
    from pathlib import Path
    import tempfile
    import captions as c
    import ja_sources as js
    def bad(fn,tag,reason=None):
        try:fn()
        except ValueError as e:ok(not reason or str(e)==reason,tag+' / '+str(e))
        else:ok(False,tag)
    vtt="""WEBVTT - QA

NOTE authored data

STYLE
::cue { color: white }

first
00:00.253 --> 00:02.999 line:20% align:start
<v A>明日は<ruby>学校<rt>がっこう</rt></ruby>ですか？</v><v.green B>はい。</v>

00:00:03.000 --> 00:00:03.900 position:45%,line-left
<i>気を</i>
つけてね。
"""
    ass=r"""[Script Info]
Title: テストデータ
Timer: 100.0000
[V4+ Styles]
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Comment: 0,0:00:00.00,0:00:12.00,Default,,0,0,0,,ignored
Dialogue: 0,0:00:00.25,0:00:02.99,Default,A,0,0,0,,{\an8\i1}明日は,学校に{\i0}\N行きません。
Dialogue: 0,0:00:03.00,0:00:03.90,Default,,0,0,0,,- 本当？\N- はい。
"""
    ssa=ass.replace('Layer','Marked').replace('Dialogue: 0,','Dialogue: Marked=0,')
    srt='1\n00:00:00,250 --> 00:00:02,990\n気をつけてください。\n\n2\n00:00:03,000 --> 00:00:03,900\nはい。\n'
    ko='1\n00:00:00,253 --> 00:00:02,999\n– 내일 학교 가요?\n– 네.\n\n2\n00:00:03,000 --> 00:00:03,900\n조심해.\n'
    A='– 明日は学校ですか？\n– はい。'
    B='– 本当？\n– はい。'
    with tempfile.TemporaryDirectory(prefix='study-source-') as folder:
        film=Path(folder)/'demo.1.mkv'
        film.write_bytes(b'unit')
        k=film.with_suffix('.srt')
        k.write_text(ko,encoding='utf-8')
        bad(lambda:js.source(film),'Korean alone is not a source')
        def take(src,content,encoding='utf8'):
            return c.sidecar(film,0,4,(film.with_suffix(src),content.encode(encoding)))
        for src in ('.ja.vtt','.jpn.vtt'):
            p=film.with_suffix(src)
            raw=vtt.replace('\n','\r\n').encode('utf-8-sig')
            p.write_bytes(raw)
            ok(js.source(film)==(p,raw),'only named source')
            ok(c.sidecar(film,0,4)==[(253,2999,A),(3000,3900,'気を つけてね。')],'WebVTT exact time, voices, ruby')
            ok(c.sidecar(film,2.999,3.700)==[(3000,3700,'気を つけてね。')],'seek preserves time')
            ok(c.read_pair(film,4)[0][0:3]==[253,2999,A],'display saved bilingual tracks')
            ok(p.read_bytes()==raw and k.read_bytes().decode().splitlines()==ko.splitlines(),'preserved bytes')
            bad(lambda:c.sidecar(film,0,3,(p,raw)),'no saving past end','srt_time')
            other=film.with_suffix('.ja.srt')
            other.write_text(srt,encoding='utf-8')
            bad(lambda:js.source(film),'ambiguous track')
            other.unlink()
            p.unlink()
        for src,f in (('.ja.ass',ass),('.jpn.ssa',ssa)):
            for enc in ('utf-8','utf-8-sig','utf-16','cp932'):
                rows=take(src,f,enc)
                ok(rows==[(250,2990,'明日は,学校に 行きません。'),(3000,3900,B)],'ASS/SSA '+enc+' exact')
        for enc in ('utf-8','utf-8-sig','utf-16','cp932'):
            out=take('.jpn.srt',srt,enc)
            ok(out==[(250,2990,'気をつけてください。'),(3000,3900,'はい。')],'SRT '+enc)
            ok(c.sidecar(film,3,4,(film.with_suffix('.ja.srt'),srt.encode(enc)))==out[1:],'seek into two kana '+enc)
        for a,b in [('WEBVTT','WEBVTT\nX-TIMESTAMP-MAP=LOCAL:00:00.000,MPEGTS:900000'),
                ('WEBVTT','bad'),('WEBVTT','WEBVTT --> malformed'),('03.000','02.998'),('00.253','60.253'),
                ('02.999','00.253'),('00.253','00,253'),('00.253','00.25'),('03.900','03.001 -->'),
                ('<i>','<script>'),('line:20%','track:file'),('つけ','&#8238;つけ'),
                ('<v A>','<v >'),('はい。','はい。</v><v C>はい。'),('はい。',''),('明日','\x00')]:
            bad(lambda:take('.ja.vtt',vtt.replace(a,b)),'bad VTT '+repr(a)+' '+repr(b))
        bad(lambda:take('.ja.vtt',vtt,'cp932'),'VTT must be UTF-8')
        bad(lambda:take('.ja.vtt',vtt,'utf-16'),'VTT UTF-16')
        bad(lambda:take('.srt',srt,'cp932'),'no guessing unlabelled encodings')
        for a,b in [('100.0000','101.0000'),('00.25','00.250'),('00.25','60.25'),('02.99','03.01'),
                ('Format:',';Format:'),('Effect, Text','Text, Effect'),('Layer','Start'),
                ('{\\an8','{\\p1'),('{\\an8','{\\p 01'),(',,{',',Banner;0;1;1,{'),('[Events]','[Fonts]'),
                ('Dialogue:','Picture:'),('{\\an8','{bad{\\an8')]:
            bad(lambda:take('.ja.ass',ass.replace(a,b)),'bad ASS '+a+' '+b)
        bad(lambda:take('.ja.ass',ass.replace('行きません。','東京').replace('明日は,学校に','福岡').replace('はい。','今日'),'cp932'),'no guessing from metadata')
        bad(lambda:js.decode(film.with_suffix('.ja.srt'),b'\xef\xbb\xbf\x81'),'malformed utf8')
        bad(lambda:js.decode(film.with_suffix('.ja.srt'),b''),'empty')
        bad(lambda:js.decode(film.with_suffix('.ja.ass'),b' '*(js.MAX_BYTES+1)),'max bytes')
        ok(c.sidecar_text(js.mark_turns(['<v A>あの、','行こうよ。</v>','<v B>うん。']))=='– あの、 行こうよ。\n– うん。','wrapped turns')
        ok(c.sidecar_text(js.mark_turns(['<v A>あの、</v>','<v A>行こうよ。']))=='あの、 行こうよ。','same speaker')
        ok(c.sidecar_text(['来週も','行きます。'])=='来週も 行きます。','no invented speaker')
