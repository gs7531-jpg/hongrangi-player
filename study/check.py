"""Offline checks. python -I -B study/check.py [file.srt original.en.srt]"""
from pathlib import Path
from types import SimpleNamespace
import sys,tempfile,runpy,re,hashlib
m=runpy.run_path(str(Path(__file__).with_name('captions.py')))
def cues(file):
    raw=file.read_text('utf-8-sig').strip()
    assert raw, 'Empty subtitle file'
    times=[]
    for n,block in enumerate(re.split(r'\n\n+',raw),1):
        lines=block.splitlines()
        assert len(lines)>=3 and int(lines[0])==n
        pair=lines[1].split(' --> ')
        assert len(pair)==2
        a,b=pair
        assert all(re.fullmatch(r'\d\d:[0-5]\d:[0-5]\d,\d\d\d',v) for v in pair)
        assert a<b and (not times or a>=times[-1][1])
        times.append(pair)
    return times
if __name__=='__main__':
    assert m['clock'](3600001)=='01:00:00,001'
    rows=[]
    for a,b,s in [(.1,1,'a'),(.6,2,'a'),(1.9,4.5,'b')]:
        m['add'](rows,a,b,s,s,4000)
    assert rows==[[100,2000,'a','a'],[2000,4000,'b','b']]
    with tempfile.TemporaryDirectory() as d:
        file=Path(d)/'test.mp4'
        file.write_bytes(b'fixture')
        try:m['publish'](file,rows,'en',SimpleNamespace(st_size=-1))
        except ValueError:pass
        else:raise AssertionError('changed input accepted')
        m['publish'](file,rows,'en',file.stat())
        sub=file.with_suffix('.srt')
        assert cues(sub)==cues(file.with_suffix('.en.srt'))
        sub.write_bytes(b'existing')
        try:m['publish'](file,rows,'en',file.stat())
        except FileExistsError:pass
        else:raise AssertionError('existing subtitle overwritten')
        assert sub.read_bytes()==b'existing'
    if len(sys.argv)>1:
        a,b=map(Path,sys.argv[1:])
        times=cues(a)
        assert times==cues(b)
        print(len(times),'matched intervals')
        for f in (a,b):print(hashlib.sha256(f.read_bytes()).hexdigest())
    print('PASS timing and no-overwrite checks')
