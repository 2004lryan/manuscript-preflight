"""Decide whether the author field of a PDF names someone.

1. A field with no word that marks it as withheld is a placeholder only when every word is known: a software
   default ("Microsoft Office User"), "Author Name", or Chinese template wording.
2. In a field that has such a word ("Anonymous", "submission", "review", "匿名"), the venue is set aside:
   what stands between "Anonymous" and "submission", and what follows "submission to" or "under review for".
   So is a single word after "Anonymous" ("Anonymous Institute").
3. What remains names someone when it has one of these:
   - a capitalised word that is not vocabulary of templates and venues ("Jane"; "CVPR" and "NeurIPS" are acronyms),
   - two capitalised words in a row that are not organisations ("JANE DOE", "J. DOE"),
   - Chinese text with a surname left once template wording is taken out, or a word with accents or in another script,
   - a part of its own, between punctuation, with none of its words known: two or more ("jane doe", "小明"); after "by"
     or "Author:" one such word is enough ("zhangsan").
"""

from __future__ import annotations

import re
import unicodedata


def _words(text: str) -> frozenset:
    return frozenset(text.split())


_WORD = re.compile(r"[^\W\d_]+|\d+")

# Words that mark an author field as withheld. Some are surnames too ("Anna Blind").
_WITHHELD = _words(
    "anonymous anon anonymized anonymised blind blinded redacted withheld removed hidden submission review"
)
# Fields made of these alone name nobody; the second line is what office software writes when no name is set.
_UNSET = _words(
    "unknown none n a author authors s name names paper id for "
    "user admin administrator owner microsoft office windows"
)
# Capitalised in titles and templates, and not used as names. "April", "Long" and a few more are names as well,
# so _NOT_A_NAME accepts them only next to a number or a word like "paper".
_VOCABULARY = _words(
    # the author block
    "academy address affiliation affiliations agency center centre city clinic college company consortium contact "
    "contributor contributors corporation corresponding country department division email entity faculty first "
    "foundation group hospital identifying identities identity institute institution institutions lab laboratory "
    "labs list investigator investigators location member members organisation organization participant person "
    "phd place postcode principal province region school second state street team university zip "
    # the submission
    "abstract acceptance anonymity appendix article articles authorship block camera chapter cite code "
    "confidential copy details distribute distribution do double draft editor editorial editors extended file "
    "final information initial issue manuscript manuscripts number openreview original papers peer pending "
    "personal policy position poster preprint process publication purposes quote ready reasons regular report "
    "researcher researchers reviewer reviewers reviewing revised revision rolling round single special student "
    "submissions submitted supplement supplemental supplementary material materials thesis title triple version "
    "writer writers "
    # what happened to the names
    "added applicable available concealed currently default deleted disclosed ensure excluded kept maintain "
    "masked omitted preserve protect provided request shown suppressed undisclosed "
    # dates
    "january february march july september october november december "
    # function words
    "after all and are as at be been before by due during from full has have in is its new no not of on only or "
    "our per please see that the their this to under until upon with "
    # venues
    "advances annals annual association benchmarks bulletin challenge conference conferences cup demo "
    "demonstration demonstrations findings frontiers industry international joint journal journals lecture "
    "letters magazine meeting notes proceedings quarterly reports reviews symposium track tracks transactions "
    "tutorial workshop workshops american asia asian european pacific acoustics advanced algorithms analysis "
    "applications applied artificial automation bioinformatics biology biomedical cell chemical chemistry "
    "clinical cognitive communication communications computation computational computer computers computing "
    "control cryptography data database databases datasets design digital ecology economics education electronics "
    "energy engineering environment environmental experimental factors genetics geoscience graphics health human "
    "image imaging informatics intelligence intelligent interaction knowledge language languages learning "
    "linguistics machine management materials mathematical mathematics mechanics medical medicine methods mining "
    "mobile molecular multimedia natural nature networking networks neural neuroscience operations optics "
    "optimization pattern physical physics planning privacy processing psychology recognition remote "
    "representation representations research retrieval robotics robots science sciences scientific security "
    "sensing sensors signal social software speech statistical statistics sustainability systems technologies "
    "technology theoretical theory vision visualization wireless "
    # venues that go by a word instead of capitals
    "asiacrypt crypto eurocrypt eurographics eurosys infocom interspeech miccai mobicom mobisys neurips recsys "
    "sensys siggraph sigmod ubicomp"
)
_KNOWN = _WITHHELD | _UNSET | _VOCABULARY
# Organisations written before another acronym ("IEEE TPAMI"); other pairs of capitals read as a name.
_ORGANISATIONS = _words("aaai acl acm iapr ieee ifac ifip siam usenix")

_NOT_A_NAME = re.compile(
    r"\b(?:april|may|june|august)\b(?=[ ,.]*\d)|(?<=\d )(?:april|may|june|august)\b"
    r"|\b(?:long|short|main)\b(?=\s+(?:papers?|track|conference|proceedings)\b)"
    r"|(?<=\btitle )page\b",
    re.IGNORECASE,
)
_NEXT = r"(?:\s+(?:&\s+)?|[-'’])"  # between two words of one venue name
_FRAMED_VENUE = re.compile(
    rf"\b(?:anonymous|anonymi[sz]ed|anon){_NEXT}(?:(?!by\b)[^\W_]+{_NEXT}){{0,8}}?"
    r"(submissions?|papers?|manuscripts?|preprints?|track|authors?)\b",
    re.IGNORECASE,
)
_ANONYMOUS_THING = re.compile(r"\b(anonymous)\s+[a-z]+(?=\s*(?:$|[^\w\s]|\band\b))", re.IGNORECASE)
# "to Nature Medicine", "to Phys. Rev. Lett.": up to "by" or punctuation other than the dot of an abbreviation.
_ABBREVIATION_DOT = "(?-i:(?:" + "|".join(rf"(?<=\b[A-Z][a-z]{{{n}}})" for n in range(5)) + r"))\.\s*"
_VENUE_AFTER = re.compile(
    r"\b(?:(?:submission|submitted|review)(?:\s+(?:id\s+|no\.?\s+|number\s+)?#?\d+)?\s+(?:to|at|in)"
    # "review for Jane Doe" is about a person.
    r"|(?:anonymous\s+submission|under\s+(?:[a-z-]+\s+)?review)\s+for)\s+"
    r"(?!(?:anonymous|blind|double|peer|publication|review)\b)"
    rf"(?:(?!by\b)[^\W_]+(?:{_ABBREVIATION_DOT}|{_NEXT}|(?![^\W_])))+",
    re.IGNORECASE,
)
_CAPITALS = re.compile(r"\b[A-Z]+(?:[ .,]+[A-Z]+)+\b\.?")
_PART = re.compile(r"\band\b|&|[,;:()\[\]{}<>|/\"“”、。【】\n]|\s[-–—]+\s|[–—]", re.IGNORECASE)
_INTRODUCES_NAME = re.compile(r"\bby\b|\b(?:authors?|names?)\s*:|(?:作者|姓名)\s*:", re.IGNORECASE)
_NAMED = "\0"  # marks a part that follows one of these

_HAN = "\u3400-\u9fff"
_HAN_WORD = re.compile(f"[{_HAN}]+")
_SCRIPT_CHANGE = re.compile(rf"(?<=[{_HAN}])\s*(?=[A-Za-z])|(?<=[A-Za-z])\s*(?=[{_HAN}])")
_CHINESE_TEMPLATE = re.compile(
    "匿名化?|作者|用户|姓名|名字|单位|机构|学校|院校|大学|学院|信息|身份|资料|个人|所有|全部|相关|第一|通讯|"
    "投稿|提交|稿件|论文|文章|本文|本稿|全文|初稿|定稿|终稿|编号|版本|会议|期刊|摘要|题目|封面|正文|附件|材料|作品|报告|"
    "学位|学士|硕士|博士|学生|高校|毕业|课程|项目|成果|时间|安排|关于|由于|方便|通过|全国|保密|满足|保证|确保|"
    "参赛|参评|竞赛|比赛|申请|申报|"
    "评审|评阅|评议|评委|专家|审稿|审查|审阅|审核|审议|送审|外审|盲审|初审|复审|终审|双盲|单盲|三盲|盲评|"
    "隐去|隐藏|隐匿|略去|从略|省略|删除|去除|去掉|移除|屏蔽|处理|暂不|不予|显示|展示|提供|公布|公开|披露|补充|"
    "修改|修订|录用|接收|需要|要求|根据|按照|遵照|规定|符合|用于|进行|期间|阶段|过程|之前|之后|"
    "应(?=[^,;:]{0,12}要求)|[已稿版本者供用的做不为因按待后前以被均请中在并和与及或人年月日第届号]"
)
_CHINESE_VENUE = re.compile("《[^》]*》|(?<=投稿)[至到给于][^,;:()、。]+")
_CHINESE_ACTION = re.compile("匿名|投稿|提交|作者|送审|外审|盲审|评审|审稿|稿件")
_CHINESE_VENUE_END = (
    "学报", "学刊", "期刊", "杂志", "通报", "通讯", "进展", "评论", "研究", "科学", "世界", "技术", "工程",
    "会议", "大会", "年会", "研讨会", "论坛",
)


# Characters that serve as surnames, simplified and traditional.
_SURNAMES = frozenset(
    "王李张刘陈杨黄赵吴周徐孙马朱胡郭何高林罗郑梁谢宋唐许韩冯邓曹彭曾肖萧田董袁潘于蒋蔡余杜叶程苏魏吕丁任"
    "沈姚卢姜崔钟谭陆汪范金石廖贾夏韦付傅方白邹孟熊秦邱江尹薛闫阎段雷侯龙史陶黎贺顾毛郝龚邵万钱严覃武戴莫"
    "孔向汤常温康施文牛樊葛邢安齐易乔伍庞颜倪庄聂章鲁岳翟殷詹申欧耿关兰焦俞左柳甘祝包宁尚符舒阮柯纪梅童凌"
    "毕单季裴霍涂成苗谷盛曲翁冉骆蓝路游辛靳管柴蒙鲍华喻祁蒲房滕屈饶解牟艾尤阳时穆农司卓古吉缪简车项连芦麦"
    "褚娄窦戚岑景党宫费卜冷晏席卫米柏宗瞿桂全佟应臧闵苟邬边卞姬师仇栾隋商刁沙荣巫寇桑郎甄丛仲虞敖巩明佘池"
    "查麻苑迟邝官封谈匡鞠惠荆乐冀郁胥南班储原栗燕楚鄢劳谌奚皮粟冼蔺楼盘满闻厉伊仝区郜海阚花权强帅屠豆朴盖"
    "练廉禹井祖漆巴丰支卿国狄平计索宣晋相门云容敬扈晁芮阙浦戈伏鹿薄邸雍辜羊阿乌母裘亓修邰赫杭况那宿鲜印逯"
    "隆茹诺战慕危玉银亢嵇哈湛宾戎勾茅利於呼居揭干尉冶斯元束檀衣展阴昝幸奉植衡富尧闭張劉陳楊黃趙吳孫馬羅鄭"
    "謝許韓馮鄧蕭蔣葉蘇呂盧鍾鐘譚陸範賈韋鄒閻龍賀顧龔萬錢嚴湯齊喬龐顏莊聶魯關蘭紀單畢塗駱藍遊華饒簡車項連"
    "蘆麥婁竇黨宮費衛閔鄔邊師欒叢遲鄺談樂儲諶樓滿聞區闞權強帥蓋練"
)
_COMPOUND_SURNAMES = _words(
    "欧阳 上官 司马 诸葛 东方 皇甫 尉迟 公孙 慕容 令狐 司徒 司空 夏侯 端木 长孙 宇文 独孤 南宫 轩辕 钟离 "
    "闻人 赫连 澹台 申屠 公冶 太史 百里 呼延 西门 歐陽 司馬 諸葛 東方 尉遲 公孫 長孫 南宮 鍾離 聞人"
)


def _is_chinese_template(word: str) -> bool:
    return not _CHINESE_TEMPLATE.sub("", word)


def _is_chinese_venue(piece: str) -> bool:
    """Whether it is a journal or a meeting such as "软件学报"; "李科学" and "诸葛工程" are people."""
    return len(piece) > 3 and piece.endswith(_CHINESE_VENUE_END) and piece[:2] not in _COMPOUND_SURNAMES


def _chinese_names_someone(word: str) -> bool:
    for piece in _CHINESE_ACTION.split(word):
        if _is_chinese_venue(piece):
            continue
        for rest in _CHINESE_TEMPLATE.split(piece):
            # A surname comes before a given name; alone, the given name was made of template characters ("张已").
            if rest in _SURNAMES or any(c in _SURNAMES for c in rest[:-1]) or rest[:2] in _COMPOUND_SURNAMES:
                return True
    return False


def _capitals_name_someone(value: str) -> bool:
    for run in _CAPITALS.findall(value):
        unknown = [
            w for w in re.findall(r"[A-Z]+\.?", run)
            if re.fullmatch(r"[A-Z]\.", w) or w.rstrip(".").lower() not in _KNOWN | _ORGANISATIONS
        ]
        if len(unknown) > 1 and any(w.rstrip(".").lower() not in _KNOWN for w in unknown):  # not "N.A."
            return True
    return False


def _part_names_someone(part: str) -> bool:
    words = [w for w in _WORD.findall(part) if not w.isdigit()]
    unknown = [w for w in words if w.lower() not in _KNOWN and not _is_chinese_template(w)]
    for word in unknown:
        if _HAN_WORD.fullmatch(word):
            if _chinese_names_someone(word):
                return True
        elif not word.isascii():
            return True
        # Three or more capitals make an acronym such as NeurIPS; "McDonald" has two.
        elif word[0].isupper() and not word.isupper() and sum(c.isupper() for c in word) < 3:
            return True
    if len(unknown) < len(words):
        return False
    if any(_HAN_WORD.fullmatch(w) and len(w) in (2, 3) and not _CHINESE_TEMPLATE.search(w) for w in unknown):
        return True
    return sum(w.islower() for w in unknown) > (0 if _NAMED in part else 1)


def _names_someone(value: str) -> bool:
    """Whether a field that looks withheld still has words that read as a name."""
    value = _CHINESE_VENUE.sub(" ", value)
    value = _SCRIPT_CHANGE.sub(" ; ", value)
    value = _NOT_A_NAME.sub("the", value)
    value = _FRAMED_VENUE.sub(r"anonymous \1", value)
    value = _ANONYMOUS_THING.sub(r"\1", value)
    value = _VENUE_AFTER.sub("submission ", value)
    value = _INTRODUCES_NAME.sub(f";{_NAMED}", value)
    return _capitals_name_someone(value) or any(_part_names_someone(p) for p in _PART.split(value))


def is_placeholder(value: str) -> bool:
    """True for empty or withheld author fields ("Anonymous CVPR submission", "Redacted", "Paper ID 12").

    A name next to a withheld word ("Jane Doe, submission 123") is still a name.
    """
    value = unicodedata.normalize("NFKC", value)
    words = [w.lower() for w in _WORD.findall(value)]
    if any(w in _WITHHELD or "匿名" in w for w in words):
        return not _names_someone(value)
    return all(w in _UNSET or w.isdigit() or _is_chinese_template(w) for w in words)
