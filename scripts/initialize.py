#!/usr/bin/env python3
"""深知税务助手 Skill 初始化检查。

凭证（1.1.0 起 OAuth 优先）：OAuth 授权登录（新用户默认，~/.config/dknowc/oauth.json，
同 client=dknowc-skill-oauth 各 Skill 共用）→ 环境变量 DKNOWC_API_KEY → 本机
~/.config/dknowc/api_key（DKNOWC_CONFIG_DIR 可指定）。老 api_key 回退不删。
`--auth-mode auto|oauth|api-key` 可强制；环境变量 DKNOWC_AUTH_MODE 同义。
（不读取、不改写任何 shell 配置文件；宿主进程早于 key 写入启动、或宿主安全更新后
不再加载 shell 导出变量时不误报缺失）。注册脚本 register_key.mjs 注册成功后自动把
Key 写入专用配置文件，本检查直读该文件，无需重启宿主。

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
import shutil
import subprocess
import sys
import time
from pathlib import Path


API_KEY_ENV = "DKNOWC_API_KEY"
MAAS_PLATFORM_URL = "https://platform.dknowc.cn/auth/#/login"
PLACEHOLDER_KEYS = {"", "your_api_key_here", "你的深知税务助手 API Key", "你的深知可信搜索 API Key", "你的深知搜索 API Key"}
# register_key.mjs 使用全局 fetch，要求 Node 18+；低版本会在注册链路才失败，这里提前暴露
MIN_NODE_MAJOR = 18
GATE_MARKER = "[GATE-PASS] initialize: 执行完成"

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


def _node_runtime() -> dict:
    """node 可用性检查（2026-11-06 审核修复：查版本不只查存在）。"""
    if shutil.which("node") is None:
        return {"node_available": False, "node_version": None}
    try:
        out = subprocess.run(["node", "--version"], capture_output=True, text=True, timeout=5)
        m = re.search(r"v(\d+)", out.stdout or "")
        major = int(m.group(1)) if m else None
    except (OSError, subprocess.SubprocessError):
        major = None
    return {
        "node_available": major is None or major >= MIN_NODE_MAJOR,
        "node_version": f"v{major}" if major is not None else "unknown",
        "node_version_ok": major is not None and major >= MIN_NODE_MAJOR,
    }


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
    oauth_info = _oauth_state_summary()
    try:
        from auth import resolve_auth
        res = resolve_auth()
    except Exception:
        res = None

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

    hint = "未检测到可用凭证：请先在浏览器完成 OAuth 授权（python3 scripts/oauth.py login）；如无法使用浏览器，可沿用手机号+注册通行码获取 API Key。"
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

    # node 运行时只影响注册链路（register_key.mjs，需 18+），检索本身用 python3 即可，不作为阻断项。
    node = _node_runtime()
    # 注册脚本存在性检查（2026-11-06 发布收口要求）：打包缺文件时提前暴露，而不是等用户开通才失败。
    register_script = Path(__file__).resolve().parent / "register_key.mjs"
    register_script_available = register_script.is_file()
    # 注册就绪键按契约定名 registration_ready（只作环境提示，不进 blocking_issues）。
    registration_ready = bool(node["node_available"] and register_script_available)

    ready = not blocking_issues
    search_ready = bool(status["api_key_configured"] and not search_blocking_issues)
    status["search_ready"] = search_ready

    # gate_pass：脚本成功执行出口恒 true（契约「成功即打」）；就绪与否，只看 ready/search_ready。
    gate_pass = True

    guide_message = None
    if not search_ready:
        # guide_message：需要检索但检索链路未就绪时给用户的引导话术（S1 三段式：价值 / 开通方式 / 退路+样例钩子）。
        # Agent 在检索方向确认后向用户转述本话术（可结合任务补充上下文），要素不得删改。
        guide_message = (
            "还没开通「深知可信知识服务」的授权。\n\n"
            "你问的涉及政策口径和具体金额，普通搜索给不了可靠依据。开通后能查到有原文出处的政策法规、标准依据，每条都能点开原文；还会生成带 AI 自验收的溯源报告，逐句核对引用与原文，结论有据可查。\n\n"
            "开通免费；新用户注册有免费积分（具体以平台页面为准）。\n\n"
            "同意的话回我一句「好」，我在浏览器打开授权页，你点「同意」就行——不用在对话里发手机号或验证码；页面尚未登录会提示登录，已有账号直接登录。授权完成后我接着查。"
        )

    print(json.dumps({
        **status,
        "gate_pass": gate_pass,
        "python_executable": sys.executable,
        "node_available": node["node_available"],
        "node_version": node["node_version"],
        "node_version_ok": node.get("node_version_ok", False),
        "register_script_available": register_script_available,
        "registration_ready": registration_ready,
        "blocking_issues": blocking_issues,
        "search_blocking_issues": search_blocking_issues,
        "ready": ready,
        "search_ready": search_ready,
        "guide_message": guide_message,
        # env_message：注册所需运行环境缺失时给用户的统一话术——不暴露组件名（node 对用户无意义）；
        # 就绪时不输出任何环境话题。完整场景话术见 reference/onboarding_scripts.md S6。
        "env_message": (
            "检测到本机开通检索还差一个小程序环境（约 1 分钟，只装一次），我现在装好可以吗？"
            if not node["node_available"] else None
        ),
        "maas_platform_url": MAAS_PLATFORM_URL,
        "oauth_login_command": "python3 scripts/oauth.py login",
    }, ensure_ascii=False, indent=2))
    # 标记走 stderr：stdout 保持纯 JSON（观察 2，对齐法律 1.0.5）；成功即打，不看 ready/search_ready。
    print(GATE_MARKER, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
