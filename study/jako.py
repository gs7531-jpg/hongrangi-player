"""Offline Japanese to Korean, pinned quantized encoder/decoder and UniDic."""
import sys, unicodedata, re, os
from pathlib import Path
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer, models

class Translator:
    def __init__(self, root):
        sys.path.insert(0,str(root/'study2-lib'))
        from fugashi import GenericTagger
        d=root/'models'/'ja-ko-68c1'
        self.tag=GenericTagger(f'-r "{d}/dic/mecabrc" -d "{d}/dic"')
        self.wp=Tokenizer(models.WordPiece.from_file(str(d/'vocab.txt'),unk_token='[UNK]'))
        self.ko=Tokenizer.from_file(str(d/'tokenizer.json'))
        o=ort.SessionOptions()
        o.intra_op_num_threads=4
        o.graph_optimization_level=ort.GraphOptimizationLevel.ORT_DISABLE_ALL
        o.add_session_config_entry('session.disable_prepacking','1')
        o.inter_op_num_threads=1
        o.add_session_config_entry('session.intra_op.allow_spinning','0')
        def model(name):
            return ort.InferenceSession(str(d/(name+'.onnx')),o,providers=['CPUExecutionProvider'])
        self.enc=model('encoder_model')
        self.dec=model('decoder_model_merged')
        self.keys=[x.name for x in self.dec.get_inputs() if x.name.startswith('past_key_values.')]
    def generate(self, text):
        words=[w.surface for w in self.tag(unicodedata.normalize('NFKC',text))]
        wp=self.wp
        ids=[wp.token_to_id('[CLS]')]+wp.encode(words,is_pretokenized=True,add_special_tokens=False).ids+[wp.token_to_id('[SEP]')]
        x=np.array([ids],np.int64)
        enc=self.enc.run(None,dict(input_ids=x,attention_mask=np.ones_like(x)))[0]
        past=[np.empty((1,12,0,64),np.float32)]*len(self.keys)
        out=[]
        token=1
        for k in range(min(104,len(text)*3+12)):
            data=dict(input_ids=np.array([[token]],np.int64),encoder_hidden_states=enc,use_cache_branch=np.array([k>0]))
            data.update(zip(self.keys,past))
            scores,*past=self.dec.run(None,data)
            token=int(scores[0,-1].argmax())
            if token==1:
                return self.ko.decode(out,skip_special_tokens=True).replace('▁',' ').strip()
            out.append(token)
        return ''

    def translate(self,src,terms):
        # 〜に貸してもらう is borrowing. A literal sequential translation
        # frequently reverses the roles. Preserve tense and politeness.
        text=re.sub(r'貸して(?:もら|貰)い(ます|ました|ません)',r'借り\1',src)
        text=re.sub(r'貸して(?:もら|貰)った',r'借りた',text)
        text=re.sub(r'貸して(?:もら|貰)う(?=[。！？、]|$)','借りる',text)
        # Japanese homophones: only normalize a reading in a constrained
        # semantic context. Keep the recognized source visible for review.
        text=re.sub(r'暑い(?=お?(?:湯|茶|紅茶|緑茶|コーヒー|スープ|ミルク|飲み物|料理))','熱い',text)
        text=re.sub(r'((?:靴下|靴|服|上着|コート|シャツ|セーター|ズボン|帽子|ジャケット|下着|サンダル|ブーツ)を)抜(きま|い[ただて]|く)',r'\1脱\2',text)
        if '熱いお茶' in text:text=text.replace('熱いお茶','熱々のお茶')
        # Normalize katakana adverbs using the UniDic lemma only when
        # kana agree exactly. Do not rewrite katakana names or loan nouns.
        def adverb(m):
            parts=list(self.tag(m[0]))
            if len(parts)==1 and len(parts[0].feature)>7 and parts[0].feature[0]=='副詞':
                lemma=parts[0].feature[7]
                if lemma==''.join(chr(ord(c)-96) for c in m[0]):return lemma
            return m[0]
        text=re.sub(r'[ァ-ヶ]{3,}',adverb,text)
        line=self.generate(text)
        if re.search(r'熱(い|々の)(?:お茶|紅茶|緑茶|コーヒー|スープ)',text):
            line=line.replace('더운 차','뜨거운 차').replace('더운 커피','뜨거운 커피')
        if 'を脱' in text and '뽑' in line:return '[번역 확인 필요]'
        def kana(m):
            return '' if m[1] in src else m[0]
        line=re.sub(r'\(([ぁ-んァ-ヶー一-龥]+)\)',kana,line)
        # Do not split native honorifics such as 선생님.
        line=re.sub(r'([가-힣])씨(?=은|는|의|가|이|을|를|께|에게|한테|도|와|과|[,.!?\s]|$)',r'\1 씨',line) if 'さん' in src else line
        if '作文' in src:
            line=re.sub('글쓰기를 (읽|보|봤|봐|썼|쓰)',r'작문을 \1',line)
        line=line.strip().strip('"')
        # Only accept a completed translation. Flag omissions instead of
        # guessing a number, negation or a recipient.
        if not line or len(line)>140 or not re.search('[가-힣]',line) or re.search(r'[ぁ-んァ-ヶ一-龥]|(.{5,})\1\1',line):
            return '[번역 확인 필요]'
        def nums(t):
            return sorted(re.findall(r'\d+(?:\.\d+)?',unicodedata.normalize('NFKC',t).replace(',','')))
        if nums(src) and nums(src)!=nums(line):return '[수치 확인 필요]'
        if any(k in src and v.replace(' ','') not in line.replace(' ','') for k,v in terms):
            return '[용어 확인 필요]'
        if re.search('ません|なかった|ない[。？！?!]*$',src) and not re.search('없|않|못|안 |아니|아닌|마세|말아|말고|마요|말라|마십|불가|금지|안돼|아닙|아냐',line):
            return '[부정 표현 확인 필요]'
        if '貸してもら' in src and re.search('빌려 ?[주줬준줄줘]',line):
            return '[번역 확인 필요]'
        if re.search(r'(ました|でした)[。！! ]*$',src) and not any('가'<=c<='힣' and (ord(c)-0xac00)%28==20 for c in line):
            return '[시제 확인 필요]'
        return re.sub(r'(몇)(시|분|초|명|개|권|층|살)',r'\1 \2',line)

def make_listener(root, cfg, quality, terms, phonetic, clean):
    import sherpa_onnx
    from concurrent.futures import ThreadPoolExecutor
    from difflib import SequenceMatcher
    sv=root/'models'/'sense'
    with ThreadPoolExecutor(max_workers=1) as pool:
        mt=pool.submit(Translator,root)
        sense=sherpa_onnx.OfflineRecognizer.from_sense_voice(model=str(sv/'model.int8.onnx'),
            tokens=str(sv/'tokens.txt'),language='ja',num_threads=3,use_itn=True)
        tr=mt.result()
    if quality:
        from faster_whisper import WhisperModel
        asr=WhisperModel(cfg['quality'],device='cpu',compute_type='int8',
            cpu_threads=min(os.cpu_count() or 4,6),local_files_only=True)
        reading=phonetic()

    small=None
    def independently(pcm):
        nonlocal small
        d=Path.home()/'.cache/huggingface/hub/models--Systran--faster-whisper-small/snapshots/536b0662742c02347bc0e980a01041f333bce120'
        if not all((d/file).is_file() for file in ('model.bin','tokenizer.json','config.json','vocabulary.txt')):return ''
        if small is None:
            from faster_whisper import WhisperModel
            small=WhisperModel(str(d),device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True)
        parts=list(small.transcribe(pcm,language='ja',beam_size=4,condition_on_previous_text=False)[0])
        if any(s.avg_logprob<-.6 or s.no_speech_prob>.6 or s.compression_ratio>2.35 for s in parts):return ''
        return normalize(clean(''.join(s.text for s in parts)))

    def canon(s):return re.sub(r'[、。！？,.?!\s]','',s)
    def agree(a,b):return SequenceMatcher(None,canon(a),canon(b)).ratio()

    def hear(pcm):
        stream=sense.create_stream()
        stream.accept_waveform(16000,pcm)
        sense.decode_stream(stream)
        return clean(stream.result.text)
    def normalize(s):
        return re.sub(r'(?<=[ぁ-んァ-ヶ一-龥ー\d])\s+(?=[ぁ-んァ-ヶ一-龥ー\d])','',s)
    def sound(s):
        # Same readings can be spelled with kana or kanji. Limit this
        # normalization to checks against a separate ASR pass.
        return ''.join(w.feature[9] if len(w.feature)>9 and w.feature[9]!='*'
                       else w.surface for w in tr.tag(canon(s)))
    def verify(spans, audio, offset):
        # Decode neighbouring lines together. Assign each word once using
        # acoustic overlap, never just the order of ASR segments.
        left=max(0,round((spans[0][0]-offset-.32)*16000))
        right=round((spans[-1][1]-offset+.2)*16000)
        parts,_=asr.transcribe(audio[left:right],language='ja',beam_size=3,
            condition_on_previous_text=False,word_timestamps=True,no_speech_threshold=.55,
            initial_prompt='、'.join(k for k,_ in terms)[:100] or None)
        words=[[] for _ in spans]
        for s in parts:
            if s.avg_logprob<-.84 or s.no_speech_prob>.7 or s.compression_ratio>2.35:continue
            for w in s.words or ():
                a,b=offset+left/16000+w.start,offset+left/16000+w.end
                scores=[min(b,y)-max(a,x) for x,y,_ in spans]
                i=max(range(len(spans)),key=scores.__getitem__)
                if scores[i]>=-.18:words[i].append(w.word)
        return [normalize(clean(''.join(ws))) for ws in words]

    first=True
    def batch(spans,audio,offset):
        nonlocal first
        # Bound utterance groups below Whisper's 30 second context.
        while spans:
            n=1
            while n<len(spans) and spans[n][1]-spans[0][0]<24:n+=1
            group,spans=spans[:n],spans[n:]
            second=verify(group,audio,offset) if quality else ['']*n
            for (_,_,pcm),other in zip(group,second):
                raw=hear(pcm)
                src=normalize(raw)
                low=False
                def varied(rate):
                    wave=np.interp(np.arange(0,len(pcm)-1,rate),np.arange(len(pcm)),pcm).astype(np.float32)
                    return normalize(hear(wave))
                # A short word error can invert the whole sense. Request a
                # tie-break only on actual disagreement between nearby rates.
                supported=False
                if len(src)<=14 and len(pcm)>12000:
                    slower=varied(.97)
                    if (canon(slower)!=canon(src) and agree(src,slower)>=.75
                        and re.findall(r'\d+',slower)==re.findall(r'\d+',src)
                        and re.findall('ない|ません|なかった',slower)==re.findall('ない|ません|なかった',src)
                        and canon(slower)==canon(varied(1.03))):
                        src=slower
                        supported=True
                unstable=False
                if raw.count(' ')>=4 or len(src)>26:
                    alt=normalize(hear(np.pad(pcm,(4000,4000))))
                    unstable=canon(src)!=canon(alt) and not supported
                if quality:
                    a,b=reading(src),reading(other)
                    score=SequenceMatcher(None,a,b).ratio()
                    if not a or not b or re.findall(r'\d+',a)!=re.findall(r'\d+',b):
                        low=True
                    elif score<.90:
                        if score>=.68 and canon(independently(pcm))==canon(other):src=other
                        else:low=True
                    elif bool(re.search('ない|ません|なかった',src))!=bool(re.search('ない|ません|なかった',other)):
                        low=True
                    elif unstable or len(src)>34:
                        third=independently(pcm)
                        if third and agree(third,other)>=.94 and agree(third,src)>=.90:
                            # Prefer the independent pass only if its transcript is
                            # confirmed by the contextual pass, ignoring punctuation.
                            if canon(third)==canon(other) or sound(third)==sound(other):src=other
                            else:low=True
                        elif unstable:low=True
                        else:src=other
                    else:
                        src=other
                elif unstable:
                    # Keep the first cue fast. Recheck later disputed lines
                    # without prompting the alternate recognizer.
                    third=independently(pcm) if not first and len(src)>25 and raw.count(' ')<4 else ''
                    if (third and agree(sound(third),sound(src))>.96 and agree(third,src)>.89
                        and not any(re.search('[一-龥]',src[i:j]) and re.search('[一-龥]',third[k:l])
                            for op,i,j,k,l in SequenceMatcher(None,src,third).get_opcodes() if op=='replace')
                        and re.findall(r'\d+',third)==re.findall(r'\d+',src)
                        and re.findall('ない|ません|なかった',third)==re.findall('ない|ません|なかった',src)):
                        src=third
                    else:low=True
                first=False
                # Direct object followed by an intransitive verb can signal a
                # homophone. Don't silently turn it into a transitive action.
                if re.search(r'を(?:傷つく|壊れる|閉まる|消える|落ちる|始まる|決まる)(?:だけ|[。、！？]|$)',src):
                    low=True
                if not src or len(src)>120 or not re.search('[ぁ-んァ-ヶ一-龥]',src):low=True
                if low:
                    yield src or '[청취 불명]','[청취 불명]'
                    continue
                ko=clean(tr.translate(src,terms))
                if ko=='[번역 확인 필요]':
                    # Offer a glossary hint separately; never substitute a guess
                    # in either transcript or present it as a verified sentence.
                    hints=set()
                    for token in re.findall('[ァ-ヶー]{4,}',src):
                        for key,value in terms:
                            nodes=list(tr.tag(key))
                            if not all(len(node.feature)>9 for node in nodes):continue
                            kana=''.join(node.feature[9] for node in nodes)
                            if len(kana)>=4 and agree(kana,token)>=.75 and key not in src:
                                hints.add(value)
                    if len(hints)==1:ko='[청취 불명] 단어 후보 · '+hints.pop()
                yield src,ko
    return batch
