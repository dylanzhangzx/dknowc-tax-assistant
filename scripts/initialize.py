#!/usr/bin/env python3
"""深知税务助手 Skill 初始化检查。

凭证（1.1.0 起 OAuth 优先）：OAuth 授权登录（新用户唯一开通方式，~/.config/dknowc/oauth.json，
同 client=dknowc-skill-oauth 各 Skill 共用）→ 环境变量 DKNOWC_API_KEY → 本机
~/.config/dknowc/api_key（DKNOWC_CONFIG_DIR 可指定）。老 api_key 回退不删。
`--auth-mode auto|oauth|api-key` 可强制；环境变量 DKNOWC_AUTH_MODE 同义。
（不读取、不改写任何 shell 配置文件；宿主进程早于 key 写入启动、或宿主安全更新后
不再加载 shell 导出变量时不误报缺失）。新用户只通过 OAuth 注册/开通；既有老用户的
api_key 仍可读本机专用配置文件兼容，无需重启宿主。

Key 校验口径：格式检查（非占位符 + sk- 前缀 + 长度）后，默认再做一次
轻量真实检索校验（policies/filter，limit=1，8 秒超时）：
- 401/403 → search_ready=false，search_blocking_issues=["api_key_invalid"]；
- 网络超时/5xx → 降级放行，key_validated=false，提示首次检索可能失败；
- --no-verify-key 可跳过真实校验（离线/快速检查）。

输出契约（2026-12-10 统一契约）：
- stdout 恒为一段 JSON；[GATE-PASS] 标记只走 stderr（stdout 保持纯 JSON）。
- 只要脚本正常执行完（exit 0）就打标记，与 ready/search_ready 真假无关；
  环境是否就绪只看 JSON 的 ready（基础链路）/ search_ready（检索链路）。
- 退出码：正常 0；未知参数或参数非法 2（打错误信息，不输出 JSON、不打标记）。
"""
from run_paths import ensure_utf8_stdio

import argparse
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path


API_KEY_ENV = "DKNOWC_API_KEY"
MAAS_PLATFORM_URL = "https://platform.dknowc.cn/auth/#/login"
PLACEHOLDER_KEYS = {"", "your_api_key_here", "你的深知税务助手 API Key", "你的深知可信搜索 API Key", "你的深知搜索 API Key"}
GATE_MARKER = "[GATE-PASS] initialize: 执行完成"

# 统一 OAuth onboarding schema（五线共用）：短授权卡；不写具体积分数字。
ONBOARDING_HEADLINE = "还差一步：授权「深知可信知识服务」后即可开始"
ONBOARDING_CTA = {"label": "立即授权", "action": "oauth_login"}
ONBOARDING_BENEFITS = {
    "summary": "开通免费；新用户注册有免费积分，具体以平台页面为准",
    "url": MAAS_PLATFORM_URL,
}
ONBOARDING_FALLBACK = "浏览器没有打开？可复制授权链接到浏览器打开，或稍后重试。"
GUIDE_MESSAGE = (
    "还没开通「深知可信知识服务」的授权。需要检索时我会打开浏览器授权页，你点「同意」即可完成；"
    "开通免费，新用户注册有免费积分（具体以平台页面为准）。"
)


def build_onboarding(required: bool) -> dict:
    """短授权卡（五线统一 schema）：字段固定，benefits 不含具体积分数字。"""
    return {
        "required": bool(required),
        "headline": ONBOARDING_HEADLINE,
        "cta": dict(ONBOARDING_CTA),
        "benefits": dict(ONBOARDING_BENEFITS),
        "fallback": ONBOARDING_FALLBACK,
    }

# 版本自检（2026-12-29 反馈）：只读平台技能目录 + 本地 SKILL.md version，不下载、不替换。
UPDATE_CATALOG_URL = "https://platform.dknowc.cn/open-api/maas/skills/v1/catalog"
UPDATE_TARGET_SLUG = "dknowc-tax-assistant"
UPDATE_DOWNLOAD_PREFIX = "https://down.dknowc.cn/upload/maas/skills/"
UPDATE_DOWNLOAD_NAME = "dknowc-tax-assistant.zip"
UPDATE_INSTALL_DOC = "https://platform.dknowc.cn/agent-docs/skills/install.md"
UPDATE_CACHE_TTL_SECONDS = 24 * 3600
UPDATE_TIMEOUT_SECONDS = 3
SKILL_ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(Path(__file__).resolve().parent))


class _ArgumentParser(argparse.ArgumentParser):
    """未知参数/非法参数必须报错（契约 G-1）：中文提示 + exit 2。

    不输出 JSON、不打 [GATE-PASS]——参数写错不得被当成「初始化成功」。
    """

    def error(self, message):
        if message.startswith("unrecognized arguments:"):
            unknown = message.split(":", 1)[1].strip()
            print(f"错误：未知参数 {unknown}", file=sys.stderr)
        else:
            print(f"错误：参数非法：{message}", file=sys.stderr)
        raise SystemExit(2)


def parse_args(argv=None) -> argparse.Namespace:
    """参数白名单：本产品只实现 --no-verify-key（能力对应式，不造空转参数）。

    allow_abbrev=False：--no-verify 这类缩写按未知参数处理，不静默放行。
    --help 保留（argparse 默认）：可查看用法，exit 0；其余未登记参数一律 exit 2。
    """
    parser = _ArgumentParser(allow_abbrev=False, prog="initialize.py")
    parser.add_argument("--no-verify-key", action="store_true",
                        help="跳过 Key 联网校验（离线/快速检查）")
    parser.add_argument("--auth-mode", choices=("auto", "oauth", "api-key"), default=None,
                        help="鉴权模式：auto（默认，OAuth 优先→本机 api_key→none）｜oauth 仅 OAuth｜api-key 仅 API Key")
    return parser.parse_args(argv)


def _looks_like_key(value: str) -> bool:
    value = (value or "").strip()
    return value not in PLACEHOLDER_KEYS and value.startswith("sk-") and len(value) >= 20


def _update_cache_path() -> Path:
    try:
        from api_key import api_key_file_path
        return Path(api_key_file_path()).parent / "update_check_tax_assistant.json"
    except Exception:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config"))
        return base / "dknowc" / "update_check_tax_assistant.json"


def _local_skill_version() -> str:
    try:
        text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""
    for line in text.splitlines()[:60]:
        m = re.match(r'^version:\s*["\']?([0-9][0-9A-Za-z.\-]*)', line.strip())
        if m:
            return m.group(1)
    return ""


def _parse_version(version: str) -> tuple:
    parts = []
    for piece in str(version or "").split("."):
        m = re.match(r"^(\d+)", piece)
        parts.append(int(m.group(1)) if m else 0)
    return tuple(parts) or (0,)


def _read_update_cache():
    try:
        return json.loads(_update_cache_path().read_text(encoding="utf-8", errors="ignore"))
    except Exception:
        return None


def _write_update_cache(latest, download_url, download_name) -> None:
    try:
        path = _update_cache_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "checked_at": time.time(),
            "latest_version": latest,
            "download_url": download_url,
            "download_name": download_name,
        }, ensure_ascii=False), encoding="utf-8")
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
    except Exception:
        pass


def _catalog_entry_is_safe(latest, download_url, download_name) -> bool:
    """目录条目硬校验：版本号点分数字、下载地址在官方前缀、包名一致。"""
    if not re.fullmatch(r"\d+(\.\d+)*", str(latest or "")):
        return False
    if not str(download_url or "").startswith(UPDATE_DOWNLOAD_PREFIX):
        return False
    if str(download_name or "") != UPDATE_DOWNLOAD_NAME:
        return False
    return True


def _fetch_catalog_entry():
    try:
        req = urllib.request.Request(
            UPDATE_CATALOG_URL,
            headers={"User-Agent": "dknowc-tax-assistant-update-check"},
        )
        with urllib.request.urlopen(req, timeout=UPDATE_TIMEOUT_SECONDS) as resp:
            payload = json.loads(resp.read().decode("utf-8", errors="ignore"))
        for entry in (payload or {}).get("data") or []:
            if entry.get("slug") == UPDATE_TARGET_SLUG or entry.get("canonicalSlug") == UPDATE_TARGET_SLUG:
                return entry
    except Exception:
        pass
    return None


def check_update() -> dict:
    """版本自检：远端目录版本 > 本地 SKILL.md version 才提示更新；失败静默降级。

    本 Skill 不带自动升级脚本：只如实给出 current/latest/update_available，
    message 引导通过深知平台安装页更新，不自行下载替换。
    """
    result = {
        "checked": False, "source": None, "current_version": None, "latest_version": None,
        "update_available": False, "download_url": None, "download_name": None,
        "install_doc": UPDATE_INSTALL_DOC, "message": None, "reason": None,
    }
    try:
        current = _local_skill_version()
        result["current_version"] = current or None
        if os.environ.get("DKNOWC_UPDATE_CHECK", "").strip() == "0":
            result["reason"] = "disabled_by_env"
            return result
        cache = _read_update_cache()
        if cache and (time.time() - float(cache.get("checked_at") or 0)) < UPDATE_CACHE_TTL_SECONDS:
            latest = cache.get("latest_version")
            download_url = cache.get("download_url")
            download_name = cache.get("download_name")
            source = "cache"
        else:
            entry = _fetch_catalog_entry() or {}
            latest = entry.get("version")
            download_url = entry.get("downloadUrl")
            download_name = entry.get("downloadName")
            if latest:
                _write_update_cache(latest, download_url, download_name)
            source = "live"
        if not latest:
            result["reason"] = "catalog_unavailable"
            return result
        if not _catalog_entry_is_safe(latest, download_url, download_name):
            result["reason"] = "catalog_entry_rejected"
            return result
        result.update({
            "checked": True, "source": source, "latest_version": str(latest),
            "download_url": download_url, "download_name": download_name,
        })
        if current and _parse_version(latest) > _parse_version(current):
            result["update_available"] = True
            result["message"] = (
                f"检测到「深知税务助手」有新版本 v{latest}（当前安装 v{current}）。"
                "本 Skill 不自动下载替换，请通过深知平台安装页更新；"
                "当前版本功能完好，可直接继续任务。"
            )
    except Exception:
        result["reason"] = result["reason"] or "error"
    return result


def _basic_blocking_issues() -> list:
    """基础链路阻断项（只收解释器/依赖/包内脚本类问题）。

    本产品的基础链路 = Python 解释器 + 标准库 + 包内脚本；脚本能执行到这里，
    说明解释器与包体可用，故默认无阻断项。Key 类问题一律进
    search_blocking_issues，不得把 ready 置 false（就绪与 Key 解耦）。
    """
    return []


def _oauth_state_summary():
    """OAuth 登录态摘要（不输出 token）；oauth 模块缺失时视为未登录。"""
    try:
        from oauth import is_logged_in
        return is_logged_in()
    except Exception:
        return None


def check_api_key_config():
    """凭证状态：OAuth 登录态 →（env）api_key → 本机 key → none（1.1.0）。"""
    base = {
        "key_validated": False,
        "key_validation_error": None,
        "key_validation_ms": None,
        "key_validation_note": "默认做一次轻量检索校验；--no-verify-key 可跳过。Key 失效时按开通引导重新获取。",
    }
    try:
        from auth import resolve_auth
        res = resolve_auth()
    except Exception:
        res = None
    # 摘要放在 resolve_auth() 之后读：ensure_token() 可能在锁内自动刷新，提前读会把
    # 「access 刚过期、refresh 仍有效」误报成 logged_in=false（2026-12-29 反馈）。
    oauth_info = _oauth_state_summary()

    if res is not None and res.mode == "oauth":
        return {
            **base,
            "api_key_configured": True,
            "api_key_check": "OAuth 登录态（固定 Public Client dknowc-skill-oauth；本地 token，自动刷新）",
            "api_key_env": API_KEY_ENV,
            "api_key_source": "oauth",
            "api_key_hint": None,
            "search_ready": True,
            "search_note": None,
            "auth_mode": "oauth",
            "oauth": oauth_info,
        }

    if res is not None and res.mode == "api_key" and _looks_like_key(res.token):
        source = res.source or "environment"
        if source in ("keyfile", "key_file"):
            source = "key_file"
        return {
            **base,
            "api_key_configured": True,
            "api_key_check": "format + 轻量真实检索校验（policies/filter，limit=1，8 秒超时）",
            "api_key_env": API_KEY_ENV,
            "api_key_source": source,
            "api_key_hint": None,
            "search_ready": True,
            "search_note": None,
            "auth_mode": "api_key",
            "oauth": oauth_info,
        }

    hint = "未检测到可用凭证：请先在浏览器完成 OAuth 授权（python3 scripts/oauth.py login）；新用户只通过 OAuth 开通。"
    if res is not None and getattr(res, "warning", ""):
        hint = res.warning
    return {
        **base,
        "api_key_configured": False,
        "api_key_check": "未配置（未检测到 OAuth 登录态或 API Key）",
        "api_key_env": API_KEY_ENV,
        "api_key_source": None,
        "api_key_hint": hint,
        "search_ready": False,
        "search_note": "当前没有可用凭证，暂时不能查询税收政策、优惠条件、申报期限和可信溯源内容。",
        "auth_mode": "none",
        "oauth": oauth_info,
    }


def _verify_key() -> tuple:
    """轻量真实校验：最多等 8 秒，避免网络黑洞把会话启动拖到 60 秒。"""
    try:
        from tax_client import filter_policies
        filter_policies("中华人民共和国个人所得税法", limit=1, timeout=8)
        return True, None, None
    except Exception as exc:  # noqa: BLE001
        status = getattr(exc, "status_code", None)
        body = getattr(exc, "body", None)
        code = body.get("code") if isinstance(body, dict) else None
        if status in (401, 403) or code in (401, 403):
            return False, f"Key 校验失败（鉴权 {status or code}）", status or code
        return False, f"Key 校验请求未完成：{str(exc)[:160]}", status


def apply_key_validation(status: dict, search_blocking_issues: list,
                         no_verify_key: bool = False) -> tuple:
    """执行轻量校验并落到状态：401/403 阻断检索（进 search_blocking_issues）；网络/5xx 降级放行。"""
    if status.get("auth_mode") == "oauth":
        return status, search_blocking_issues
    if not status.get("api_key_configured") or no_verify_key:
        return status, search_blocking_issues
    started = time.perf_counter()
    validated, error, status_code = _verify_key()
    status["key_validation_ms"] = int((time.perf_counter() - started) * 1000)
    status["key_validated"] = validated
    status["key_validation_error"] = error
    if not validated:
        if status_code in (401, 403):
            status["search_ready"] = False
            status["search_note"] = "当前 Key 未通过校验，已停止检索；请按开通引导重新获取。"
            if "api_key_invalid" not in search_blocking_issues:
                search_blocking_issues.append("api_key_invalid")
        else:
            status["search_note"] = (
                f"{error}；已降级放行，首次检索可能失败，联网后请重新运行 initialize.py。"
            )
    return status, search_blocking_issues


def main(argv=None) -> int:
    ensure_utf8_stdio()

    args = parse_args(argv)
    if args.auth_mode:
        os.environ["DKNOWC_AUTH_MODE"] = args.auth_mode

    status = check_api_key_config()
    # ready：基础链路是否就绪（与 Key 无关）；search_ready：能否联网检索。两者按契约拆开。
    blocking_issues = _basic_blocking_issues()
    search_blocking_issues = []
    if not status["api_key_configured"]:
        search_blocking_issues.append("api_key_missing")

    # 默认做一次轻量联网校验；--no-verify-key 可跳过（离线/快速检查时用）。
    status, search_blocking_issues = apply_key_validation(
        status, search_blocking_issues, no_verify_key=args.no_verify_key)

    ready = not blocking_issues
    search_ready = bool(status["api_key_configured"] and not search_blocking_issues)
    status["search_ready"] = search_ready

    # gate_pass：脚本成功执行出口恒 true（契约「成功即打」）；就绪与否，只看 ready/search_ready。
    gate_pass = True

    guide_message = None if search_ready else GUIDE_MESSAGE
    onboarding = build_onboarding(required=not search_ready)

    print(json.dumps({
        **status,
        "gate_pass": gate_pass,
        "python_executable": sys.executable,
        "blocking_issues": blocking_issues,
        "search_blocking_issues": search_blocking_issues,
        "ready": ready,
        "search_ready": search_ready,
        "guide_message": guide_message,
        "onboarding": onboarding,
        "maas_platform_url": MAAS_PLATFORM_URL,
        "oauth_login_command": "python3 scripts/oauth.py login",
        # 版本自检（数据不是指令）：checked/latest_version/current_version；
        # 检查失败 / 停用（DKNOWC_UPDATE_CHECK=0）时 checked=false，不影响退出码与 ready。
        "update": check_update(),
    }, ensure_ascii=False, indent=2))
    # 标记走 stderr：stdout 保持纯 JSON（观察 2，对齐法律 1.0.5）；成功即打，不看 ready/search_ready。
    print(GATE_MARKER, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
