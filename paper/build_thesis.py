"""生成第 4、6 章的 Word 文档（福州大学本科毕业论文排版惯例）。

用法：
    python paper/build_thesis.py

输出：paper/第4章_第6章_密码子优化.docx
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "paper" / "figures"
OUT = ROOT / "paper" / "第4章_第6章_密码子优化.docx"

STATS = json.loads((ROOT / "paper" / "stats.json").read_text(encoding="utf-8"))
T = STATS["tools"]
UNC, DP, OURS, DC = T["unconstrained"], T["dp_only"], T["ours"], T["dnachisel"]
CASE = STATS["case"]
N = STATS["n_proteins"]
MEAN_LEN = STATS["mean_length"]
MIN_LEN = STATS["min_length"]
MAX_LEN = STATS["max_length"]

BODY_FONT = "宋体"
HEAD_FONT = "黑体"
LATIN_FONT = "Times New Roman"
BODY_SIZE = 12  # 小四
CAPTION_SIZE = 10.5  # 五号


# ---------------------------------------------------------------- 基础排版
def set_run(run, east_asia=BODY_FONT, latin=LATIN_FONT, size=BODY_SIZE, bold=False):
    run.font.name = latin
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor(0, 0, 0)
    rpr = run._element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.append(fonts)
    fonts.set(qn("w:eastAsia"), east_asia)
    fonts.set(qn("w:ascii"), latin)
    fonts.set(qn("w:hAnsi"), latin)
    return run


def setup_document() -> Document:
    document = Document()
    section = document.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(3.0)
    section.right_margin = Cm(2.5)

    normal = document.styles["Normal"]
    normal.font.name = LATIN_FONT
    normal.font.size = Pt(BODY_SIZE)
    normal.element.get_or_add_rPr()
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)

    # 页眉
    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run(header.add_run("福州大学本科毕业论文（设计）"), size=9)
    # 页脚页码
    footer = section.footer.paragraphs[0]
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
    return document


def h1(document: Document, text: str) -> None:
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(18)
    paragraph.paragraph_format.space_after = Pt(12)
    paragraph.paragraph_format.line_spacing = 1.5
    paragraph.paragraph_format.keep_with_next = True
    paragraph.paragraph_format.page_break_before = True
    set_run(paragraph.add_run(text), east_asia=HEAD_FONT, size=16, bold=True)
    paragraph.style = document.styles["Heading 1"]


def h2(document: Document, text: str) -> None:
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(12)
    paragraph.paragraph_format.space_after = Pt(6)
    paragraph.paragraph_format.line_spacing = 1.5
    paragraph.paragraph_format.keep_with_next = True
    set_run(paragraph.add_run(text), east_asia=HEAD_FONT, size=14, bold=True)
    paragraph.style = document.styles["Heading 2"]


def h3(document: Document, text: str) -> None:
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(8)
    paragraph.paragraph_format.space_after = Pt(4)
    paragraph.paragraph_format.line_spacing = 1.5
    paragraph.paragraph_format.keep_with_next = True
    set_run(paragraph.add_run(text), east_asia=HEAD_FONT, size=12, bold=True)
    paragraph.style = document.styles["Heading 3"]


_MARKUP = re.compile(r"(_\{[^}]*\}|\^\{[^}]*\})")


def rich(paragraph, text: str, **run_kwargs) -> None:
    """写入一段文本，支持 ``_{下标}`` 与 ``^{上标}`` 标记。"""
    for piece in _MARKUP.split(text):
        if not piece:
            continue
        if piece.startswith("_{"):
            set_run(paragraph.add_run(piece[2:-1]), **run_kwargs).font.subscript = True
        elif piece.startswith("^{"):
            set_run(paragraph.add_run(piece[2:-1]), **run_kwargs).font.superscript = True
        else:
            set_run(paragraph.add_run(piece), **run_kwargs)


def body(document: Document, text: str, indent: bool = True) -> None:
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.line_spacing = 1.5
    paragraph.paragraph_format.space_after = Pt(0)
    if indent:
        paragraph.paragraph_format.first_line_indent = Pt(BODY_SIZE * 2)
    rich(paragraph, text)


def formula(document: Document, text: str) -> None:
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(6)
    paragraph.paragraph_format.space_after = Pt(6)
    paragraph.paragraph_format.line_spacing = 1.5
    rich(paragraph, text, size=BODY_SIZE)


def caption(document: Document, text: str) -> None:
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(4)
    paragraph.paragraph_format.space_after = Pt(8)
    paragraph.paragraph_format.line_spacing = 1.0
    set_run(paragraph.add_run(text), size=CAPTION_SIZE)


def figure(document: Document, filename: str, text: str, width_cm: float = 14.0) -> None:
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(8)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.keep_with_next = True
    paragraph.add_run().add_picture(str(FIG / filename), width=Cm(width_cm))
    caption(document, text)


def _three_line(table) -> None:
    def border(cell, edge, size):
        tc_pr = cell._tc.get_or_add_tcPr()
        borders = tc_pr.find(qn("w:tcBorders"))
        if borders is None:
            borders = OxmlElement("w:tcBorders")
            tc_pr.append(borders)
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), str(size))
        element.set(qn("w:color"), "000000")
        borders.append(element)

    rows = table.rows
    for cell in rows[0].cells:
        border(cell, "top", 12)
        border(cell, "bottom", 6)
    for cell in rows[-1].cells:
        border(cell, "bottom", 12)


def _cell_margins(tbl, left: int = 100) -> None:
    """为表格设置单元格内边距（单位 twips），避免文字紧贴框线。"""
    mar = OxmlElement("w:tblCellMar")
    for side, width in (("top", 20), ("left", left), ("bottom", 20), ("right", left)):
        element = OxmlElement(f"w:{side}")
        element.set(qn("w:w"), str(width))
        element.set(qn("w:type"), "dxa")
        mar.append(element)
    tbl_pr = tbl._tbl.tblPr
    look = tbl_pr.find(qn("w:tblLook"))
    if look is not None:
        look.addprevious(mar)
    else:
        tbl_pr.append(mar)


def table(document: Document, headers, rows, text: str, widths=None, left_cols=()) -> None:
    caption(document, text)
    tbl = document.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _cell_margins(tbl)
    if widths:
        tbl.autofit = False
        twips = [int(width * 567) for width in widths]  # 1 cm ≈ 567 twips
        tbl_w = tbl._tbl.tblPr.find(qn("w:tblW"))
        if tbl_w is None:
            tbl_w = OxmlElement("w:tblW")
            tbl._tbl.tblPr.append(tbl_w)
        tbl_w.set(qn("w:type"), "dxa")
        tbl_w.set(qn("w:w"), str(sum(twips)))
        for grid_col, width in zip(tbl._tbl.tblGrid.gridCol_lst, twips):
            grid_col.set(qn("w:w"), str(width))
        for row in tbl.rows:
            for cell, width in zip(row.cells, widths):
                cell.width = Cm(width)
    for index, header in enumerate(headers):
        cell = tbl.rows[0].cells[index]
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.line_spacing = 1.0
        set_run(paragraph.add_run(header), size=CAPTION_SIZE, bold=True)
    for row_index, values in enumerate(rows, start=1):
        for col_index, value in enumerate(values):
            paragraph = tbl.rows[row_index].cells[col_index].paragraphs[0]
            paragraph.alignment = (
                WD_ALIGN_PARAGRAPH.LEFT if col_index in left_cols else WD_ALIGN_PARAGRAPH.CENTER
            )
            paragraph.paragraph_format.line_spacing = 1.0
            set_run(paragraph.add_run(str(value)), size=CAPTION_SIZE)
    _three_line(tbl)
    spacer = document.add_paragraph()
    spacer.paragraph_format.space_after = Pt(4)


def code_block(document: Document, lines: list[str]) -> None:
    for index, line in enumerate(lines):
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.line_spacing = 1.0
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.left_indent = Cm(0.8)
        paragraph.paragraph_format.right_indent = Cm(0.4)
        p_pr = paragraph._p.get_or_add_pPr()
        shade = OxmlElement("w:shd")
        shade.set(qn("w:val"), "clear")
        shade.set(qn("w:color"), "auto")
        shade.set(qn("w:fill"), "F5F5FA")
        p_pr.append(shade)
        set_run(paragraph.add_run(line), east_asia="宋体", latin="Consolas", size=9)
        if index == 0:
            paragraph.paragraph_format.space_before = Pt(6)
            paragraph.paragraph_format.keep_with_next = True
    document.add_paragraph().paragraph_format.space_after = Pt(4)


def pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def chapter4(doc: Document) -> None:
    h1(doc, "第4章  密码子优化算法设计")

    body(doc, "本章给出约束感知密码子优化问题的形式化描述，论证约束按“可状态化”与“不可状态化”划分的依据，"
              "并分别给出面向局部模式约束的精确动态规划与面向聚合约束的模拟退火修复，最后说明二者组合后的"
              "整体流程。整体设计如图 4-1 所示。")
    figure(doc, "fig_4_1_pipeline.png", "图 4-1  约束感知密码子优化的整体流程")

    h2(doc, "4.1  问题形式化")
    body(doc, "设目标蛋白序列为 P = p_{1}p_{2}…p_{L}，其中每个 p_{i} 取自 20 种标准氨基酸；目标宿主为 h，"
              "其密码子使用频率由密码子使用数据库给出。对残基 p_{i}，记其同义密码子集合为 S(p_{i})，"
              "则优化的决策变量是一组密码子选择 c_{i} ∈ S(p_{i})，得到的编码序列为 X = c_{1}c_{2}…c_{L}，"
              "长度为 3L。由于遗传密码的简并性，同一蛋白对应至多 6^{L} 种核酸序列，直接枚举不可行。")
    body(doc, "优化目标采用密码子适应指数。定义密码子 c 在宿主 h 下的相对适应度")
    formula(doc, "w_{h}(c) = f_{h}(c) / max{ f_{h}(c′) | c′ ∈ S(aa(c)) }        （4-1）")
    body(doc, "其中 f_{h}(·) 为宿主密码子使用频率，aa(c) 表示密码子 c 编码的氨基酸。CAI 定义为全部密码子相对"
              "适应度的几何平均。为便于逐位优化，对其取对数，把几何平均转化为可加的求和形式，得到等价目标")
    formula(doc, "max  F(X) = Σ_{i=1}^{L} ln w_{h}(c_{i})        （4-2）")
    body(doc, "需要说明两点。第一，甲硫氨酸与色氨酸各只有一个密码子，其相对适应度恒为 1，按 Sharp 与 Li 的"
              "原始定义不计入 CAI，本文实现同样将其排除，以免人为抬高指标。第二，目标函数只刻画密码子偏好，"
              "并不等价于蛋白表达量，这一点将在 6.7 节讨论。")
    body(doc, "除目标函数外，序列还需满足一组工程约束，记为约束集 C。本文考虑的约束包括全局 GC 含量、"
              "滑窗 GC 含量、同聚物长度、限制性内切酶识别位点以及内部核糖体结合位点类似序列。"
              "于是问题可写为在约束集 C 下最大化式（4-2）。")

    h2(doc, "4.2  约束的分类与可状态化分析")
    body(doc, "上述约束在计算性质上并不相同，直接混在一起处理是本问题的主要难点。本文按“是否能把约束压缩"
              "进有限状态”将其分为两类，如表 4-1 所示。")
    table(
        doc,
        ["约束类别", "判据", "代表约束", "本文求解方式"],
        [
            ["局部模式约束", "违规只取决于长度有界的核苷酸窗口", "酶切位点、同聚物、内部 SD", "自动机状态 DP（精确）"],
            ["全局聚合约束", "违规取决于整条序列或任意长窗口的累计量", "全局 GC、滑窗 GC", "模拟退火（启发式）"],
        ],
        "表 4-1  两类约束及其求解方式",
        widths=[2.9, 4.3, 3.9, 4.4],
        left_cols=(1, 2),
    )
    body(doc, "局部模式约束的判定只依赖最近若干个碱基。若最长禁用模式长度为 m，那么“当前前缀是否已经命中"
              "某个模式”完全由长度为 m−1 的后缀决定，可压缩为有限状态。把所有模式合并成一台 Aho-Corasick "
              "自动机后，状态数为 O(Σ|p|)，本文默认的 34 条模式（开启内部 SD 后为 37 条）只产生 157 至"
              "162 个状态，完全可以作为动态规划的一个维度使用。")
    body(doc, "聚合约束则不具备这一性质。以滑窗 GC 为例，窗口长度 W=60 时，要让窗口向前滑动一位后仍能"
              "O(1) 得到新窗口的 GC 计数，就必须知道刚移出窗口的那个碱基属于 G/C 还是 A/T；也就是说，"
              "必须记住最近 W−1 个碱基的类别，状态数为 2^{59}，无法进入动态规划。即使退一步只记录窗口内的"
              "GC 计数，滑窗后仍会因丢失移出碱基的信息而无法正确更新。因此这类约束只能采用启发式方法。")
    body(doc, "这一划分直接决定了本文的算法结构：对局部模式约束求精确最优，对聚合约束做启发式修复，"
              "并在实验中量化启发式带来的适应度损失。相比把全部约束交给一个通用求解器，这种分层方式"
              "既保留了可证明的最优性，也明确了方法的适用边界。")

    h2(doc, "4.3  基于自动机状态的精确动态规划")
    h3(doc, "4.3.1  自动机构造")
    body(doc, "模式集由三部分组成：30 种常用 II 型限制性内切酶的识别位点（含 IUPAC 简并碱基，展开为具体"
              "序列）、四条同聚物模式（A^N、C^N、G^N、T^N）以及三条大肠杆菌内部 SD 类似序列。"
              "按标准 Aho-Corasick 算法先构造 trie，再按广度优先建立失败指针，并把输出标记沿失败链继承，"
              "使得“是否命中任一模式”可以只看当前状态。")
    body(doc, "自动机状态 q 的语义是：在已读入的前缀中，最长的、同时是某个模式前缀的那段后缀所对应的 trie "
              "节点。因此只要 q 不是输出态，前缀中就不含任何完整模式；反之则必然含有。这一性质是 DP "
              "能够正确剪枝的基础。")

    h3(doc, "4.3.2  状态定义与转移")
    body(doc, "记 f[i][q] 为前 i 个密码子已经确定、自动机处于状态 q 时，对数适应度的最大值。转移时枚举"
              "第 i+1 位残基的同义密码子 c，把它当作 3 个碱基连续读入自动机，得到新状态 q′：")
    formula(doc, "f[i+1][q′] = max { f[i][q] + ln w_{h}(c) | δ(q, c) = q′, q′ ∉ F }        （4-3）")
    body(doc, "其中 δ(q,c) 表示连续读入密码子 c 的 3 个碱基后的状态，F 为输出态集合。若读入过程中任一时刻"
              "进入 F，则该密码子在此上下文中被禁用，直接剪枝。初值为 f[0][q₀]=0、其余为负无穷；"
              "最终答案为 max_q f[L][q]，再沿记录的前驱回溯得到具体密码子序列。图 4-2 以一位残基的两个同义"
              "密码子为例，展示了转移如何在自动机状态上推进并在输出态处剪枝。")
    body(doc, "实现上有两个细节影响正确性。其一，模式可能跨越密码子边界，因此必须按碱基而非按密码子推进"
              "自动机；本文在转移时逐碱基读入并在每一步检查输出态。其二，终止密码子若在优化结束后追加，"
              "可能与末位密码子拼出新的酶切位点。实测中确实出现过这类情况：一条 238 残基的序列在追加终止"
              "密码子后于连接处产生了 1 个酶切位点。为此本文将终止密码子作为第 L+1 位一并纳入 DP，"
              "其对目标函数的贡献记为 0，从而在求解阶段就排除该风险。")
    figure(doc, "fig_4_2_dp.png", "图 4-2  自动机状态上的动态规划转移示意")

    h3(doc, "4.3.3  正确性与最优性")
    body(doc, "引理 4-1：对任意前缀 X，其自动机状态 q 唯一确定“X 中是否存在完整禁用模式”这一事实。")
    body(doc, "证明：由 Aho-Corasick 自动机的构造可知，q 对应 X 的最长模式前缀后缀；若 X 含有完整模式，"
              "则该模式在读取到其末位碱基时即进入输出态，且输出标记沿失败链继承，故 q 为输出态。反之，"
              "若 q 为输出态，则存在以当前后缀结尾的模式，X 必含该模式。证毕。")
    body(doc, "定理 4-1：在仅含局部模式约束时，式（4-3）的动态规划返回全局最优解。")
    body(doc, "证明：由引理 4-1，只要每一步都不进入输出态，最终序列就不含任何禁用模式，因此 DP 的可行域"
              "与约束集完全一致。目标函数是可加的，且第 i+1 步的可行转移只依赖当前状态 q 而与更早的选择"
              "无关（马尔可夫性），故问题具有最优子结构。对位数 L 归纳即可：若 f[i][q] 已是前 i 位的"
              "最优值，则按式（4-3）取最大得到的 f[i+1][q′] 必然是前 i+1 位的最优值。证毕。")

    h3(doc, "4.3.4  复杂度分析")
    body(doc, "自动机构建的时间与空间均为 O(Σ|p|·|Σ|)，其中 |Σ|=4。动态规划的状态数为 |Q|，每位的候选"
              "密码子数不超过 6，每次转移读入 3 个碱基，故时间复杂度为 O(L·|S|·|Q|)，空间复杂度为"
              "O(L·|Q|)（需保存回溯指针）。以基准集中最长的 575 残基蛋白为例，|Q|≈160、|S|≤6，"
              "转移次数约 5.6×10⁵，Python 实现下求解耗时约 6 ms（见 6.4 节）。")

    h2(doc, "4.4  面向聚合约束的模拟退火修复")
    h3(doc, "4.4.1  能量函数")
    body(doc, "精确 DP 只保证模式约束，输出序列仍可能违反 GC 约束，因此需要第二阶段修复。记 X 为当前序列，"
              "定义能量")
    formula(doc, "E(X) = −Σ ln w_{h}(c_{i}) + λ_{gc}·excess + κ·[excess > 0] + λ_{win}·N_{bad}        （4-4）")
    body(doc, "其中 excess 为 GC 越界的碱基数，N_{bad} 为越界窗口数，[·] 为示性函数。设置固定附加项 κ 是必要的："
              "若只按越界量线性惩罚，为消除最后 1 至 2 个碱基的越界所付出的适应度代价可能大于惩罚增量，"
              "退火就会选择保留微小越界。实测中正是这一项把基准集的可行率从 96% 提升到 100%。")

    h3(doc, "4.4.2  邻域设计与增量评估")
    body(doc, "邻域定义为对单个位置做同义替换，即把某个密码子换成编码同一氨基酸的另一个密码子。这样每次"
              "移动只改动 3 个碱基，翻译结果保持不变，搜索空间自然限制在合法解内。为控制单步开销，实现中"
              "维护了窗口 GC 计数数组与越界窗口集合，单次替换只更新受影响的 O(W) 个窗口，而不是重算整条序列。"
              "移动位置的选择带有偏向性：当存在越界窗口时，以 70% 的概率从越界窗口覆盖的密码子中抽取，"
              "使搜索集中到问题区域。")
    body(doc, "为避免修复过程破坏已经满足的模式约束，每次移动前先在受影响的局部窗口（长度约为两个最长模式）"
              "内做一次朴素匹配，若会新命中禁用模式则直接拒绝。该校验的开销与模式数量成正比，但只需检查"
              "几十个碱基，对整体性能影响很小。")

    h3(doc, "4.4.3  两阶段策略：先可行、再最优")
    body(doc, "退火的目标是消除违规，而一旦可行，继续保留高温反而会破坏已满足的约束。为此本文在退火之后"
              "追加一个确定性的爬山阶段：只在可行域内接受“Σln w 严格增大”的同义替换，预算为退火迭代"
              "次数的一半。")
    body(doc, "引入该阶段的动机来自实测。仅使用退火时，50 条基准序列中有 2 条残留单点违规，平均 CAI 为"
              "0.948；加入两阶段收尾后 50 条全部可行，平均 CAI 提升到 0.966。原因在于退火末段温度已很低，"
              "几乎不再接受新解，而爬山阶段可以持续回收那些在修复过程中被牺牲的适应度。")

    h2(doc, "4.5  整体算法流程")
    body(doc, "将上述模块组合，得到完整的求解流程如算法 4-1 所示。若第一次退火后仍不可行，算法会以不同"
              "随机种子和加倍迭代次数重试一次，并取两次结果中较优者，以缓解启发式方法对初值的敏感性。")
    code_block(
        doc,
        [
            "算法 4-1  约束感知密码子优化",
            "输入: 蛋白序列 P, 宿主 h, 约束集 C, 随机种子 s, 迭代上限 T",
            "输出: CDS 序列 X, 校验报告 R",
            " 1: S ← 各残基的同义密码子集合, 终止密码子并入末位",
            " 2: A ← BuildAhoCorasick(C 中全部局部模式)",
            " 3: f ← ExactDP(S, h, A)            // 式(4-3), 精确最优",
            " 4: if f = ∅ then return 不可行",
            " 5: for (seed, iters) in {(s,T), (s+1,2T)} do",
            " 6:     X ← Anneal(f, h, C, seed, iters)      // 式(4-4)",
            " 7:     if X 可行 then X ← HillClimb(X, h, C, iters/2)",
            " 8:     R ← IndependentValidate(X, P, h, C)",
            " 9:     if R 全部通过 then break",
            "10: end for",
            "11: return 较优的 (X, R)",
        ],
    )
    body(doc, "值得注意的是，第 8 步的校验器与第 3 至 7 步的求解器完全独立：它用逐位扫描与正则匹配重新判定"
              "翻译一致性和全部约束，不复用自动机或退火中的任何检测代码。这一设计既用于单元测试的交叉验证，"
              "也用于第 6 章中给所有对比工具统一打分，避免“自己验证自己”。")

    h2(doc, "4.6  本章小结")
    body(doc, "本章把密码子优化刻画为带工程约束的组合优化问题，指出约束在计算性质上的差异是问题的主要"
              "难点，并据此提出分层求解：对可压缩为有限状态的局部模式约束，用 Aho-Corasick 自动机把"
              "禁用模式编码为状态转移，在动态规划中求全局最优；对无法状态化的 GC 聚合约束，用带增量评估"
              "和违规感知邻域的模拟退火修复，并通过两阶段策略保证最终可行。第 6 章将对这一设计进行"
              "正确性验证与对比评估。")


def chapter6(doc: Document) -> None:
    h1(doc, "第6章  系统测试与实验评估")

    body(doc, "本章先说明测试方案与正确性验证结果，再给出与现有工具的对比实验、消融实验和案例研究，"
              "最后讨论方法的适用范围与局限。")

    h2(doc, "6.1  测试方案")
    body(doc, "系统采用分层测试：算法内核以单元测试与交叉验证为主，服务层以接口测试为主，二者合计 66 个"
              "用例，全部通过。测试分布如表 6-1 所示。")
    table(
        doc,
        ["测试模块", "用例数", "验证目标"],
        [
            ["密码子表", "13", "遗传密码完整性、各宿主频率归一化、相对适应度取值范围"],
            ["序列处理", "8", "输入规范化、翻译、反向翻译与非法字符拒绝"],
            ["使用指标", "8", "CAI 与 Biopython 对照、RSCU 性质、滑窗 GC 计算"],
            ["自动机", "5", "与正则匹配在随机串上的一致性、失败链输出继承"],
            ["约束", "9", "各类约束的检出与边界条件"],
            ["动态规划", "4", "与穷举的最优值对照、不可行情形返回空解"],
            ["设计流程", "7", "端到端可行性、可复现性、自定义约束、多宿主"],
            ["校验器", "4", "接受合法序列、识别翻译错误与 GC 违规"],
            ["REST 接口", "8", "健康检查、设计、校验、历史记录与错误码"],
        ],
        "表 6-1  测试用例分布",
        widths=[3.2, 2.2, 10.1],
        left_cols=(2,),
    )

    h2(doc, "6.2  正确性验证")
    body(doc, "指标实现的正确性用 Biopython 的 CodonAdaptationIndex 交叉验证。在同一组相对适应度权重下，"
              "本文实现与 Biopython 的计算结果相对误差小于 10⁻⁹。该对照保证了 CAI 不是自说自话的指标。")
    body(doc, "动态规划的最优性用穷举验证：对长度不超过 4 的短蛋白，枚举全部同义密码子组合，分别在不含"
              "约束与含同聚物约束两种情形下比较，DP 取得的最优值与穷举完全相同；对不可能满足约束的输入"
              "（如要求禁止连续两个相同碱基的同时优化连续脯氨酸），DP 正确返回空解。")
    body(doc, "自动机的正确性用随机测试验证：生成 300 条长度 0 至 40 的随机核苷酸串，把 Aho-Corasick 的"
              "命中判断与朴素子串匹配逐一比较，结果完全一致。")
    body(doc, "端到端正确性由校验器保证：所有设计结果都必须通过翻译一致性检查，即把输出序列翻译回氨基酸"
              "后与原蛋白逐位相同；同时全部约束必须无违规。基准集中 50 条序列均通过该校验。")

    h2(doc, "6.3  实验设置")
    body(doc, f"数据集取自 UniProt[18]，筛选条件为大肠杆菌 K-12、reviewed 条目、长度 120 至 600 个残基，"
              f"共 {N} 条，实际长度范围 {MIN_LEN} 至 {MAX_LEN} 个残基，均值 {MEAN_LEN}。约束设置与系统默认值"
              f"一致：全局 GC 40%–60%，窗口 60 nt 的滑窗 GC 30%–70%，同聚物不超过 5，规避 30 种常用"
              f"II 型限制性内切酶位点。")
    body(doc, "对比对象包括四组：逐位取最高频密码子的无约束上界，用于给出 CAI 的理论最大值；仅使用精确 DP "
              "的中途结果，用于观察模式约束的作用；本文完整方法；以及学术界开源工具 DNA Chisel 3.2.16，"
              "它在相同约束下以 ILP 与局部搜索求解。所有工具的输出都用本文的独立校验器重新打分，"
              "以保证比较使用同一把尺子。")
    body(doc, "实验环境为 Windows 11、AMD Ryzen 9 7945HX、Python 3.14.7，单线程运行，每种方法每条序列"
              "运行一次，随机种子固定为 0。")

    h2(doc, "6.4  对比实验结果")
    body(doc, "表 6-2 给出四组方法的汇总结果，图 6-1 至图 6-3 分别展示 CAI 分布、违规与可行率、以及运行"
              "时间。")
    table(
        doc,
        ["方法", "CAI", "GC", "违规数", "酶切位点", "可行率", "耗时/ms"],
        [
            ["无约束上界", f"{UNC['cai_mean']:.3f} ± {UNC['cai_sd']:.3f}", pct(UNC["gc_mean"]),
             f"{UNC['violations_mean']:.1f}", f"{UNC['hits_mean']:.2f}", pct(UNC["feasible_rate"]),
             f"{UNC['runtime_mean']:.0f}"],
            ["精确 DP", f"{DP['cai_mean']:.3f} ± {DP['cai_sd']:.3f}", pct(DP["gc_mean"]),
             f"{DP['violations_mean']:.1f}", f"{DP['hits_mean']:.2f}", pct(DP["feasible_rate"]),
             f"{DP['runtime_mean']:.0f}"],
            ["本文方法", f"{OURS['cai_mean']:.3f} ± {OURS['cai_sd']:.3f}", pct(OURS["gc_mean"]),
             f"{OURS['violations_mean']:.1f}", f"{OURS['hits_mean']:.2f}", pct(OURS["feasible_rate"]),
             f"{OURS['runtime_mean']:.0f}"],
            ["DNA Chisel", f"{DC['cai_mean']:.3f} ± {DC['cai_sd']:.3f}", pct(DC["gc_mean"]),
             f"{DC['violations_mean']:.1f}", f"{DC['hits_mean']:.2f}", pct(DC["feasible_rate"]),
             f"{DC['runtime_mean']:.0f}"],
        ],
        "表 6-2  四组方法在 50 条大肠杆菌蛋白上的对比结果",
        widths=[3.2, 2.9, 1.9, 2.0, 2.1, 1.8, 1.6],
    )
    body(doc, f"第一，仅仅追求高 CAI 会直接破坏工程约束。无约束上界的 CAI 恒为 1.000，但平均每条序列有 "
              f"{UNC['violations_mean']:.1f} 个违规、{UNC['hits_mean']:.2f} 个残留酶切位点，可行率为 "
              f"{pct(UNC['feasible_rate'])}。这说明“选最高频密码子”并不是问题本身，约束才是。")
    body(doc, f"第二，精确 DP 对模式约束非常有效。酶切位点从 {UNC['hits_mean']:.2f} 降到 "
              f"{DP['hits_mean']:.2f}，代价只有约 1.6% 的 CAI。残留的 0.02 来自中途结果未把终止密码子"
              f"纳入 DP 的对比实现，恰好反证了 4.3.2 节所述细节的必要性；本文完整方法该项为 0。"
              f"同时，DP 完全不含 GC 处理，因此平均仍有 {DP['violations_mean']:.1f} 个窗口违规，"
              f"可行率仅 {pct(DP['feasible_rate'])}。")
    body(doc, f"第三，加入退火修复后可行率达到 {pct(OURS['feasible_rate'])}，平均 CAI 为 "
              f"{OURS['cai_mean']:.3f}，相对 DP 再下降约 1.8%。也就是说，从理论上界到完全可行，"
              f"总共付出约 3.4% 的适应度，换来全部约束满足。")
    body(doc, f"第四，与 DNA Chisel 相比，本文方法的平均 CAI 为 {OURS['cai_mean']:.3f}，对方为 "
              f"{DC['cai_mean']:.3f}，高约 0.3 个百分点；两者可行率均为 {pct(DC['feasible_rate'])}；"
              f"但本文平均耗时 {OURS['runtime_mean']:.0f} ms，约为对方的 "
              f"{OURS['runtime_mean'] / max(DC['runtime_mean'], 1e-9):.1f} 倍。差距主要来自实现层面："
              f"对方基于 NumPy 与 ILP 求解器，本文为纯 Python 实现。考虑到数千碱基的基因在交互式使用中"
              f"仍属可接受范围，本文更看重的是分层结构带来的可解释性与模式约束上的精确性保证，"
              f"而非绝对速度。")
    figure(doc, "fig_6_1_cai_box.png", "图 6-1  各方法 CAI 分布（箱线图）", width_cm=13.0)
    figure(doc, "fig_6_2_violations.png", "图 6-2  各方法平均违规数与可行率", width_cm=12.5)
    figure(doc, "fig_6_3_runtime.png", "图 6-3  各方法单条序列平均耗时（对数坐标）", width_cm=11.0)

    h2(doc, "6.5  消融实验")
    body(doc, "表 6-2 中的前三行本身构成一组消融：从无约束上界到精确 DP，加入的是模式约束；从精确 DP 到"
              "本文方法，加入的是 GC 修复。表 6-3 汇总了每一步的代价。")
    table(
        doc,
        ["阶段", "CAI", "违规数", "酶切位点", "可行率"],
        [
            ["无约束上界", f"{UNC['cai_mean']:.3f}", f"{UNC['violations_mean']:.1f}",
             f"{UNC['hits_mean']:.2f}", pct(UNC["feasible_rate"])],
            ["+ 精确 DP（模式约束）", f"{DP['cai_mean']:.3f}", f"{DP['violations_mean']:.1f}",
             f"{DP['hits_mean']:.2f}", pct(DP["feasible_rate"])],
            ["+ 模拟退火（GC 约束）", f"{OURS['cai_mean']:.3f}", f"{OURS['violations_mean']:.1f}",
             f"{OURS['hits_mean']:.2f}", pct(OURS["feasible_rate"])],
        ],
        "表 6-3  逐阶段消融结果",
        widths=[5.3, 2.4, 2.6, 2.6, 2.6],
        left_cols=(0,),
    )
    body(doc, "两项开销的量级相近，说明模式约束与 GC 约束对适应度的挤压程度相当，不能只做其中一项。"
              "这也解释了为什么单一阶段的工具往往在某类约束上表现良好、另一类上明显不足。")

    h2(doc, "6.6  案例研究")
    body(doc, f"以基准集中的天冬氨酸转氨酶（UniProt P00509，{CASE['length_aa']} 个残基，编码序列 "
              f"{CASE['nt_length']} nt）为例。无约束上界的 CAI 为 1.000，但在 {CASE['windows_total']} 个"
              f"60 nt 窗口中，有 {CASE['windows_outside_unconstrained']} 个落在 30%–70% 之外；"
              f"本文方法把 CAI 调整为 {CASE['cai_ours']:.3f}、全局 GC 调整为 {pct(CASE['gc_ours'])} 后，"
              f"全部窗口回到约束区间。图 6-4 给出两条序列的滑窗 GC 曲线。")
    figure(doc, "fig_6_4_gc_window.png", "图 6-4  案例序列的滑窗 GC 曲线对比")
    body(doc, "可以看到，无约束曲线在若干区段明显越出上下界，而本文方法的曲线始终位于约束带内，且没有"
              "出现人为压平整体 GC 的情况——全局 GC 仅从 57.9% 微调到 56.8%。这说明修复是局部的，"
              "而不是以牺牲全局组成为代价。")
    figure(doc, "fig_6_5_codon_weight.png", "图 6-5  案例序列前 120 个密码子的相对适应度对比")
    body(doc, "图 6-5 进一步展示了适应度在序列上的分布。两条曲线大部分重合，说明本文方法并未普遍降低"
              "密码子质量；差异集中在局部区段，正是那些需要调整 GC 才能满足滑窗约束的位置。这与 4.4 节"
              "“最小代价修复”的设计目标一致。")

    h2(doc, "6.7  讨论与局限")
    body(doc, "实验结果支持本文的核心判断：密码子优化的困难来自约束而非目标函数，按约束性质分层处理"
              "可以在保证模式约束精确最优的前提下，用可量化的代价换得全面可行。但以下几点需要说明。")
    body(doc, "其一，CAI 高不等于表达量高。近年的大规模合成序列实验表明，密码子对表达的影响更多通过"
              "mRNA 结构、翻译速率等机制间接发生，CAI 只是其中一个侧面。本文方法解决的是序列层面的"
              "工程约束满足问题，不声称预测蛋白产量。")
    body(doc, "其二，滑窗 GC 由启发式修复，不保证全局最优。本文在小规模实例上可以用穷举得到真实最优并"
              "量化差距，但在数百残基的规模上只能给出可行解。这一点在方法定位上应当明确，而不是掩盖。")
    body(doc, "其三，实验仅覆盖大肠杆菌宿主与单一约束组合。人源、酵母宿主的密码子偏好差异较大，"
              "约束更紧时退火的可达性也需要重新评估，这些留作后续工作。")
    body(doc, "其四，本文方法的优势在可解释性与精确性，而非速度。若实际场景以吞吐量为第一目标，"
              "基于 ILP 或 NumPy 向量化的实现会更合适；本文的分层结构同样可以作为这类实现的预处理步骤，"
              "先用精确 DP 消解模式约束，再交给通用求解器处理剩余约束。")

    h2(doc, "6.8  本章小结")
    body(doc, f"本章用 66 个测试用例验证了指标、自动机、动态规划与校验器的正确性，并在 {N} 条真实蛋白上"
              f"完成了对比与消融实验。结果表明：无约束优化虽能达到 CAI 上界，但完全不可行；精确 DP 以约"
              f"1.6% 的适应度代价消除全部模式违规；模拟退火再以约 1.8% 的代价消除 GC 违规，使可行率达到"
              f"{pct(OURS['feasible_rate'])}。与 DNA Chisel 相比，本文方法在 CAI 上略优、在速度上偏慢，"
              f"差异来源与适用边界已在 6.7 节说明。")

def main() -> None:
    doc = setup_document()
    chapter4(doc)
    chapter6(doc)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(f"已生成: {OUT}")


if __name__ == "__main__":
    main()
