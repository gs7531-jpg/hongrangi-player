# 말소리를 대사와 단어 시각으로 바꾼다. 이 PC 안에서만 돈다. 한 줄에 JSON 하나씩 쓴다.
import sys,json
def out(**k): print(json.dumps(k,ensure_ascii=False),flush=True)
def main():
    model,wav,lang,length=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4])
    import os
    from faster_whisper import WhisperModel
    m=WhisperModel(model,device='cpu',compute_type='int8',cpu_threads=min(os.cpu_count() or 4,8),local_files_only=True)
    segs,info=m.transcribe(wav,language=None if lang=='auto' else lang,word_timestamps=True,vad_filter=True,condition_on_previous_text=False,beam_size=5)
    out(lang=info.language)
    for s in segs:
        # 긴 대사는 문장 끝이나 0.7초 넘는 쉼에서 나눈다
        cur=[]
        def flush():
            if cur: out(a=round(cur[0][0],3),b=round(cur[-1][1],3),t=''.join(w[2] for w in cur).strip(),w=[[round(x,3),round(y,3),z.strip()] for x,y,z in cur]); cur.clear()
        for w in s.words or []:
            if cur and (w.start-cur[-1][1]>.7 or (cur[-1][2].strip()[-1:] in '.?!。？！' and cur[-1][1]-cur[0][0]>1.2) or cur[-1][1]-cur[0][0]>7): flush()
            cur.append((w.start,w.end,w.word))
        flush(); out(p=min(1,s.end/max(length,.1)))
    out(done=1)
if __name__=='__main__':
    try: sys.stdout.reconfigure(encoding='utf8'); main()
    except Exception as e: out(error=type(e).__name__+': '+str(e)[:300]); sys.exit(1)
