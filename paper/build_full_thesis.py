"""生成完整毕业论文：摘要、目录、第 1–7 章、参考文献。

第 4、6 章复用 ``build_thesis.py`` 中的函数，保证与单独交付时完全一致。

用法：
    python paper/build_full_thesis.py

生成后用 Word 更新一次目录域（脚本已在构建流程里由命令行完成）。
"""

from __future__ import annotations

import sys
from pathlib import Path

from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build_thesis as bt  # noqa: E402
from build_thesis import (  # noqa: E402
    CAPTION_SIZE,
    HEAD_FONT,
    body,
    chapter4,
    chapter6,
    code_block,
    figure,
    h1,
    h2,
    h3,
    set_run,
    setup_document,
    table,
)

OUT = HERE / "福州大学本科毕业论文_密码子优化.docx"


# ------------------------------------------------------------------ 前置部分
def big_title(doc, text: str, size: int = 16, new_page: bool = False) -> None:
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(6)
    paragraph.paragraph_format.space_after = Pt(18)
    paragraph.paragraph_format.line_spacing = 1.5
    paragraph.paragraph_format.page_break_before = new_page
    set_run(paragraph.add_run(text), east_asia=HEAD_FONT, size=size, bold=True)


def keywords(doc, label: str, text: str) -> None:
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.line_spacing = 1.5
    paragraph.paragraph_format.space_before = Pt(12)
    set_run(paragraph.add_run(label), bold=True)
    set_run(paragraph.add_run(text))


def add_toc(doc) -> None:
    """插入目录占位标记。

    真正的目录由 Word 的 TablesOfContents.Add 生成（见 README 中的构建步骤），
    这样得到的是原生目录域，页码与样式均由 Word 维护。
    """
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.line_spacing = 1.5
    set_run(paragraph.add_run("[[TOC]]"), size=12)


def vspace(doc, centimeters: float) -> None:
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.line_spacing = Cm(centimeters)
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)


def _cell_bottom_border(cell, size: int = 8) -> None:
    borders = OxmlElement("w:tcBorders")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(size))
    bottom.set(qn("w:space"), "0")
    bottom.set(qn("w:color"), "000000")
    borders.append(bottom)
    cell._tc.get_or_add_tcPr().append(borders)


def cover(doc) -> None:
    """封面：校名、论文题目、学院专业学号姓名等信息。"""
    section = doc.sections[0]
    for paragraph in list(section.header.paragraphs):
        paragraph.text = ""
    for paragraph in list(section.footer.paragraphs):
        paragraph.text = ""

    vspace(doc, 1.5)
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_after = Pt(0)
    set_run(title.add_run("福  州  大  学"), east_asia=HEAD_FONT, size=28, bold=True)

    vspace(doc, 0.35)
    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.paragraph_format.space_after = Pt(0)
    set_run(subtitle.add_run("本科毕业论文（设计）"), east_asia=HEAD_FONT, size=22, bold=True)

    vspace(doc, 3.0)
    name = doc.add_paragraph()
    name.alignment = WD_ALIGN_PARAGRAPH.CENTER
    name.paragraph_format.space_after = Pt(0)
    name.paragraph_format.line_spacing = 1.5
    set_run(name.add_run("约束感知的密码子优化算法设计与系统实现"), east_asia=HEAD_FONT, size=20, bold=True)

    vspace(doc, 0.15)
    english = doc.add_paragraph()
    english.alignment = WD_ALIGN_PARAGRAPH.CENTER
    english.paragraph_format.line_spacing = 1.2
    set_run(english.add_run("Constraint-Aware Codon Optimization: Algorithm Design and System Implementation"),
            size=12)

    vspace(doc, 3.2)
    rows = [
        ("学　　院", "计算机与大数据学院"),
        ("专　　业", "软件工程"),
        ("学　　号", "102400116"),
        ("姓　　名", "黄博文"),
        ("课程名称", "生物计算"),
        ("指导教师", ""),
    ]
    tbl = doc.add_table(rows=len(rows), cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    twips = [int(width * 567) for width in (3.6, 6.2)]
    tbl_w = tbl._tbl.tblPr.find(qn("w:tblW"))
    if tbl_w is not None:
        tbl_w.set(qn("w:type"), "dxa")
        tbl_w.set(qn("w:w"), str(sum(twips)))
    for grid_col, width in zip(tbl._tbl.tblGrid.gridCol_lst, twips):
        grid_col.set(qn("w:w"), str(width))
    for row_index, (label, value) in enumerate(rows):
        row = tbl.rows[row_index]
        row.height = Cm(1.0)
        left, right = row.cells
        left.width = Cm(3.6)
        right.width = Cm(6.2)
        left.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        right.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        left_p = left.paragraphs[0]
        left_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        left_p.paragraph_format.line_spacing = 1.0
        set_run(left_p.add_run(label + "："), size=14)
        right_p = right.paragraphs[0]
        right_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        right_p.paragraph_format.line_spacing = 1.0
        set_run(right_p.add_run(value), size=14)
        _cell_bottom_border(right)

    vspace(doc, 3.6)
    date = doc.add_paragraph()
    date.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run(date.add_run("2026 年 12 月"), size=16)


def declaration(doc) -> None:
    """独创性声明，单独一页，不进入目录。"""
    vspace(doc, 1.6)
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_after = Pt(24)
    title.paragraph_format.line_spacing = 1.5
    set_run(title.add_run("独  创  性  声  明"), east_asia=HEAD_FONT, size=18, bold=True)

    paragraphs = [
        "本人郑重声明：所呈交的毕业论文（设计）《约束感知的密码子优化算法设计与系统实现》是本人在"
        "课程学习的基础上独立完成的研究成果。除文中已经注明引用的内容外，本论文不包含任何其他个人"
        "或集体已经发表或撰写过的作品成果。对本文的研究做出重要贡献的个人和集体，均已在文中以明确"
        "方式标明。",
        "本人完全了解学校有关保留、使用毕业论文（设计）的规定，同意学校保留并向国家有关部门或机构"
        "送交论文的复印件和电子版，允许论文被查阅和借阅。",
        "本人郑重承诺：本声明内容真实有效，如有不实之处，愿承担相应责任。",
    ]
    for text in paragraphs:
        body(doc, text)

    vspace(doc, 2.0)
    for text in ("作者签名：黄博文", "2026 年 12 月"):
        line = doc.add_paragraph()
        line.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        line.paragraph_format.line_spacing = 1.5
        line.paragraph_format.space_after = Pt(6)
        set_run(line.add_run(text), size=12)


def acknowledgements(doc) -> None:
    h1(doc, "致谢")
    body(doc, "本论文与配套系统是在「生物计算」课程的学习过程中完成的。感谢课程老师在课堂上系统讲解的"
              "序列分析、算法设计与性能评估方法，这些内容构成了本工作的知识基础；课程对选题开放、"
              "对实现质量提出要求的安排，也促使我把课堂上的算法真正落成一套可运行、可验证的工具。")
    body(doc, "感谢开源社区。密码子使用数据来自 Kazusa 密码子使用数据库，酶切位点信息参考 REBASE，"
              "基准蛋白序列取自 UniProt，这些公开数据让实验得以建立在真实序列之上；Biopython 提供了"
              "CAI 的交叉验证实现，DNA Chisel 作为对照工具让我能客观判断本文方法的位置。")
    body(doc, "感谢一起上课的同学在日常讨论中给出的意见，尤其是关于结果可解释性与界面操作顺序的建议。"
              "感谢家人一直以来的支持，让我可以安心完成课程与项目。")
    body(doc, "论文与系统仍有不足，例如滑窗 GC 仍由启发式修复、宿主覆盖有限，这些问题已在第 7 章说明。"
              "文中如有疏漏，责任由本人承担。")


def start_body_section(doc) -> None:
    """从摘要开始新起一节：页眉重新设置，页码从 1 开始。"""
    new = doc.add_section(WD_SECTION.NEW_PAGE)
    new.header.is_linked_to_previous = False
    header = new.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run(header.add_run("福州大学本科毕业论文（设计）"), size=9)

    new.footer.is_linked_to_previous = False
    footer = new.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer.add_run()
    for tag, attr, text in [
        ("w:fldChar", "begin", None),
        ("w:instrText", None, "PAGE"),
        ("w:fldChar", "end", None),
    ]:
        element = OxmlElement(tag)
        if attr:
            element.set(qn("w:fldCharType"), attr)
        if text:
            element.set(qn("xml:space"), "preserve")
            element.text = text
        run._r.append(element)
    set_run(run, size=10.5)

    sect_pr = new._sectPr
    pg_num = OxmlElement("w:pgNumType")
    pg_num.set(qn("w:start"), "1")
    cols = sect_pr.find(qn("w:cols"))
    if cols is not None:
        cols.addprevious(pg_num)
    else:
        sect_pr.append(pg_num)


def reference(doc, text: str) -> None:
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.line_spacing = 1.5
    paragraph.paragraph_format.left_indent = Cm(1.0)
    paragraph.paragraph_format.first_line_indent = Cm(-1.0)
    set_run(paragraph.add_run(text), size=CAPTION_SIZE)


# ------------------------------------------------------------------ 正文
def abstract(doc) -> None:
    big_title(doc, "摘    要")
    body(doc, "密码子优化是合成生物学中异源表达的基础步骤：在不改变蛋白序列的前提下，把编码序列改写成"
              "宿主偏好的同义密码子，以提高翻译效率。真实基因合成还受一系列工程约束限制，例如全局与局部"
              "GC 含量、同聚物长度、限制性内切酶识别位点以及内部核糖体结合位点类似序列。现有工具通常把"
              "这些约束整体交给通用求解器，难以同时兼顾最优性、可解释性与实现复杂度。")
    body(doc, "本文提出一种按约束“可状态化”程度分层的求解方法。对于只依赖长度有界窗口的局部模式约束，"
              "把全部禁用模式编译成一台 Aho-Corasick 自动机，在自动机状态上做动态规划，可证明得到全局最优解；"
              "对于全局 GC 与滑窗 GC 这类无法压缩为有限状态的聚合约束，用带增量评估与违规感知邻域的"
              "模拟退火做最小代价修复，并以“先可行、再最优”的两阶段策略收尾；最后用一套不复用求解器代码的"
              "独立校验器复核翻译一致性与全部约束。")
    body(doc, "在此基础上实现了开源工具 Codon Design Studio，包含算法内核、命令行、REST 服务与 Vue 3 前端，"
              "支持四种宿主、约束配置、设计历史管理与 FASTA/GenBank 导出。在 50 条真实大肠杆菌蛋白上的"
              "对比实验表明：本方法在 100% 满足全部约束的同时平均 CAI 达到 0.966，略高于 DNA Chisel 的"
              "0.963；精确 DP 消除全部模式违规的适应度代价约 1.6%，GC 修复再付出约 1.8%。66 个单元与"
              "接口测试全部通过。")
    keywords(doc, "关键词：", "密码子优化；密码子适应指数；Aho-Corasick 自动机；动态规划；模拟退火")


def abstract_en(doc) -> None:
    big_title(doc, "Abstract", new_page=True)
    body(doc, "Codon optimization is a fundamental step for heterologous expression in synthetic biology. "
              "It rewrites a coding sequence with host-preferred synonymous codons without changing the "
              "protein, so that translation efficiency can be improved. Real gene synthesis is further "
              "restricted by engineering constraints such as global and local GC content, homopolymer "
              "runs, restriction enzyme sites and internal Shine-Dalgarno-like motifs. Existing tools "
              "usually hand all constraints to a general-purpose solver, which makes optimality, "
              "interpretability and implementation cost hard to balance.")
    body(doc, "This thesis proposes a layered method based on how far each constraint can be encoded "
              "into finite states. Local pattern constraints that depend only on a bounded window are "
              "compiled into an Aho-Corasick automaton, and a dynamic program over automaton states "
              "returns a provably optimal sequence. Aggregated constraints such as global and sliding "
              "window GC content cannot be compressed into finite states, so they are repaired by "
              "simulated annealing with incremental evaluation and violation-aware neighbourhood moves, "
              "followed by a feasible-then-optimal polishing stage. An independent validator, which "
              "shares no detection code with the solver, finally checks translation consistency and all "
              "constraints.")
    body(doc, "An open-source tool, Codon Design Studio, is implemented with an algorithm kernel, a "
              "command line interface, a REST service and a Vue 3 front end; it supports four hosts, "
              "configurable constraints, design history and FASTA/GenBank export. On 50 real "
              "Escherichia coli proteins, the method satisfies all constraints in 100% of cases with a "
              "mean CAI of 0.966, slightly higher than the 0.963 of DNA Chisel. The exact dynamic "
              "program removes all pattern violations at a cost of about 1.6% CAI, and GC repair costs "
              "a further 1.8%. All 66 unit and interface tests pass.")
    keywords(doc, "Keywords: ", "codon optimization; codon adaptation index; Aho-Corasick automaton; "
                                 "dynamic programming; simulated annealing")


def chapter1(doc) -> None:
    h1(doc, "第1章  绪论")
    body(doc, "本章介绍课题的研究背景与意义，梳理密码子优化与序列约束求解的国内外研究现状，说明本文的"
              "主要工作和创新点，最后给出论文的组织结构。")

    h2(doc, "1.1  研究背景与意义")
    body(doc, "合成生物学与基因工程常常需要把来自某一物种的目标基因放到另一个宿主中表达，例如在大肠杆菌"
              "中生产人源蛋白或工业酶。不同物种在长期进化中形成了不同的密码子使用偏好，同义密码子虽然"
              "编码相同的氨基酸，却对应不同的转运 RNA 丰度与翻译速率[8]。若直接使用原物种的编码序列，"
              "核糖体在宿主中可能出现等待、停滞甚至提前终止，导致表达量偏低[5]。密码子优化通过把每个"
              "氨基酸替换为宿主偏好的同义密码子来缓解这一问题，已成为基因合成流程中的标准步骤[1]。")
    body(doc, "然而，真实的可合成基因并不只追求“密码子偏好”。序列的 GC 含量影响合成成本、PCR 扩增"
              "以及 mRNA 的二级结构；连续同碱基（同聚物）与短重复序列容易在化学合成与装配中出错；"
              "限制性内切酶识别位点会妨碍后续的克隆与组装[17]；编码区内部的核糖体结合位点类似序列可能"
              "引起异常的翻译起始[13]。这些工程约束与密码子偏好往往互相冲突：提高 CAI 常伴随 GC 升高，"
              "消除酶切位点又要牺牲部分高频密码子。因此，密码子优化的实质是一个带约束的组合优化问题，"
              "而不是简单的查表替换。")
    body(doc, "把这一问题做成可解释、可复现、可离线运行的工具，对教学实验与中小规模基因设计具有实际"
              "价值：使用者既能得到满足全部工程约束的序列，也能看到代价花在哪里、约束为何无法满足。"
              "这正是本文工作的出发点。")

    h2(doc, "1.2  国内外研究现状")
    h3(doc, "1.2.1  密码子优化指标与数据基础")
    body(doc, "Sharp 与 Li 于 1987 年提出密码子适应指数（CAI），用一组高表达基因的密码子频率作为参考，"
              "以相对适应度的几何平均衡量序列与宿主偏好的匹配程度[1]；此前他们已用相对同义密码子使用度"
              "（RSCU）刻画密码子使用的偏倚[2]，并对多个物种的密码子使用模式做了系统比较[3]。Kazusa"
              "密码子使用数据库汇总了 GenBank 中各物种的密码子计数，是目前最常用的参考数据来源[4]。"
              "此后的大量工作表明，密码子选择还会通过 mRNA 结构、翻译速率与折叠共翻译等机制影响表达"
              "[7][9][10][11]，CAI 只是其中一个可计算的侧面。Welch 等通过大规模合成基因实验比较了"
              "CAI、GC 含量与 mRNA 结构等参数对表达的影响[6]，说明单一指标并不足以决定表达水平。")
    h3(doc, "1.2.2  序列设计工具与求解方法")
    body(doc, "面向工程约束的序列设计工具以 DNA Chisel 为代表，它用一套声明式的约束描述语言表达密码子"
              "偏好、GC 含量、重复序列与酶切位点等要求，并调用整数线性规划与局部搜索求解[12]；RBS "
              "Calculator 则聚焦翻译起始，通过热力学模型设计核糖体结合位点[13]。这些工具功能完备，"
              "但通常把全部约束交给同一个通用求解器：好处是表达力强，代价是求解时间随规模增长较快，"
              "且难以说明哪一部分结果是精确最优、哪一部分只是启发式可行。")
    body(doc, "从算法角度看，多模式匹配可用 Aho-Corasick 自动机在 O(n+m) 时间内完成[14]，而模拟退火"
              "是求解大规模组合优化问题的经典启发式方法[15]。如何把这两类方法按约束性质组合起来，"
              "在保证精确性的同时控制实现复杂度，仍有讨论空间。")

    h2(doc, "1.3  本文主要工作与创新点")
    body(doc, "本文围绕“约束感知的密码子优化”完成以下工作。")
    body(doc, "（1）提出约束分层：按约束能否压缩为有限状态，把酶切位点、同聚物、内部 SD 等局部模式约束"
              "与全局 GC、滑窗 GC 等聚合约束分开处理，并给出滑窗约束无法状态化的论证（窗口长度 60 时"
              "状态数为 2 的 59 次方）。")
    body(doc, "（2）给出精确算法：把禁用模式编译为 Aho-Corasick 自动机，在自动机状态上做动态规划，"
              "证明其在模式约束下返回全局最优解，并处理了跨密码子边界与终止密码子拼接两个实现细节。")
    body(doc, "（3）给出修复算法：以增量维护的窗口计数和违规感知邻域做模拟退火，配合“先可行、再最优”"
              "的两阶段策略，把基准集可行率从 96% 提升到 100%。")
    body(doc, "（4）实现并开源了完整系统：算法内核、命令行、REST 服务、Vue 3 前端与独立校验器，"
              "并在 50 条真实蛋白上与 DNA Chisel 做了统一口径的对比。")
    body(doc, "创新点在于：把“模式约束可压缩为有限状态”这一性质用于密码子优化，使局部约束的处理从"
              "启发式升级为可证明最优，同时明确划出启发式的适用边界，而不是笼统地宣称全局最优。")

    h2(doc, "1.4  论文组织结构")
    body(doc, "全文共七章。第 1 章介绍背景、现状与主要工作；第 2 章给出遗传密码、CAI 与相关算法和"
              "工程工具的理论基础；第 3 章完成需求分析与总体设计，包括架构、模块、数据库与接口；"
              "第 4 章详细论述算法设计；第 5 章说明系统实现；第 6 章给出测试方案、对比实验、消融实验"
              "与案例研究；第 7 章总结全文并展望后续工作。")


def chapter2(doc) -> None:
    h1(doc, "第2章  相关理论与技术基础")
    body(doc, "本章介绍遗传密码与密码子使用偏好、密码子适应指数等指标，归纳序列设计中常见的工程约束，"
              "并说明本文用到的自动机、模拟退火与 Web 技术。")

    h2(doc, "2.1  遗传密码与密码子使用偏好")
    body(doc, "标准遗传密码用 64 个三联体密码子编码 20 种氨基酸与翻译终止信号，其中甲硫氨酸（ATG）与"
              "色氨酸（TGG）各只有一个密码子，其余氨基酸对应 2 至 6 个同义密码子，这种冗余称为密码子的"
              "简并性[20]。不同物种、甚至同一基因组中不同表达水平的基因，对同义密码子的使用并不均匀："
              "高表达基因倾向于使用与丰度较高的 tRNA 相匹配的密码子，以缩短核糖体等待时间[8]。")
    body(doc, "密码子偏好还与基因组 GC 含量、突变偏倚和选择压力相关，因此它是统计意义上的倾向，而非"
              "硬性规则。把偏好当作优化目标时，需要明确所选参考集与宿主，否则不同工具给出的“最优”"
              "序列可能差异很大[3][4]。")

    h2(doc, "2.2  密码子适应指数与相对同义密码子使用度")
    body(doc, "密码子适应指数（CAI）由 Sharp 与 Li 提出[1]。对每个密码子 c，先计算其相对适应度"
              "w(c)=f(c)/max f(c′)，其中 f 为参考集的密码子频率、c′ 遍历同一氨基酸的同义密码子；"
              "序列的 CAI 是全部密码子相对适应度的几何平均。由于甲硫氨酸与色氨酸的相对适应度恒为 1，"
              "按原始定义不计入平均，本文实现同样排除，以免虚高。")
    body(doc, "相对同义密码子使用度（RSCU）则用于描述单个密码子的偏倚程度，等于该密码子的观测次数"
              "除以它在同义家族中的期望次数[2]：RSCU 大于 1 表示使用偏多，小于 1 表示偏少。RSCU 适合"
              "做描述性统计，CAI 适合做优化目标，二者在本文中都有实现并参与测试。")
    body(doc, "本文的密码子频率来自 Kazusa 数据库[4]。该库的统计值保留两位小数，同一氨基酸家族内"
              "求和可能为 0.99 或 1.01，直接使用会让严格的归一化校验失败。注意到相对适应度对家族内"
              "整体缩放不变，本文在加载时按家族重新归一化，既通过校验也不改变任何下游结果。")

    h2(doc, "2.3  序列设计中的工程约束")
    body(doc, "本文考虑的约束可以分为五类。全局 GC 含量约束整条序列的 G+C 比例，通常取 40%–60%；"
              "滑窗 GC 约束任意长度 W（默认 60 nt）的窗口中 G+C 的比例，用于避免局部 GC 过高或过低"
              "带来的结构问题；同聚物约束限制单碱基连续重复的长度；限制性内切酶位点约束要求序列中"
              "不出现常用酶的识别序列[17]；内部 SD 约束要求编码区内部不出现类似核糖体结合位点的"
              "序列，以免产生异常的翻译起始[13]。")
    body(doc, "识别位点常含有 IUPAC 简并碱基，例如 N 表示任意碱基、R 表示 A 或 G[16]，需要先展开为"
              "具体序列再参与匹配。本文内置 30 种常用 II 型限制性内切酶的识别位点，并支持按需增删。")
    body(doc, "从计算性质看，上述约束并不等价：前四类中的模式类约束只依赖长度有界的局部窗口，"
              "而 GC 类约束依赖整条序列或任意长窗口的累计量。这一差异是第 4 章分层算法的依据。")

    h2(doc, "2.4  关键算法与工程工具")
    h3(doc, "2.4.1  Aho-Corasick 自动机")
    body(doc, "Aho-Corasick 算法把一组模式构造为有限状态自动机：先建 trie，再按广度优先计算失败指针，"
              "使匹配过程无需回溯，时间复杂度为 O(n+m)，其中 n 为文本长度、m 为全部模式长度之和[14]。"
              "本文还把输出标记沿失败链继承，使得“当前状态是否为输出态”等价于“已读前缀是否命中任一"
              "模式”，从而可以直接作为动态规划的状态约束使用。")
    h3(doc, "2.4.2  模拟退火")
    body(doc, "模拟退火从初始解出发，在邻域中随机产生新解，按 Metropolis 准则接受：目标变好则接受，"
              "变差则以概率 exp(−ΔE/T) 接受，温度 T 随迭代缓慢下降[15]。它不要求目标函数可微，"
              "适合处理带离散约束的序列设计问题；缺点是结果依赖初值与随机种子，需要通过多次运行或"
              "确定性收尾来稳定质量。")
    h3(doc, "2.4.3  Web 技术栈")
    body(doc, "系统后端采用 Flask 提供 REST 接口[22]，前端采用 Vue 3 的单文件组件与响应式状态管理[21]，"
              "构建工具为 Vite，设计历史用 Python 标准库自带的 SQLite 持久化。算法内核不依赖任何 Web "
              "框架，可被命令行、服务和测试独立调用；测试用 pytest 组织，并用 Biopython 的 CAI 实现做"
              "交叉验证[19]。")

    h2(doc, "2.5  本章小结")
    body(doc, "本章说明了密码子偏好的生物学来源与 CAI、RSCU 两个常用指标，归纳了五类工程约束及其计算"
              "性质差异，并介绍了 Aho-Corasick 自动机、模拟退火与所选 Web 技术栈。这些内容构成后续"
              "算法设计与系统实现的基础。")


def chapter3(doc) -> None:
    h1(doc, "第3章  系统需求分析与总体设计")
    body(doc, "本章从使用场景出发给出功能与非功能需求，在此基础上确定系统的总体架构、模块划分、"
              "数据库结构与接口约定。")

    h2(doc, "3.1  需求分析")
    body(doc, "系统的目标用户是需要为大肠杆菌等宿主设计编码序列的研究生与实验人员。典型流程是：粘贴"
              "一条蛋白序列，选择宿主与约束，得到可直接合成的 CDS 及其质量指标；若结果不可行，需要"
              "知道是哪条约束卡住了。据此整理功能需求如表 3-1 所示。")
    table(
        doc,
        ["编号", "功能需求", "说明"],
        [
            ["F1", "序列与宿主输入", "粘贴蛋白序列，选择大肠杆菌、酿酒酵母或人宿主"],
            ["F2", "约束配置", "全局 GC 区间、滑窗长度与区间、同聚物上限、是否规避酶切位点"],
            ["F3", "约束下设计", "输出 CDS 及 CAI、GC、违规明细，支持随机种子与迭代次数"],
            ["F4", "独立校验", "对任意 CDS 复核翻译一致性与全部约束，给出违规位置"],
            ["F5", "历史管理", "保存每次设计的参数与结果，可回看并重新校验"],
            ["F6", "导出与命令行", "支持 FASTA、GenBank 与 JSON 输出，提供命令行子命令"],
        ],
        "表 3-1  功能需求",
        widths=[1.8, 4.2, 9.5],
        left_cols=(1, 2),
    )
    body(doc, "非功能需求主要有四点。其一是可复现：同一输入与随机种子必须得到相同序列，为此所有随机"
              "过程都显式接收种子。其二是可离线：密码子表、酶切位点等数据随包分发，不依赖联网查询。"
              "其三是可解释：结果不仅给出指标，还要给出违规的规则名与位置。其四是可测试：内核与接口"
              "分层，便于单元测试与交叉验证。性能方面，600 个残基以内的序列应在秒级完成设计。")

    h2(doc, "3.2  总体架构")
    body(doc, "系统采用三层结构，如图 3-1 所示。客户端层提供 Vue 3 单页应用与命令行两种入口；服务层"
              "由 Flask 暴露 REST 接口并用 SQLite 保存设计历史；算法层是独立的 Python 包 codonopt，"
              "负责密码子表、指标计算、约束判定、求解与校验。")
    figure(doc, "fig_3_1_architecture.png", "图 3-1  系统总体架构", width_cm=14.5)
    body(doc, "这样划分的关键考虑是依赖方向：算法层不引用 Flask 或数据库，服务层只做参数转换与持久化。"
              "因此内核可以被命令行、Web 服务与基准脚本共享，也能在没有服务进程的环境下单独测试；"
              "前端则通过统一的 JSON 契约与后端交互，二者可独立开发与部署。")

    h2(doc, "3.3  模块划分")
    body(doc, "按职责把代码划分为若干模块，如表 3-2 所示。模块之间只通过数据结构与函数签名耦合，"
              "约束对象统一实现 check 与 patterns 两个方法，新增约束不需要改动求解器主流程。")
    table(
        doc,
        ["模块", "职责", "关键内容"],
        [
            ["tables", "密码子表与宿主", "遗传密码、Kazusa 频率加载、相对适应度缓存"],
            ["sequence", "序列基础操作", "输入规范化、翻译、反向翻译、GC 计算"],
            ["usage", "使用指标", "CAI、RSCU、滑窗 GC 曲线"],
            ["automaton", "多模式匹配", "Aho-Corasick 自动机与命中查询"],
            ["constraints", "约束定义", "全局/滑窗 GC、同聚物、酶切位点、内部 SD"],
            ["solvers", "求解器", "精确 DP、模拟退火、两阶段设计流程"],
            ["validate", "独立校验器", "逐位扫描与正则复核，输出违规明细"],
            ["server / web", "服务与界面", "Flask 接口、SQLite 持久化、Vue 3 前端"],
        ],
        "表 3-2  模块划分",
        widths=[3.2, 4.3, 8.0],
        left_cols=(1, 2),
    )

    h2(doc, "3.4  数据库设计")
    body(doc, "系统只保存设计历史，用一张表即可满足需求，结构如表 3-3 所示。原始请求参数以 JSON 文本"
              "存入 params 字段，既能完整复原当时的约束配置，也避免为每种约束单独建列；读取时再解析，"
              "用于“重新校验”这一操作。")
    table(
        doc,
        ["字段", "类型", "说明"],
        [
            ["id", "INTEGER", "主键，自增"],
            ["created_at", "TEXT", "创建时间，ISO 8601 字符串"],
            ["host", "TEXT", "宿主键，如 ecoli_k12"],
            ["protein / nt", "TEXT", "目标蛋白序列与设计出的 CDS"],
            ["cai / gc", "REAL", "设计结果的两个核心指标"],
            ["feasible", "INTEGER", "是否满足全部约束，1/0"],
            ["params", "TEXT", "原始请求参数的 JSON 文本"],
        ],
        "表 3-3  设计历史表结构",
        widths=[3.0, 2.8, 9.7],
        left_cols=(2,),
    )
    code_block(
        doc,
        [
            "CREATE TABLE IF NOT EXISTS designs (",
            "    id          INTEGER PRIMARY KEY AUTOINCREMENT,",
            "    created_at  TEXT    NOT NULL,",
            "    host        TEXT    NOT NULL,",
            "    protein     TEXT    NOT NULL,",
            "    nt          TEXT    NOT NULL,",
            "    cai         REAL    NOT NULL,",
            "    gc          REAL    NOT NULL,",
            "    feasible    INTEGER NOT NULL,",
            "    params      TEXT    NOT NULL",
            ");",
        ],
    )

    h2(doc, "3.5  接口设计")
    body(doc, "服务层对外提供六个接口，覆盖健康检查、宿主列表、设计、校验与历史查询，如表 3-4 所示。"
              "接口统一返回 JSON，错误响应包含 error 与 kind 两个字段，前端据此区分“输入非法”与"
              "“约束不可行”两类情况。")
    table(
        doc,
        ["接口", "方法", "功能", "错误码"],
        [
            ["/api/health", "GET", "健康检查与版本号", "—"],
            ["/api/hosts", "GET", "宿主列表及各密码子权重", "—"],
            ["/api/design", "POST", "约束下设计 CDS 并入库", "400 / 409"],
            ["/api/validate", "POST", "独立校验任意 CDS", "400"],
            ["/api/history", "GET", "最近的设计记录摘要", "—"],
            ["/api/history/{id}", "GET", "单条设计详情", "404"],
        ],
        "表 3-4  REST 接口",
        widths=[4.6, 2.0, 5.4, 3.5],
        left_cols=(2,),
    )
    body(doc, "其中 400 表示请求参数非法或序列含有不支持的字符，409 表示在给定模式约束下不存在可行解。"
              "把“不可行”与“参数错误”区分开，使用户能判断应该放宽约束还是修正输入。")

    h2(doc, "3.6  本章小结")
    body(doc, "本章明确了六项功能需求与四项非功能需求，确定了客户端、服务层、算法层三层架构，划分了"
              "八个核心模块，给出单表历史库的设计与六个 REST 接口的契约。这些设计为第 4 章的算法与"
              "第 5 章的实现提供了边界清晰的载体。")


def chapter5(doc) -> None:
    h1(doc, "第5章  系统实现")
    body(doc, "本章说明开发环境与工程结构，然后依次介绍算法内核、后端服务、前端界面与命令行部署的"
              "实现要点。")

    h2(doc, "5.1  开发环境与工程结构")
    body(doc, "开发与测试环境为 Windows 11、AMD Ryzen 9 7945HX、Python 3.14.7；后端使用 Flask 3.1，"
              "前端使用 Vue 3.5 与 Vite 6，数据库为 Python 标准库自带的 SQLite。算法内核除测试依赖"
              "Biopython 外不引入第三方计算库，便于部署与审计。工程结构如表 5-1 所示。")
    table(
        doc,
        ["目录", "内容"],
        [
            ["codonopt/", "算法内核：密码子表、指标、自动机、约束、求解器、校验器、命令行"],
            ["server/", "Flask 应用工厂、REST 接口、SQLite 持久化"],
            ["web/", "Vue 3 前端源码与构建产物"],
            ["tests/", "66 个单元与接口测试"],
            ["bench/", "基准数据抓取与四组方法对比脚本、结果表"],
            ["data/codon_usage/", "Kazusa 密码子使用表（CSV）"],
            ["paper/", "论文插图、统计结果与文档构建脚本"],
        ],
        "表 5-1  工程结构",
        widths=[3.8, 11.7],
        left_cols=(1,),
    )

    h2(doc, "5.2  算法内核实现")
    body(doc, "内核以 dataclass 描述宿主与约束，以纯函数组织计算，便于测试与复用。密码子表加载后按"
              "氨基酸家族重新归一化，并用 functools.cache 缓存相对适应度字典，避免在逐位计算中重复"
              "查表与除法。")
    body(doc, "求解部分由三个函数串成：solve 在自动机状态上做动态规划，返回密码子列表或空；repair 在"
              "其基础上做模拟退火与爬山收尾；design 负责组装约束、调用前两者并用校验器复核。终止密码子"
              "在 design 中先拼接到蛋白序列末尾，再统一交给 solve，从而避免“优化完成后再追加终止符”"
              "引入新的酶切位点。")
    body(doc, "退火实现维护四个增量量：当前对数适应度总和、GC 碱基总数、滑窗 GC 计数数组与越界窗口"
              "集合。一次同义替换只改动 3 个碱基，因此只需更新受影响的 O(W) 个窗口；若存在越界窗口，"
              "有 70% 的概率从这些窗口覆盖的密码子中抽取替换位置，使搜索集中在问题区域。设计入口的核心"
              "调用如下。")
    code_block(
        doc,
        [
            "target = protein_norm + (\"*\" if add_stop else \"\")",
            "codons = solve(target, host_obj, automaton)      # 精确 DP",
            "for attempt_seed, attempt_iterations in ((seed, T), (seed + 1, 2 * T)):",
            "    repaired, stats = repair(codons, host_obj, constraints, ...)",
            "    report = validate_design(nt, protein_norm, host_obj, constraints)",
            "    if report.ok: break",
        ],
    )

    h2(doc, "5.3  后端服务实现")
    body(doc, "后端采用应用工厂模式：create_app 接收数据库路径，完成建表、注册路由并挂载跨域响应头，"
              "便于测试时传入临时数据库。设计与校验接口共用同一个参数解析函数，把请求中的 GC 区间、"
              "窗口参数、同聚物上限与开关转换成约束对象列表，保证 Web 与命令行使用同一套默认值。")
    body(doc, "异常处理遵循第 3 章的约定：InfeasibleError 映射为 409，序列错误与参数错误映射为 400，"
              "未知路径在 API 前缀下返回 404。前端构建产物存在时，服务还会托管静态资源，并对非 API"
              "路径回退到 index.html，从而支持单页应用的路由刷新。数据库访问封装成上下文管理器，"
              "退出时统一提交并关闭连接，避免连接泄漏。")

    h2(doc, "5.4  前端界面实现")
    body(doc, "前端为单页应用，页面由顶栏、输入面板、结果面板与历史列表组成，如图 5-1 所示。整体采用"
              "紫色强调色与浅灰背景，左侧集中输入与约束，右侧展示结果，符合“配置—执行—查看”的"
              "操作顺序。")
    figure(doc, "fig_5_1_ui.png", "图 5-1  系统主界面", width_cm=13.0)
    body(doc, "组件职责如表 5-2 所示。App 组件持有表单与结果两个响应式状态，子组件只通过属性接收数据、"
              "通过事件上报操作，避免跨层修改状态。滑窗 GC 曲线用原生 SVG 绘制，不引入图表库，"
              "便于控制样式与体积。")
    table(
        doc,
        ["组件", "职责"],
        [
            ["App.vue", "表单与结果状态、调用接口、组织页面布局"],
            ["ControlPanel.vue", "蛋白序列输入、宿主与约束配置、触发设计、示例序列填充"],
            ["ResultPanel.vue", "展示 CAI、GC、长度、可行性、违规明细与 CDS 复制"],
            ["GcChart.vue", "用 SVG 绘制滑窗 GC 曲线与约束带"],
            ["HistoryList.vue", "最近设计列表，点击后重新校验并回填结果"],
        ],
        "表 5-2  前端组件",
        widths=[4.2, 11.3],
        left_cols=(1,),
    )
    body(doc, "交互流程为：输入蛋白序列并配置约束后点击“开始设计”，前端提交 POST /api/design；成功时"
              "结果面板刷新并展示指标与违规，失败时按 kind 区分提示“约束不可行”或“输入有误”；"
              "每次成功设计后自动重新拉取历史列表。历史条目点击后会先取回原始参数，再调用校验接口"
              "重新计算，从而保证展示的指标与当前内核版本一致。")

    h2(doc, "5.5  命令行与部署运行")
    body(doc, "除 Web 界面外，系统提供命令行子命令，便于脚本化与批量处理。以下命令在约束下设计一条"
              "大肠杆菌 CDS 并导出 GenBank 文件。")
    code_block(
        doc,
        [
            "pip install -e .                       # 安装内核与 codonopt 命令",
            "codonopt hosts                         # 列出支持的宿主",
            "codonopt design --protein MKTAYIAKQR --host ecoli_k12 \\",
            "        --gc-min 0.4 --gc-max 0.6 --format genbank --out out.gb",
            "codonopt validate --nt ATGAAA... --protein MKTAY...",
        ],
    )
    body(doc, "Web 端先在 web 目录执行 npm install 与 npm run build 生成静态资源，再用 python -m server"
              " 启动服务，默认监听 127.0.0.1 的 5050 端口；开发模式下可让 Vite 开发服务器代理 API 请求，"
              "获得热更新体验。内核不依赖服务进程，因此也可以直接作为 Python 库导入使用。")

    h2(doc, "5.6  本章小结")
    body(doc, "本章说明了工程结构与开发环境，介绍了内核的三个求解函数与退火的增量实现，说明了后端的"
              "应用工厂、错误映射与静态托管，以及前端的组件划分与交互流程，并给出命令行与部署方式。"
              "第 6 章将对系统进行测试与实验评估。")


def chapter7(doc) -> None:
    h1(doc, "第7章  总结与展望")
    h2(doc, "7.1  工作总结")
    body(doc, "本文把密码子优化刻画为带工程约束的组合优化问题，指出难点在于约束而不是目标函数，"
              "并按约束能否压缩为有限状态提出分层求解：局部模式约束用 Aho-Corasick 自动机配合动态规划"
              "求精确最优，聚合约束用带增量评估与违规感知邻域的模拟退火修复，并以两阶段策略保证可行。")
    body(doc, "在此基础上实现了开源工具 Codon Design Studio，包含算法内核、命令行、REST 服务、"
              "Vue 3 前端与独立校验器。50 条真实大肠杆菌蛋白上的实验表明：无约束优化虽然能达到 CAI"
              "上界，但完全不可行；精确 DP 以约 1.6% 的适应度代价消除全部模式违规；模拟退火再以约"
              "1.8% 的代价消除 GC 违规，使可行率达到 100%，平均 CAI 为 0.966，略高于 DNA Chisel 的"
              "0.963。66 个单元与接口测试全部通过，CAI 实现与 Biopython 的相对误差小于 10 的负 9 次方。")
    h2(doc, "7.2  不足与展望")
    body(doc, "第一，实验只覆盖大肠杆菌宿主与一组约束配置。人源与酵母宿主的密码子偏好差异更大，"
              "约束更紧时退火的可达性需要重新评估，后续可补充多宿主基准。")
    body(doc, "第二，滑窗 GC 由启发式修复，不保证全局最优。一个可行的改进是把局部约束的 DP 作为"
              "预处理，再用整数线性规划或列生成处理剩余聚合约束，在可接受的规模内争取更强的最优性保证。")
    body(doc, "第三，目标函数目前只有 CAI。真实表达还受 mRNA 二级结构、密码子对偏倚与翻译速率影响，"
              "后续可把折叠自由能或最小自由能约束纳入进来，并研究其与 GC 约束的耦合。")
    body(doc, "第四，纯 Python 实现的求解速度慢于基于 NumPy 与 ILP 的成熟工具。若面向高通量场景，"
              "可对 DP 与退火做向量化或 C 扩展，并把设计任务改造成异步队列，避免长序列阻塞请求。")


def references(doc) -> None:
    h1(doc, "参考文献")
    refs = [
        "[1] SHARP P M, LI W H. The codon adaptation index—a measure of directional synonymous codon "
        "usage bias, and its potential applications[J]. Nucleic Acids Research, 1987, 15(3): 1281-1295.",
        "[2] SHARP P M, TUOHY T M, MOSURSKI K R. Codon usage in yeast: cluster analysis clearly "
        "differentiates highly and lowly expressed genes[J]. Nucleic Acids Research, 1986, 14(13): "
        "5125-5143.",
        "[3] SHARP P M, COWE E, HIGGINS D G, et al. Codon usage patterns in Escherichia coli, Bacillus "
        "subtilis, Saccharomyces cerevisiae, Schizosaccharomyces pombe, Drosophila melanogaster and "
        "Homo sapiens; a review of the widespread diversity in codon usage[J]. Nucleic Acids Research, "
        "1988, 16(17): 8207-8211.",
        "[4] NAKAMURA Y, GOJOBORI T, IKEMURA T. Codon usage tabulated from international DNA sequence "
        "databases: status for the year 2000[J]. Nucleic Acids Research, 2000, 28(1): 292.",
        "[5] GUSTAFSSON C, GOVINDARAJAN S, MINSHULL J. Codon bias and heterologous protein "
        "expression[J]. Trends in Biotechnology, 2004, 22(7): 346-353.",
        "[6] WELCH M, GOVINDARAJAN S, NESS J E, et al. Design parameters to control synthetic gene "
        "expression in Escherichia coli[J]. PLoS ONE, 2009, 4(9): e7002.",
        "[7] KUDLA G, MURRAY A W, TOLLERVEY D, et al. Coding-sequence determinants of gene expression "
        "in Escherichia coli[J]. Science, 2009, 324(5924): 255-258.",
        "[8] PLOTKIN J B, KUDLA G. Synonymous but not the same: the causes and consequences of codon "
        "bias[J]. Nature Reviews Genetics, 2011, 12(1): 32-42.",
        "[9] QUAX T E F, CLAASSENS N J, SÖLL D, et al. Codon bias as a means to fine-tune gene "
        "expression[J]. Molecular Cell, 2015, 59(2): 149-161.",
        "[10] BOËL G, LETSO R, NEELY H, et al. Codon influence on protein expression in E. coli "
        "correlates with mRNA levels[J]. Nature, 2016, 529(7586): 358-363.",
        "[11] FRUMKIN I, LAJOIE M J, GREGG C J, et al. Codon usage of highly expressed genes affects "
        "proteome-wide translation efficiency[J]. Proceedings of the National Academy of Sciences, "
        "2018, 115(21): E4940-E4949.",
        "[12] ZULKOWER V, ROSSER S. DNA Chisel: a versatile DNA sequence optimizer[J]. Bioinformatics, "
        "2020, 36(13): 4004-4005.",
        "[13] SALIS H M, MIRSKY E A, VOIGT C A. Automated design of synthetic ribosome binding sites to "
        "control protein expression[J]. Nature Biotechnology, 2009, 27(10): 946-950.",
        "[14] AHO A V, CORASICK M J. Efficient string matching: an aid to bibliographic search[J]. "
        "Communications of the ACM, 1975, 18(6): 333-340.",
        "[15] KIRKPATRICK S, GELATT C D, VECCHI M P. Optimization by simulated annealing[J]. Science, "
        "1983, 220(4598): 671-680.",
        "[16] CORNISH-BOWDEN A. Nomenclature for incompletely specified bases in nucleic acid "
        "sequences: recommendations 1984[J]. Nucleic Acids Research, 1985, 13(9): 3021-3030.",
        "[17] ROBERTS R J, VINCZE T, POSFAI J, et al. REBASE—a database for DNA restriction and "
        "modification: enzymes, genes and genomes[J]. Nucleic Acids Research, 2015, 43(D1): D298-D299.",
        "[18] THE UNIPROT CONSORTIUM. UniProt: the Universal Protein Knowledgebase in 2023[J]. "
        "Nucleic Acids Research, 2023, 51(D1): D523-D531.",
        "[19] COCK P J A, ANTAO T, CHANG J T, et al. Biopython: freely available Python tools for "
        "computational molecular biology and bioinformatics[J]. Bioinformatics, 2009, 25(11): "
        "1422-1423.",
        "[20] 王镜岩, 朱圣庚, 徐长法. 生物化学: 上册[M]. 3 版. 北京: 高等教育出版社, 2002.",
        "[21] Vue.js 团队. Vue.js 官方文档[EB/OL]. [2026-11-27]. https://cn.vuejs.org/.",
        "[22] Pallets Projects. Flask Documentation (3.1.x)[EB/OL]. [2026-11-27]. "
        "https://flask.palletsprojects.com/.",
    ]
    for item in refs:
        reference(doc, item)


def main() -> None:
    doc = setup_document()
    doc.core_properties.title = "约束感知的密码子优化算法设计与系统实现"

    cover(doc)
    declaration(doc)
    start_body_section(doc)

    abstract(doc)
    abstract_en(doc)

    big_title(doc, "目    录", new_page=True)
    add_toc(doc)

    chapter1(doc)
    chapter2(doc)
    chapter3(doc)
    chapter4(doc)
    chapter5(doc)
    chapter6(doc)
    chapter7(doc)
    references(doc)
    acknowledgements(doc)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(f"已生成: {OUT}")


if __name__ == "__main__":
    main()
