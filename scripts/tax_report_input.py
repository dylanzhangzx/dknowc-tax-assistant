#!/usr/bin/env python3
"""税务通用 JSON 生成包装器（2026-12-25）。

调用上游内核 `build_report_input.py`（逐字节不改）后做两件税务侧显示/口径修正：
1. 外部联网材料（来源性质=unofficial）的标题/段落实行网页清洗（导航/页脚/长标题）；
2. 12366 留言答复（咨询答复）标 `可引用=false` + `不可引用原因`（仅供参考，不可作正文
   依据/direct）。内核 build_report_input 不映射 `不可引用原因`，这里补回，渲染器才会把
   徽标从「✓ 可作为正文依据」显示成「◐ 不可引用」并在卡下显示原因。

CLI 参数与 `build_report_input.py` 完全一致；输出仍由内核生成到 `--output`（默认 input.json）。
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

import web_clean

SCRIPT_DIR = Path(__file__).resolve().parent
KERNEL = SCRIPT_DIR / "build_report_input.py"


def annotate_input(data: Dict[str, Any]) -> Dict[str, int]:
    """就地清洗 materials 并标注咨询答复；返回计数（便于审计）。"""
    stats = {"cleaned": 0, "consult": 0}
    materials = data.get("materials") if isinstance(data, dict) else None
    if not isinstance(materials, list):
        return stats
    for mat in materials:
        if not isinstance(mat, dict):
            continue
        unofficial = str(mat.get("来源性质") or "").strip().lower() in ("unofficial", "非官方", "非官方来源")
        if unofficial:
            raw_title = mat.get("标题") or ""
            title = web_clean.clean_title(
                raw_title,
                data_source="",  # build_report_input 未透传数据源；短题可从原文提，否则公开网络材料兜底
                date=str(mat.get("发布日期") or ""),
            )
            if title and title != raw_title:
                mat["标题"] = title
                stats["cleaned"] += 1
            paras = mat.get("段落")
            if isinstance(paras, list):
                for para in paras:
                    if isinstance(para, dict):
                        key = "内容" if "内容" in para else ("content" if "content" in para else "内容")
                        val = web_clean.clean_body(para.get(key) or "")
                        if val:
                            para[key] = val
            if web_clean.is_consult_reply(mat):
                mat["可引用"] = False
                mat["不可引用原因"] = web_clean.CONSULT_REPLY_REASON
                stats["consult"] += 1
    return stats


def main(argv: List[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    proc = subprocess.run(
        [sys.executable, str(KERNEL), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if proc.stdout:
        sys.stdout.write(proc.stdout)
    if proc.stderr:
        sys.stderr.write(proc.stderr)
    if proc.returncode != 0:
        return proc.returncode
    m = re.search(r"已生成通用 JSON：(.+)", proc.stdout or "")
    if not m:
        print("错误：未找到 build_report_input 输出路径，无法补写税务显示字段", file=sys.stderr)
        return 1
    out = Path(m.group(1).strip())
    try:
        data = json.loads(out.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"错误：input JSON 回读失败：{exc}", file=sys.stderr)
        return 1
    stats = annotate_input(data)
    if stats["cleaned"] or stats["consult"]:
        out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"税务补充：外部正文清洗 {stats['cleaned']} 条；咨询答复 {stats['consult']} 条（可引用=False，仅供参考）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
