"""Correct lexical ambiguities only in an aligned acoustic or textual context.
Never edit a Japanese file or infer a speaker from a subtitle line break.
"""
import re
from ja_broadcast import squash,support,alt
from ja_reactions import conversational
from ja_register_style import surface
from ja_dialog import wrap
_HUES={'黒い':'검은','青い':'푸른','白い':'하얀','赤い':'붉은','暗い':'어두운','大きな':'큰',
       '長い':'긴','広い':'넓은','深い':'깊은','小さな':'작은','冷たい':'차가운'}
_RIVER=re.compile('('+alt(_HUES)+r')?(皮|革|川|河|かわ)(が|を|は|の|に|で|はね)(流れていて|流れている|流れていた|流れてて|あって|ある|あった)?[。]?')
_FLOW=re.compile('流れ|河川|水深|水が|川岸|対岸|橋を|橋が|木の橋|渡れ|渡っ|泳げ|泳い|あふれ|増水|氾濫|岸辺|小舟|カヌー')
_MATERIAL=re.compile('革|財布|製品|靴|カバン|鞄|バッグ|スーツ|ジャンパー|手袋|食べ|肉|料理|果物|りんご|リンゴ|みかん|ミカン|バナナ|魚|焼き|野菜|牛|豚|蛇|動物|鶏|皮膚|肌|傷|剥く|むく|切る|革製|はが|剥が|磨い|削[るっ]|表面|色の|店で')
def river(src):
    m=_RIVER.fullmatch(src)
    if not m or m[2] not in ('川','河'):return
    return (_HUES[m[1]]+' ' if m[1] else '')+'강'+{'が':'이','を':'을','は':'은','はね':'은','の':'의','に':'에','で':'에서'}[m[3]]+{
        '流れていて':' 흐르고 있어서…','流れてて':' 흐르고 있어서…','流れている':' 흘러.',
        '流れていた':' 흐르고 있었어.','あって':' 있는데…','ある':' 있어.','あった':' 있었어.',None:'…'}[m[4]]
def water(obj,line):
    if line.reason or not line.text or not getattr(line,'other','') or len(line.text)>24:return
    if any(k in line.text+line.other for k,_ in obj.terms):return
    if re.search('[「」【】…!?？！／\\n]',line.text):return
    m=_RIVER.fullmatch(squash(line.text))
    if not m or m[2] not in ('皮','かわ'):return
    alt_line=squash(line.other)
    compare=_RIVER.fullmatch(alt_line)
    if not compare or compare[2] not in ('川','河'):return
    if m[1]!=compare[1] or m.groups()[2:]!=compare.groups()[2:]:return
    prev=squash(obj.prev) if -.05<=line.start-obj.stop<=.87 else ''
    after=squash(getattr(obj,'following','') or '')
    context=prev+after
    if not -.36<=line.score<=0 or _MATERIAL.search(context) or re.search(r'[「」『』?！!]|話は変わ|ところで|人の名前',context):return
    if not (_FLOW.search(context) or m[4] and m[4].startswith('流れ') or
          m[3]=='が' and re.search(r'(?:間|間に|両側|谷|下|向こう|手前|奥|麓|山の中|平野|森|遠く|街中|そこ)(?:に|で)?(?:は|も)?(?:大きく|深く|幅が広く|長く|広く)て$',prev)):return
    line.text=line.text.replace(m[2],compare[2],1)

def before(source,prev,following,terms,other):
    if not source or len(source)>128 or ' ／ ' in source or '\n' in source:return
    s=squash(source)
    peer=squash(other or '')
    if not any(k in source for k,_ in terms):
        v=river(s)
        if v:return v
        if '大丈夫' in s or s.endswith(('めちゃめちゃ','めちゃくちゃ')):
            from ja_reactions import doubts
            # Distinguish a repeated, quoted worry from reassurance. A
            # second reader must explicitly preserve the question.
            stem=re.sub(r'(?:大丈夫)?[?。]*$','',s)
            if len(stem)>9 and peer.endswith(stem+'大丈夫?大丈夫?'):
                answer=doubts(stem+'大丈夫?大丈夫?')
                if answer:return wrap(answer)
        if re.fullmatch(r'(?:その|この|あの)?間には?(?:こう)?深くて',s):
            return ('이' if s.startswith('この') else '저' if s.startswith('あの') else '그')+' 사이엔 깊고…'
        if re.fullmatch(r'(?:流れて(?:い)?て)?(?:私|僕|俺)(?:は|には)(?:そこ|ここ|あそこ)(?:は|を)?渡れない(?:みたいな|感じで|みたいで)(?:眺めて(?:るだけ|だと|て|ると)?)(?:いいね|いいな)で終わる[。]?',s) and re.search('川|河',prev):
            return wrap('난 그 강을 못 건널 것 같아서 바라만 보다가 ‘좋겠다’ 하고 끝나.')
        if re.fullmatch(r'(?:SMS|ショートメッセージ|ショートメール)はどうなるんだとか(?:分かる|わかる)(?:何か|なんか)?言ったかもしれ(?:へん|ん|ない)それ[。]?',s):
            return wrap('“문자 메시지는 어떻게 돼?” 같은 거. 아, 뭔지 알겠다. 그런 말 했을지도 몰라.')
    return support(source,terms) or conversational(source,terms) or surface(source,terms)
