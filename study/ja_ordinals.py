"""Spoken ordinals are not always tagged as quantities by a tokenizer.
Keep their order and their unit. Do not equate a missing rank with zero."""
import re,unicodedata
from ja_dialog import integer
_DIG='0-9〇零一二三四五六七八九十百千'
_JA=re.compile(r'第\s*(['+_DIG+r']{1,7})(?!['+_DIG+'])')
_KIND={'志望':'지망|지원|순위','希望':'지망|희망|순위','候補':'후보|순위',
       '回戦':'회전|라운드|차전','話':'화|회|편','章':'장','条':'조','項':'항','節':'절',
       '部':'부','巻':'권','位':'위|등','楽章':'악장','世代':'세대','会場':'회장|행사장',
       '問':'문제|문','回':'회|차|번째','学期':'학기','学年':'학년','次':'차','号':'호'}
_NUMBERED=re.compile(r'第\s*(['+_DIG+r']{1,7})\s*('+'|'.join(sorted(_KIND,key=len,reverse=True))+')')
_KO_D='영일이삼사오육칠팔구십백천'
_KO_J='零一二三四五六七八九十百千'
_KO_NATIVE={'첫':1,'한':1,'두':2,'세':3,'네':4,'다섯':5,'여섯':6,'일곱':7,'여덟':8,'아홉':9,'열':10}
def ranks(text):
    if not text or '第' not in text:return ()
    return tuple(integer(m[1]) for m in _JA.finditer(unicodedata.normalize('NFKC',text)))

def conflict(*readings):
    return len({ids for raw in readings if (ids:=ranks(raw))})>1

def disputed(primary,*other):
    # Require a second occurrence before disclosing an ordinal from audio.
    group=ranks(primary)
    if not group:return False
    return conflict(primary,*other) or all(ranks(t)!=group for t in other)

def equivalent(src,ko):
    if '第' not in src:return src,ko
    source=unicodedata.normalize('NFKC',src)
    ms=list(_NUMBERED.finditer(source))
    if not ms:return src,ko
    answer=unicodedata.normalize('NFKC',ko)
    updated=[];pos=0
    # Accept the same ordinal in numerals, 제삼..., or 세 번째 ...
    # only at an aligned ordinal position. No free-word substitution.
    for m in ms:
        units='(?:'+_KIND[m[2]]+')'
        n=integer(m[1])
        native='|'.join(_KO_NATIVE)
        pattern=(r'(?<![0-9])(?:제\s*)?([0-9]{1,7}|['+_KO_D+r']{1,7})\s*(?:번째\s*)?'+units+
                 r'|(?<![가-힣])('+native+r')\s*번째'+('' if m[2]=='回' else r'\s*'+units))
        match=re.search(pattern,answer[pos:])
        if not match:return
        token=match[1] or match[2]
        v=(_KO_NATIVE.get(token) if match[2] else integer(token.translate(str.maketrans(_KO_D,_KO_J))))
        if not n or v!=n:return
        i=1 if match[1] else 2
        start,stop=match.span(i)
        updated.append(answer[pos:pos+start]+str(n)+answer[pos+stop:pos+match.end()])
        pos+=match.end()
    output=''.join(updated)+answer[pos:]
    return _NUMBERED.sub(lambda m:'第'+str(integer(m[1]))+m[2],source),output
