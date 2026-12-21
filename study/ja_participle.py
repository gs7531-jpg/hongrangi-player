"""Discourse particles and commonly misspelled loanwords in live ASR.
Never run on written subtitles. Each recovery needs several independent
transcripts within the same utterance, including a dialogue transcript."""
import re
from ja_dialog import counts
from ja_local_terms import flat
from ja_tape import key

def near(t):
    t=flat(key(t)).strip('。!?！？')
    return re.sub('^あっ(?=あの)','あ',t).replace('ワイファイ','WiFi')
def restore(line,sense,wh,prob,d):
    if (line.reason!='청취 불명' or not sense or line.score<-.49 or not d or d.score<-.22
            or not 1.05<=line.end-line.start<=10.7 or not getattr(d,'trace',None)):return
    if re.search('[/／「」<>{}…【】]|さん|ちゃん|先生|部長|課長|先輩|氏|君|様',line.text+sense+d.text):return
    raw=line.text
    k,s,w,x=[near(v) for v in (raw,sense,wh,d.text)]
    if 'いっとき' in k and 'いっとき' in x and 'なんか' in x:
        # 一時 can be one o'clock. A digit, a clock suffix or inconsistent
        # readings must still veto the temporal adverb interpretation.
        if re.search('[0-9〇]|時(?:間|頃|半|から|に|で|まで)|何時|午後|午前|正午|夜|お昼',k+s+x+w):return
        s=s.replace('一時なんか','いっときなんか')
    if not x or not k or not s or any(counts(v) for v in (k,s,w,x)):return
    if re.search('なかっ|ません|なく|ない|ずに|じゃな|なきゃ|ぬので|いけな|かもしれ|ほど|だけど',k+s+x+w):return
    if w and prob<.57:w=''
    # Some decoders include punctuation in the mean log-probability.
    # For a confirmed interjection allow only a bad punctuation score.
    # Both independent listeners must hear a *question*, and all word
    # probabilities plus the boundary between the clauses must be clear.
    reply=False
    if d.score<-.08 and d.score>=-.19 and w and prob>=.63 and k and x.startswith(k) and x==s:
        try:
            tape=d.trace[-1]
            n=len(k)
            reply=(wh.rstrip().endswith(('?','？')) and sense.rstrip().endswith(('?','？'))
                and '、' in d.text and tape.model=='d'
                and tape.flat==x and len(x)==len(tape.pts)==len(tape.score) and 2<=n<len(x)-1
                and .49<=tape.pts[n]-tape.pts[n-1]<=1.6 and max(tape.pts)<=tape.seconds+.05
                and min(tape.score)>=-.10 and sum(tape.score)/len(x)>=-.034)
        except (AttributeError,IndexError,TypeError,ValueError):pass
    if (reply or d.score>=-.08) and line.score>=-.45:
        # A reply can interrupt an opening clause. Preserve the two
        # statements, but do not claim a speaker, name or a subject.
        if (re.fullmatch('そしたら|それで|でもね|そうしたら|それから|だからね|そこで|あのね',k)
            and s==x and s.startswith(k) and re.fullmatch('何それ|どうしたの|そうなの|どういうこと|何が|なんで|何で|どうして|どこで|誰が',s[len(k):])
            and (not w or re.fullmatch(re.escape(k)+r'(?:結局|え|なんか|その)?'+re.escape(s[len(k):]),w))
            and re.search('[?？]',d.text+sense)):
            return raw+' ／ '+s[len(k):]+'？',''
        if reply:return
        # Network terms are easily rendered in four scripts. Do not
        # extend the excerpt to a neighbouring number, name or action.
        topic=r'(?:ああの|あの|その|あ|あのね|この|えっと|そのね)?(?:メッシュ)?WiFi'
        if (d.score>=-.045 and re.fullmatch(topic,k) and k==s==x and (not w or w==x)):
            return raw,''
        if (re.fullmatch('(?:その)?WiFiとWiFiの間で',x) and k.startswith(x)
            and s.startswith(x) and (not w or w.startswith(x))
            and all(re.fullmatch('(?:ツーッと|こう|通|つ|つーっと)?',v[len(x):]) for v in (k,s,w) if v)):
            return x,''
    if line.score<-.36 or d.score<-.13:return
    # いっとき with a filler in a dense conversation is not the clock
    # reading 一時. Require both kana witnesses and the exact following noun.
    def passage(y):
        return re.sub('なんかその(?=結婚式|披露宴|授業|旅行|面接|住宅|仕事|演奏|公演|研修|会議|試験|ゲーム|病院)','なんか',y.replace('何か','なんか'))
    if ('いっとき' in k and 'いっとき' in x and
        re.fullmatch(r'(?:すごい|すごく|もう)?いっときなんか(?:結婚式|披露宴|授業|旅行|面接|住宅|仕事|演奏|公演|研修|会議|試験|ゲーム|病院)',passage(k))
        and passage(k)==passage(x)==passage(s.replace('一時','いっとき'))
        and (not w or (len(w)>=2 and passage(k).endswith(passage(w))))):
        return raw,''
    if w and prob>=.78 and len(k)>=11 and len(x)>=12 and d.score>=-.115:
        # A disputed suffix is not a license to supply a future tense.
        # Use the common conjunctive form and mark the uncertain edge.
        def std(v):
            v=re.sub(r'^っていう|^という','',v)
            v=re.sub('何か|なんか','',v)
            return re.sub('伸びて','延びて',v)
        m=re.fullmatch(r'(披露宴|会議|公演|練習|面接|休憩|授業|結婚式|研修|講義|式)の時間が(?:めちゃくちゃ|すごく|結構|かなり|大分|だいぶ)?延びて',std(x))
        if m and m[1]=='披露宴' and '披露宴' in k and '披露宴' in w and '披露宴' in x:
            s=s.replace('披ごの時間','披露宴の時間')
        if m and std(k) in (std(x),std(x)+'きて',std(x)+'て') and std(w)==std(x) and std(s).endswith(std(x)[len(m[1]):]) and len(std(s))==len(std(x)):
            if sum(a!=b for a,b in zip(std(s),std(x)))<=1:
                return std(x)+'…','일부 청취 불명'
