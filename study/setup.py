"""User-invoked only. Windows x64, CPython 3.12, isolated Teureum runtime."""
from pathlib import Path
import sys, os, subprocess, hashlib, json, urllib.request, shutil, platform
root=Path(os.environ["LOCALAPPDATA"])/"Teureum"
sense=root/'models'/'sense'
sv='csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/resolve/2365baeacb507f821a0c8120fcee3d484dba7a07/'
best=root/'models'/'turbo-0a363e'
turbo='mobiuslabsgmbh/faster-whisper-large-v3-turbo/resolve/0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf/'
def fetch(d,name,src,digest):
    d.mkdir(parents=True,exist_ok=True)
    p=d/name
    def check(path):
        with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()==digest
    if p.exists():
        if not check(p):raise RuntimeError('Unverified existing file: '+name)
        return
    print('Downloading',name,flush=True)
    tmp=p.with_suffix(p.suffix+'.'+os.urandom(4).hex()+'.part')
    try:
        with urllib.request.urlopen('https://huggingface.co/'+src,timeout=240) as stream,tmp.open('xb') as out:
            shutil.copyfileobj(stream,out,1024*1024)
        if not check(tmp): raise RuntimeError('Checksum mismatch: '+name)
        tmp.rename(p)
    finally:
        tmp.unlink(missing_ok=True)

def install(full):
    if sys.version_info[:2]!=(3,12) or sys.platform!='win32' or platform.machine().lower() not in ('amd64','x86_64') or sys.maxsize<2**32:
        raise SystemExit('Use CPython 3.12 x64 for Windows.')
    root.mkdir(parents=True,exist_ok=True)
    cfg=root/'study.json'
    py=root/'study-runtime'/'Scripts'/'python.exe'
    if cfg.exists():
        old=json.loads(cfg.read_text('utf-8-sig'))
        if old['python']!=str(py.with_name('pythonw.exe')):raise SystemExit('Existing custom setup preserved.')
        full=full or old.get('full',False)
    if shutil.disk_usage(root).free < (8 if full else 6)*1024**3:
        raise SystemExit('Not enough free space.')
    def invoke(args):
        subprocess.run([str(x) for x in args],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    if not py.exists():invoke([sys.executable,'-I','-m','venv',py.parent.parent])
    dependencies=['faster-whisper==1.2.1','ctranslate2==4.8.5','av==18.1.0','sherpa-onnx==2.0.4',
                  'pykakasi==2.3.0','https://github.com/abetlen/llama-cpp-python/releases/download/v0.3.19/llama_cpp_python-0.3.19-cp312-cp312-win_amd64.whl#sha256=1843b30d90e35296dbd9bd0b2b753b42f0fafa6aec6d2b1c0fff352f801bc89b']
    print('Installing private Python packages from PyPI and upstream wheel.',flush=True)
    invoke([py,'-I','-m','pip','--isolated','--disable-pip-version-check','install','--no-input',
            '--only-binary=:all:','--no-cache-dir']+dependencies)
    invoke([py,'-I','-c','import av, faster_whisper, ctranslate2, sherpa_onnx, llama_cpp, pykakasi'])
    for f,h in {'model.int8.onnx':'c71f0ce00bec95b07744e116345e33d8cbbe08cef896382cf907bf4b51a2cd51',
                'tokens.txt':'f449eb28dc567533d7fa59be34e2abca8784f771850c78a47fb731a31429a1dc'}.items():
        fetch(sense,f,sv+f,h)
    if full:
        for f,h in {'config.json':'b0253ea6c0d3bea6b1e19e91a02acfd3b53f4467362efcb5a3e6b16c9b3a9b7e',
            'model.bin':'e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da',
            'preprocessor_config.json':'7ccc62c6f2765af1f3b46c00c9b5894426835a05021c8b9c01eecb6dfb542711',
            'tokenizer.json':'297b13372ac43916285644fb9687add3cc62ee2a1adb60da3dc25cc94c1871fd',
            'vocabulary.json':'c69260f2ab26d659b7c398f9a2b2b48ed0df16c3b47d7326782fd9cba71690c1'}.items():
            fetch(best,f,turbo+f,h)
    fetch(root/'models','study-q4.gguf','unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/a06e946bb6b655725eafa393f4a9745d460374c9/Qwen3-4B-Instruct-2507-Q4_K_M.gguf','3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597')
    info=dict(quality=str(best) if full else None,python=str(py.with_name('pythonw.exe')),full=full)
    temp=cfg.with_suffix('.'+os.urandom(6).hex()+'.new')
    temp.write_text(json.dumps(info,ensure_ascii=False),encoding='utf8')
    temp.replace(cfg)
    print('Ready. Open Teureum Study and press F11.')

if __name__=='__main__':
    if sys.argv[1:] not in (['--basic'],['--full']):raise SystemExit('Choose --basic or --full. See study/README.md for size and requirements.')
    install(sys.argv[1]=='--full')

