"""Complete speech acts whose direction or modality a literal translation
often loses. Consume the whole turn, including any explicit participant.
Unmatched prefixes, intervening quotes and replies remain with the model."""
import re
from ja_verbs import BASIC,LINK,root_and_prefix
from ja_requests import _THINGS as THINGS,obj
from ja_dialog import number_ok

_PEOPLE={'君':'너','きみ':'너','お前':'너','おまえ':'너','あんた':'너','あなた':'당신','彼':'그 사람',
         '彼女':'그 사람','あの人':'그 사람','あいつ':'걔','こいつ':'얘','あの子':'그 애',
         'あの方':'그분','同僚':'동료','上司':'상사','友達':'친구','親':'부모님','先生':'선생님',
         '先輩':'선배','母':'엄마','父':'아빠','母親':'엄마','父親':'아빠','両親':'부모님'}
def choice(x):return '(?:'+'|'.join(re.escape(t) for t in sorted(x,key=len,reverse=True))+')'

def direction(t,q):
    m=re.fullmatch(r'(それは|そんなこと|そんなことは|そんな事|そんな事は|そういうこと|そういうことは)?('+
        choice(_PEOPLE)+r')(にだけは|にだけ|には|に|からだけは|からは|から)(言われ|いわれ|聞かれ|笑われ|嫌われ|怒られ|叱られ|見られ|知られ|責められ)たく(なかった|ない)(よ|ね|な|んだ|んです|です|ですよ|んだよ|よね|んだよね)?',t)
    if m and not q:
        thing,person,p,v,neg,ending=m.groups()
        said=v in ('言われ','いわれ')
        if thing and not said:return ''
        # 聞かれたくない is ambiguous between being asked and overheard.
        if v=='聞かれ':return ''
        if p.endswith('だけ') or ('から' in p and not said):return ''
        pol=ending and 'です' in ending
        who=_PEOPLE[person]
        if pol and who=='너':return ''
        if v in ('見られ','知られ'):return ''
        phrase='그런 말 듣고' if said else {
                '笑われ':'비웃음 당하고','嫌われ':'미움받고','怒られ':'혼나고','叱られ':'혼나고','責められ':'비난받고'}[v]
        before='그 말은 ' if thing=='それは' else '그런 말은 ' if thing else ''
        if before:phrase='듣고'
        party=who+('한테만은 ' if 'だけは' in p else '한테는 ' if p.endswith('は') else '한테 ')
        then=neg=='なかった'
        if ending in ('ね','よね','んだよね'):end='싫었지.' if then else '싫지.'
        else:end=('싶지 않았어' if then else '싶지 않아')+('요.' if pol else '.')
        return before+party+phrase+' '+end
    m=re.fullmatch(r'(できれば|本当は|ほんとは|正直|もう|あんまり|あまり)?(そう|そんなこと|そんな事|そこまで|それを|無理を|無理)?'
            r'(.{1,18}?)(?:ほし|欲し)く(なかった|ない)(?:んだよ|んだ|の|んです|ですよ|です|よ|な|のに|んだけど|けど)?',t)
    if m and not q:
        task=root_and_prefix(m[3],LINK,0)
        if not task or task[1][0] in ('いる','くる','見る','聞く','出る','上げる','忘れる') and m[2]:return ''
        if m[2] and (m[2] in ('無理','無理を','そう') and task[1][0]!='する' or
                m[2] in ('そんなこと','そんな事') and task[1][0] not in ('する','言う','話す')):return ''
        if task[1][0] not in ('する','言う','来る','くる','行く','帰る','戻る','話す','怒る','泣く','笑う',
                '買う','呼ぶ','使う','忘れる','借りる','捨てる','渡す','見せる','触る','電話する','連絡する','やめる','出かける','諦める'):return ''
        subj={None:'','そう':'그렇게 ','そんなこと':'그런 말 ' if m[3]=='言って' else '그런 일 ',
            'そんな事':'그런 말 ' if m[3]=='言って' else '그런 일 ','そこまで':'그렇게까지 ','それを':'그걸 ','無理を':'무리','無理':'무리'}[m[2]]
        pre={None:'','できれば':'되도록 ','本当は':'사실 ','ほんとは':'사실 ','正直':'솔직히 ','もう':'이제 ','あんまり':'너무 ','あまり':'너무 '}[m[1]]
        ending='했는데…' if t.endswith(('のに','けど')) else '했어요.' if re.search('です',t) else '했어.'
        if m[4]=='ない':ending='좋겠는데…' if t.endswith('けど') else '좋겠어요.' if 'です' in t else '좋겠어.'
        if t.endswith('のに') and m[4]=='ない':return ''
        return pre+subj+task[1][4]+'지 않았으면 '+ending
    return ''

def borrowed(t,q):
    # Lend as a favour to the speaker, as opposed to asking permission
    # to lend something to someone else.
    m=re.fullmatch(r'(すみません|悪いけど|ちょっと|お願い)?(この|その|あの)?('+choice(THINGS)+
          r')(?:を)?(ちょっと|少し|しばらく|一度|もう一度|ちょっとだけ|少しだけ)?(?:貸して|かして)'
          r'(もらえ|貰え|いただけ|頂け|くれ)(ませんか|ませんでしょうか|ないでしょうか|ないかな|ないですか|ない|ません|るかな|る|ますか)',t)
    if not m or not q and m[6] in ('る','ない','ません'):return ''
    if m[6] in ('る','るかな') and m[5]=='くれ':return ''
    if m[6]=='ません':return ''
    if m[3] in ('お金','金') and m[2]:return ''
    article={None:'','この':'이 ','その':'그 ','あの':'저 '}[m[2]]
    soft={None:'','すみません':'죄송하지만 ','悪いけど':'미안한데 ','ちょっと':'','お願い':'부탁인데 '}[m[1]]
    duration={None:'좀','ちょっと':'잠깐','少し':'잠깐','しばらく':'당분간','一度':'한 번',
              'もう一度':'한 번 더','ちょっとだけ':'잠깐만','少しだけ':'잠깐만'}[m[4]]
    polite=not m[6] in ('る','るかな','ない','ないかな')
    return soft+article+THINGS[m[3]]+' '+duration+(' 빌려 주시겠어요?' if polite else ' 빌려 줄래?')

def no_point(t,q):
    if q:return ''
    m=re.fullmatch(r'(私が|僕が|俺が|自分で|君が|あなたが|自分が)?(.{1,20}?)までも(ない|ありません|なかった|ありませんでした)(と思う|と思います|と思うよ|と思うけど|よ|です|よね|んだ|んです|でしょう|だろう)?',t)
    if m:
        task=root_and_prefix(m[2],BASIC)
        if not task or task[1][0] not in ('行く','言う','話す','聞く','見る','読む','買う','書く','来る','戻る','説明する','謝る','調べる','待つ','驚く','確認する','心配する','呼ぶ','答える','相談する','出かける','連絡する','使う','電話する','教える','する','払う','借りる','返す','渡す'):return ''
        if m[3].startswith('ありません') and m[4]:return ''
        if task[1][0]=='聞く':return ''
        pol='ません' in t or 'です' in t or '思います' in t
        person={None:'','私が':'제가 ' if pol else '내가 ','僕が':'제가 ' if pol else '내가 ','俺が':'내가 ','自分で':'직접 ',
            '自分が':'본인이 ','君が':'네가 ','あなたが':'당신이 '}[m[1]]
        stem=task[0]+task[1][6]+(' 것도 ' if task[1][0]=='言う' else ' 필요까진 ')
        past=m[3] in ('なかった','ありませんでした')
        if m[4] and '思' in m[4]:
            end=('없었던' if past else '없는')+' 것 같'+('은데…' if t.endswith('けど') else '아요.' if pol else '아.')
        elif m[4] in ('でしょう','だろう'):end=('없었겠' if past else '없겠')+('죠.' if m[4]=='でしょう' else '지.')
        elif m[4]=='よね':end='없었잖아.' if past else '없잖아.'
        else:end=('없었' if past else '없')+('어요.' if pol else '어.')
        return person+stem+end
    m=re.fullmatch(r'(どうせ|今更|今さら|今から|もう|いくら|いまさら)?(.{1,14}?[ただ])ところで'
             r'(どうにもならない|何も変わらない|無駄だ|無駄|意味がない|意味ない|仕方ない|仕方がない|遅い|もう遅い|どうしようもない|しょうがない|何になる)(んだよ|んだ|よ|でしょう|です|じゃん|だろ|から)?',t)
    if m:
        te=m[2][:-1]+('て' if m[2].endswith('た') else 'で')
        z=root_and_prefix(te,LINK)
        if not z or z[1][0] not in ('行く','帰る','来る','言う','待つ','話す','電話する','連絡する','泣く','謝る','考える','説明する','後悔する','頼む','聞く','買う','戻る','怒る','言い訳する','調べる','頑張る','急ぐ'):return ''
        if m[3]=='何になる':return ''
        pre={None:'','どうせ':'어차피 ','今更':'이제 와서 ','今さら':'이제 와서 ','今から':'지금부터 ','もう':'이제 ','いくら':'아무리 ','いまさら':'이제 와서 '}[m[1]]
        if m[1]=='今から' and z[1][0] in ('行く','帰る','急ぐ','来る','言う','電話する','謝る'):pre='지금 '
        root={'どうにもならない':'어쩔 수 없','何も変わらない':'아무것도 달라지지 않','無駄':'소용없','無駄だ':'소용없',
              '意味がない':'의미 없','意味ない':'의미 없','仕方ない':'소용없','仕方がない':'소용없',
              '遅い':'늦','もう遅い':'이미 늦','どうしようもない':'어쩔 수 없','しょうがない':'소용없'}[m[3]]
        if m[4] in ('じゃん','でしょう','だろ','から'):
            end={'じゃん':'잖아.','でしょう':'겠죠.','だろ':'겠지.','から':'으니까…'}[m[4]]
        else:end=('아' if root.endswith('않') else '어')+('요.' if m[4]=='です' else '.')
        return pre+z[0]+z[1][5]+' 봐야 '+root+end
    return ''

def resolve(src):
    if not src or len(src)>62 or re.search(r'[\dA-Za-z「」『』<>【】…／\n\[\]\\]',src):return ''
    z=re.sub(r'[、, \t]','',src)
    q=bool(re.search(r'[?？][!！]*$',z))
    t=z.rstrip('。?.!？！')
    if not t or re.search(r'[。?.!？！]',t):return ''
    result=direction(t,q) or borrowed(t,q) or no_point(t,q)
    return result if result and number_ok(t,result) else ''

def mismatch(src,t):
    if re.search(r'借り|貸して(?:もら|貰)',src) and re.search('빌려 ?[주줬준줄줘]',t):
        # A loan can itself be lent on. Check both predicates in order.
        # Do not license a reversed reading, or a single lending event.
        if (re.search(r'借り(?:た|て).{0,14}(?:又|また)?貸し(?:た|てしまっ|ちゃっ|まし)',src)
            and not re.search(r'借り(?:た|て).{0,20}貸して(?:もら|貰)|借り(?:ない|なかった)|貸さな',src)
            and re.search(r'(?:빌린|빌려서|빌렸다가|빌려 온|빌려온|빌리고).{0,25}빌려 ?(?:줬|줘 버렸|주었)',t)
            and not re.search(r'빌려 ?(?:줬|준|주었).{0,30}(?:빌린|빌렸|빌려서|빌리고)',t)):return False
        if re.search(r'(?:주셔|주셨|주신|주십|내게|나한테|제게|저에게|저한테|빌려 ?줘서)',t):return False
        if '貸して' in src and ('주시겠어요?' in t or '줄래?' in t) and resolve(src)==t:return False
        return True
    return False
