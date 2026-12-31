"""Which author fields name someone, and which are withheld."""

import pytest

from manuscript_preflight.author_field import is_placeholder

WITHHELD = """
Anonymous Authors
Anonymous Author 1, Anonymous Author 2
Anonymous Author A and Anonymous Author B
Anonymous ECCV 2026 Submission
Anonymous ECCV submission, Paper ID 1234
Anonymous EMNLP submission
Anonymous ACL-IJCNLP submission
Anonymous NAACL-HLT 2027 submission
Anonymous AAAI Submission
Anonymous Interspeech submission
Anonymous KDD submission
Anonymous Biometrika submission
Anonymous Eurocrypt 2027 Submission
Anonymous ICSE SEIP submission
Anonymous CHI Play submission
Anonymous SIGGRAPH Asia submission
Anonymous BMVC Workshop submission
Anonymous Pattern Recognition Letters submission
Anonymous submission to Eurocrypt 2027
Anonymous Submission to IEEE Transactions on Image Processing
Anonymous Submission to Phys. Rev. Lett.
Anonymous Submission to J. Am. Chem. Soc.
Anonymous Submission #42
Anonymous Paper
Anonymous Manuscript
Anonymous for Peer Review
Anonymous for review
Anonymous School
Anonymous Lab
Anonymous University
Anonymous Research Group
Anonymous Company, Anonymous Address
Anonymous Institution / Anonymous Department
Anonymous Hospital
Anonymous Contributor
Anonymous (double-blind review)
Anonymized for double-blind review
Anonymised for Peer Review
Anonymized Authors
Anonymous et al.
anonymous
anonymous authors
anonymous cvpr submission
anonymous@anonymous.edu
cvpr 2026, anonymous
kdd cup 2026, anonymous
ANONYMOUS SUBMISSION
ANONYMOUS CVPR SUBMISSION
ANONYMOUS SUBMISSION TO NATURE MEDICINE
UNDER DOUBLE-BLIND REVIEW
Under review by the International Conference on Machine Learning (ICML)
Under review at the Journal of Machine Learning Research
Under Review at Biometrika
Under Review for Management Science
Paper Under Review
Submission 1234 to The Lancet
Submission to Applied Energy, May 2026
Submitted for Blind Review
NeurIPS 2026 Datasets and Benchmarks Track Submission
ICML 2026 Workshop Submission
ACM MM 2026 Submission ID 77
IEEE ICRA 2027 Submission
USENIX Security 2027 Submission
Blinded for Review
Blinded Manuscript
Author Names Blinded
Double-Blind Submission
Names Withheld
Names Withheld to Preserve Anonymity
Names removed for blind review
Name redacted
Author(s) Redacted
Authors Hidden for Review
Author List Hidden Until Acceptance
Identity Hidden Per Conference Policy
Author Information Removed for Double-Blind Reviewing
Authors' names and affiliations removed for review
[Redacted for peer review]
Hidden
Blind Copy
Long Paper Submission
Short Paper Submission 12
Main Conference Submission
April 2026 Submission
Details to be added after acceptance (double-blind)
Withheld, see supplementary material
https://anonymous.4open.science/r/paper-7C2A
匿名 作者
匿名投稿人
匿名稿件
匿名评审
匿名评审稿
匿名送审
匿名送审稿
匿名审稿
匿名单位
匿名机构
匿名大学
匿名（盲审用）
（匿名）
作者匿名
作者：匿名
本文匿名投稿
作者信息匿名
姓名已匿名
作者姓名及单位已匿名
按要求匿名
为双盲评审匿名处理
匿名 CVPR 投稿
匿名ICLR投稿
匿名 Pattern Recognition 投稿
匿名投稿至《管理世界》
匿名投稿，软件学报
计算机学报匿名投稿
《自动化学报》匿名投稿
2026年匿名投稿
匿名（录用后公布）
匿名提交，稿件编号 123
作者信息已隐藏
作者姓名已隐去
作者信息已删除
盲审稿
双盲投稿
投稿 123
稿件编号：2026001
外审稿
送审稿
Anonymous Submission for The Astrophysical Journal
Anonymous submission to ACM Trans. Graph.
Anonymous Middleware 2027 submission
Anonymous Computer Vision and Image Understanding submission
Anonymous Findings of ACL submission
Anonymous VLDB Journal submission
Anonymous OSDI '27 submission
Anonymous RSS 2027 Submission. Do not distribute.
Anonymous CoRL 2026 submission
Anonymous Nature Submission
Anonymous Main Track Submission
Anonymous Position Paper
Anonymous Student Abstract Submission
Anonymous Reviewers Copy
Anonymous Writer
Anonymous Researcher
Anonymous Team
Anonymous Co-Author
Anonymous First Author and Anonymous Second Author
Anonymous Department, Anonymous University, Anonymous City
Anonymous Hospital, Department of Medicine
Submission #1234. Confidential Review Copy. DO NOT DISTRIBUTE.
ICCV 2027 Submission #1234. CONFIDENTIAL REVIEW COPY.
CVPR 2027 Submission 5 - Confidential Review Copy
Under review as submission to TMLR
Preprint. Under review.
Preprint. Under Review by ICML 2027. Do Not Distribute.
Manuscript Submitted for Review to IEEE Access
Manuscript submitted for review
Submission for Journal of Applied Physics
In Submission
In Review
Under Blind Review
Double Blind
Double Blinded for Peer Review
Triple-Blind Review
Author Names Removed for Double-Blind Review
Author Names and Affiliations Withheld
Authors: Anonymous
Author: Anonymous for Review
Name Withheld on Request
Withheld by Request
Removed by Authors
Withheld by the authors during review
Names of the authors have been removed for blind review
Author names hidden during the review process
Blinded Title Page
Blinded for peer review, see title page
Redacted Author
REDACTED FOR REVIEW
Anon.
Anon. Author(s)
anonymous author, anonymous affiliation
paper under review, do not cite
author1, author2 (anonymous)
XXX (anonymized)
匿名用户
匿名投稿者
匿名作者 1，匿名作者 2
匿名（双盲评审期间）
匿名会议投稿
匿名参赛论文
匿名参评论文
匿名学位论文
匿名硕士论文
匿名评阅本
匿名评阅版
匿名版
匿名版本
匿名初审稿
匿名修改稿
作者匿名，单位匿名
应评审要求匿名
因匿名评审需要，作者信息从略
已匿名化处理
已做匿名处理
作者信息在匿名评审阶段不显示
匿名投稿 编号 2026-0123
匿名 NeurIPS 2026 投稿
中文信息学报匿名投稿
中国科学匿名投稿
本文已投稿《中国科学》，作者匿名
Anonymous Submission to Bioinformatics
Anonymous Submission at EuroSys 2027
Anonymous PLOS ONE submission
Anonymous Cell Reports Medicine manuscript
Anonymous AISTATS 2027 submission
Anonymous LREC-COLING submission
Anonymous IEEE VIS submission
Anonymous DAC Late Breaking Results submission
Anonymous Organisation, Anonymous Street, Anonymous Town
Anonymous Authors, Anonymous Affiliations
Anonymous Principal Investigator
Anonymous PhD Student
Anonymous Entry
Anonymous Applicant
Blinded Author
Blinded Affiliation
Blinded by the Editorial Office
Blind Manuscript
Manuscript Under Review
Manuscript under review by AISTATS 2027
Article under double-anonymous review
Currently Under Review
Under Review - Not for Distribution
Paper Submission 81
Workshop Paper Submission
Review Version
Review Draft
Author details withheld to maintain the integrity of the review process
Author information has been hidden for blind review
Author names omitted for anonymous review
Author Names Redacted for Anonymous Review
Removed to Ensure Anonymity
Removed for Anonymity
Information Removed
Information Withheld for Blind Review
Affiliation Hidden
Identifying Information Removed
Hidden for Blind Review
Not Shown (Blind Review)
Redacted per journal guidelines
author names withheld
submission 81
review only
ACL 2027 submission 81
匿名投稿论文
匿名参会论文
匿名评审专家用
匿名评委版
匿名申请人
匿名申报书
匿名开题报告
匿名毕业设计
匿名审核版
匿名终稿
匿名第一作者
匿名通讯作者
匿名，单位略
匿名（为保证评审公平）
匿名（投稿系统要求）
匿名提交至系统
匿名研究者
匿名团队
匿名课题组
匿名学生
匿名某高校
匿名经济研究投稿
匿名投稿给经济研究
Anonymous Submission to Knowledge-Based Systems
Anonymous submission for NAACL 2027 Industry Track
Anonymous Submission to the British Machine Vision Conference
Anonymous Submission to Expert Systems with Applications
Anonymous MLSys 2027 Submission
Anonymous Autonomous Agents and Multi-Agent Systems submission
Anonymous Ph.D. Thesis
Anonymous Authors (Under Review)
Anonymous Authors1
Anonymous Authors, 2026
Anonymous Author; Anonymous Institute; Anonymous Email
Anonymous Author(s) Submission ID: 123
Anonymous Institution(s)
Anonymous, Anonymous, and Anonymous
Anonymous Double-Blind Submission
Double-Blind Review Copy
Author Names Withheld for Double Blind Review
Author Block Removed for Review
Authorship Withheld
Author(s) Name(s) Withheld
Author Affiliations Removed for Peer Review
Personal Information Removed
Authors Blinded for Review
Names Hidden
Redacted for Anonymity
Title Page Removed
Submission Number 55
Submission No. 55
Submission ID 55
OpenReview Submission 55
EMNLP Submission 55
TMLR Under Review
Under review at an ACM conference
In submission to VLDB
Under Double Blind Review at ACL Rolling Review
ACL Rolling Review Submission
Initial Submission
Final Submission
New Submission
Regular Paper Submission
Extended Abstract Submission
Original Manuscript for Review
Withheld for Anonymous Review
removed for anonymity
hidden for review
匿名投稿 2027
匿名投稿（第 3 轮）
匿名外审
匿名盲审稿
匿名论文评审
匿名作者（单位略）
匿名（投稿阶段）
匿名（评审结束后公布）
匿名稿，请勿外传
匿名稿件，仅供评审
匿名投稿，仅供审稿人使用
匿名会议论文
匿名国际会议投稿
匿名基金申请书
匿名技术报告
匿名实验室
匿名研究院
匿名公司
作者及单位匿名
作者信息因匿名评审隐去
作者信息匿名，录用后补充
为满足双盲要求，已匿名
""".strip().splitlines()

NAMED = """
Jane Doe, Anonymous Institution
Jane Doe, Anonymous University
Jane Doe (anonymized)
Jane Doe [blinded]
Jane Doe; submission 77
Jane Doe / CVPR submission
Jane Doe submission
Jane Doe CVPR 2026 submission
Jane Doe Anonymous Submission
Anonymous Author Jane Doe
Anonymous Submission Jane Doe
Anonymous - Jane Doe submission
Anonymous, Jane Doe
Submission to CVPR. Jane Doe
Submission to Nature Medicine, Jane Doe
Under review at ICLR - Jane Doe
Submitted by Jane Doe for review
Prepared for review by Jane Doe
Submission by jane doe
jane doe
jane doe, submission 123
jane doe (for review)
j. doe, anonymized
jane.doe@mit.edu (for review)
jane doe - blind review
JANE DOE (UNDER REVIEW)
DOE, JANE, submission 12
DOE, J., submission 12
DOE J, submission 12
A. DOE, submission 3
JANE DOE, IEEE submission
JANE MARIE DOE - CVPR SUBMISSION
KIM JI-HOON, submission 9
Madonna (for review)
Zhangsan, submission 8
José García (for review)
josé garcía, submission 5
JOSÉ GARCÍA, submission 5
François Müller, anonymized
Łukasz Kaiser, submission 5
Søren Kierkegaard - review copy
Jean-Pierre Dupont, blind review
Mary-Jane O'Brien (submission 4)
Sean O'Connor, submission 4
Ronald McDonald, submission 4
Vincent van Gogh (blinded)
Xiao-Li Meng, review
Ji-ho Kim (for review)
Karsten Blind
April Long (for review)
May Long, submission 3
June Short, submission 3
April May, submission 3
Will May (for review)
Grace Law, submission 3
Mark Page, submission 3
Rose Field (for review)
Justice Main, submission 12
Art Price, anonymized
Hope Young, submission 1
Paul Review
Иван Петров (submission 5)
山田太郎 (submission 5)
김철수, submission 5
张三，匿名
张三（匿名）
张三 匿名
匿名：张三
匿名投稿 张三
匿名投稿（张三）
作者：张三
作者：张三（匿名投稿）
作者张三，投稿 12
张三，清华大学，匿名投稿
张三，《软件学报》匿名投稿
张三匿名投稿软件学报
欧阳修（双盲评审）
艾伦·图灵（匿名）
张已（匿名投稿）
李用，匿名
zhangsan，投稿
zhangsan（双盲评审）
ZHANG，作者信息已隐去
zhang san（匿名投稿）
zhang san匿名投稿
作者：ZHANG SAN
作者：Zhang San
作者：zhang san（匿名）
作者：zhangsan（匿名）
张三 (submission 12)
张三, for review
Maria Silva (submission 12)
Silva, Maria, submission 12
Maria da Silva - under review
Nguyễn Văn An, submission 2
Wei Li (hidden)
Li Wei, review
Li, W., submission 40
W. Li (submission)
O. Hidden and P. Smith
Submission 40 (Maria Silva)
Submission 40, M. Silva
CVPR 2026 submission, Maria Silva
Review copy for Maria Silva
Maria Silva's submission
Submitted by M. Silva
Submitted by msilva
Under review. Maria Silva
Maria Silva, Stanford University, anonymous
Anonymous Author(s) and Maria Silva
Anonymous (Maria Silva)
Anonymized version of Maria Silva
maria silva; anonymous
maria silva and wei li, submission 3
Author: maria (submission 3)
MARIA SILVA, WEI LI, submission 3
MARIA SILVA AND WEI LI (REVIEW)
SILVA M., submission 3
Yi An (for review)
An Na, submission 5
He Is (for review)
Young Long, submission 5
Summer Journal, submission 5
Joy Science, submission 5
Drew Barrymore, anonymized
Bill Gates (blinded)
Christian Page (blinded)
Rich Hill, submission 5
Zoë, submission 5
Ana-María López-Núñez, blinded
ÅSA ÖBERG, submission 5
Σωκράτης Παπάς, submission 5
李雷、韩梅梅（匿名）
李雷 韩梅梅 匿名投稿
李雷等，匿名投稿
司马相如，盲审
作者：李雷，单位：匿名
作者：lilei，匿名
作者 lilei，投稿 5
lilei，稿件编号 5
LiLei，投稿
Li Lei 匿名投稿
LI LEI（匿名投稿）
匿名评审稿-李雷
李雷-匿名
匿名_李雷
李雷_匿名投稿
安全（匿名）
高文章（匿名投稿）
于中和（匿名）
李雷 (blind review)
Olga Petrova, blind copy
Petrova O., review
Tom Hidden, Jane Roe
Lee, submission 10
Kim, Minji (submission 10)
minji kim, submission 10
MINJI KIM - REVIEW
Prince (blinded)
Carlos III University, Olga Petrova, blinded
Dr. Olga Petrova (for peer review)
Prof. Petrova, submission
Olga Petrova et al., submission 10
Olga Petrova & Tom Roe, submission 10
Olga Petrova and others (submission)
Olga Petrova 2026 submission
Anonymized for review: Olga Petrova
Olga Petrova (authors withheld)
OLGA PETROVA (AUTHORS WITHHELD)
Petrova, submission to Nature
O'Neil, submission 10
Van Tran, submission 10
Mai Phương, submission 10
Li Na, submission 10
He Zhang, submission 10
Yu Do, submission 10
Kun Li, submission 10
Page Main, submission 10
Violet State, submission 10
August Wilson, submission 10
June, submission 10
June Lee, submission 10
王伟（匿名）
王伟、李娜，匿名投稿
王伟 匿名评审稿
匿名评审稿：王伟
匿名评审稿（王伟）
王伟匿名评审稿
王伟的匿名投稿
上官婉儿（匿名）
王本用（匿名）
周世界（匿名投稿）
陈工程，匿名
诸葛工程（匿名）
wang wei，匿名投稿
Wang Wei，匿名投稿
WANG Wei，匿名投稿
Wangwei（匿名）
姓名：王伟，稿件匿名
姓名：wangwei，稿件匿名
作者：王伟；单位：清华大学；匿名
作者：王伟
作者：wangwei；稿件编号 5
通讯作者：王伟，双盲评审
Emma Stone (submission 6)
Stone, Emma; review
Emma (submission 6)
E. Stone, submission 6
E Stone, submission 6
STONE, E. (REVIEW)
Tim Cook, submission to ICML 2027
Submission to ICML 2027 (Tim Cook)
Submission to ICML 2027; Tim Cook
Submitted to ICML 2027 by Tim Cook
Blinded manuscript by Tim Cook
Blinded manuscript - tim cook
tim cook, blinded manuscript
tim cook, mit, blinded
Author: Tim Cook (Anonymous)
Author: tim (Anonymous)
Authors: Tim Cook; Submission 6
Name: Tim Cook, submission 6
Contact Tim Cook for review
ICML 2027 submission by Tim Cook
Tim Cook's Review
Tim Cook | Anonymous
Anonymous | Tim Cook
Anonymous & Tim Cook
Anonymous and Tim Cook
Anonymous Authors: Tim Cook
Anonymous Authors (Tim Cook)
Smith-Jones, blinded
Müller (hidden)
Ng, submission 6
Ma, Jun, submission 6
Hidden Figures by Tim Cook
Harry Potter, long paper submission
Harry Long Paper Submission
Tian Long, long paper submission
陈晓（盲审）匿名
陈晓明 匿名 投稿
匿名陈晓明
匿名（陈晓明）
匿名作者陈晓明
匿名作者：陈晓明
匿名作者（陈晓明、王芳）
陈晓明，匿名作者
作者陈晓明已匿名
已匿名（陈晓明）
為匿名投稿，陳曉明
陳曉明（匿名）
小明，匿名投稿
子涵（匿名）
欧阳娜娜匿名
学生陈晓明匿名投稿
陈晓明等人匿名投稿
陈晓明教授（匿名）
导师陈晓明，匿名
阿卜杜拉（匿名）
买买提·艾力（匿名投稿）
陈晓明 chenxm@tsinghua.edu.cn 匿名
""".strip().splitlines()

# Cases the field alone does not settle; README "Limits" lists them.
MISSED_NAMES = """
jane doe submission
jane, submission 123
DOE, submission 12
KARSTEN BLIND
K. Blind
wangwei，匿名投稿
小明匿名投稿
李雷软件学报匿名投稿
Submission to Jane Doe
Anonymous Jane
Anonymous Jane Doe submission
Mobile Nature, submission 5
""".strip().splitlines()

REPORTED_VENUES = """
Biometrika submission 12
ICSE SEIP submission 12
Anonymous submission, Biometrika
王牌匿名投稿
""".strip().splitlines()


@pytest.mark.parametrize(
    "value,placeholder",
    [
        ("Anonymous Author(s)", True),
        ("Anonymous CVPR submission", True),
        ("Anonymous ACL submission", True),
        ("ICLR 2026 Conference Submission", True),
        ("CVPR 2026 Submission #123", True),
        ("Redacted", True),
        ("Removed for review", True),
        ("Author details removed for peer review", True),
        ("Withheld for review", True),
        ("匿名", True),
        ("匿名作者", True),
        ("Microsoft Office User", True),
        ("Windows User", True),
        ("Admin", True),
        ("Author Name", True),
        ("Paper ID 1234", True),
        ("N/A", True),
        ("", True),
        ("Jane A. Doe", False),
        ("Panlin Li, et al.", False),
        ("张三, 李四", False),
        ("1" * 40 + "x", False),
    ],
)
def test_placeholder_authors(value, placeholder):
    assert is_placeholder(value) is placeholder


@pytest.mark.parametrize(
    "value",
    [
        "Jane Doe, submission 123",
        "Jane Doe (for review)",
        "Jane Doe - ICML submission",
        "Submission 123 by Jane Doe",
        "Submission to Pattern Recognition by Jane Doe",
        "J. Doe, anonymized",
        "JANE DOE, submission 123",
        "J. DOE (under review)",
        "JANE DOE IEEE submission",
        "José Núñez, submission 123",
        "Anna Blind",
        "Jane Doe, John Roe and Anna Blind",
        "张三（匿名投稿）",
        "张三匿名投稿",
        "作者：zhangsan",
        "作者：zhang san",
    ],
)
def test_name_next_to_a_withheld_word_is_a_name(value):
    assert is_placeholder(value) is False


@pytest.mark.parametrize(
    "value",
    [
        "Anonymous NeurIPS submission",
        "ACL ARR 2026 February Submission",
        "IEEE TPAMI Submission",
        "Interspeech 2027 Submission",
        "Anonymous Submission to Pattern Recognition",
        "Under Review at Nature Medicine",
        "Paper under double-blind review",
        "Under review as a conference paper at ICLR 2027",
        "Anonymous Author(s), Affiliation, Address, Email",
        "Anonymous Institution, Anonymous City, Anonymous Country",
        "Author Details Omitted for Double-Blind Peer Review",
        "ANONYMOUS AUTHORS",
        "匿名投稿",
        "作者信息已隐去（双盲评审）",
        "作者信息已隐去",
        "双盲评审",
        "Anonymous Organization",
        "Anonymous Institute",
        "Anonymous Preprint",
        "Under Review for Nature Medicine",
        "Anonymous Submission for Nature Communications",
        "Author Identity Withheld for Review",
        "Anonymous USENIX Security submission",
        "Anonymous WACV Algorithms Track submission",
        "匿名提交",
        "作者信息已匿名处理",
    ],
)
def test_withheld_author_with_venue_or_template_words(value):
    assert is_placeholder(value) is True


@pytest.mark.parametrize("value", WITHHELD + MISSED_NAMES)
def test_reads_as_withheld(value):
    assert is_placeholder(value) is True


@pytest.mark.parametrize("value", NAMED + REPORTED_VENUES)
def test_reads_as_a_name(value):
    assert is_placeholder(value) is False
