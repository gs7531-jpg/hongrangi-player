"""Repair a single-kana error only when other decoders can reproduce
the entire utterance with the expected object and predicate intact."""
import re
from ja_alignment import compact,valid,grammatical
# No free substitutions. Only events with an independently attested
# object, no names, no quotes, no quantities or additional clauses.
_CLIP=re.compile(r'[\dA-Za-z<>【】／…「」『』\n\[\]{}一二三四五六七八九十百千万億〇零]|さん|くん|ちゃん|なのに|ならば|わけ|ない|ません|だろう|らしい|かもし|からって|という')
_AUX={'心配':('しんぱい','しんたい','しんはい','しんばい','しんぱえ','しんかい'),
      '確認':('かくにん','かくねん','かくみん','かくしん'),
      '連絡':('れんらく','れんだく','れんなく','れんやく'),
      '約束':('やくそく','やくぞく','やくしょく'),
      '準備':('じゅんび','じゅんぴ','じゅんみ'),
      '予約':('よやく','よやっく','ようやく')}
_LEFT={'心配':r'(?:僕|私|俺|あなた|君|子供|母|父|息子|娘|この子|あの子|相手)(?:のこと|の事)?を',
       '確認':r'(?:時間|注文|内容|場所|商品|日時|書類|住所|予定|日付|番号|名前|画面|設定|日程|金額|席|時間帯)を',
       '連絡':r'(?:僕|私|俺|あなた|君|会社|家|学校|担当者|家族|友達|店|職場|受付|こちら|あちら|上司)に',
       '約束':r'(?:僕|私|俺|あなた|君|みんな|友達|子供|彼|彼女|家族|父|母)と',
       '準備':r'(?:明日|引っ越し|出張|食事|仕事|出発|旅行|会議|夕食|朝食|お弁当|昼食|夕飯|試合|面接|発表|結婚式)の',
       '予約':r'(?:部屋|ホテル|旅館|レストラン|店|宿|席|飛行機|病院|切符|美容院|タクシー|会議室|チケット|列車)を'}
_END=r'(?:を)?(?:して(?:くれ(?:ている|てる|た|たの|ました|る|ます)|ほしい(?:です)?|おいて|ください|もらえる)|します|しました|してる|している|した|したよ|したんです|する|するよ|するね)(?:ってこと|ってことか|んだ|んだよ|んです|んだね|よ|ね|の|から|んですか|か|よね|のか|んじゃないの)?'
def risk(text):
    return bool(text and 8<=len(text)<=60 and any(x in text for v in _AUX.values() for x in v[1:]))
def base(t):
    from ja_turns import spelling
    return compact(spelling(t))
def proposal(t,s):
    if not risk(t) or not s or _CLIP.search(t+s):return ''
    k,z=base(t),base(s)
    for word,shapes in _AUX.items():
        if z.count(word)!=1 or word in k:continue
        m=re.fullmatch(r'(?:それって|それは|その後|じゃあ|どうして|なぜ|今|先に|ちゃんと|昨日|明日|今日|さっき|もう|ほんとに|本当に)?'+_LEFT[word]+'('+word+')'+_END,z)
        if not m:continue
        for sound in shapes[1:]:
            if z[:m.start(1)]+sound+z[m.end(1):]==k:return z
    return ''
def vote(line,sense,wh,prob,other):
    if not -.42<=line.score<=0. or not 0<=prob<=1 or not 1<=line.end-line.start<=9.8:return
    z=proposal(line.text,sense)
    if not z or not valid(z,line.end-line.start) or not grammatical(z):return
    # The CTC correction needs corroboration from Whisper or the
    # independent dialogue reader, preserving the exact case particles.
    strong=bool(wh and prob>=.78)
    if strong and (_CLIP.search(wh) or base(wh)!=z):return
    if other and (_CLIP.search(other) or base(other)!=z):return
    if not other and not strong:return
    return z+('？' if sense.rstrip().endswith(('?','？')) and
                (wh if strong else other).rstrip().endswith(('?','？')) else ''),''

def concern(t,q):
    m=re.fullmatch(r'(それって|それは|もしかして|ひょっとして|なんで|どうして)?(僕|私|俺|ぼく|わたし|おれ|子供|母|父|あの子|この子|友達)(?:のこと|の事)?(?:を|の)?心配して(くれてる|くれている|くれた|くれる|くれます|くれました)(ってこと|ってことか|の|んですか|のか|んだ|んだね|んだよね|んだよ|から|か|よね|んです|んだよね)?',t)
    if not m or m[4] in ('から','んだよ'):return ''
    formal='です' in t or m[3].endswith(('ます','ました'))
    whom={'母':'엄마','父':'아빠','子供':'아이','あの子':'그 애','この子':'이 애','友達':'친구'}.get(m[2],'제' if formal else '내')
    why=m[1] in ('なんで','どうして')
    past=m[3] in ('くれた','くれました')
    head='왜 ' if why else '혹시 ' if m[1] in ('もしかして','ひょっとして') else '그럼 ' if m[1] else ''
    question=q or why or m[4] in ('ってこと','ってことか','んですか','のか','か') or m[1] in ('もしかして','ひょっとして')
    if m[4] in ('んだね','よね','んだよね') and not q:
        end='해 주셨군요.' if formal else '해 줬구나.' if past else '해 주는구나.'
    elif question:
        end=('해 주신 거예요?' if past else '해 주시는 거예요?') if formal else '해 준 거야?' if past else '해 주는 거야?'
    else:return ''
    return head+whom+' 걱정'+end
