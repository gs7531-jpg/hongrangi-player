"""Small deterministic tests for speculative verification. No model is loaded."""
def run(ok):
    from ja_conversation import Reading, DialogueReader
    import ja_quick as q
    from unittest.mock import patch
    from types import SimpleNamespace
    import numpy as np
    a='先に予定をかくみんしてくれる'
    b='先に予定を確認してくれる'
    ok(q.useful(a) and q.hint(a,b,'kana_word')==b,'corroboration before correction')
    for t in ('今予定を確認してくれる','先に名前を確認してくれる','先に予定を確認してくれない','先に予定を確認してもらった','先に予定を確認してくれた','先に予定を確認してくれるよ'):
        ok(not q.hint(a,t,'kana_word'),'do not alter second concept '+t)
    for t in ('5人の子供が話した','佐藤さんが来ました','これは貸しました','貸したのは私です','本人が望んでいない','三千円かかります','締め切りは明日って','勝手に決めないで'):
        ok(not q.hint(t,t,''),'sensitive confirmation stays on standard path '+t)
    tail='そんな話はありませんでした'
    ok(not q.hint(tail,'絶対間違いない、それは間違えないよ'+tail,''),'no unsafe extension')
    ok(q.hint('もうねそれだよ','絶対間違いないよ。それは間違えないよ、もうねそれだよ。','')=='絶対間違いないよそれは間違いないよもうねそれだよ','spelling variation on repeated predicate')
    ok(not q.hint('もうねそれだよ','絶対間違えないよ。それは間違えないよ、もうねそれだよ。',''),'not two homophones')
    for t in ('そうですね、これ面白いですね。','明日もう少し早く出よう'):
        target=q.hint(t,t,'')
        ok(target and q.verify(Reading(t,-.034,.15,2.45),target,2.88),'exact whole utterance '+t)
    for t,s,i,j in [(b,-.101,.05,2.1),(b,.27,.02,2.4),(b,-.01,.8,2.44),(b,-.01,.07,1.15),
                    (b,-.01,.07,3.10),(a,-.01,.0,2.3),(b+'ね',-.02,.3,2.1),('しない',-.01,.0,2.3)]:
        ok(not q.verify(Reading(t,s,i,j),b,2.8),'weak, different or truncated')
    class Simple:
        def __init__(self):self.n=0
        def decode(self,x):
            self.n+=1
            text=b if x[5]==0 else '違う文章を聞きました'
            return SimpleNamespace(text=text,tokens=[text[:5],text[5:]],ys_log_probs=[-.01,-.01],timestamps=[.12,2.35])
    with (patch('ja_listen.mb',return_value=8000),patch('ja_conversation.mark'),patch('ja_pending.mark'),
          patch.dict('os.environ',{'TEUREUM_DIALOGUE_ASR':'1','TEUREUM_FAST_CONFIRM':'1'})):
        for changed in (False,True):
            unit=Simple()
            owner=DialogueReader('local',False)
            x=np.zeros(44800,dtype='float32')
            with patch.object(q,'load',return_value=unit),patch.object(owner,'once',return_value='canonical') as standard:
                try:
                    owner.prime(a,x)
                    if changed:x[5]=1e-5
                    ask=owner.consult(x,a,'kana_word',b)
                    answer=ask.result(timeout=4)
                    if changed:
                        ok(answer=='canonical' and standard.call_count==1 and unit.n==2,'single-sample mismatch forces fresh decode')
                    else:ok(answer and answer.text==b and unit.n==1 and not standard.called,'early decode reused on exactly matching pcm')
                finally:owner.close()
                ok(owner.mapped is None and owner.early is None and owner.decoder is None,'no retained waveform')
        for error in (MemoryError(),ImportError(),RuntimeError()):
            owner=DialogueReader('local',False)
            with patch.object(q,'load',side_effect=error),patch.object(owner,'once',return_value='canonical') as standard:
                try:
                    t=owner.consult(x,a,'kana_word',b)
                    ok(t.result(timeout=4)=='canonical' and standard.call_count==1,'optional reader failure is recoverable')
                finally:owner.close()
        for precise,off in ((True,'1'),(False,'0')):
            owner=DialogueReader('local',precise)
            with patch.dict('os.environ',{'TEUREUM_FAST_CONFIRM':off}),patch.object(q,'load') as called,patch.object(owner,'once',return_value='standard'):
                try:
                    owner.prime(a,x)
                    z=owner.consult(x,a,'kana_word',b)
                    ok((z if precise else z.result(timeout=4))=='standard' and not called.called,'full save and manual bypass use normal path')
                finally:owner.close()
