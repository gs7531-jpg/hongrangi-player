"""Local regression tests for subtitle timing, failure modes and JA->KO."""
from pathlib import Path
import sys,tempfile,hashlib,runpy
d=Path(__file__).resolve().parent
sys.path.insert(0,str(d))
from captions import sidecar,ROOT
from jako import Translator
with tempfile.TemporaryDirectory() as tmp:
    f=Path(tmp)/'学習 [1].mp4'
    f.write_bytes(b'fixture')
    ja=f.with_suffix('.ja.srt')
    t='1\r\n00:00:00,123 --> 00:00:01,050\r\n<i>こんにちは。</i>\r\n\r\n2\r\n00:00:02,000 --> 00:00:04,200\r\nありがとう。\r\n'
    ja.write_text(t,encoding='utf-8-sig',newline='')
    raw=ja.read_bytes()
    assert sidecar(f,0,4)==[(123,1050,'こんにちは。'),(2000,4000,'ありがとう。')]
    assert sidecar(f,1.2,6)==[(2000,4200,'ありがとう。')]
    assert raw==ja.read_bytes()
    def bad():
        try:sidecar(f,0,6)
        except ValueError as e:assert str(e)=='srt'
        else:raise ValueError('accepted unsafe subtitle')
    jp=f.with_suffix('.jpn.srt')
    jp.write_bytes(raw)
    bad()
    ja.unlink()
    assert len(sidecar(f,0,6))==2
    for data in (b'',b'\xff',raw.replace(b'02,000',b'01,000'),raw.replace(b'02,000',b'65,000'),raw.replace(b'-->',b'->'),b'x'*4194305):
        jp.write_bytes(data)
        bad()
    jp.unlink()
    bad()
    print('PASS sidecar selection, source preservation, invalid and overlapping timings')
m=Translator(ROOT)
for s in ['姉に自転車を貸してもらいました。','弟にお金を貸しました。','予約はしていません。','午後3時に会いましょう。','私には弟が二人います。','お名前は何ですか？','忘れないでください。','もうコーヒーを飲みましたか。','この電車は京都には止まりません。']:
    print(s,m.translate(s,[]))
m.generate=lambda t:'오후 4시에 만나겠습니다.'
assert m.translate('午後3時に会いましょう。',[]).startswith('[수치')
m.generate=lambda t:'갑니다.'
assert m.translate('行きません。',[]).startswith('[부정')
assert m.translate('行きました。',[]).startswith('[시제')
assert m.translate('地下鉄に行く。',[('地下鉄','지하철')]).startswith('[용어')
print('PASS number, negative, past, glossary checks')
