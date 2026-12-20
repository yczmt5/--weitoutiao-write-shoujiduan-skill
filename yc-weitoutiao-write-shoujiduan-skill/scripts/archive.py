#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
YT-NX 微头条技能 · 一条命令入库

把"入库"从十几次文件编辑压缩成一条命令：一次写入认可作品库（头部统计/索引表/正文与分析），
并同步 SKILL.md 的 8.47 验证记录（篇数/技法条数/去AI闭环计数 + 日志行）。

用法：
  python archive.py 输入文件 --dry-run      # 只打印将要改什么，不写盘（可选，日常免跑）
  python archive.py 输入文件                # 真正写入

输入文件格式（键值行 + 分隔块，UTF-8）：

  N: 44
  DATE: 2026-09-17
  TOPIC: 有多少人跟我一样，老婆不让碰
  TYPE: 事件型E·发牢骚
  WORDS: ~670
  VER: 第2版
  SRC: 用户给出主题
  TECH: 一句话写清这版的核心技法
  INDEX: 索引表这一行的核心方法列（可以长）
  DIAG: yes            # 本版算不算"去AI诊断闭环"一例，no 可省略
  TECHCOUNT: 29        # 8.47 标题里的"核心技法条数"，照抄当前标题里的数字（现为 29，变了才改）
  BODY_FILE: C:/.../drafts/47.txt  # 可选：正文从文件读，与 ===BODY=== 块二选一（省得重抄正文）
  MEMLOG: C:/.../memory/2026-09-17.md   # 可选：顺带追加一行工作日志
  LOG: - 样本44入库（主题，第2版100%人工）...
  MEM: C:/.../memory/MEMORY.md          # 可选：自动更新项目长期记忆的库进度
  LATEST: 最新入库：44（老婆不让碰，事件型E）   # MEM 存在时替换"- 最新入库："整行
  ===BODY===
  正文原文……
  ===NOTES===
  本版写作方法分析……
  ===EDITS===           # 可选：框架/自检回流，一条命令顺手改 SKILL.md
  OLD:
  要被替换的原文（逐字匹配，可多行；空=纯插入）
  NEW:
  替换后的新文
  -----                 # 多条编辑用一行五个减号分隔
  OLD:
  ...
  NEW:
  ...

"""

import argparse
import re
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
APPROVED = SKILL_DIR / "references" / "approved_examples.md"
SKILLMD = SKILL_DIR / "SKILL.md"

INDEX_ANCHOR = "<!-- INDEX-END -->"
SAMPLES_ANCHOR = "<!-- SAMPLES-END -->"
LOG_ANCHOR = "<!-- 847-LOG-END -->"


def parse_input(path):
    raw = Path(path).read_text(encoding="utf-8")
    if "===NOTES===" not in raw:
        sys.exit("输入文件缺少 ===NOTES=== 分隔符")
    if "===BODY===" in raw:
        head, rest = raw.split("===BODY===", 1)
        body, rest2 = rest.split("===NOTES===", 1)
    else:
        head, rest2 = raw.split("===NOTES===", 1)
        body = ""
    edits = []
    if "===EDITS===" in rest2:
        notes, edits_raw = rest2.split("===EDITS===", 1)
        for chunk in re.split(r"^-----\s*$", edits_raw, flags=re.M):
            chunk = chunk.strip()
            if not chunk:
                continue
            if "\nNEW:" in ("\n" + chunk):
                old_part, new_part = re.split(r"^NEW:\s*$", chunk, maxsplit=1, flags=re.M)
            else:
                sys.exit("===EDITS=== 里某条缺少 NEW: 行")
            old_text = re.sub(r"^OLD:\s*$", "", old_part, count=1, flags=re.M).strip("\n")
            edits.append((old_text, new_part.strip("\n")))
    else:
        notes = rest2
    meta = {}
    for line in head.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        meta[k.strip().upper()] = v.strip()
    meta["BODY"] = body.strip("\n").strip()
    meta["NOTES"] = notes.strip("\n").strip()
    meta["EDITS"] = edits
    return meta


def repl1(text, pattern, fn, label, report):
    new, count = re.subn(pattern, fn, text, count=1)
    if count == 0:
        report.append(f"  [警告] 没匹配到：{label}")
        return text
    if new != text:
        report.append(f"  [OK] {label}")
    return new


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    m = parse_input(args.input)
    if m.get("BODY_FILE"):
        bf = Path(m["BODY_FILE"])
        if bf.exists():
            m["BODY"] = bf.read_text(encoding="utf-8").strip()
        else:
            sys.exit(f"BODY_FILE 指向的文件不存在：{m['BODY_FILE']}")
    if not m.get("BODY"):
        sys.exit("缺少正文：既没有 ===BODY=== 块，也没有有效的 BODY_FILE")
    n = int(m["N"])
    date = m.get("DATE", "")
    topic = m.get("TOPIC", "")
    typ = m.get("TYPE", "")
    words = m.get("WORDS", "")
    ver = m.get("VER", "")
    src = m.get("SRC", "")
    tech = m.get("TECH", "")
    index_cell = m.get("INDEX", tech)
    diag = m.get("DIAG", "no").lower().startswith("y")
    chain = m.get("CHAIN", "no").lower().startswith("y")
    techcount = m.get("TECHCOUNT", "").strip()

    is_event = "事件型" in typ
    report = []

    # ---------- approved_examples.md ----------
    appr = APPROVED.read_text(encoding="utf-8")
    nums = {}

    def head_fn(mo):
        total, ev, ro = int(mo.group(1)), int(mo.group(2)), int(mo.group(3))
        nums["total"] = total + 1
        nums["ev"] = ev + (1 if is_event else 0)
        nums["ro"] = ro + (0 if is_event else 1)
        return f"> {nums['total']}篇通过（事件型{nums['ev']}篇+罗列型{nums['ro']}篇"

    appr = repl1(appr, r"> (\d+)篇通过（事件型(\d+)篇\+罗列型(\d+)篇", head_fn, "头部统计行", report)

    # 罗列型 F 细分计数（F1/F2/F3）自动累加（2026-09-17 补：此前只更新总数，F细分会漂）
    m_f = re.search(r"F([123])", typ)
    if not is_event and m_f:
        def f_fn(mo):
            a, b, c = int(mo.group(1)), int(mo.group(2)), int(mo.group(3))
            k = int(m_f.group(1))
            if k == 1:
                a += 1
            elif k == 2:
                b += 1
            else:
                c += 1
            return f"F1×{a}+F2×{b}+F3×{c}"

        appr = repl1(appr, r"F1×(\d+)\+F2×(\d+)\+F3×(\d+)", f_fn, "罗列型F细分计数", report)

    def diag_fn(mo):
        cnt, lst = int(mo.group(1)), mo.group(2)
        return f"去AI诊断+改写实战闭环已{cnt + 1}例（{lst}/{n}）"

    if diag:
        appr = repl1(appr, r"去AI诊断\+改写实战闭环已(\d+)例（([^）]*)）", diag_fn, "去AI闭环计数", report)

    row = f"| {n} | {topic} | {typ} | {words} | {ver} | {src} | {index_cell} |"
    if INDEX_ANCHOR in appr:
        appr = appr.replace(INDEX_ANCHOR, row + "\n" + INDEX_ANCHOR, 1)
        report.append("  [OK] 索引表新增一行")
    else:
        report.append("  [警告] 找不到 INDEX-END 锚点")

    section = (
        f"### 认可样本{n}（{date}）\n\n"
        f"**主题/字数/类型**：{topic} / {words} / {typ}\n"
        f"**通过轮次**：{ver}\n"
        f"**来源**：{src}\n"
        f"**核心技法**：{tech}\n\n"
        f"**正文原文（朱雀通过版，100%人工特征）：**\n\n"
        f"{m['BODY']}\n\n"
        f"**本版写作方法分析：**\n\n"
        f"{m['NOTES']}\n\n"
    )
    if SAMPLES_ANCHOR in appr:
        appr = appr.replace(SAMPLES_ANCHOR, section + SAMPLES_ANCHOR, 1)
        report.append("  [OK] 正文与方法分析已追加")
    else:
        report.append("  [警告] 找不到 SAMPLES-END 锚点")

    # ---------- SKILL.md ----------
    skill = SKILLMD.read_text(encoding="utf-8")

    def title_fn(mo):
        tc = techcount or mo.group(2)
        return f"## 8.47 验证记录（精简版，{nums.get('total', n)}篇通过作品提炼的{tc}条核心技法）"

    skill = repl1(skill, r"## 8\.47 验证记录（精简版，(\d+)篇通过作品提炼的(\d+)条核心技法）", title_fn, "8.47标题（篇数/技法条数）", report)

    def bq_fn(mo):
        return f"已{nums.get('total', n)}篇通过（事件型{nums.get('ev', 0)}篇+罗列型{nums.get('ro', 0)}篇"

    skill = repl1(skill, r"已(\d+)篇通过（事件型(\d+)篇\+罗列型(\d+)篇", bq_fn, "8.47统计行", report)

    # "编号至样本N" 与参考资源表里的"NN篇朱雀通过作品"跟着走（2026-09-17 补：此前会漂）
    if re.search(r"编号至样本\d+", skill):
        skill = re.sub(r"编号至样本\d+", f"编号至样本{n}", skill)
        report.append(f"  [OK] 编号至样本{n}")
    skill = repl1(skill, r"\d+篇朱雀通过作品（编号至样本\d+）",
                  lambda mo: f"{nums.get('total', n)}篇朱雀通过作品（编号至样本{n}）",
                  "参考资源表：库篇数/编号", report)

    def diag2_fn(mo):
        cnt, lst = int(mo.group(1)), mo.group(2)
        return f"去AI诊断闭环累计{cnt + 1}例（{lst}/{n}）"

    if diag:
        skill = repl1(skill, r"去AI诊断闭环累计(\d+)例（([^）]*)）", diag2_fn, "8.47去AI闭环累计", report)

    # 2026-09-17 版本回退后：SKILL.md 已无"新链路…篇验证"计数行，此段停用（如需恢复，参照 skill_snapshots/history）

    log_line = f"> ⚠️ **样本{n}（{date}）**：{tech}\n\n"
    if LOG_ANCHOR in skill:
        skill = skill.replace(LOG_ANCHOR, log_line + LOG_ANCHOR, 1)
        report.append("  [OK] 8.47 日志区新增一条")
    else:
        report.append("  [警告] 找不到 847-LOG-END 锚点")

    # ---------- 可选：框架/自检回流（===EDITS=== 块） ----------
    for i, (old_text, new_text) in enumerate(m["EDITS"], 1):
        if old_text and old_text in skill:
            skill = skill.replace(old_text, new_text, 1)
            report.append(f"  [OK] 框架回流第{i}条")
        elif not old_text:
            skill += ("\n" if not skill.endswith("\n") else "") + new_text + "\n"
            report.append(f"  [OK] 框架回流第{i}条（追加）")
        else:
            report.append(f"  [警告] 框架回流第{i}条：原文没匹配到，需人工处理")

    print(f"入库准备：样本{n} · {topic}")
    print("\n".join(report))

    if args.dry_run:
        print("\n[ dry-run ] 未写入任何文件")
        return

    APPROVED.write_text(appr, encoding="utf-8")
    SKILLMD.write_text(skill, encoding="utf-8")

    memlog = m.get("MEMLOG")
    if memlog and m.get("LOG"):
        p = Path(memlog)
        if p.exists():
            with p.open("a", encoding="utf-8") as f:
                f.write("\n" + m["LOG"] + "\n")
            print("  [OK] 工作日志已追加")
        else:
            print("  [警告] 工作日志路径不存在，跳过")

    mem = m.get("MEM")
    if mem and Path(mem).exists():
        mtxt = Path(mem).read_text(encoding="utf-8")
        changed = False

        def mem_head_fn(mo):
            return (f"认可作品库 **{nums.get('total', n)}篇**"
                    f"（事件型{nums.get('ev', 0)}＋罗列型{nums.get('ro', 0)}")

        mtxt2 = re.sub(r"认可作品库 \*\*\d+篇\*\*（事件型\d+＋罗列型\d+", mem_head_fn, mtxt, count=1)
        if mtxt2 != mtxt:
            changed = True
            mtxt = mtxt2
        if m.get("LATEST"):
            mtxt2 = re.sub(r"- 最新入库：.*", f"- 最新入库：{m['LATEST']}", mtxt, count=1)
            if mtxt2 != mtxt:
                changed = True
                mtxt = mtxt2
        if changed:
            Path(mem).write_text(mtxt, encoding="utf-8")
            print("  [OK] 项目长期记忆库进度已更新")
        else:
            print("  [警告] 项目长期记忆没匹配到进度行，跳过")

    print(f"\n完成：库累计 {nums.get('total', n)} 篇（事件型{nums.get('ev', '?')} + 罗列型{nums.get('ro', '?')}）")
    print("下一步：把轮换位（模板/机关/结构/结尾/称呼）记进工作日志，供下一篇错开。")


if __name__ == "__main__":
    main()
