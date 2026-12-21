"""No window, network, user's videos, or change to an existing subtitle."""
import os,json
from pathlib import Path

def run(ok):
    if os.name!='nt':return
    from tempfile import TemporaryDirectory
    from unittest.mock import patch
    from ja_revision import (edit,reviewed,source_id,join,render,parse,clock,
            output,selected,needs,children,encode,current,offer,main,sha)
    from captions import write
    def rejects(cb,msg):
        try:cb()
        except (OSError,ValueError):ok(True,msg)
        else:ok(False,msg)
    rows=[[260,1280,'もう行くの？','벌써 가?'],[1300,3970,'【聞き取り不明】明日帰る','[청취 불명]'],
          [4010,6120,'待って。\n一緒に行こう。','기다려.\n같이 가자.'],[9500,10000,'本当？','정말?']]
    original=[render(rows,x).encode() for x in ('src','ko')]
    ok(parse(original[0],10)[2][2]=='待って。\n一緒に行こう。','two source lines')
    ok(join(*original,10)==rows,'canonical')
    for at,j in [(0,0),(.75,0),(1.28,0),(1.295,1),(1.30,1),(4.2,2),(9.5,3),(10.,3)]:
        ok(selected(rows,at)==j,'selection '+str(at))
    for at in (7.8,float('nan'),float('inf'),-1,14):
        rejects(lambda:selected(rows,at),'no cue here')
    for other in [original[1].replace(b'970',b'980'),original[1][1:],original[1].replace(b'260',b'999'),
                  original[1].replace(b'280',b'470'),b'bad',b'\xff',original[1]+original[1]]:
        rejects(lambda:join(original[0],other,10.),'bad pair')
    with TemporaryDirectory(prefix='captions-review-') as d:
        root=Path(d)
        media=root/'우리 수업 (A).mp4'
        media.write_bytes(b'K'*237000)
        identity=source_id(media,10.)
        job='study-9-90-1'
        source=root/(job+'.src.srt');ko=root/(job+'.ko.srt');status=root/(job+'.json')
        copies=[media.with_suffix('.srt'),media.with_suffix('.ja.srt')]
        for path,data in zip(copies,original[::-1]):path.write_bytes(data)
        def load(items=rows,n=0,state='done'):
            for path,k in ((source,'src'),(ko,'ko')):write(path,render(items,k))
            write(status,json.dumps({'state':state,'count':len(items),'media':identity,'device':{'revision':n}}))
        def offer_new(value,n=0,at=2.):return edit(media,10.,job,n,at,lambda box:value,root)
        changes=dict(source='明日は帰れない。',translation='내일은 돌아갈 수 없어.')
        load(state='progress')
        rejects(lambda:offer_new(changes),'work in progress')
        load()
        rejects(lambda:current(media,10.,'..\\..\\',0,2.,root),'invalid job')
        ok(offer_new(None)['state']=='cancelled' and not output(media).exists(),'cancel creates nothing')
        ok(offer_new(dict(source=rows[1][2],translation=rows[1][3]))['state']=='same','no change')
        rejects(lambda:offer_new(dict(source=rows[1][2],translation='내일 집에 가.')),'do not confirm a guess silently')
        for field,sample in [('source',''),('translation',''),('translation','a'),('source','가나다라'),
                             ('source','\\pos(1,2)'),('source','<b>今</b>'),('translation','가\n나\n다'),
                             ('translation','집에 -->'),('translation','집에\u202e'),('translation','가'*261),
                             ('source','ね'*221),('translation','가\n\n나'),('translation','태그{\\an3}')]:
            rejects(lambda:offer_new(dict(changes,**{field:sample})),'invalid '+field)
        ok(not output(media).exists(),'validation leaves no intermediate')
        def concurrent(source_row):
            write(source,render(rows,'src').replace('明日','明後日'))
            return changes
        rejects(lambda:edit(media,10.,job,0,2.,concurrent,root),'active pair changed')
        ok(len(children(media))==0,'no partial')
        load(state='saved')
        with patch.object(Path,'rename',side_effect=PermissionError('reserved')):
            rejects(lambda:offer_new(changes),'busy storage')
        ok(not list(output(media).iterdir()),'empty after failure')
        result=offer_new(changes)
        after,m=reviewed(media,10.)
        ok(result=={'state':'updated','edition':1,'index':2,'at':1300},'correct position')
        ok(m['focus']==2 and m['edition']==1 and len(after)==4 and not any(map(needs,after)),'review marks')
        ok(after[1][2:]==list(changes.values()) and after[:1]+after[2:]==rows[:1]+rows[2:],'only selected caption')
        ok([r[:2] for r in after]==[r[:2] for r in rows],'timing unchanged')
        ok([p.read_bytes() for p in copies]==original[::-1] and source.read_bytes()==original[0] and ko.read_bytes()==original[1],'originals intact')
        rejects(lambda:offer_new(changes),'newer edit present')
        first=output(media)/'000001'
        files={f:sha(f.read_bytes()) for f in first.iterdir()}
        ok(len(files)==3,'two SRTs and checks')
        load(after,1)
        next_version=offer_new(dict(source=after[2][2],translation='잠깐.\n같이 가자.'),1,5.)
        last,m=reviewed(media,10.)
        ok(next_version['edition']==2 and last[1]==after[1] and last[2][3]=='잠깐.\n같이 가자.','continue editing')
        ok(files=={f:sha(f.read_bytes()) for f in first.iterdir()},'first snapshot intact')
        load(last,2)
        for seconds in (10.1,9.0):
            rejects(lambda:reviewed(media,seconds),'reject drifted duration')
        with media.open('r+b') as f:
            f.seek(116000);f.write(b'A')
        old=media.stat()
        os.utime(media,ns=(old.st_atime_ns,identity['mtime']))
        rejects(lambda:reviewed(media,10.),'middle media changed, same size and mtime')
        media.write_bytes(b'K'*237000)
        os.utime(media,ns=(old.st_atime_ns,identity['mtime']))
        ok(reviewed(media,10.)[0]==last,'restore original identity')
        folder=output(media)/'000002'
        for item in folder.iterdir():
            content=item.read_bytes()
            item.write_bytes(b'changed')
            rejects(lambda:reviewed(media,10.),'reject changed '+item.suffix)
            item.write_bytes(content)
        ok(len(children(media))==2,'unchanged history')
        ok(main(['!'])['state']=='review','no external data in error')
