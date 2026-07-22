# -*- coding: utf-8 -*-
"""
把《译脉·先知 2.0 预知记忆网络设计文档》补充进竞赛初赛设计文档 docx。
策略：
  1) 填充竞赛模板 9 个必填空章节（项目类型/名称/简介/链接/设计思路/功能描述/优势点/相关资源/试用效果）
  2) 末尾追加“附：2.0 完整技术设计文档”，解析设计文档 md 渲染为 docx 段落/表格/代码块
依赖：python-docx（managed venv）。用法见文件底部 __main__。
"""
import re
import shutil
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

FONT_CN = "微软雅黑"
FONT_EN = "Segoe UI"

SRC_DOCX = r"D:\Agent work\buddy\第四届全国翻译技术大赛智能体和技能（Skills）创新设计赛道·OpenClaw创新挑战方向设计文档（初赛） .docx"
SRC_MD = r"D:\Agent work\buddy\译脉·先知2.0_预知记忆网络_设计文档.md"
OUT_DOCX = SRC_DOCX  # 原地覆盖（已备份 .bak）


# ---------------- 字体工具 ----------------
def set_run_font(run, size=None, bold=None, color=None):
    run.font.name = FONT_EN
    r = run._element
    rPr = r.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = rPr.makeelement(qn('w:rFonts'), {})
        rPr.append(rFonts)
    rFonts.set(qn('w:eastAsia'), FONT_CN)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if color is not None:
        run.font.color.rgb = RGBColor(*color)


def add_para(doc, text, size=10.5, bold=False, align=None, color=None, space_after=6):
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    run = p.add_run(strip_inline(text))
    set_run_font(run, size=size, bold=bold, color=color)
    return p


def replace_text(para, text):
    for r in list(para.runs):
        r._element.getparent().remove(r._element)
    run = para.add_run(strip_inline(text))
    set_run_font(run, size=10.5)
    return para


def add_para_after(doc, ref_para, text, size=10.5):
    new_p = doc.add_paragraph()
    set_run_font(new_p.add_run(strip_inline(text)), size=size)
    ref_para._p.addnext(new_p._p)
    return new_p


# ---------------- md 内联去标记 ----------------
INLINE_CODE = re.compile(r"`([^`]*)`")
BOLD = re.compile(r"\*\*([^*]+)\*\*")
ITALIC = re.compile(r"(?<!\*)\*([^*]+)\*(?!\*)")


def strip_inline(text):
    text = INLINE_CODE.sub(r"\1", text)
    text = BOLD.sub(r"\1", text)
    text = ITALIC.sub(r"\1", text)
    return text.replace("`", "").replace("**", "")


# ---------------- 填充：在标题后插入内容 ----------------
def fill_after_title(doc, title_prefix, paras):
    paragraphs = list(doc.paragraphs)
    title_p = None
    for p in paragraphs:
        if p.text.strip().startswith(title_prefix):
            title_p = p
            break
    if title_p is None:
        print("  [WARN] 未找到标题:", title_prefix)
        return
    i = paragraphs.index(title_p)
    if i + 1 < len(paragraphs):
        hint = paragraphs[i + 1]
        replace_text(hint, paras[0])
        ref = hint
        for txt in paras[1:]:
            ref = add_para_after(doc, ref, txt)
    else:
        ref = title_p
        for txt in paras:
            ref = add_para_after(doc, ref, txt)
    print("  [OK] 填充:", title_prefix)


# ---------------- md 解析渲染（追加到末尾） ----------------
def parse_table(lines, i):
    rows = []
    while i < len(lines) and lines[i].lstrip().startswith("|"):
        row = lines[i].strip().strip("|")
        cells = [c.strip() for c in row.split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            i += 1
            continue
        rows.append(cells)
        i += 1
    return rows, i


def add_table(doc, rows):
    if not rows:
        return
    ncol = max(len(r) for r in rows)
    tbl = doc.add_table(rows=len(rows), cols=ncol)
    try:
        tbl.style = "Table Grid"
    except Exception:
        pass
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for ri, r in enumerate(rows):
        for ci in range(ncol):
            cell = tbl.cell(ri, ci)
            text = strip_inline(r[ci]) if ci < len(r) else ""
            cell.text = ""
            p = cell.paragraphs[0]
            run = p.add_run(text)
            set_run_font(run, size=9, bold=(ri == 0))
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def render_md_appendix(doc, md_path):
    with open(md_path, "r", encoding="utf-8") as f:
        lines = f.read().split("\n")
    # 分隔大标题
    add_para(doc, "附：译脉·先知 2.0 完整技术设计文档（据设计文档补充）",
             size=18, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
             color=(0x1F, 0x3A, 0x5F), space_after=10)
    i = 0
    in_code = False
    code_buf = []
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith("```"):
            if not in_code:
                in_code = True
                code_buf = []
            else:
                in_code = False
                for cl in code_buf:
                    p = doc.add_paragraph()
                    p.paragraph_format.left_indent = Inches(0.3)
                    p.paragraph_format.space_after = Pt(0)
                    run = p.add_run(cl if cl else " ")
                    run.font.name = "Consolas"
                    run.font.size = Pt(9)
                    run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
                doc.add_paragraph().paragraph_format.space_after = Pt(4)
            i += 1
            continue
        if in_code:
            code_buf.append(line)
            i += 1
            continue
        if stripped.startswith("|"):
            rows, ni = parse_table(lines, i)
            add_table(doc, rows)
            i = ni
            continue
        if stripped.startswith("# "):
            add_para(doc, stripped[2:], size=17, bold=True,
                     align=WD_ALIGN_PARAGRAPH.CENTER, color=(0x1F, 0x3A, 0x5F), space_after=4)
        elif stripped.startswith("## "):
            add_para(doc, stripped[3:], size=14, bold=True,
                     align=WD_ALIGN_PARAGRAPH.CENTER, color=(0x2E, 0x5A, 0x88), space_after=6)
        elif stripped.startswith("### "):
            add_para(doc, stripped[4:], size=12.5, bold=True, color=(0x2E, 0x5A, 0x88))
        elif stripped.startswith("#### "):
            add_para(doc, stripped[5:], size=11, bold=True, color=(0x3A, 0x6E, 0xA5))
        elif stripped.startswith("> "):
            p = add_para(doc, stripped[2:], size=10, color=(0x55, 0x55, 0x55))
            p.paragraph_format.left_indent = Inches(0.2)
        elif stripped == "---":
            pass
        elif re.match(r"^\d+\.\s", stripped):
            p = add_para(doc, stripped, size=10.5)
            try:
                p.style = doc.styles["List Number"]
            except Exception:
                pass
        elif stripped.startswith("- "):
            try:
                p = doc.add_paragraph(style="List Bullet")
            except Exception:
                p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(3)
            run = p.add_run(strip_inline(stripped[2:]))
            set_run_font(run, size=10.5)
        elif stripped == "":
            pass
        else:
            add_para(doc, stripped, size=10.5)
        i += 1


# ---------------- 主流程 ----------------
def main():
    doc = Document(SRC_DOCX)

    fill = {
        "一、项目类型": ["技能（Coze 智能体 + Skills）。译脉·先知以单文件零依赖 Python 实现，可直接作为 Coze 代码节点运行，同时以 Skills 形式封装复用。"],
        "二、项目名称": ["译脉·先知（YiMai·Prophet）— 预知记忆网络（Predictive Memory Network, PMN）"],
        "三、项目简介": [
            "译脉·先知是面向翻译与国际传播智能体的下一代记忆引擎。针对 1.0「记录型记忆」只会记住过去、无法预判下一步的软肋，2.0 用神经科学启发的轻量算法（突触图谱、激活扩散、预测前向、概念抽象），把孤立记忆连成会激活、会学习、会预测的网络。",
            "其核心价值判据是：只有能预测未来发展的记忆才是好记忆。系统在复杂多项目、多客户、跨领域场景下，能主动预判并预取用户下一步需求，且全程本地零依赖、可解释、可回滚。",
            "经两轮「进化引擎→代码审查→自我进化」技能驱动迭代，预测命中率 Hit@3 达 0.825，并具备从未见过主题的冷启动泛化能力。",
        ],
        "四、项目链接": [
            "Coze 智能体 / 技能发布链接（公开可见、永久有效）；技能文件夹获取方式见文末附件。本地引擎源码见 yimai_prophecy/yimai_prophecy.py。",
        ],
        "（一）设计思路": [
            "1.0 的本质局限——记录型记忆：条目扁平孤立、被动余弦检索、价值指标全部面向过去（频次/时效/反馈），能回答「过去发生了什么」，却无法回答「接下来要用什么」。这是复杂现实场景（大项目、多客户、跨领域）里最致命的滞后。",
            "2.0 核心判据——只有能预测未来发展的记忆才是好记忆。由此把记忆的价值定义从「记得准」改写为「预判得准」。",
            "神经网络逻辑 → 可操作机制：不塞 PyTorch 大模型（会毁掉零依赖与 Coze 可跑性），而是用神经科学启发的轻量算法——突触加权边、赫布学习、激活扩散、预测编码、固化重放，纯标准库实现。网络过小时自动降级为 1.0 余弦检索，守住复杂场景的可操作性底线。",
        ],
        "（二）功能描述": [
            "D1 突触记忆图谱：记忆即节点，共现即加权边，赫布在线强化。",
            "D2 激活扩散召回：有界 2 跳扩散召回 + 激活路径；小网络降级 1.0 余弦。",
            "D3 预测前向模型（灵魂）：由「紧邻前驱」建一阶马尔可夫转移，平方近期加权预测下一步。",
            "D4 预测价值定价：V = α·U_past + β·U_pred + γ·C_graph + δ·R − ε·Cost，β=0.45 主导，无预测力的高频噪声自然衰减。",
            "D5 情景序列记忆：episodes 有序记忆链，支撑工作流记忆。",
            "D6 固化重放引擎：离线剪枝 / 重算价值 / 可选压缩；执行前快照 + restore 回滚（约束契约）。",
            "D7 不确定性量化与可解释：predict 返回 confidence / uncertainty / path；explain 白盒回放激活路径。",
            "D8 概念抽象层（迭代 2 新增）：role_trans 角色级转移跨主题归纳通用规律，冷启动用角色回退补位，实现从未见主题的泛化预测。",
            "API 扩展为六能力之上再加 reward/restore：remember / observe / recall / predict / explain / reward / consolidate / restore / stats / end_episode（state 跨调用闭环，向后兼容 1.0）。",
        ],
        "（三）优势点": [
            "范式领先：从「记录」跃迁到「预知」，用一条硬判据为记忆定价。",
            "零依赖可部署：单文件纯标准库，Coze 代码节点直接粘贴即跑；异常自动降级，复杂场景 100% 可操作。",
            "可解释可信：预测带激活路径与不确定性，explain 白盒审计，不黑箱。",
            "冷启动泛化：D8 概念抽象让全新项目也能预测下一步，不止记住老套路。",
            "自进化闭环：以「进化引擎→代码审查→自我进化」迭代，质量可量化持续提升。",
        ],
        "（四）相关资源": [
            "可选用译脉术语库 / 翻译风格规范文档作为知识库输入；引擎自带结构化记忆（memories / transitions / episodes / role_trans）即其运行时知识库。",
        ],
        "六、试用效果": [
            "本地 demo（翻译项目工作流：建项目→提取术语→对齐风格→分段翻译→质检→导出）：预测命中率 Hit@3 = 0.825（目标 ≥0.60）。",
            "样本核对：训练后 60 对中 50 对「预测项」在随后被实际观察到，且含循环回环（导出→新建项目），证实真实前向预测而非自匹配。",
            "冷启动泛化：全新主题「量子计算综述」从未出现，仍泛化预测出「提取核心术语表并锁定」(0.547)，路径同时含具体转移与角色回退。",
            "两轮技能驱动迭代：D1–D8 全量落地；指标由 0.804 升至 0.825；新增 reward / restore / explore 并验证。",
        ],
    }

    print("=== 填充竞赛模板必填章节 ===")
    for k, v in fill.items():
        fill_after_title(doc, k, v)

    print("=== 追加完整 2.0 技术设计文档 ===")
    render_md_appendix(doc, SRC_MD)

    doc.save(OUT_DOCX)
    print("Saved:", OUT_DOCX)


if __name__ == "__main__":
    main()
