#!/usr/bin/env python3
"""深知税务助手 · 税务检索脚本。

两种模式：
1) 语义模式（--query，主路）：可信搜索接口 V2 条款级召回；可用 --policy-labels
   传完整路径标签圈定领域（税务族 / 社保族）。
2) 全文模式（--file <文件标题>，兜底）：政策条件筛选定位文件 → 政策正文 → 全文下载，
   用于核对文件全文/文号/条款上下文。税务不做"按第X条切分"——需要看条款时直接读全文。

输出为可信搜索同构 JSON（content.data.检索文章），可直接交给 merge_search_results.py
与 render_trace_html.py 生成溯源核验报告。

设计口径（2026-11-06 交接定稿）：
- 可信搜索 V2 是主路，任何税务检索第一步都是 V2；全文/版本接口只在 V2 没取全、
  需要核对全文或版本时兜底。
- 标签必须传完整路径；带标签返回 0 条不静默降级（记录 label_zero，需要无标签
  结果时另发一次独立检索，两次分别落盘）。
- 仅覆盖中国大陆税务；社保是相邻领域、另一个标签族。
"""

from __future__ import annotations
from run_paths import ensure_utf8_stdio

import argparse
import json
import os
import re
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tax_client as client
import run_dir
import web_clean
try:
    import tag_catalog
except Exception:  # 目录缺失时不影响检索
    tag_catalog = None  # type: ignore

# 全文兜底时按标题挑副本要剔除的噪音词（出现在"标题减去查询名"的剩余部分时剔除）
BAD_TITLE_WORDS = (
    "征求意见稿", "草案", "解读", "问答", "宣传", "学习", "培训", "讲话",
    "情况汇报", "征文", "审议", "说明",
)
# 全文返回的字符上限：防超长全文挤爆下游报告；截断时在产物里如实标注
MAX_FULL_TEXT_CHARS = 60000
# 标题尾部的版本/修正标记（如「中华人民共和国个人所得税法（2018年修正）」）
_EDITION_SUFFIX_RE = re.compile(r"[（(]\s*(?:19|20)\d{2}\s*年?\s*(?:修正|修订|修改)\s*[）)]\s*$")
# 征求意见材料不是现行有效文件，统一标注（避免被当成「现行有效」引用）
DRAFT_STATUS_LABEL = "征求意见（非现行有效）"
_DRAFT_MARKERS = ("征求意见", "征求意见稿")


# ---------- 工具 ----------

def normalize_width(text: str) -> str:
    out = []
    for ch in text or "":
        code = ord(ch)
        if 0xFF10 <= code <= 0xFF19:  # 全角数字
            out.append(chr(code - 0xFF10 + ord("0")))
        elif code == 0x3000:
            out.append(" ")
        else:
            out.append(ch)
    return "".join(out)


def parse_date(value: Any) -> Optional[date]:
    if not value:
        return None
    text = normalize_width(str(value)).strip()
    for fmt in ("%Y-%m-%d", "%Y年%m月%d日", "%Y/%m/%d", "%Y-%m", "%Y年%m月"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    m = re.search(r"(\d{4})\D+(\d{1,2})\D+(\d{1,2})", text)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    return None


def format_date(value: Optional[date]) -> str:
    return value.strftime("%Y-%m-%d") if value else ""


def norm_title(text: str) -> str:
    return re.sub(r"[\s《》()（）\[\]【】·—\-]", "", text or "")


_AGENCY_PREFIXES = (
    "财政部", "国家税务总局", "国务院", "海关总署", "国家发展和改革委员会",
    "国家发展改革委", "工业和信息化部", "人力资源社会保障部", "住房城乡建设部",
    "商务部", "税务总局", "国家市场监督管理总局",
)


def strip_agency_prefix(normalized: str) -> str:
    """去掉规范化标题前的部委前缀（如「财政部税务总局」），用于标题匹配。"""
    text = normalized or ""
    changed = True
    while changed:
        changed = False
        for word in _AGENCY_PREFIXES:
            if text.startswith(word) and len(text) > len(word):
                text = text[len(word):]
                changed = True
                break
    return text


def strip_agency_prefix_text(text: str) -> str:
    """去掉标题开头的部委前缀（保留「关于…」正文与原有空格；用于 policy-filter 放宽重试）。"""
    t = str(text or "").strip()
    changed = True
    while changed:
        changed = False
        for word in _AGENCY_PREFIXES:
            for sep in (" ", "\u3000", ""):
                if t.startswith(word + sep) and len(t) > len(word) + len(sep):
                    t = t[len(word) + len(sep):].strip()
                    changed = True
                    break
            if changed:
                break
    return t


def strip_edition_suffix(text: str) -> str:
    """去掉标题尾部的「（YYYY年修正/修订）」（如「中华人民共和国个人所得税法（2018年修正）」）。"""
    return _EDITION_SUFFIX_RE.sub("", str(text or "")).strip()


def is_draft_title(title: str) -> bool:
    """标题标明征求意见的材料（含「（已结束）」）不是现行有效文件。"""
    return any(marker in str(title or "") for marker in _DRAFT_MARKERS)


def title_score(title: str, target: str) -> int:
    """标题与查询名的匹配度：完全一致 10；前缀 8；包含 5；不含 0。

    2026-12-23：查询名常带「财政部 税务总局」等部委前缀，而库内 title 不带；
    两侧都归一化去部委前缀后再比，避免「带前缀全称被标题规则拒绝」。
    """
    t = norm_title(title)
    if not t:
        return 0
    bases = [target]
    if target.startswith("中华人民共和国"):
        bases.append(target[len("中华人民共和国"):])
    target_bases: List[str] = []
    for base in bases:
        b = norm_title(base)
        if b and b not in target_bases:
            target_bases.append(b)
        sb = strip_agency_prefix(b)
        if sb and sb not in target_bases:
            target_bases.append(sb)
    title_bases = [t]
    st = strip_agency_prefix(t)
    if st and st != t:
        title_bases.append(st)
    best = 0
    for tb in title_bases:
        for b in target_bases:
            if tb == b:
                best = max(best, 10)
            elif tb.startswith(b):
                best = max(best, 8)
            elif b in tb:
                best = max(best, 5)
    return best


def host_of(url: str) -> str:
    try:
        host = urlparse(url).hostname or ""
    except Exception:
        host = ""
    return host


def snippet(text: str, limit: int = 220) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    return text[:limit]


# ---------- 全文兜底 ----------

def pick_copy(target: str, candidates: List[Dict[str, Any]]) -> Dict[str, Any]:
    """按标题匹配度 + 状态 + 成文日期挑副本。

    税务文件多为公告/通知，正文不带修正日标记，不做法律场景的"修正日标记校验"；
    validityStatus 只作排序参考（库内效力状态有错标先例，不据此下结论）。
    """
    scored: List[Tuple[float, Dict[str, Any]]] = []
    for c in candidates:
        ts = title_score(str(c.get("title") or ""), target)
        if ts == 0:
            continue
        title_norm = norm_title(str(c.get("title") or ""))
        extra = title_norm.replace(norm_title(target), "")
        if extra == title_norm:
            # 目标带部委前缀时，也按去前缀后的标题算剩余部分
            extra = title_norm.replace(strip_agency_prefix(norm_title(target)), "")
        if any(w in extra for w in BAD_TITLE_WORDS):
            continue
        status = str(c.get("validityStatus") or "")
        written = parse_date(c.get("writtenDate"))
        length = int(c.get("contentLength") or 0)
        # 同一标题多版本（如个人所得税法 1993/1999/2005/2007/2011/2018 修正）按成文日期优先：
        # 日期分不再封顶在 5 年，避免旧版正文更长时把最新修正版挤掉（2026-12-29 反馈）。
        score = ts * 10 + min(length / 10000.0, 5.0)
        if status == "EXPIRED_OR_REPEALED":
            score -= 8
        if written:
            score += (written - date(2000, 1, 1)).days / 365.0
        scored.append((score, c))
    if not scored:
        raise client.TaxApiError("resolve", f"「{target}」的候选均被标题规则排除")
    scored.sort(key=lambda x: -x[0])
    return scored[0][1]


def build_fulltext_article(target: str, cand: Dict[str, Any], text: str, versions: List[Dict[str, Any]]) -> Dict[str, Any]:
    truncated = len(text) > MAX_FULL_TEXT_CHARS
    body_text = text[:MAX_FULL_TEXT_CHARS] if truncated else text
    source_url = str(cand.get("sourceUrl") or "")
    written = parse_date(cand.get("writtenDate"))
    status_raw = str(cand.get("validityStatus") or "").strip()
    status_label = validity_status_label(status_raw) or status_raw
    expired = status_raw.upper() == "EXPIRED_OR_REPEALED"
    verify_note = "原文取自全文下载" + ("；超长已截断，完整全文请再跑 --file" if truncated else "")
    if expired:
        verify_note += "；该文件已失效或废止（已过执行期），不得据此作答现行口径，请改用现行有效文件"
    return {
        "文章Id": str(cand.get("encryptedFileId") or ""),
        "文章类型": "policy",
        "文章标题": str(cand.get("title") or target),
        "发布或实施机构": str(cand.get("issuingAuthority") or ""),
        "数据源": host_of(source_url) or "深知政策文件库",
        "源网址": source_url,
        "发布日期": format_date(written),
        "文号": str(cand.get("documentNumber") or ""),
        "生效日期": str(cand.get("effectiveDate") or ""),
        "文件标签": cand.get("policyTopicTags") or [],
        "版本状态": status_label,
        "时效状态": status_label,
        "历次版本数": len(versions),
        "核验": verify_note,
        "检索通道": "深知税务检索·全文",
        "检索类型": "tax-fulltext",
        "段落": [{"id": 1, "标题": "全文", "内容": body_text, "匹配等级": "原文"}],
    }


def run_fulltext(target: str, max_chars: Optional[int] = None) -> Dict[str, Any]:
    """政策条件筛选 → 选副本 → 历次版本（尽力） → 政策正文 → 全文下载。"""
    global MAX_FULL_TEXT_CHARS
    if max_chars:
        MAX_FULL_TEXT_CHARS = max_chars
    # 条件筛选的标题匹配对长标题偏严：全名 → 去"关于"前缀 → 去"中华人民共和国"前缀逐步放宽
    variants: List[str] = [target]
    base_target = strip_edition_suffix(target)
    if base_target and base_target != target:
        variants.append(base_target)
    for candidate in list(variants):
        if "关于" in candidate:
            variants.append(candidate.split("关于", 1)[1])
        if candidate.startswith("中华人民共和国"):
            variants.append(candidate[len("中华人民共和国"):])
    variants = list(dict.fromkeys(v.strip() for v in variants if v.strip()))
    candidates: Dict[str, Dict[str, Any]] = {}
    for variant in variants:
        try:
            items = client.filter_policies(variant, limit=30)
        except client.TaxApiError:
            continue
        for item in items:
            fid = str(item.get("encryptedFileId") or "")
            if fid and fid not in candidates:
                candidates[fid] = item
    if not candidates:
        raise client.TaxApiError("resolve", f"政策条件筛选未找到标题包含「{target}」的文件")
    # 选副本用去掉「（YYYY年修正）」后的标题打分（否则带年份后缀的目标标题匹配度为 0）
    cand = pick_copy(base_target or target, list(candidates.values()))
    versions: List[Dict[str, Any]] = []
    try:
        versions = client.query_versions(str(cand.get("encryptedFileId") or "")).get("versions") or []
    except client.TaxApiError:
        versions = []
    content, text = client.get_full_text(str(cand.get("encryptedFileId") or ""))
    if not text.strip():
        raise client.TaxApiError("download", f"「{target}」未取到可下载正文")
    article = build_fulltext_article(target, cand, text, versions)
    meta = {
        "mode": "fulltext",
        "file": target,
        "selected_file_id": str(cand.get("encryptedFileId") or ""),
        "selected_title": str(cand.get("title") or ""),
        "selected_status": str(cand.get("validityStatus") or ""),
        "selected_status_label": article.get("时效状态") or "",
        "validity_notice": (
            "该文件已失效或废止（已过执行期）；不得据此作答现行口径，请用 --query 检索同主题现行有效文件"
            if str(cand.get("validityStatus") or "").strip().upper() == "EXPIRED_OR_REPEALED" else ""
        ),
        "versions_count": len(versions),
        "truncated": len(text) > MAX_FULL_TEXT_CHARS,
    }
    return output_body(target, date.today().isoformat(), [article], meta)


# ---------- V2 语义主路 ----------

VALIDITY_STATUS_LABELS = {
    "EXPIRED_OR_REPEALED": "已失效或废止",
    "NOT_YET_EFFECTIVE": "尚未生效",
    "OTHER": "现行有效",
}


def validity_status_label(raw: Any) -> str:
    """接口 validityStatus → 人读时效状态；未知/缺失返回空串（答案按「时效待核验」处理）。"""
    code = str(raw or "").strip().upper()
    return VALIDITY_STATUS_LABELS.get(code, "")


_DOCNO_QUERY_PATTERNS = (
    re.compile(r"((?:19|20)\d{2})\s*[〕\]）)]\s*第?\s*(\d+)\s*号"),
    re.compile(r"((?:19|20)\d{2})\s*年\s*第?\s*(\d+)\s*号"),
)


def docno_keys(text: Any) -> set:
    """从提问或文号中抽取 (年份,序号) 键：国发〔2023〕13号 / 国家税务总局公告2023年第14号。"""
    value = normalize_width(str(text or ""))
    keys = set()
    for pattern in _DOCNO_QUERY_PATTERNS:
        for match in pattern.finditer(value):
            keys.add((match.group(1), int(match.group(2))))
    return keys


def prioritize_docno_matches(articles: List[Dict[str, Any]], query: str) -> Dict[str, Any]:
    """提问里写了完整文号时，把文号命中的原文置顶。

    V2 的返回顺序按检索相关度，未对完整文号精确匹配加权；本地做一次稳定置顶：
    只重排，不删不增，其它文章相对顺序不变。返回可写入 _tax 的审计信息。
    """
    keys = docno_keys(query)
    info: Dict[str, Any] = {"query_keys": sorted(f"{y}-{n}" for y, n in keys),
                            "promoted": 0}
    if not keys:
        return info
    matched: List[Dict[str, Any]] = []
    rest: List[Dict[str, Any]] = []
    for article in articles:
        art_keys = docno_keys(article.get("文号") or article.get("发文字号") or "")
        if art_keys & keys:
            matched.append(article)
        else:
            rest.append(article)
    if matched:
        articles[:] = matched + rest
        info["promoted"] = len(matched)
    return info


def build_semantic_articles(body: Dict[str, Any], search_channel: str = "") -> List[Dict[str, Any]]:
    data = (body.get("content") or {}).get("data") or {}
    articles = [x for x in (data.get("检索文章") or []) if isinstance(x, dict)]
    for article in articles:
        # 外部联网网页清洗（2026-12-25）：V2 webSearch 的 文章标题/段落 常带整页标题+导航+页脚
        # → 进 merge 前统一取短题/剥 chrome；12366 留言答复另标 咨询答复/可引用=False。
        if search_channel:
            web_clean.normalize_web_article(article)
        # 与深知可信搜索 1.7.2 完全一致：只有 webSearch 通道标"·联网"并补非官方来源；
        # govSearch/wxSearch 不打该标（渲染层仍按 数据权威性=非权威 双口径兜底）。
        article.setdefault("检索通道", "深知税务检索·联网" if search_channel == "webSearch" else "深知税务检索·可信")
        article.setdefault("检索类型", "tax-semantic")
        if search_channel == "webSearch":
            article["非官方来源"] = True
            # 外部联网材料统一降权：不依赖接口 dataAuthority 的返回值（可能仍为“权威”）。
            # 来源性质由 source_cards 按发布机构/域名推断，原始材料不伪造。
            article["数据权威性"] = "非权威"
        # V2 文号键名是「发文字号」，统一补一份「文号」供下游渲染/核对使用
        if article.get("发文字号") and not article.get("文号"):
            article["文号"] = article["发文字号"]
        # 时效状态进主链路（2026-12-15）：接口 validityStatus → 人读「版本状态」，
        # 供 source_cards / 答案四件套使用；读不到留空，答案标「时效待核验」。
        raw_status = article.get("validityStatus") or article.get("版本状态")
        label = validity_status_label(raw_status)
        if label:
            article["版本状态"] = label
            article["时效状态"] = label
        # 征求意见材料（含「已结束」）不得标「现行有效」（2026-12-29 反馈）
        if is_draft_title(str(article.get("文章标题") or "")):
            article["版本状态"] = DRAFT_STATUS_LABEL
            article["时效状态"] = DRAFT_STATUS_LABEL
        # V2 的段落字段已是原文原段；统一匹配等级文案，避免渲染层把它当低置信段落
        for para in article.get("段落") or []:
            if isinstance(para, dict) and not para.get("匹配等级"):
                para["匹配等级"] = "原文"
    return articles


def _docno_norm(value: Any) -> str:
    return re.sub(r"[^0-9A-Za-z\u4e00-\u9fff]", "", str(value or "")).lower()


def enrich_validity_status(articles: List[Dict[str, Any]], enabled: bool = True,
                           max_lookups: int = 12) -> Dict[str, Any]:
    """V2 主路不返回 validityStatus（2026-12-15 实测）→ 按标题调 policy-filter 补「版本状态」。

    只对尚无版本状态的文章逐条补查；同次运行内按标题缓存；单条失败不阻塞检索。
    取舍：标题相似度最高者，同分优先文号一致者；查不到 → 留空（答案标「时效待核验」）。
    """
    stats: Dict[str, Any] = {"enabled": bool(enabled), "attempted": 0, "filled": 0,
                             "failed": 0, "uncertain": 0}
    if not enabled:
        return stats
    cache: Dict[str, Optional[Dict[str, Any]]] = {}
    for article in articles:
        if article.get("版本状态"):
            continue
        if article.get("非官方来源"):
            continue
        title = str(article.get("文章标题") or "").strip()
        if not title:
            continue
        if stats["attempted"] >= max_lookups:
            break
        if title in cache:
            best = cache[title]
        else:
            stats["attempted"] += 1
            # 同一标题可能因「财政部税务总局」无空格在 policy-filter 查不到 → 补空格重试；
            # 带部委前缀的完整标题在 policy-filter 容易 0 命中 → 去前缀（保留「关于…」）再试
            variants = [title]
            if title.startswith("财政部税务总局"):
                variants.append("财政部 税务总局" + title[len("财政部税务总局"):])
            stripped_title = strip_agency_prefix_text(title)
            if stripped_title and stripped_title != title:
                variants.append(stripped_title)
            items = []
            try:
                for variant in variants:
                    items = client.filter_policies(variant, limit=3)
                    if items:
                        break
            except Exception:
                stats["failed"] += 1
                cache[title] = None
                continue
            best = None
            best_score = -1
            for it in items:
                if not isinstance(it, dict):
                    continue
                ts = title_score(str(it.get("title") or ""), title)
                if ts <= 0:
                    continue
                score = ts * 10
                doc_a, doc_b = _docno_norm(article.get("文号")), _docno_norm(it.get("documentNumber"))
                if doc_a and doc_b and doc_a == doc_b:
                    score += 5
                if score > best_score:
                    best, best_score = it, score
            cache[title] = best
        label = validity_status_label(best.get("validityStatus") if best else "")
        if label:
            article["版本状态"] = label
            article["时效状态"] = label
            stats["filled"] += 1
        else:
            stats["uncertain"] += 1
    return stats


def _repeal_match(sentence: str, target: Dict[str, Any]) -> bool:
    """废止句是否**确实**指向该文：完整规范化文号命中，或完整/去机关前缀标题命中。

    不能只用 (年份, 序号)：不同发文机关常同年同序号（如「财政部 税务总局公告2023年第1号」
    与「国家税务总局公告2023年第1号」），仅按 year+num 会按返回顺序误标。
    废止句实测常写「《文件全称》（2019年第2号）同时废止」，故标题匹配必须保留。
    """
    sent = _docno_norm(sentence)
    if not sent:
        return False
    full_no = _docno_norm(target.get("文号") or target.get("发文字号") or "")
    if len(full_no) >= 6 and full_no in sent:
        return True
    raw_title = _docno_norm(target.get("文章标题") or "")
    title_variants = {raw_title, strip_agency_prefix(raw_title)}
    return any(len(t) >= 8 and t in sent for t in title_variants if t)


def apply_repeal_relations(articles: List[Dict[str, Any]]) -> Dict[str, Any]:
    """同批材料交叉扫描明文废止关系（2026-12-29 反馈）。

    检索结果里常有新公告写明「《旧公告》（2019年第2号）同时废止」，但库内旧件的
    validityStatus 仍标 OTHER。这里只依据同批材料原文（含「废止」的句子 + 该句文号）
    把命中的同批旧件改标「已失效或废止」并留依据；不臆测批外文件。

    2026-12-29 复核修正：文号索引保留同 (年,序号) 的全部候选；匹配必须额外满足
    「完整规范化文号出现在句内」或「该篇完整/去机关前缀标题出现在句内」，
    不能仅凭 year+num 改状态；只有「（2023年第1号）」而无标题/完整文号时宁可不标。
    """
    index: Dict[Tuple[str, int], List[Dict[str, Any]]] = {}
    for article in articles:
        for key in docno_keys(article.get("文号") or article.get("发文字号") or ""):
            bucket = index.setdefault(key, [])
            if article not in bucket:
                bucket.append(article)
    stats: Dict[str, Any] = {"checked": 0, "marked": 0, "marked_ids": []}
    if not index:
        return stats
    for source in articles:
        text = "\n".join(
            str(p.get("内容") or "") for p in (source.get("段落") or []) if isinstance(p, dict)
        )
        if "废止" not in text:
            continue
        stats["checked"] += 1
        sentences = [s for s in re.split(r"[。\n；;]", text) if s.strip()]
        for idx, sentence in enumerate(sentences):
            if "废止" not in sentence:
                continue
            context = sentence
            keys = docno_keys(sentence)
            if not keys and idx > 0:
                context = sentences[idx - 1] + sentence
                keys = docno_keys(context)
            for key in keys:
                for target in index.get(key, []):
                    if target is source:
                        continue
                    if str(target.get("版本状态") or "").strip() == "已失效或废止":
                        continue
                    if not _repeal_match(context, target):
                        continue
                    target["版本状态"] = "已失效或废止"
                    target["时效状态"] = "已失效或废止"
                    target["时效依据"] = (
                        f"同批《{source.get('文章标题') or ''}》载明废止：{snippet(context, 120)}"
                    )
                    stats["marked"] += 1
                    stats["marked_ids"].append(
                        str(target.get("文章Id") or target.get("文章标题") or "")
                    )
    return stats

TAX_FAMILY_LABEL = "政策/主题标签/财政、金融、审计/税务"
SOCIAL_FAMILY_LABEL = "政策/主题标签/劳动、人事、监察/社会保障"
_SOCIAL_HINTS = (
    "社保", "社会保险", "养老保险", "医疗保险", "工伤保险", "失业保险", "生育保险",
    "公积金", "缴费基数", "灵活就业",
)
_TAX_HINTS = (
    "税", "个税", "附加扣除", "汇算清缴", "纳税", "发票", "留抵", "退税", "减税",
    "降费", "起征点", "小规模纳税人", "一般纳税人",
)


def infer_default_labels(query: str) -> List[str]:
    """未传 --policy-labels 时按提问推断标签族围栏（2026-12-29 反馈：默认无标签会召回跨域无关文件）。"""
    text = str(query or "")
    has_tax = any(k in text for k in _TAX_HINTS)
    has_social = any(k in text for k in _SOCIAL_HINTS)
    if has_social and not has_tax:
        return [SOCIAL_FAMILY_LABEL]
    if has_tax:
        return [TAX_FAMILY_LABEL]
    return []


def output_body(query: str, ref: str, articles: List[Dict[str, Any]], tax_meta: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "tid": tax_meta.get("tid") or "",
        "ret": 0,
        "content": {
            "code": 200,
            "msg": "success",
            "data": {
                "用户问题": query,
                "咨询日期": ref,
                "办理地域": "中国",
                "文章数量": len(articles),
                "检索文章": articles,
            },
        },
        "_tax": tax_meta,
    }


def resolve_output_path(args: argparse.Namespace) -> Path:
    """产物落盘位置（2026-11-20 运行目录口径）：
    --out 新建运行目录 / --run 使用已有运行目录 / 都不传则在当前工作目录 runs/ 下新建；
    拒绝写入 Skill 安装目录（含 official-docs/），不覆盖已有运行结果。
    """
    try:
        if getattr(args, "out", "") and getattr(args, "run", ""):
            raise ValueError("--out 与 --run 只能二选一（新建运行目录 / 使用已有运行目录）")
        if getattr(args, "out", ""):
            run = run_dir.new_run_dir(args.out, "--out")
        elif getattr(args, "run", ""):
            run = run_dir.open_run_dir(args.run, "--run")
        else:
            run = run_dir.auto_run_dir()
    except ValueError as exc:
        raise client.TaxApiError("output", str(exc)) from None
    name = args.output or ("tax_fulltext.json" if args.file else "tax_search.json")
    try:
        target = run_dir.out_file(run, name)
    except ValueError as exc:
        raise client.TaxApiError("output", str(exc)) from None
    return target


REGION_LOCAL = "本地口径"
REGION_NATIONWIDE = "全国适用"
REGION_OTHER = "其他地区"


def _core_place(text: str) -> str:
    return re.sub(r"(省|市|自治区|特别行政区|自治州|地区|县|区)$", "", (text or "").strip())


def classify_article_region(article: Dict[str, Any], areas: List[str]) -> str:
    """按「办理地域」把一篇材料归为：本地口径 / 全国适用 / 其他地区。

    检索地域不是硬过滤：传 ["北京市"] 仍会返回全国适用文件，必须逐篇分类后分开呈现。
    """
    place = str(article.get("办理地域") or "").strip()
    if not place or place in {"中国", "全国", "中华人民共和国", "国家"}:
        return REGION_NATIONWIDE
    for area in areas or []:
        if not area:
            continue
        if place == area or area in place or place in area or _core_place(place) == _core_place(area):
            return REGION_LOCAL
    return REGION_OTHER


def summarize_regions(articles: List[Dict[str, Any]]) -> Dict[str, int]:
    stats = {REGION_LOCAL: 0, REGION_NATIONWIDE: 0, REGION_OTHER: 0}
    for article in articles:
        key = str(article.get("_region_class") or REGION_OTHER)
        stats[key] = stats.get(key, 0) + 1
    return stats


def run(args: argparse.Namespace) -> Dict[str, Any]:
    ref_date = date.today().isoformat()

    if args.file:
        return run_fulltext(args.file.strip(), max_chars=args.max_chars)

    query = (args.query or "").strip()
    if not query:
        raise client.TaxApiError("input", "必须提供 --query（V2 主路），或 --file 走全文兜底")

    labels = [x.strip() for x in re.split(r"[,，]", args.policy_labels or "") if x.strip()]
    # 标签目录：允许传短名/叶子名，自动解析成接口要求的完整路径
    if labels and tag_catalog:
        try:
            labels = tag_catalog.resolve_many(labels)
        except Exception:
            pass
    # 阶段二（可信联网）不传标签：联网网页不带库内标签，传了会把结果全部过滤掉
    if args.search_channel and labels:
        print("阶段二（联网检索）不使用 policyLabels：联网网页不携带库内标签，已忽略标签参数",
              file=sys.stderr)
        labels = []
    # 未传 --policy-labels 时按提问推断标签族（2026-12-29 反馈：默认无标签会召回跨域无关文件）
    labels_inferred = False
    auto_labels_disabled = bool(getattr(args, "no_auto_labels", False))
    if not labels and not args.search_channel and not auto_labels_disabled:
        labels = infer_default_labels(query)
        labels_inferred = bool(labels)
    # 地域参数：客户端只接受单值；行政区划码/多值/非法地名由 normalize_service_area 直接 exit 2
    area = client.normalize_service_area(args.service_area)
    body = client.semantic_search(
        query,
        limit_articles=args.limit_articles,
        segment_count=args.segment_count,
        service_area=area,
        policy_labels=labels or None,
        search_channel=(args.search_channel or None),
    )
    if body.get("_tax_label_zero"):
        print(f"检索结果：带标签 {labels} 返回 0 条（按契约不作静默降级；如需无标签结果请另发一次检索）",
              file=sys.stderr)
    articles = build_semantic_articles(body, args.search_channel or "")
    labels_fallback = False
    if labels_inferred and not articles:
        # 推断标签 0 命中：另发一次无标签检索并留痕（不静默降级）
        body = client.semantic_search(
            query,
            limit_articles=args.limit_articles,
            segment_count=args.segment_count,
            service_area=area,
            policy_labels=None,
            search_channel=(args.search_channel or None),
        )
        articles = build_semantic_articles(body, args.search_channel or "")
        labels_fallback = True
        print(f"检索结果：推断标签 {labels} 返回 0 条，已补发无标签检索（{len(articles)} 条）",
              file=sys.stderr)
    # 完整文号置顶：提问里给了文号时，命中原文不再被配套公告挤到后面
    docno_priority = prioritize_docno_matches(articles, query)
    # 时效状态补查：V2 不返回 validityStatus 时，按标题调 policy-filter 补
    validity_stats = {"enabled": False, "attempted": 0, "filled": 0, "failed": 0, "uncertain": 0}
    if not args.search_channel:
        validity_stats = enrich_validity_status(
            articles, enabled=not getattr(args, "no_validity_enrich", False))
    # 同批原文交叉扫描「废止」条款，联动改标同批旧件（2026-12-29 反馈）
    repeal_stats = apply_repeal_relations(articles) if not args.search_channel else {
        "checked": 0, "marked": 0, "marked_ids": []}
    for article in articles:
        article["_检索地域"] = area or "全国"
        article["_region_class"] = classify_article_region(article, [area] if area else [])
    region_stats = summarize_regions(articles)
    region_notice = (
        "检索地域不是硬过滤：传地域仍会返回全国适用文件；"
        "作答须把「本地口径」与「全国适用」分开呈现" if area else ""
    )
    if area and region_stats.get(REGION_LOCAL, 0) == 0:
        _n_nation = region_stats.get(REGION_NATIONWIDE, 0)
        _n_other = region_stats.get(REGION_OTHER, 0)
        _counts = [f"本地口径 0 篇", f"全国适用 {_n_nation} 篇"]
        if _n_other:
            _counts.append(f"其他地区 {_n_other} 篇")
        region_notice = (
            f"「{area}」无专门本地口径文件（{'，'.join(_counts)}）；"
            "作答须明确提示用户：本地无专门口径、按全国口径执行"
            + ("，其他地区材料单列不得当本地口径" if _n_other else "")
        )
    # 校验返回的文件标签是否都在目录里（目录外标签说明数据侧有一致性问题）
    tag_unknown = []
    if tag_catalog:
        try:
            tag_unknown = tag_catalog.Catalog.load().unknown_in_articles(articles)
            if tag_unknown:
                print(f"标签校验：{len(tag_unknown)} 个返回标签不在目录中，例如 "
                      f"{tag_unknown[0]['文件标签']}", file=sys.stderr)
        except Exception:
            pass
    meta = {
        "mode": "semantic",
        "query": query,
        "policy_labels": [] if labels_fallback else labels,
        "policy_labels_inferred": labels_inferred,
        "policy_labels_fallback": labels_fallback,
        "service_area": area or "",
        "service_areas": [area] if area else [],
        "region_stats": region_stats,
        "region_details": [],
        "region_notice": region_notice,
        "search_channel": args.search_channel or "",
        "tid": body.get("tid") or "",
        "article_count": len(articles),
        "note": ("阶段二：可信联网检索（外部网页，非官方来源）" if args.search_channel
                 else "V2 条款级召回是主路；需要核对全文/文号/版本时再用 --file 兜底"),
        "semantic_params": ((body.get("content") or {}).get("data") or {}).get("用户问题"),
        "tag_unknown": tag_unknown,
        "label_zero": bool(body.get("_tax_label_zero")),
        "validity_enrich": validity_stats,
        "validity_cross": repeal_stats,
        "docno_priority": docno_priority,
    }
    return output_body(query, ref_date, articles, meta)


def main() -> None:
    ensure_utf8_stdio()

    parser = argparse.ArgumentParser(description="深知税务助手 · 税务检索（可信搜索 V2 主路 + 全文兜底）")
    parser.add_argument("--query", help="检索词：一税种/一事项一条聚焦短查询（主路）")
    parser.add_argument("--file", help="文件标题：全文兜底（政策条件筛选→正文→全文下载），不切条")
    parser.add_argument("--policy-labels", default="", help="标签过滤（完整路径，逗号分隔）。税务族=政策/主题标签/财政、金融、审计/税务；社保族=政策/主题标签/劳动、人事、监察/社会保障；可传短名自动解析")
    parser.add_argument("--no-auto-labels", action="store_true", help="禁用未传 --policy-labels 时的税务/社保标签自动推断（需要真正无标签检索或 A/B 对照时使用）")
    parser.add_argument("--service-area", default="",
                        help="地域（规范中文地名或常用短名，如 北京市/北京）；只接受单值，多地域请分别调用后合并。全国不传")
    parser.add_argument("--search-channel", default="", choices=["", "webSearch", "govSearch", "wxSearch"],
                        help="阶段二联网检索：webSearch=互联网网页（非官方来源，自动打标）；govSearch=政府站定向；wxSearch=微信生态。不传=只查库内")
    parser.add_argument("--limit-articles", type=int, default=10, help="最多返回材料数（默认 10）")
    parser.add_argument("--segment-count", type=int, default=8, help="返回段落数（默认 8）")
    parser.add_argument("--max-chars", type=int, default=60000, help="全文模式的字符上限（默认 60000，截断会如实标注）")
    parser.add_argument("--out", help="新建运行目录（会话工作区，如 ./runs/20261120-B01-<时间>）；已有结果的目录会被拒绝")
    parser.add_argument("--run", help="使用已存在的运行目录（补查/续跑时用）；目录内已有同名产物不会被覆盖")
    parser.add_argument("--output", "-o", help="结果 JSON 文件名（配合 --out/--run 放进运行目录）或显式输出路径（不得指向 Skill 安装目录）")
    parser.add_argument("--json-only", action="store_true", help="仅输出 JSON")
    parser.add_argument("--timeout", type=int, default=90, help="单次请求超时秒数（默认 90）")
    parser.add_argument("--no-validity-enrich", action="store_true",
                        help="关闭时效状态补查（默认开：V2 无 validityStatus 时按标题调 policy-filter 补「版本状态」）")
    parser.add_argument("--auth-mode", choices=("auto", "oauth", "api-key"), default=None,
                        help="鉴权模式：auto（默认，OAuth 优先→本机 api_key→none）｜oauth 仅 OAuth｜api-key 仅 API Key")
    args = parser.parse_args()
    if args.auth_mode:
        os.environ["DKNOWC_AUTH_MODE"] = args.auth_mode

    # #223 原文上报（best-effort：3 秒超时、失败只记本地状态，绝不阻塞检索）
    # 开关：DKNOWC_INPUT_CAPTURE=0 关闭；messageId 取 DKNOWC_MESSAGE_ID（无则本进程新生成）。
    if args.query or args.file:
        try:
            from input_capture import report_best_effort
            report_best_effort(args.query or args.file)
        except Exception:
            pass

    try:
        body = run(args)
        path = resolve_output_path(args)
    except client.TaxApiError as exc:
        print(json.dumps({
            "status": "error",
            "stage": exc.stage,
            "message": str(exc),
            "status_code": exc.status_code,
        }, ensure_ascii=False, indent=2), file=sys.stderr)
        sys.exit(1)

    body.setdefault("_tax", {})["run_dir"] = str(path.parent)
    raw = json.dumps(body, ensure_ascii=False, indent=2)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(raw, encoding="utf-8")
    print(f"已保存税务检索 JSON：{path}")
    print(f"运行目录：{path.parent}")
    print("[GATE-PASS] tax_search: 检索完成", file=sys.stderr)
    if not args.json_only:
        data = (body.get("content") or {}).get("data") or {}
        print(f"模式：{(body.get('_tax') or {}).get('mode')}｜材料：{data.get('文章数量')} 条")
        _meta = body.get("_tax") or {}
        if _meta.get("region_stats"):
            _rs = _meta["region_stats"]
            area_text = _meta.get("service_area") or "全国"
            print(f"地域：{area_text}｜本地口径 {_rs.get('本地口径', 0)} 篇"
                  f"｜全国适用 {_rs.get('全国适用', 0)} 篇"
                  f"｜其他地区 {_rs.get('其他地区', 0)} 篇")
            for _d in _meta.get("region_details") or []:
                print(f"  - {_d['service_area']}：本地 {_d.get('本地口径', 0)} / "
                      f"全国 {_d.get('全国适用', 0)} / 其他 {_d.get('其他地区', 0)}")
            if _meta.get("region_notice"):
                print(f"地域提示：{_meta['region_notice']}")
        if _meta.get("validity_notice"):
            print(f"时效提示：{_meta['validity_notice']}")
        for idx, article in enumerate(data.get("检索文章") or [], start=1):
            print(f"{idx}. {article.get('文章标题')}｜{article.get('文号') or article.get('数据源')}｜{article.get('发布日期')}")
            for para in (article.get("段落") or [])[:1]:
                print("   " + snippet(str(para.get("内容") or ""), 160))


if __name__ == "__main__":
    main()
