"""整理目录版面。

Word 首次更新目录域后会留下一个空段落，并把目录撑满整页，导致正文前出现空白页。
本脚本把目录样式压缩为单倍行距，并删除紧邻章标题之前的空段落。

用法（在 Word 更新过一次域之后执行，然后再更新一次域）：
    python paper/postprocess_thesis.py
"""

from __future__ import annotations

import sys
from pathlib import Path

from docx import Document
from docx.shared import Pt

DEFAULT = Path(__file__).resolve().parent / "福州大学本科毕业论文_密码子优化.docx"


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    doc = Document(str(path))

    for name in ("toc 1", "toc 2", "toc 3"):
        try:
            style = doc.styles[name]
        except KeyError:
            continue
        fmt = style.paragraph_format
        fmt.line_spacing = 1.0
        fmt.space_before = Pt(0)
        fmt.space_after = Pt(0)

    paragraphs = list(doc.paragraphs)
    targets = []
    for index, paragraph in enumerate(paragraphs):
        if paragraph.text.strip():
            continue
        previous = paragraphs[index - 1] if index else None
        following = paragraphs[index + 1] if index + 1 < len(paragraphs) else None
        if (
            previous is not None
            and following is not None
            and previous.style.name.lower().startswith("toc")
            and following.style.name == "Heading 1"
            and "fldChar" not in paragraph._p.xml
        ):
            targets.append(paragraph)
    for paragraph in targets:
        paragraph._element.getparent().remove(paragraph._element)

    doc.save(str(path))
    print(f"目录样式已压缩，删除空段落 {len(targets)} 个: {path}")


if __name__ == "__main__":
    main()
