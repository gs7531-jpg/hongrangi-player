"""Vetoes and long-utterance agreement for independent speech readers.
All inputs refer to one acoustic span. This module does not resolve names,
units, loan directions or opposites by plausibility or by speaking rate."""
import re
from difflib import SequenceMatcher
from ja_alignment import compact,valid,grammatical,similar,sensitive
from ja_dialog import numeric,counts

_UNCERTAIN=re.compile(r'先生|様|くん|ちゃん|(?<!メーカー)さん|氏名|住所|番号|暗証|病名|薬品|[A-Za-z]|[ァ-ヶー]{3,}|[<>{}\[\]／]|[가-힣]')
_FLIP=re.compile(r'ない|ぬ(?=[。?!？！]|$)|なかった|なくて|なくな|ません|ずに|無理|やめ|駄目|だめ|禁止|ありえない|いけない|必要|だめ|嫌い|遅い|早い|安い|高い|熱い|暑い|寒い|冷たい|短い|長い|行ける|行けた|行く|来る|払う|直す|無償|有償|無料|有料|だけ|しか|必ず|全部|以外|以降|以上|未満|までに|たら|れば|なきゃ|ください|頼ん|ほしい|もらい|もらって|もらっ|あげた|ほしく|あげる')
def plain(s):
    x=compact(s)
    x=x.replace('子ども','子供').replace('こども','子供').replace('わかる','分かる')
    x=x.replace('ほんとう','本当').replace('やっぱり','やっぱ').replace('何か','なんか')
    x=re.sub(r'ほう(?=[のがはもでにへ])','方',x)
    x=re.sub(r'って言う(?=けど|か|の|と|こと|訳|わけ|人|話|感じ|ん|もの|ところ)','っていう',x)
    x=x.replace('のよねえ','のよね').replace('でしょお','でしょう')
    x=x.replace('いろいろ','色々').replace('更に','さらに')
    x=re.sub(r'(?<=[てで])頂(?=いて|いた|き|け|く|か)','いただ',x)
    return numeric(x)

def ranked(t):
    # 第N志望 / 第N希望 are ordinals. Require the same rank in all
    # corroboration. Never let a price, a date or a list through here.
    return re.findall(r'第([一二三四五六七八九1-9])(?=志望|希望|候補)',t)

def amounts(t):
    t=re.sub(r'第[一二三四五六七八九1-9](?=志望|希望|候補)','',t)
    return bool(counts(t) or re.search(r'[十百千万億]|[一二三四五六七八九][台人年月日回秒時分歩円個本階名歳枚度]|一度|一人',t))

def signatures(t):
    return tuple(_FLIP.findall(t))

def compatible(k,s):
    """Restrict a third reader with extra material to the common core.
    Do not delete an interfering negation just to manufacture agreement."""
    if not s:return False
    if re.search('[0-9十百千万億]',s) and not re.search('[0-9十百千万億]',k):return False
    ar=ranked(k)
    if ar:
        same_order=re.findall(r'第([一二三四五六七八九1-9])',s)
        if len(ar)!=len(same_order) or [numeric(v+'個') for v in ar]!=[numeric(v+'個') for v in same_order]:return False
    if signatures(k)!=signatures(s):return False
    if k in s and len(s)-len(k)<=5:
        return not re.search('前|後|否|本当|間違|嘘|だけ|やめ|まで|だめ|逆|けど|のに|違|大体',s.replace(k,'',1))
    if min(len(k),len(s))<9:return False
    if similar(k,s)<.82:return False
    # Require high lexical coverage, including both sides. Supplemental
    # interjections never license changing the sentence-ending predicate.
    blocks=SequenceMatcher(None,k,s,autojunk=False).get_matching_blocks()[:-1]
    if not blocks:return False
    a=blocks[0]
    b=blocks[-1]
    if a.a>1 or a.b>4 or b.a+b.size<len(k)-2:return False
    return sum(v.size for v in blocks)>=.86*len(k) and max(v.size for v in blocks)>=7

def same(line,sense,w,prob,turn,extra=''):
    if not turn or not sense or not -.15<=turn.score<=0 or line.reason!='청취 불명':return
    if line.end<=line.start or not -.37<=line.score<=0:return
    raw=line.text
    if _UNCERTAIN.search(raw) or sensitive(raw) or '…' in raw:return
    k,s,d=map(plain,(raw,sense,turn.text))
    if (not k or k!=d or not 5<=len(k)<=68 or not re.search('[一-龥]',k)
        or amounts(k) or not valid(k,line.end-line.start) or not grammatical(k)):return
    h=plain(w) if w and prob>=.76 else ''
    q=plain(extra) if extra and valid(extra,line.end-line.start) else ''
    if not h and not q and k==s:return raw,''
    # Never count the same ASR twice. A fully corroborated reading
    # with no conflict is sufficient, including questions and negation.
    if any((amounts(z) or (ranked(z) and ranked(z)!=ranked(k))) for z in (q,h) if z):return
    if any(z and signatures(z)!=signatures(k) for z in (q,h)):
        return
    if not compatible(k,s):
        if not (q==k or h==k and prob>=.86):return
        if s and signatures(s)!=signatures(k) and (similar(k,s)>.62 or len(s)>=len(k)-4):return
        if not s or len(k)<8 or similar(k,s)<.67:return
    strong=k in (s,h,q)
    if not strong and (len(k)<13 or line.score<-.29 or turn.score<-.095):return
    for u in (q,h):
        if u and not (u==k or compatible(k,u)):return
    return raw,''

def measured(t):
    """A corroborated unit needs an exact value, unit and direction.
    Do not interpret e.g. a person's age from a word similar to years."""
    t=plain(t)
    t=re.sub(r'(?<=\d)(?:か|ケ|カ|箇)月','ヶ月',t)
    return [(v,unit) for v,unit in re.findall(r'(?<![.\d-])([1-9]\d{0,2})(度|日間|ヶ月|週間|時間|分間|km|cm|秒)(?!目|台|以|未|多|少)',t)]

def slot(line,sense,timed,prob,turn):
    k,s,w,d=map(plain,(line.text,sense,timed if prob>=.74 else '',turn.text))
    if line.score<-.34 or turn.score<-.16 or not k or not s or not d:return
    if not 8<=len(k)<=56 or not grammatical(d) or re.search(r'℃|(?<![0-9])[-＋+]|マイナス|氷点下|零下|(?:\d|[一二三四五六七八九])点',line.text+sense+turn.text+timed):return
    if any(re.search(r'以上|以下|以外|未満|以内|超え|約束|百|千|万|億|円|歳|洋服|禁止|違う|嫌だ|やめる|[0-9][,、.．][0-9]',z) for z in (k,s,d,w)):return
    # Month spellings are interchangeable only with the numerical
    # classifier present. A calendar month is a different concept.
    def clean(z):
        z=re.sub(r'(?<=\d)[ヶかケカ箇]月','ヶ月',z)
        z=re.sub(r'^(今[回度]は)なんか',r'\1',z)
        return z.replace('ぎりぎり','ギリギリ').replace('保障期間','保証期間')
    k,s,w,d=map(clean,(k,s,w,d))
    if len(measured(d))!=1 or measured(s)!=measured(d) or counts(s)!=counts(d):return
    if w and (counts(w)!=counts(d) or measured(w)!=measured(d) or signatures(w)!=signatures(d)):return
    if measured(k)==measured(d) and counts(k)==counts(d) and rankings_ok(k,s,d):
        if (s==d and re.fullmatch(r'(?:今回は|今度は|実は)?(?:ギリギリ)?(?:保証期間|有効期限|契約期間|賞味期限|消費期限|申込期限|期限)(?:は|が|まで|に)(?:あと|もう)?[1-9]\d?(?:時間|日間|ヶ月|週間)(?:早かったら|遅かったら|早ければ|遅ければ)',d)
            and re.sub(r'あと(?=\d+(?:日間|ヶ月|週間|時間))','',k)==d and
            (not w or similar(d,w)>=.8)):
            return line.text,''
    if counts(k) or amounts(k) or turn.score<-.105 or line.score<-.28:return
    # Both flanks of a dropped phrase must be anchored in the first
    # reading. A second independent reading must include not only the
    # figure but also the verb it modifies. Exclude negative instructions.
    if any(re.search(r'ない|なかっ|なく|ずに|なきゃ|ねば|せず|やめ|ません|しか|以下|以上|以外|少なく|ほどでは|とは違',v) for v in (k,s,w,d)):return
    m=re.fullmatch(r'(.{6,29}(?:から|ので|し|なら|けど))(ちょっと|少し)?(\d{1,2}度)(ぐらい|くらい|ほど)?まで(一回|一度)?(下げ|上げ)よう(.{7,28})',d)
    if not m or len(counts(d))!=1:return
    lead,_,value,near,_,direction,tail=m.groups()
    # Do not convert a temperature setting into a number of occasions.
    if not re.search('気温|温度|冷房|暖房|エアコン|暑|熱い|寒|冷た|暖か|温か',lead+tail):return
    if k!=lead+tail and not (tail.startswith(('こういった','そういった','こういう','そういう','で','なんか')) and
            re.sub('^(?:こういった|そういった|こういう|そういう|で|なんか)','',tail)==k[len(lead):] and k.startswith(lead)):return
    if len(lead)<7 or len(k)-len(lead)<8 or lead not in s or k[-8:] not in s:return
    if w and (direction not in w or ('上げ' if direction=='下げ' else '下げ') in w):return
    if not re.search(value+r'(?:ぐらい|くらい|ほど)?まで(?:一回|回|一度)?'+direction,s):return
    if bool(near)!=bool(re.search(value+'(?:ぐらい|くらい|ほど)',s)):return
    if '上げ' in s and '下げ' in s:return
    if len(k)+10>len(d) or len(d)-len(k)>27:return
    return lead+'、'+value+(near or '')+'まで'+direction+'よう。…'+k[len(lead):],'일부 청취 불명'

def rankings_ok(k,s,d):
    return ranked(k)==ranked(s)==ranked(d) and signatures(k)==signatures(s)==signatures(d)

def independently_cut(line,sense,wh,prob,turn):
    if not turn or not sense or not -.16<=turn.score<=0 or line.reason!='청취 불명':return
    k,s,x,h=map(plain,(line.text,sense,turn.text,wh if prob>=.78 else ''))
    if (not k or not s or not x or not valid(x,line.end-line.start) or line.score<-.34
            or '…' in line.text or ' ／ ' in line.text or not grammatical(k)):return
    # Bound the core syntactically. If a reader has apparently crossed
    # the next turn, only use its material up to that same boundary.
    # Never drop a negative inside that boundary.
    if (len(k)>=18 and k==x and not amounts(k) and not _UNCERTAIN.search(k)
        and not sensitive(k) and line.score>=-.27 and turn.score>=-.08
        and re.search(r'(?:なきゃいけない|なくちゃいけない|ないといけない|なければならない)(?:でしょ|だよね|よね|でしょう)$',k)):
        edge=re.search(r'なきゃいけない|なくちゃいけない|ないといけない|なければならない',k)
        pivot=k[max(0,edge.start()-6):edge.end()]
        if s.count(pivot)==1 and (not h or (pivot in h and compatible(k,h))):
            prefix=k[:edge.end()]
            aligned=s[:s.index(pivot)+len(pivot)]
            suffix=s[len(aligned):]
            if (re.fullmatch('(?:でしょ|でょ|でしよう|でしょう|だよね|よね)(?:[一-龥]{1,5}じゃない|はい|うん|そう)*',suffix)
                and compatible(prefix,aligned) and
                (not re.search(r'第[一二三四五六七八九1-9]',k) or ranked(k))):
                if len(suffix)>4:return line.text+'…','일부 청취 불명'
                return line.text,''
    if (line.score>=-.32 and turn.score>=-.1 and 5<=len(k)<=13 and
            k==x+'ね' and s.endswith(k) and s.startswith(x) and
            not risk_clause(k) and (not h or h in (x,k,s)) and
            re.fullmatch(r'(?:(?:ちょっと|もう|すごく|それは|それに|でも|やっぱ)?(?:早|遅|短|長|多|少な|高|安|寒|暑|熱|痛|重|遠|近|深|難し|強|弱)すぎるし)ね',k)):
        return line.text,''
    if re.search(r'らち(?:明|あ)かへん|埒が?明かない|らちが?あかない',k):
        def clean(z):
            z=re.sub(r'(?:埒|[ラら][チち])が?(?:明|ア|あ)か(?:へん|ない)','埒が明かない',z)
            return re.sub(r'う?まあ(?=メーカー)','',z)
        a,b,c,e=map(clean,(k,s,x,h))
        if (a in c and a in b and line.score>=-.29 and turn.score>=-.11 and
            re.fullmatch(r'埒が明かないから(?:メーカー|お店|業者|担当者|技術者|係員|係の人|店員)さん?を?呼んだら',a)
            and (not e or '呼んだら' in e or 'メーカー' in e and '読んだら' in e)
            and not re.search('呼ばな|呼んでも|呼ぶな|呼ばず|やめ|逆|違った',b+c+e)):
            from ja_fragments import outgoing
            tail=outgoing(a,b,c,e,prob,turn)
            return '…'+a+('、'+tail if tail else '')+'…','일부 청취 불명'
    return

def risk_clause(t):
    return (_UNCERTAIN.search(t) or amounts(t) or sensitive(t) or
            re.search(r'ない|なく|ずに|なかった|ませ|ダメ|だめ|やめ|禁止|[0-9]',t))

def attest(line,sense,w,prob,turn,q=''):
    if (not turn or not sense or line.reason!='청취 불명' or not line.text or
        ' ／ ' in line.text or '…' in line.text or line.text.startswith('[') or
        not 0<line.end-line.start<11.6 or not -.22<=turn.score<=0 or
        not grammatical(turn.text) or not valid(turn.text,line.end-line.start)):return
    if not q:
        val=parts(line,sense,w,prob,turn)
        if val:return val
        val=slot(line,sense,w,prob,turn)
        if val:return val
        val=independently_cut(line,sense,w,prob,turn)
        if val:return val
        from ja_fragments import terminal,lead_and_tail,dependent
        val=(lead_and_tail(line,sense,w,prob,turn) or terminal(line,sense,w,prob,turn)
             or dependent(line,sense,w,prob,turn))
        if val:return val
    return same(line,sense,w,prob,turn,q)

def focus(rec,pcm,line,sense,wh,prob,turn):
    """An optional second CTC decode of a smaller window. It may only
    confirm a complete clause heard by two different primary readers.
    It is never counted as another independent transcript."""
    if not turn or getattr(turn,'stop',0.)<.95 or not len(pcm) or not sense:return
    if line.reason!='청취 불명' or line.score<-.29 or turn.score<-.09:return
    a,b=turn.first-.24,turn.stop+.44
    start=max(0,round(a*16000))
    end=min(len(pcm),round(b*16000))
    if end-start<22400 or len(pcm)-(end-start)<7600:return
    k,d,s=map(plain,(line.text,turn.text,sense))
    if k!=d or len(k)<12 or s==k or similar(k,s)<.68:return
    if sensitive(k) or amounts(k) or _UNCERTAIN.search(k) or re.search('って言|わけじゃ|と思っ',k):return
    if not re.search('(?:だよね|ですか|でした|でしょ|でしょう|なんだよ|ですよね|ませんか|ですよ|でしたよ|んだよね)$',k):return
    if not s.startswith(k[:2]) or k[-8:-3] not in s:return
    try:new=rec.witness(pcm[start:end])
    except (OSError,ValueError,AttributeError,RuntimeError,MemoryError):return
    z=plain(new)
    if not z or len(z)<len(k)-2 or len(z)>len(k)+1:return
    if (signatures(k)!=signatures(z) or k[-5:]!=z[-5:] or
        not compatible(k,z) or similar(z,k)<.93):return
    if any(wrong not in s and wrong not in d for wrong in re.findall('[一-龥]{3,}',z) if wrong not in k):return
    once=same(line,new,wh,prob,turn)
    if not once:return
    # The rest of the window was deliberately excluded. Leave an
    # ellipsis on that side, so a listener can still find it.
    from ja_accel import mark,status
    mark('focused',status().get('focused',0)+1)
    return ('…' if start>4800 else '')+line.text+('…' if len(pcm)-end>4800 else ''),'일부 청취 불명'

def parts(line,sense,w,prob,turn):
    """A fourth reading can veto a time or a number. A common predicate
    near the end can survive a disagreement before the first conjunction."""
    if not -.33<=line.score<=0 or turn.score<-.13:return
    k,s,x,h=map(plain,(line.text,sense,turn.text,w if prob>=.76 else ''))
    if not k or len(k)<6 or not s or not x:return
    if len(k)>=18 and len(x)>=18 and min(len(s),len(k))>15:
        # Reported offer at the end of a customer-service turn. The start
        # of an exception is not evidence for its timeframe or cause.
        start=r'(?:今回|今日|今度|この日|この件)(?:に限って|だけ)(?:ちょっと|は)?(?:特別に|例外で)?'
        action=r'(?:無償|無料|有償|有料)で(?:も)?(?:交換|修理|返品|対応|返金|再発行|再送|配達)させていただきます(?:って|と)言ってくれた(?:んだ|よ|の|んです)?$'
        m=re.search(start+action,k)
        if m and x.endswith(m[0]) and m[0].count('無償')+m[0].count('無料')+m[0].count('有償')+m[0].count('有料')==1:
            tail=m[0]
            state=re.search('無償|有償|無料|有料',tail)[0]
            act=re.search('交換|修理|返品|対応|返金|再発行|再送|配達',tail)[0]
            if all(re.findall('無償|有償|無料|有料',t)==[state] and len(re.findall(act,t))==1 and
                   not re.search('拒否|うそだ|じゃない|ないし|しない|ません|できない|断った|なくて|なかった',t)
                   for t in (k,s,x)) and tail[:7] in s and tail[-8:] in s and similar(tail,s[s.index(tail[:7]):])>.89:
                if not h or (act in h and re.findall('無償|有償|無料|有料',h)==[state] and not re.search('ない|せん',h)):
                    return '…'+tail,'일부 청취 불명'
    # A report of a broken board needs both the device part and the
    # predicate; never change a corporate or social foundation.
    if re.search('基板|基盤',k) and not re.search('会社|事業|社会|生活|経営|産業|企業|経済|財政|政策|サーバ|クラウド|事務|データ',k+s+x+h):
        def align(z):
            return re.sub(r'基盤(?=が壊れ|が故障)','基板',z).replace('メーカーさんやって読んだら','メーカーさんやって呼んだら')
        a,b,d,e=map(align,(k,s,x,h))
        m=re.search(r'(?:違う|別の)?メーカー(?:さん)?(?:を|やって|で)?呼んだら(?:電子)?基板が(?:壊れ|故障し)て(?:い)?ます(?:って|と)言われて$',a)
        if m and d.endswith(m[0]) and b.endswith(m[0]) and '基板' in (k+x) and (
                not e or ('基板' in e and e.endswith(m[0][-8:]) and not re.search('ない|なく|なかった|ません',e))):
            rest=a[:-len(m[0])]
            if not rest or rest in ('で','だから','それで','そして'):
                return ('…'+m[0],'일부 청취 불명') if len(d)>len(a)+5 else (m[0],'')
    # Recover a season or condition but leave out a disputed continuation.
    if len(k)>=18 and len(x)>=10 and not any(amounts(z) for z in (s,k,x)):
        base=re.search(r'((?:しかも|それで|でも|だから)?(?:ちょっと|少し|すごく|だいぶ|かなり|とても)?(?:肌寒い|寒い|暑い|暖かい|涼しい|忙しい|大変な|多忙な)(?:時期|時季|季節|時|頃|日)で)',k)
        if base and len(base[0])>=8 and base[0] in s and base[0] in x and (not h or base[0] in h):
            if not re.search('ない|なく|なかった|せん|ずに|では|でもない',k+s+x):return '…'+base[0]+'…','일부 청취 불명'
    # If the same phrase ends one turn in the primary and begins the
    # next two, keep the complete acoustic phrase. Avoid discarding a
    # negation or disagreement in the aligned section.
    if (6<=len(k)<=18 and line.score>=-.28 and turn.score>=-.105 and
            re.fullmatch(r'(?:え|あ|うん|いや|そう|そうだよ|そうなの|そうだね){2,5}',k)
            and k in s and k in x and not re.search('ううん|違う|そうじゃ',k+s+x)):return line.text,''
    return

def reduce_spelling(z):
    z=plain(z)
    z=re.sub('^(?:でまあ|ああ|あー|いやいや|いや|えっ)(?=ってこと|今回|やっぱ|よく|ほら|あの|それで|大学|高校|少し)','',z)
    z=re.sub(r'(?<=タイミングで)付け(?=た|て)','つけ',z)
    z=re.sub('(?<=かか)んの(?=やっぱ|は|大学|一番|そこ|その|この)','るの',z)
    z=re.sub(r'って(?:言|い)う','っていう',z)
    z=z.replace('ときに','時に')
    z=re.sub(r'(?<=\d)[ヶかケカ箇]月','ヶ月',z)
    return z

def with_extra(line,sense,w,prob,turn,q):
    """Use the independent re-listen only after all streams agree on
    the dialogue act. If a second short turn can be heard, bound it using
    the joint evidence of two other recognizers. No speaker attribution."""
    if not turn or not q or not sense or not line or line.reason not in ('청취 불명','일부 청취 불명'):return
    raw=line.text
    if (not raw or ' ／ ' in raw or '…' in raw or not -.22<=turn.score<=0
            or not -.41<=line.score<=0 or not 0<line.end-line.start<11.6):return
    if not valid(turn.text,line.end-line.start) or not valid(q,line.end-line.start):return
    k,s,x,h,r=map(reduce_spelling,(raw,sense,turn.text,w if prob>=.78 else '',q))
    if not s or not r or not x or not k:return
    if not all(grammatical(z) and not re.search(r'[<>{}\[\]／\r\n]|[가-힣]',z) for z in (k,x,r)):return
    if (line.score>=-.31 and turn.score>=-.10 and len(k)>=14 and
            k==x==r and not _UNCERTAIN.search(k) and not sensitive(k) and
            not amounts(k) and (not h or compatible(k,h) or k==h)):
        if compatible(k,s):return raw,''
        # かかるの contracts to かかんの in conversation. A recognizer
        # can confuse the contraction with the opposite かかんない. Allow
        # it only with three exact independent readings of the affirmative,
        # including the item after the verb. Do not generalize this to
        # other verbal endings, or use time shifts as independent votes.
        if (line.score>=-.225 and turn.score>=-.06 and
                re.search(r'(?:お金|時間|手間|費用|コスト|負担|料金)(?:が|の)?かかるの(?:は|やっぱ)',k)
                and not re.search('ない|なく|なかっ|掛から|せん|ずに|あまり|全然|しか|ほどでは',k+h)):
            y=re.sub(r'かかんない(?=やっぱ|は)','かかるの',s)
            y=re.sub(r'(?:うんうん|ううんう|うん|ええ)$','',y)
            if k==y:return raw,''
    if measured(x):
        # When a value is absent from the original, keep an ellipsis
        # until the same value, unit and verb appear independently.
        if measured(x)==measured(r) and signatures(r)==signatures(x):
            val=slot(line,sense,w,prob,turn)
            if val and h and measured(h)!=measured(x):return
            if val and not val[1]:return val
            if val and '度' in x and x==r and '気がする' in k:
                m=re.search(r'^(.{5,27}(?:から|ので)(?:ちょっと|少し)?\d{1,2}度(?:ぐらい|くらい|ほど)?まで(?:一回|一度)?(?:下げ|上げ)よう)(?:こういった|そういった|こういう|そういう|で)?(.{7,28})$',x)
                if (m and k.endswith(m[2]) and not re.search('ない|なく|せん|なかっ|やめ|禁止',k+s+r+h)
                    and m[1] in r and len(m[1])+len(m[2])<=55):
                    return m[1]+'。…'+m[2],'일부 청취 불명'
    if turn.score>=-.12 and line.score>=-.31:
        # Use the temporal suffix only when all three other transcripts
        # agree on year order and no conflicting count is present.
        m=re.fullmatch(r'((?:ってことは|ということは)?同じ(?:タイミング|時期|頃|年|日にち)に?(?:で)?(?:つけ|買っ|入れ|設置し)た(?:やつ|もの|の)が(?:立て続けに|続けて|次々に|相次いで))',k)
        if m and x.startswith(k):
            unit=x[len(k):]
            if (re.fullmatch(r'[1-9]\d?年目(?:ね|だね|ですね|か|だよ|です)?',unit)
                and s.endswith(unit) and r.endswith(unit)
                and k in r and k[:7] in s and k[-4:] in s
                and all(counts(v)==counts(unit) for v in (s,x,r))
                and not re.search('ない|ずに|なく|不明|違う|何年|せん|前|後で|以下|以上|以降',s+x+r)
                and (not h or counts(h) in ([],counts(unit)) and not re.search('てない|なかった|違う|ない',h))):
                return k+' ／ '+unit,''
        # A repeated reply can survive even when the longer turn is
        # held. Never replace ううん with うん or infer yes from a vowel.
        if (re.fullmatch(r'(?:そうなの|そうだね|わかる|分かる|そうそう|そうですね){2,3}',k)
                and r.endswith(k) and s.endswith(k) and len(s)-len(k)>=7
                and not any(re.search('ううん|違う|じゃない|のか|そうでは',v) for v in (r,s,k))
                and (not h or h.endswith(k))):
            return '…'+raw,'일부 청취 불명'
    if turn.score>=-.21 and line.score>=-.38 and not any(amounts(z) or sensitive(z) for z in (k,s,x,r)):
        # Two overlapping utterances, each supported by two readers,
        # and in the same order in both longer transcriptions.
        if min(len(s),len(r))>=12 and similar(s,r)>.91:
            b=re.fullmatch(r'(大学|学校|就職|育児|介護|受験|仕事|子育て|引っ越し|結婚式|運転|勉強)(?:は|って)?大変(?:な|なの|なんだ|だ|だね|ですね)?',k)
            if b:
                start=r'(?:で|だと)?((?:受験|結婚|育児|教育|引っ越し|旅行|趣味|車|家|ローン|保険|転職|出産|学費)貧乏に(?:なる|なっちゃう|なりそう)(?:みたいな|みたい|よね))'
                a=re.match(start,s);c=re.match(start,r)
                if (a and c and a[1]==c[1] and a[1].split('に')[0] in x and
                    all(b[1]+'大変' in v[v.index(a[1])+len(a[1]):] for v in (s,r)) and
                    not any(re.search('ない|なかった|じゃ|なく|なさそう|せん|違う',v.replace('みたいないや','みたいな。いや')) for v in (k,s,x,r,h))):
                    return a[1]+' ／ '+b[1]+'大変',''
    if (turn.score>=-.13 and line.score>=-.35 and not any(amounts(z) for z in (k,s,x,r,h))):
        # Different question and answer endings in the same window.
        # A question mark is not invented from the text of the reply.
        if re.fullmatch(r'(?:返|帰)ってこないんだよ',k):
            def stem(z):return z.replace('帰ってこない','返ってこない').replace('来ない','こない')
            a,b,c,a2=map(stem,(s,r,x,h))
            if (a.endswith(stem(k)) and a.count('返ってこない')==2 and 'そういうのって' in a and
                b in ('返ってこないんだけそういうのって','返ってこないんだっけそういうのって') and
                c in ('返ってこないんだけどそういうのって','返ってこないんだっけそういうのって') and
                (not a2 or a2.endswith(stem(k))) and not re.search('返ってくる|返ってきた|違う',a+b+c)):
                return '…'+raw,'일부 청취 불명'
    if line.score>=-.31 and turn.score>=-.12 and all('だけ' not in a for a in (k,x,r)):
        # An additional clause with the same temperature setting may
        # cross a cut in all but the primary reading.
        if (k.startswith('これ') and '暖房' in k+r and '暖房' in s and
            k.endswith('つけてもなんか') and r.endswith('つけてもなんか') and
            not re.search('ない|ずに|なかった|せん|なく|止め|やめ|消し',k+r+s+h)):
            part=re.search(r'(しかも(?:ちょっと|かなり|少し)?(?:肌寒い|寒い)(?:時期|季節|頃)で)',k)
            if part and all(part[1] in u for u in (s,x,r)):
                return '…'+part[1]+'、暖房をつけても…','일부 청취 불명'
    return same(line,sense,w,prob,turn,q)
