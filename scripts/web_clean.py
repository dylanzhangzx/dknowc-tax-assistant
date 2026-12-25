#!/usr/bin/env python3
"""外部联网网页的标题/正文清洗与答复类识别（2026-12-25）。

背景（实测）：V2 searchChannel=webSearch 对 12366 等网页返回的 `文章标题` 是整页
「标题+留言时间+问题内容+答复内容」，`段落` 混入站点导航（智能咨询/首页/…/退出）与
页脚（+1 收藏/你可能关注的/版权所有/网站标识码/京ICP备…）；接口不做模板清洗。
本模块只做显示与引用口径所需的确定性清洗，不改原文实质内容，也不改 article_id/编号。

规则：
- 标题：去导航页脚 → 取「留言时间/咨询时间/提问时间」前的短题；不可靠时用
  `数据源 + 日期` 兜底（无日期用数据源/公开网络材料）。
- 正文：段首剥导航；从页脚锚点截断；保留「答复内容」「感谢您的咨询…仅供参考」等
  实质内容与免责声明；不删正文句子。
- 12366 留言答复 → `材料性质=咨询答复`、`可引用=False`、`不可引用原因`（仅参考，
  不可作正文依据/direct）；域名仍属政府网站（公开网络·官方 徽标保留）。
"""

from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Optional
from urllib.parse import urlparse

CONSULT_REPLY_REASON = (
    "咨询答复仅供参考，不可作正文依据（direct）；请以正式文件原文为准"
)

# 页脚锚点（仅在正文较后位置命中才截断，避免误删正文词）
_FOOTER_MARKERS = (
    "+1 收藏", "你可能关注的", "换一换", "版权所有：", "版权所有:",
    "网站标识码", "京ICP备", "京公网安备", "主办单位：", "主办单位:",
    "联系我们", "建议您使用IE9", "您即将离开", "分享到",
)
# 站点导航（仅段首命中；需同时具 [切换] 或 智能咨询 首页 特征）
_NAV_RES = (
    re.compile(r"^\s*(?:智能咨询\s+)?首页.*?\[切换\].*?退出\s*", re.S),
    re.compile(r"^\s*智能咨询\s+首页.*?退出\s*", re.S),
)
_TITLE_STOP_RE = re.compile(r"\s*(?:留言时间|咨询时间|提问时间)\s*[:：]")
_TITLE_BAD = ("答复内容", "问题内容", "留言时间", "纳税人所属地")
_CONSULT_HOST = "12366.chinatax.gov.cn"
_CONSULT_PATH = "/nszx/onlinemessage/"


def _text(value: Any) -> str:
    return value if isinstance(value, str) else str(value or "")


def _strip_nav(text: str) -> str:
    for pattern in _NAV_RES:
        m = pattern.match(text)
        if m:
            return text[m.end():]
    return text


def _strip_footer(text: str) -> str:
    cut: Optional[int] = None
    for marker in _FOOTER_MARKERS:
        idx = text.find(marker)
        if idx >= 20 and (cut is None or idx < cut):
            cut = idx
    return text[:cut] if cut is not None else text


def _strip_page_chrome(text: str) -> str:
    value = _text(text).replace("\r\n", "\n").replace("\r", "\n")
    value = _strip_nav(value)
    value = _strip_footer(value)
    return value.strip()


def clean_title(raw: Any, *, data_source: str = "", date: str = "") -> str:
    """整页长标题 → 短题；无法可靠提取时用 `数据源`/日期兜底。"""
    raw_text = _text(raw).replace("\r", "\n")
    # 标题可能把导航/页脚也拼进来；先按同一规则剥
    value = _strip_nav(raw_text)
    value = _strip_footer(value)
    value = re.sub(r"\s+", " ", value).strip()
    part = _TITLE_STOP_RE.split(value, maxsplit=1)[0].strip(" \t\u3000-—·:：")
    if part and len(part) <= 60 and not any(bad in part for bad in _TITLE_BAD):
        return part
    src = re.sub(r"\s+", " ", _text(data_source)).strip()
    day = re.sub(r"\s+", " ", _text(date)).strip()
    if src and day:
        return f"{src} · {day}"
    if src:
        return src
    return "公开网络材料"


def clean_body(text: Any) -> str:
    """单段网页正文去站点导航/页脚；保留答复正文与免责声明，不改其它文字。"""
    value = _strip_page_chrome(_text(text))
    # 清理段首仅由孤立空白/换行造成的残留（不动正文中的全角空格与换行）
    return value.strip()


def _paragraph_texts(item: Dict[str, Any]) -> List[str]:
    out: List[str] = []
    for key in ("段落", "spans"):
        seq = item.get(key)
        if not isinstance(seq, list):
            continue
        for entry in seq:
            if isinstance(entry, dict):
                txt = _text(entry.get("内容") or entry.get("content") or entry.get("text") or "")
            else:
                txt = _text(entry)
            if txt:
                out.append(txt)
    return out


def is_consult_reply(item: Any) -> bool:
    """是否 12366 留言答复：域名+留言路径，或文本含 留言时间+答复内容/问题内容。"""
    if not isinstance(item, dict):
        return False
    if _text(item.get("材料性质") or item.get("文档类型")).strip() == "咨询答复":
        return True
    url = _text(item.get("源网址") or item.get("url") or item.get("sourceUrl") or "")
    try:
        host = (urlparse(url).hostname or "").lower()
    except Exception:
        host = ""
    if host == _CONSULT_HOST and _CONSULT_PATH in url:
        return True
    title = _text(item.get("文章标题") or item.get("title") or "")
    body = " ".join(_paragraph_texts(item))
    text = title + " " + body
    return ("留言时间" in text) and ("答复内容" in text or "问题内容" in text)


def normalize_web_article(article: Any) -> Dict[str, Any]:
    """就地清洗外部网页文章；12366 留言答复同步标 `可引用=False` + 原因。"""
    if not isinstance(article, dict):
        return article  # type: ignore[return-value]
    article["文章标题"] = clean_title(
        article.get("文章标题"),
        data_source=_text(article.get("数据源")),
        date=_text(article.get("发布日期")),
    )
    paragraphs = article.get("段落")
    if isinstance(paragraphs, list):
        cleaned: List[Any] = []
        for para in paragraphs:
            if isinstance(para, dict):
                key = "内容" if "内容" in para else ("content" if "content" in para else "内容")
                value = clean_body(para.get(key) or para.get("text") or "")
                if value:
                    para[key] = value
                    cleaned.append(para)
            else:
                value = clean_body(para)
                if value:
                    cleaned.append(value)
        article["段落"] = cleaned
    if is_consult_reply(article):
        article["材料性质"] = "咨询答复"
        article["可引用"] = False
        article["不可引用原因"] = CONSULT_REPLY_REASON
    return article


def clean_web_text(text: Any) -> str:
    """阶段三转换器用：HTML 已转纯文本后的整篇去 chrome。"""
    return clean_body(text)
