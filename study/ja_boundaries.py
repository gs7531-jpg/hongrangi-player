"""Preserve the slow VAD on sparse media and look for shorter breathing
pauses inside sustained, dense conversation. Each sample belongs to only
one time interval and no detector output is treated as a transcript."""
RATE=16000

def groups(spans):
    # The VAD may cut a long sentence at 9s. Adjacent automatic cuts
    # should not constrain the timestamp of an independently heard pause.
    out=[]
    for seg in spans:
        if not out or seg['start']-out[-1][-1]['end']>int(.17*RATE):
            out.append([seg])
        else:out[-1].append(seg)
    return out

def needs_split(spans):
    if not spans:return False
    total=sum(s['end']-s['start'] for s in spans)
    width=max(1,spans[-1]['end']-spans[0]['start'])
    # A single long sentence among short, well-delimited turns is often
    # one speaker. A second split would cut its modifiers off from nouns.
    return total>=int(8.8*RATE) and total>=len(spans)*5*RATE and total/width>.86 and any(s['end']-s['start']>=int(5.2*RATE) for s in spans)

def balanced(spans,trial):
    if not needs_split(spans) or not trial:return spans
    out=[]
    def ms(x):return int(x*RATE)
    for group in groups(spans):
        a,b=group[0]['start'],group[-1]['end']
        if b-a<ms(3.9):
            out.extend(group);continue
        options=[dict(s) for s in trial if a<=(s['start']+s['end'])/2<b]
        if (len(options)<=len(group) or len(options)>1+(b-a)/ms(.93) or
                abs(options[0]['start']-a)>ms(.38) or abs(options[-1]['end']-b)>ms(.34)):
            out.extend(group);continue
        options[0]['start']=a
        options[-1]['end']=b
        if (any(s['end']-s['start']<ms(.34) for s in options) or
                any(t['start']<s['end'] or t['start']-s['end']>ms(.42)
                    for s,t in zip(options,options[1:])) or
                sum(s['end']-s['start'] for s in options)<(b-a)*.89):
            out.extend(group);continue
        out.extend(options)
    return out


class Review:
    """A late timing pass can precede subdivision of a long VAD interval.
    Preserve the original parent boundary and the actual word times, never
    hand a child the parent's text. Do not retain a reference to audio."""
    def __init__(self,pieces,words):
        if len(pieces)!=len(words):raise ValueError('shape')
        self.words={(a,b):tuple(row) for (a,b,_),row in zip(pieces,words,strict=True)}

    @staticmethod
    def summarize(row):
        from ja_dialog import numeric_split
        from ja_voice import tidy
        values=[]
        total=0.
        last=None
        for a,b,text,p,seq in row:
            if values and numeric_split(values[-1],text,last!=seq):
                text='、'+text
            values.append(text)
            total+=p
            last=seq
        return tidy(''.join(values)),total/max(1,len(values))

    def get(self,key,default=None):
        if key in self.words:return self.summarize(self.words[key])
        a,b=key
        # The endpoints at the split belong to the second fragment.
        # No expansion into a neighbour, overlap, gap or unrelated window.
        if b-a<.26:return default
        parents=[(x,y) for x,y in self.words if x<=a and y>=b]
        if len(parents)!=1:return default
        x,y=parents[0]
        inside=[]
        for w in self.words[x,y]:
            start,stop=w[:2]
            midpoint=(start+stop)/2
            if not (a<=midpoint<b):continue
            if stop<start or (start<a-.17 and a!=x) or (stop>b+.17 and b!=y):
                return default
            inside.append(w)
        if not inside:return default
        return self.summarize(inside)

def review_words(m,pieces,audio,offset,width=4):
    """Assign each timestamped word to at most one detected voice span.
    Discard generated tails sitting entirely in a pause or outside the span."""
    ret=[[] for _ in pieces]
    i=0
    while i<len(pieces):
        j=i+1
        start=max(offset,pieces[i][0]-.30)
        while j<len(pieces) and pieces[j][1]-start<26.5:j+=1
        stop=pieces[j-1][1]+.18
        cut=audio[round((start-offset)*RATE):round((stop-offset)*RATE)]
        parts,_=m.transcribe(cut,language='ja',beam_size=width,word_timestamps=True,
                  condition_on_previous_text=False,no_speech_threshold=.55,temperature=0)

        for seq,s in enumerate(parts):
            if s.no_speech_prob>.70 or s.avg_logprob<-.90 or s.compression_ratio>2.35:continue
            for w in s.words or ():
                a,b=w.start+start,w.end+start
                scores=[min(b,y)-max(a,x) for x,y,_ in pieces[i:j]]
                score=max(scores)
                if score<-.12:continue
                k=scores.index(score)+i
                if a>pieces[k][1]+.06 or b<pieces[k][0]-.12:continue
                ret[k].append((a,b,w.word,float(w.probability),seq))
        i=j
    return Review(pieces,ret)

