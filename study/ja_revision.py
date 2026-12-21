"""One-cue Japanese/Korean corrections, with immutable version directories.

A correction always starts from a finished display pair. Never replace the
audio, the Japanese or Korean original, or a previous reviewed pair. Input
is a private UTF-8 pipe. No text is placed on the command line or in a log.
"""
from pathlib import Path
import sys,os,hashlib,math,re,json,stat,subprocess
if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parent))
from captions import clock,render,needs_review,ROOT
LIMIT=8*1024*1024
FOLDER='.틀음교정'
FORMAT='teureum-ko-ja-v1'
REV=re.compile(r'[0-9]{6}')
BAD=re.compile(r'[\x00-\x09\x0b-\x1f\x7f-\x9f\u200b\u2028-\u202e\u2066-\u2069\ufeff\ufffd<>{}\\]|-->')
STAMP=re.compile(r'(\d{2}):([0-5]\d):([0-5]\d),(\d{3})')

def sha(x):return hashlib.sha256(x).hexdigest()
def require(value,reason='review'):
    if not value:raise ValueError(reason)

def plain(path,folder=False):
    info=path.lstat()
    require(not info.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT and
            (stat.S_ISDIR(info.st_mode) if folder else stat.S_ISREG(info.st_mode)),'changed')
    return info

def source_id(media,duration):
    require(os.name=='nt' and re.match(r'^[a-zA-Z]:[\\/]',str(media)) and ':' not in str(media)[2:]
            and not str(media.resolve(strict=True)).startswith('\\\\') and 0<duration<=86400)
    original=plain(media)
    size=original.st_size
    require(size>0)
    h=hashlib.sha256()
    with media.open('rb') as f:
        for offset in sorted(set([0,max(0,(size-65536)//2),max(0,size-65536)])):
            f.seek(offset)
            h.update(f.read(min(size,65536)))
    now=plain(media)
    require((original.st_mtime_ns,size,original.st_ino)==(now.st_mtime_ns,now.st_size,now.st_ino),'changed')
    return dict(bytes=size,mtime=now.st_mtime_ns,edges=h.hexdigest(),milliseconds=round(duration*1000))

def fetch(path,limit=LIMIT):
    n=plain(path).st_size
    require(0<n<=limit)
    with path.open('rb') as stream:data=stream.read(limit+1)
    require(len(data)==n,'changed')
    return data

def stamp(s):
    m=STAMP.fullmatch(s)
    require(m)
    h,m,s,z=map(int,m.groups())
    return ((h*60+m)*60+s)*1000+z

def parse(body,duration):
    s=body.decode('utf-8-sig').replace('\r\n','\n')
    require(s.strip() and '\r' not in s)
    rows=[]
    for i,block in enumerate(s.strip('\n').split('\n\n'),1):
        head,*text=block.split('\n')
        require(head==str(i) and 2<=len(text)<=7 and len(rows)<120000)
        span=text[0].split(' --> ')
        require(len(span)==2)
        a,b=map(stamp,span)
        require(a<b<=round(duration*1000)+1 and (not rows or a>=rows[-1][1]))
        cue='\n'.join(text[1:])
        require(cue.strip() and len(cue)<=1200 and not BAD.search(cue))
        rows.append([a,b,cue])
    return rows

def join(ja,ko,duration):
    a,b=parse(ja,duration),parse(ko,duration)
    require(len(a)==len(b) and all(x[:2]==y[:2] for x,y in zip(a,b)),'changed')
    return [[at,end,t,y[2]] for (at,end,t),y in zip(a,b)]

def output(media):return media.with_name(media.name+FOLDER)
def children(media,create=False):
    base=output(media)
    if not os.path.lexists(base):
        if not create:return ()
        base.mkdir()
    plain(base,True)
    require(base.resolve(strict=True).parent==media.resolve(strict=True).parent,'changed')
    dirs=[]
    for entry in base.iterdir():
        if REV.fullmatch(entry.name):
            plain(entry,True)
            dirs.append(entry)
        else:require(re.fullmatch(r'\.new-[0-9a-f]{24}',entry.name),'changed')
        require(len(dirs)<100000)
    result=tuple(sorted(dirs))
    require(all(x.name==f'{i:06d}' for i,x in enumerate(result,1)),'changed')
    return result
def read_folder(media,duration,path,version,signature):
    meta=json.loads(fetch(path/'review.json',8192).decode('utf8'))
    require(isinstance(meta,dict) and meta.get('format')==FORMAT and meta.get('edition')==version
       and meta.get('media')==signature,'changed')
    s=fetch(path/(media.stem+'.ja.srt'))
    k=fetch(path/(media.stem+'.srt'))
    require((sha(s),sha(k))==(meta.get('source'),meta.get('translation')),'changed')
    rows=join(s,k,duration)
    require(len(rows)==meta.get('count') and 1<=meta.get('focus',0)<=len(rows),'changed')
    return rows,meta
def reviewed(media,duration):
    version=children(media)
    require(version,'no_review')
    identity=source_id(media,duration)
    value=read_folder(media,duration,version[-1],len(version),identity)
    require(children(media)==version and identity==source_id(media,duration),'changed')
    return value
def needs(row):
    return bool(needs_review(row[3]) or row[2].startswith(('【聞き取り不明】','【数値要確認】','【意味要確認】')))

def selected(rows,where):
    import bisect
    require(0<=where and math.isfinite(where))
    at=round(where*1000)
    j=bisect.bisect_right([o[0] for o in rows],at)-1
    if 0<=j and rows[j][0]<=at<rows[j][1]:return j
    left=at-rows[j][1] if j>=0 else math.inf
    right=rows[j+1][0]-at if j+1<len(rows) else math.inf
    require(min(left,right)<=1450,'move')
    return j if left<right else j+1

def current(media,duration,job,edition,where,root=ROOT):
    require(re.fullmatch('study-[0-9-]{3,60}',job) and type(edition)==int and 0<=edition<100000)
    status=json.loads(fetch(root/(job+'.json'),LIMIT).decode('utf8'))
    require(isinstance(status,dict) and status.get('state') in ('saved','done'),'unfinished')
    files=tuple(root/(job+ext) for ext in ('.src.srt','.ko.srt'))
    data=tuple(fetch(path) for path in files)
    rows=join(*data,duration)
    require(len(rows)==status.get('count') and (status.get('device',{}).get('revision') or 0)==edition,'changed')
    basis=source_id(media,duration)
    require(basis==status.get('media'),'changed')
    dirs=children(media)
    require(edition==len(dirs),'newer')
    if edition:
        latest,meta=read_folder(media,duration,dirs[-1],edition,basis)
        require(rows==latest,'changed')
    index=selected(rows,where)
    return rows,index,basis,tuple(map(sha,data))

def checked(previous,new,limit):
    require(type(new)==str)
    if new==previous:return new
    clean='\n'.join(z.strip() for z in new.strip().replace('\r\n','\n').split('\n'))
    require(0<len(clean)<=limit and clean.count('\n')<=1 and '\n\n' not in clean and not BAD.search(clean),'content')
    return clean
def encode(rows,index,values,duration):
    a,b,s,k=rows[index]
    require(isinstance(values,dict) and set(values)=={'source','translation'},'content')
    src=checked(s,values['source'],220)
    ko=checked(k,values['translation'],260)
    if src==s and ko==k:return
    if src!=s:require(re.search(r'[ぁ-んァ-ヶ一-龯々ーa-zA-Z0-9０-９]',src),'content')
    if ko!=k:require(re.search('[가-힣]',ko),'content')
    require(not (ko!=k and needs_review(k) and not needs_review(ko) and src==s and
      src.startswith(('【聞き取り不明】','【数値要確認】','【意味要確認】'))),'unclear')
    out=rows.copy()
    out[index]=[a,b,src,ko]
    ja,kr=[render(out,x).encode('utf8') for x in ('src','ko')]
    require(max(len(ja),len(kr))<=LIMIT and join(ja,kr,duration)==out,'changed')
    return out,ja,kr

def commit(media,duration,edition,base,sig,index,encoded,validate):
    after,ja,ko=encoded
    new=edition+1
    meta=dict(format=FORMAT,edition=new,count=len(after),focus=index+1,
              media=base,parent=list(sig),source=sha(ja),translation=sha(ko))
    payload={media.stem+'.ja.srt':ja,media.stem+'.srt':ko,'review.json':
             (json.dumps(meta,ensure_ascii=False,sort_keys=True)+'\n').encode('utf8')}
    versions=children(media,True)
    require(len(versions)==edition,'newer')
    home=output(media)
    target=home/f'{new:06d}'
    prep=home/('.new-'+os.urandom(12).hex())
    require(not os.path.lexists(target),'newer')
    prep.mkdir()
    created=[]
    try:
        plain(prep,True)
        for name,data in payload.items():
            path=prep/name
            with path.open('xb') as f:
                created.append(path)
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            require(fetch(path)==data)
        expect=(after,meta)
        require(read_folder(media,duration,prep,new,base)==expect)
        require(validate() and source_id(media,duration)==base,'changed')
        require(children(media)==versions and not os.path.lexists(target),'newer')
        # Same volume, Windows rename never replaces an existing directory.
        prep.rename(target)
        require(read_folder(media,duration,target,new,base)==expect,'verify')
        return dict(state='updated',edition=new,index=index+1,at=after[index][0])
    finally:
        # Never remove a published version, nor an unfamiliar file.
        if os.path.lexists(prep):
            try:
                plain(home,True);plain(prep,True)
                for path in created:
                    if fetch(path)==payload[path.name]:path.unlink()
                prep.rmdir()
            except (OSError,ValueError):pass

def offer(rows,index):
    a,b,s,k=rows[index]
    why=needs(rows[index])
    return dict(index=index+1,count=len(rows),period=clock(a)[:-1]+' — '+clock(b)[:-1],
        source=s,translation=k,review=why)
def edit(media,duration,job,edition,where,ask,root=ROOT):
    def read():return current(media,duration,job,edition,where,root)
    snapshot=read()
    rows,index,basis,sig=snapshot
    fields=ask(offer(rows,index))
    if fields is None:return dict(state='cancelled')
    values=encode(rows,index,fields,duration)
    if values is None:return dict(state='same')
    return commit(media,duration,edition,basis,sig,index,values,lambda:read()==snapshot)

def show_dialog(value):
    # User action only. Reviewed builds pin the native input dialog.
    ui=Path(__file__).with_name('ReviewPane.exe')
    require(sha(fetch(ui,262144))=='51c771f5d8e8cebca0fe47af666aa936e6a49c8e898d60bdc79a15d593a9a1db','component')
    r=subprocess.run([str(ui),'--caption',str(os.getpid())],input=json.dumps(value,ensure_ascii=False).encode('utf8'),
        stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW,check=False)
    if r.returncode==2:return
    require(r.returncode==0 and len(r.stdout)<=8192,'component')
    return json.loads(r.stdout.decode('utf8-sig'))

def main(args):
    try:
        file,job,duration,edition,when=args
        return edit(Path(file),float(duration),job,int(edition),float(when),show_dialog)
    except (OSError,ValueError,OverflowError,TypeError,IndexError,KeyError,RuntimeError) as ex:
        reason=str(ex)
        return dict(state=reason if reason in ('move','unfinished','no_review','changed','verify','component',
                    'unclear','content','newer') else 'review')
if __name__=='__main__':
    print(json.dumps(main(sys.argv[1:]),separators=(',',':')))
