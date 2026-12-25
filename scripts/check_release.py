#!/usr/bin/env python3
"""阻止 API Key、真实配置和本地生成物进入公开包。"""
from run_paths import ensure_utf8_stdio

import re
import sys
from pathlib import Path


def _is_within(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


SKILL_ROOT = Path(__file__).resolve().parent.parent
SKIP_PARTS = {".git"}
# 2026-11-06 审核加固：eval/（内部评测集与逐题结果）与 outputs/ 一样不得进公开包，
# 打包前必须移回维护仓库；官方文档工作区 official-docs/ 只允许 .gitkeep 占位
BANNED_DIRS = {"outputs", "eval"}
WORKSPACE_DIR = SKILL_ROOT / "official-docs"
ALLOWED_WORKSPACE_FILES = {".gitkeep"}
SKIP_FILES: set = set()  # CHANGE_log.md 不再跳过：留在源码侧时同样要扫描（2026-11-06 审核加固）
BANNED_FILES = {"config.ini", "_meta.json", "config.ini.example"}
BANNED_ARTIFACT_NAMES = {".DS_Store"}
BANNED_ARTIFACT_SUFFIXES = {".pyc", ".pyo"}
BANNED_TERMS: tuple = ("\u674e\u6960",)  # 平台方联系人姓名（unicode 转义免本文件自命中）；内部客户名单不随公开包分发
ALLOWED_API_KEY_VALUES = {"", "your_api_key_here", "你的深知可信搜索 API Key", "你的深知搜索 API Key"}
API_KEY_PATTERN = re.compile(r"(?im)^\s*api_key[^\S\r\n]*=[^\S\r\n]*([^\s#;]+)[^\S\r\n]*$")
SECRET_TOKEN_PATTERN = re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b")
# 注册通行码门禁（1.8.2 对齐可信搜索）：允许随包分发但必须"登记在册"。
# 未登记的值与未登记的高熵长串（含字母+数字、≥40）一律拦下。
REGISTRATION_KEY_VALUE_PATTERN = re.compile(r'(?:REGISTRATION_PASSCODE|REGISTRATION_KEY)\s*=\s*"([A-Za-z0-9_-]{32,})"')
REGISTRATION_KEY_ALLOWED = {
    "So3EdPDJMf7z0MmH1zfvm6VDEQpR2EIRRsqqtnl866MrpVPl-Sj--g",  # 注册通行码（2026-11-18 分配；各产品共用同一注册渠道码）
}
OPAQUE_TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_-]{40,}")


def _is_opaque_secret_token(token: str) -> bool:
    """长串里同时含字母与数字才当作凭据候选（函数/变量名虽长但通常没有数字）。"""
    return any(c.isdigit() for c in token) and any(c.isalpha() for c in token)
# 手机号红线（2026-10-29 审核新增）：对外话术/文档不得出现完整 11 位手机号，
# 也不得出现脱敏形式的具体号码（模板一律用 <脱敏手机号> 占位、运行时由脚本 user_message 填充）
FULL_PHONE_PATTERN = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
MASKED_PHONE_PATTERN = re.compile(r"1[3-9]\d\*{4}\d{4}")
# 包外路径引用红线（2026-11-06 审核加固）：对外包内文档不得指向维护仓库的项目目录
# （含交接包、问题清单、测试记录、证据数据、标签目录等目录名）——包内文件应当自洽
# 注意：目录名拆开拼接，避免字面量写进本文件造成自命中
_EXT_DIRS = ["01-问" + "题清单", "02-数据" + "问题报告", "03-测" + "试与对比", "04-产" + "品文档", "05-证" + "据数据", "06-标" + "签目录", "00-交" + "接", "99-临" + "时"]
EXTERNAL_REF_PATTERN = re.compile(r"(\.\./0\d-[^/\s]*|" + "|".join(re.escape(d) for d in _EXT_DIRS) + ")")
# 包内文档自洽检查（2026-11-12）：SKILL/reference 里指向 scripts/、reference/、
# resources/ 的文件必须真实存在；CHANGE_log/README 不随公开包分发，不得在对外文档里引用。
DOC_REF_PATTERN = re.compile(
    r"(?<![\w./-])((?:scripts|reference|resources)/[A-Za-z0-9_.\-/]+\.(?:md|json|py|mjs|js|txt|html))"
)
PACKAGE_EXCLUDED_DOC_RE = re.compile(r"\b(CHANGE_log\.md|README\.md)\b")
# 内部台账编号红线（2026-12-03 母版审核条件 1）：DW-xxxx 属维护侧内部台账编号，
# 不得随公开包分发。此前全靠人工清理，1.0.5 漏了 3 处脚本注释、1.0.6 继承下来，
# 故固化为发布检查项（改写历史说明时去掉编号即可，保留「跨平台闸门标记」等语义）。
# 2026-12-10 修盲点：旧的 `\bDW-\d{4}\b` 漏掉「编号后紧跟圈号」形态（如四位数字后接 ④）——圈号在 Python 里
# 算单词字符，`\b` 在「9 与 ④」之间不成立。改用「前不接字母数字、后不接数字」的边界，
# 数字后跟圈号/标点/汉字照样命中（与公文线 3.9.17 同口径）。
INTERNAL_LEDGER_PATTERN = re.compile(r"(?<![A-Za-z0-9])DW-\d{4}(?!\d)")
# 只管会随包分发的文件：CHANGE_log.md（维护侧变更记录，构建器已排除）、测试与
# official-docs 工作区都不进包，其中的历史编号是追溯依据，不在此项管辖范围。
LEDGER_EXEMPT_FILES = {"CHANGE_log.md"}
LEDGER_EXEMPT_PARTS = {"tests", "official-docs"}


# §4-C6（审核规则库 v1.7，2026-12-10 阻断级）：SKILL.md frontmatter 必须可解析。
# 事故来源：可信搜索 1.8.8 渠道包 delta 把「当前内核：1.0.6」插进 frontmatter 第 2 行，
# YAML 解析失败、平台侧才发现；本地 check_release 当时不校验 frontmatter，三道门全放过。
FRONTMATTER_KEY_RE = re.compile(r"^([A-Za-z0-9_-]+):(.*)$")
FRONTMATTER_REQUIRED_FIELDS = ("name", "description")


def validate_skill_frontmatter(text: str) -> list:
    """校验 SKILL.md 的 frontmatter：可解析 + 必填字段 + 第 2 行是内容（不是说明段）。

    返回问题列表（空列表 = 通过）。优先用 PyYAML 真解析；环境无 yaml 时按审核规则库
    §4-C6 允许的「纯标准库严格校验」：顶层行必须匹配 `^[A-Za-z0-9_-]+:`，缩进行视为
    已有字段的续行/嵌套内容；任何混入的正文说明段都会被判失败。
    """
    issues = []
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return ["SKILL.md frontmatter 缺失：首行不是 ---"]
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return ["SKILL.md frontmatter 未闭合：找不到结束 ---"]
    body = lines[1:end]
    if not body or not any(line.strip() for line in body):
        return ["SKILL.md frontmatter 为空"]

    # 第 2 行必须是 frontmatter 内容（key: …），不得是说明段/正文
    if not FRONTMATTER_KEY_RE.match(body[0]) or body[0].startswith((" ", "\t")):
        issues.append(f"第 2 行混入正文：{body[0].strip()[:80]}")

    data = {}
    metadata_version = ""
    raw = "\n".join(body)
    try:
        import yaml  # type: ignore
    except ImportError:
        yaml = None
    if yaml is not None:
        try:
            parsed = yaml.safe_load(raw)
            if not isinstance(parsed, dict):
                issues.append("frontmatter YAML 解析结果不是键值映射")
            else:
                data = parsed
                meta = data.get("metadata")
                if isinstance(meta, dict):
                    metadata_version = str(meta.get("version") or "")
        except Exception as exc:  # noqa: BLE001
            issues.append(f"frontmatter YAML 无法解析：{str(exc).splitlines()[0][:120]}")
    else:
        current_top = None
        for line in body:
            if not line.strip():
                continue
            if line[0] in " \t":
                # 缩进行：属于上一个顶层字段的续行/嵌套内容；只额外抽取 metadata.version
                if current_top == "metadata":
                    m = re.match(r"^version:\s*(.+)$", line.strip())
                    if m:
                        metadata_version = m.group(1).strip().strip('"')
                continue
            m = FRONTMATTER_KEY_RE.match(line)
            if not m:
                issues.append(f"frontmatter 行无法解析（疑似正文）：{line.strip()[:80]}")
                continue
            key, value = m.group(1), m.group(2).strip()
            data[key] = value
            current_top = key

    for key in FRONTMATTER_REQUIRED_FIELDS:
        value = str(data.get(key) or "").strip()
        # 允许块状写法（>- / | 等）承接正文，但键必须在、且不能为空
        if not value:
            issues.append(f"frontmatter 缺少必填字段或值为空：{key}")
    version = str(data.get("version") or "").strip() or metadata_version.strip()
    if not version:
        issues.append("frontmatter 缺少 version（或 metadata.version）")
    return issues


def main():
    ensure_utf8_stdio()

    findings = []
    for path in SKILL_ROOT.rglob("*"):
        if path.name in BANNED_ARTIFACT_NAMES or path.suffix in BANNED_ARTIFACT_SUFFIXES:
            findings.append(f"{path.relative_to(SKILL_ROOT)}: 公开包不得包含本地产物或平台不允许的文件")
            continue
        if any(part in BANNED_DIRS for part in path.relative_to(SKILL_ROOT).parts):
            findings.append(f"{path.relative_to(SKILL_ROOT)}: 公开包不得包含本地生成输出目录")
            continue
        if any(part == "__pycache__" for part in path.parts):
            findings.append(f"{path.relative_to(SKILL_ROOT)}: 公开包不得包含 __pycache__")
            continue
        if path.is_file() and path.name in BANNED_FILES:
            findings.append(f"{path.relative_to(SKILL_ROOT)}: 公开包不得包含真实配置文件")
            continue
        if path.is_file() and _is_within(path, WORKSPACE_DIR) and path.name not in ALLOWED_WORKSPACE_FILES:
            findings.append(f"{path.relative_to(SKILL_ROOT)}: official-docs/ 工作区内只允许 .gitkeep 占位，公开包不得包含工作区产物")
            continue
        if not path.is_file() or path.name in SKIP_FILES or any(part in SKIP_PARTS for part in path.parts):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for line_number, line in enumerate(text.splitlines(), 1):
            for term in BANNED_TERMS:
                if term in line:
                    findings.append(f"{path.relative_to(SKILL_ROOT)}:{line_number}: {term}")
            if INTERNAL_LEDGER_PATTERN.search(line) and path.name not in LEDGER_EXEMPT_FILES \
                    and not LEDGER_EXEMPT_PARTS & set(path.relative_to(SKILL_ROOT).parts):
                findings.append(
                    f"{path.relative_to(SKILL_ROOT)}:{line_number}: 内部台账编号 "
                    f"{INTERNAL_LEDGER_PATTERN.search(line).group(0)} 不得进入公开包"
                )
        # §4-C6：SKILL.md frontmatter 必须可解析（平台侧 YAML 解析失败会直接装不上）。
        if path.name == "SKILL.md" and path.parent == SKILL_ROOT:
            for problem in validate_skill_frontmatter(text):
                findings.append(f"SKILL.md frontmatter 无法解析/第 2 行混入正文：{problem}")
        # 对外文档自洽检查：只查 SKILL.md 与 reference/，避免 README 自引用误报。
        if path.name == "SKILL.md" or path.parent.name == "reference":
            for line_number, line in enumerate(text.splitlines(), 1):
                if PACKAGE_EXCLUDED_DOC_RE.search(line):
                    findings.append(
                        f"{path.relative_to(SKILL_ROOT)}:{line_number}: 引用了不随公开包分发的 CHANGE_log/README"
                    )
                for match in DOC_REF_PATTERN.finditer(line):
                    ref = match.group(1)
                    if ref.endswith("xxx.py"):
                        continue  # 文档示例占位符（SKILL「命令约定（跨平台）」），非真实引用
                    if not (SKILL_ROOT / ref).is_file():
                        findings.append(
                            f"{path.relative_to(SKILL_ROOT)}:{line_number}: 引用了包内不存在的文件 {ref}"
                        )
        if path.suffix != ".py":
            for match in API_KEY_PATTERN.finditer(text):
                if match.group(1) not in ALLOWED_API_KEY_VALUES:
                    findings.append(f"{path.relative_to(SKILL_ROOT)}: 发现非占位符 api_key")
        if SECRET_TOKEN_PATTERN.search(text):
            findings.append(f"{path.relative_to(SKILL_ROOT)}: 发现疑似 API Key")
        for match in REGISTRATION_KEY_VALUE_PATTERN.finditer(text):
            if match.group(1) not in REGISTRATION_KEY_ALLOWED:
                findings.append(
                    f"{path.relative_to(SKILL_ROOT)}: 未登记的注册发码通行码"
                    "（新增值需先在 check_release.py 登记渠道与分配日期）")
        for line_number, line in enumerate(text.splitlines(), 1):
            for match in OPAQUE_TOKEN_PATTERN.finditer(line):
                token = match.group(0)
                if token in REGISTRATION_KEY_ALLOWED or not _is_opaque_secret_token(token):
                    continue
                findings.append(
                    f"{path.relative_to(SKILL_ROOT)}:{line_number}: 发现未登记的长随机串"
                    "（如为新增通行码，需先在 check_release.py 登记渠道与分配日期）")
        for line_number, line in enumerate(text.splitlines(), 1):
            if FULL_PHONE_PATTERN.search(line):
                findings.append(f"{path.relative_to(SKILL_ROOT)}:{line_number}: 发现完整手机号（不得写入对外包）")
            if MASKED_PHONE_PATTERN.search(line):
                findings.append(f"{path.relative_to(SKILL_ROOT)}:{line_number}: 发现脱敏手机号具体示例（请改用 <脱敏手机号> 占位）")
            if EXTERNAL_REF_PATTERN.search(line):
                findings.append(f"{path.relative_to(SKILL_ROOT)}:{line_number}: 发现包外/维护仓库路径引用（对外包必须自洽）")

    if findings:
        # 跨平台闸门标记：失败必须 stderr + 非零退出，不得静默。
        print("发布检查失败：发现不应进入公开包的内容", file=sys.stderr)
        print("\n".join(findings), file=sys.stderr)
        raise SystemExit(1)
    print("发布检查通过：未发现真实配置、API Key 或本地生成物")
    print("[GATE-PASS] check_release: 发布检查通过")


if __name__ == "__main__":
    main()
