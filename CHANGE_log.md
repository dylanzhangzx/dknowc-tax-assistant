# CHANGE_log · dknowc-tax-assistant

## v1.1.1（2026-12-29，内核 1.0.11；对外反馈群 12-29 税务条目；2026-12-30 复核修订）

- **C9（2026-12-30 复审整改）· 只用 OAuth 注册/开通**：删除 `scripts/register_key.mjs` 及全部手机号+短信验证码注册链路/话术（含 `tests/test_register_key_channel.py`）；`reference/onboarding_scripts.md` 仅保留 OAuth 引导与失败降级；`scripts/initialize.py` 移除注册脚本/Node 注册就绪字段、`env_message` 与手机号回退提示；`scripts/oauth.py` 无浏览器/取消/超时只引导重新 OAuth。既有老用户 API Key 仅作兼容鉴权，不提供任何非 OAuth 的新注册/开通入口。
- **DOC-01（2026-12-30 复审整改）**：删除 `reference/troubleshooting.md` 中不存在的 `--no-trim-uncited` 排障参数（全包无实现）；重扫全部文档 CLI 参数与包内脚本一致（50/50）。
- **S11/C9 复审（2026-12-30）· 移除 `oauth.py token` 子命令**：删除 `scripts/oauth.py` 的 `token` CLI 选项及直接 `print(tok)` 分支，仅保留 `login/status/refresh/logout`，避免 access token 打印到 stdout/进入模型上下文；同步 `SKILL.md` 命令清单与 `tests/test_oauth_only.py` 回归。
- **OAuth onboarding 方案二（2026-12-30，张子玄确认）**：新增 `scripts/bootstrap.py --auto-login --json`（initialize → 短授权卡 → OAuth login → 复检；state=ready/needs_auth/authorizing/authorized；取消/超时/失败 exit 0 不阻断；取消/超时后 10 分钟保护不自动反复弹，`--retry` 才重试）；`initialize.py` 新增统一 `onboarding`（required/headline/cta/benefits/fallback，benefits 用模糊口径 + 权益入口 `https://platform.dknowc.cn/auth/#/login`）并缩短 `guide_message`；删除“先说明→等用户确认→下一轮才 login”旧规则与话术；能力咨询只显示卡不弹、已授权不重复弹、不检索也可答的任务不强制授权；OAuth-only/C9/DOC-01/token 移除/内核 1.0.11 保持。
- **内核统一 1.0.11（2026-12-30 复审）**：`scripts/render_trace_html.py` 整文件换为 trace-report 正式 1.0.11（238,056 B / `508d57f6…`；官方包 `a39c3646…` / 303,983 B / 18 文件）；`--contract` → `kernel_version=1.0.11`、`compat.since=1.0.5`；其余 4 个内核脚本同 1.0.10 rev4。
- **DW-0624 · OAuth 超时提示**：`scripts/oauth.py` 授权等待超时的报错补「超时后需重新发起登录：python3 scripts/oauth.py login（旧授权链接已失效）」。
- **DW-0580 · 全文兜底时效标注**：`--file` 命中已过执行期/已废止文件时，`版本状态`/`时效状态` 统一写人读标签（如 `已失效或废止`，不再留 `EXPIRED_OR_REPEALED` 原码），`核验` 与 `_tax.validity_notice` 明确提示「已过执行期，不得据此答现行口径」。
- **DW-0583 · OAuth 刷新态误判未登录**：`oauth.is_logged_in()` 改为「access 有效或持有 refresh_token」即 `logged_in=true`（新增 `refreshable`）；`initialize.py` 在 `resolve_auth()` 之后取 OAuth 摘要（自动刷新后不再报 `logged_in:false`）；`auth.py` 对「过期且刷新失败」给专门提示（先 `refresh` 再 `login`）。
- **DW-0586 · 个人所得税法 2018 修正版选版**：`tax_search --file` 支持标题尾部「（YYYY年修正/修订）」后缀（去后缀查 policy-filter、按去后缀标题打分）；`pick_copy` 成文日期分不再封顶，同标题多版本优先最新修正版（`中华人民共和国个人所得税法` → 2018-08-31 版，不再落 2011 版）。
- **DW-0597 · 征求意见材料错标现行有效**：标题含「征求意见」的材料统一标 `征求意见（非现行有效）`；`verify_claims.py` 遇该状态不得作现行依据。
- **DW-0607 · initialize 版本自检**：输出 `update` 字段（`checked/source/current_version/latest_version/update_available/download_url/install_doc/message/reason`），读平台技能目录 + 本地 SKILL.md version，24h 缓存、3s 超时、失败静默 `checked=false`、`DKNOWC_UPDATE_CHECK=0` 可关；不自动下载替换。
- **DW-0613 · 参数约定与文档对齐**：`source_cards.py` / `verify_claims.py` 增加 `--run`（与 `--out` 等价、二选一）；`reference/websearch-fallback.md` 阶段二命令改 `--query`（不再用位置参数）；`reference/capability-layer.md` 的 `--as_of` 改 `--as-of`。
- **DW-0614 · 默认标签族围栏**：未传 `--policy-labels` 时 `tax_search.py` 按提问关键词推断税务族/社保族标签（`_tax.policy_labels_inferred`）；推断标签 0 命中自动补发一次无标签检索并留痕（`policy_labels_fallback`），避免「个人所得税专项附加扣除标准」落到银行考试公告。**真无标签检索 / A/B 对照须加 `--no-auto-labels`**（禁用自动推断）；`reference/retrieval-v2.md`、`troubleshooting.md`、`SKILL.md` 同步。
- **DW-0619 · 同批废止联动**：`tax_search.py` 新增 `apply_repeal_relations()`：同批材料原文写明「《…》（2023年第1号）同时废止」时，把命中的同批旧件改标 `已失效或废止` 并在 `时效依据` 留原句（`_tax.validity_cross`）。**匹配改为完整规范化文号命中或标题（含去机关前缀）命中，且同 (年,序号) 保留多候选**；不能仅凭 year+num，宁可不标也不跨机关误标（2026-12-30 复核）。
- **DW-0623 · 补查放宽 + 地域无本地口径提示**：`enrich_validity_status` 增加「去部委前缀」重试（2026 年第 9/11 号公告补到状态，filled 5→7）；`--service-area` 且本地口径 0 篇时 `_tax.region_notice` 明确写「XX 无专门本地口径文件」并给出各类计数（全国适用/其他地区）与作答要求。
- **DW-0627 · 年终奖适用年度**：`calc_tax.py --mode bonus` 增加 `tax_year` 与 `tax_year_basis`（月度税率表依据 + 2023 年第 30 号公告执行至 2027-12-31）。
- **DW-0596 · 引用弹窗原文依据（随正式内核 1.0.11 收编）**：内核 1.0.11 将「原文依据·被引句」改为从来源原文摘录按相似度定位（阈值 `_CITE_SIM_MIN=0.30`），无/低匹配不拿来源首句冒充；税务线此前无对应实现，本次随单源内核补齐，未私有改渲染。非本线：DW-0576（公文写作）、DW-0604（法律/可信搜索）。
- **验证（2026-12-30 复核 + C9/DOC-01/S11/自动授权整改）**：23 个测试文件，`python3 -m unittest discover -s tests` → **209 tests OK**（skipped=6；asset repo 快照无 package/tools，相关 2 文件按设计跳过）；`tests/test_oauth_auth.py` 49/49；`tests/test_oauth_only.py` 8/8；`tests/test_bootstrap.py` 7/7；`check_release` GATE-PASS；`compileall` 通过。

## v1.1.0（2026-12-25，内核 1.0.10 rev4；OAuth 话术定稿 + input-capture 补齐）

- **外部网页清洗 + 12366 咨询答复降级（2026-12-25 实测反馈）**：新增 `web_clean.py`、`tax_report_input.py`。
  - `tax_search`（webSearch/govSearch/wxSearch）与 `websearch_convert`（阶段三）统一清 `文章标题`（取 留言时间 前短题；`数据源+日期` 兜底）与段落（剥「智能咨询 首页…退出」导航、`+1 收藏/版权所有/网站标识码/京ICP备/…` 页脚，保留答复正文/「感谢您的咨询…仅供参考」）。
  - `source_cards._doc_type`：12366 留言答复识为 **`咨询答复`**（不再因正文「问答」误落 `政策解读`）；`source_grade=政府网站`/`official=True`/`公开网络·官方` 保留，但**不判可作正文依据**：`可引用=false` + `不可引用原因=咨询答复仅供参考，不可作正文依据（direct）；请以正式文件原文为准`。
  - `merge_search_results` 近似去重：双方均 `非官方来源` 且规范化 URL 不同 → 不按句指纹近似合并（否则不同 12366 问答因共同引用法条被误并成一张卡；原始 10 条被并成 2 卡、编号14 混入 8 个其他 Q&A；修复后 10 条独立保留，库内 13 + web 10 = 23 材料）。
  - `verify_claims`：`direct` 依据引用 `咨询答复`/`不可引用` 材料直接报错（不能作为正式条文依据，可改 `external` 或改引正式文件）；`merge_search_results` 透传 `可引用/不可引用原因/材料性质`；`tax_report_input.py` 包装内核 `build_report_input`（内核不改）补回 `不可引用原因`，渲染器显示「◐ 不可引用」+ 仅供参考原因而非「✓ 可作为正文依据」。
  - 文档同步 SKILL 4.1/工作流、`websearch-fallback.md`、`answer-and-report.md`、`capability-layer.md`、`troubleshooting.md`；新增 `tests/test_web_clean.py` 10 项（10/10 标题短且无导航页脚/答复保留/咨询答复不可引用/direct 拒绝/wrapper/阶段三转换；fixture=本次真实 `tax_search_web_rent.json`）。
- **policy-data ret 兼容（2026-12-25 接口调整）**：`tax_client.py` 的 policy-filter / policy-versions / policy-content 成功判定改 **`code==200 and ret in (0,1)`**（新实测 ret=0 成功，旧 ret=1 仍认；失败 ret=-1/code400 照常抛 TaxApiError，不吞「未找到」）；SKILL 第 8 条同步；新增 `tests/test_policy_ret_compat.py` 3 项。
- **CH-07 注销披露（同号重封补回）**：SKILL / onboarding S-OAuth / README 补回「`platform.dknowc.cn` 账号设置中注销账号 / 删除本机访问密钥 `~/.config/dknowc/api_key` / `python3 scripts/oauth.py logout` 注销本机登录态（或删 `~/.config/dknowc/oauth.json`）」；全包「注销」命中恢复。
- **内核 1.0.10 rev4 终版**：`render_trace_html.py` → `dc899b1b8388a132…`（232,128 B；引用弹窗**方案 A 上下对照卡**：正文引用处完整句+[n]+「该角标在正文中引用 N 处·当前第 i 处」→ 原文依据 → 上下文默认折叠 → 同角标多引用折叠；无 `<mark>` 黄底/加粗；保留 0511/0512/0525，撤回 0513/0526）。其余 4 内核同 rev1（`0a7e7842` / `bc06fbbf` / `7e2094db` / `5115177b`）；`--contract` → 1.0.10。
- **OAuth 话术对齐 trusted 1.9.0 定稿**：统一称「深知可信知识服务」；`initialize.guide_message` 改口语 4 段（价值 → 开通免费 / 新用户注册有免费积分（具体以平台页面为准）→「同意的话回我一句『好』」→ 浏览器授权页点「同意」）；删「也可以先不开通…」末句，清 10 万积分旧数字；**先说明 → 等用户明确确认 → 下一轮才 `oauth.py login`**（禁未说明弹浏览器、禁说明与 login 同轮）；`oauth.py` 用户可见名/提示同步（深知可信知识服务 OAuth、浏览器提示、`--no-browser` URL、超时重试/回退）；SKILL / onboarding S-OAuth / README 同步。
- **input-capture 补齐**：`report` 自动带 `version`（SKILL frontmatter）与 `conversationId`（显式 → DKNOWC_CONVERSATION_ID → DSH_SESSION_ID → CODEBUDDY_SESSION_ID → 空，不伪造）；`resolve_key` 顺序 `DKNOWC_INPUT_CAPTURE_KEY` → `DKNOWC_GLOBAL_API_KEY` → `DKNOWC_API_KEY` → `~/.config/dknowc/api_key` → 无；**删除 gateway_key / api_key fallback**；OAuth-only 无 key → `skipped_no_capture_key`（http null, key_source ""，不发请求，不再 401）。
- 测试：`tests/test_input_capture.py` 17 项（新增 version/conversationId/key 顺序/OAuth-only 跳过 gateway）、OAuth 词句断言更新；全量回归待跑。

## v1.0.15（2026-12-24，内核 1.0.10；OAuth 登录接入；同号重封）

> 同号重封：1.0.15 首轮送审未上传；按张子玄口径不升版本（1.0.16 作废，回 1.0.15 重封新 SHA），送审说明首轮作废重审。

- **OAuth 引导两段式（体验修复）**：`auth_mode=none` 先给用户发**用户可见文字说明**（为什么开通 / 免费权益 / 接下来会打开浏览器授权 / 页面点「同意」/ 完成后继续），并**等用户明确确认（如「好」「可以」）后下一轮才运行 `oauth.py login`**；禁止不解释直接弹浏览器、禁止说明与 login 同轮工具调用；浏览器未开/失败 → 给授权 URL（`login --no-browser`）与手机号/注册通行码回退。`initialize.guide_message`、SKILL OAuth 段、onboarding S1、README 同步。
- **OAuth 共性问题修正（同号重封）**：`scripts/oauth.py` docstring 去人名（「平台确认 OAuth 生产已发布」，shared 同步；新 sha `014fdc41…`）；SKILL OAuth 段新增硬规则——新用户 `auth_mode=none` 必须先走 OAuth 引导，MCP `create_api_key` 仅 OAuth 不可用 / 用户拒绝 / 无浏览器 / OAuth 失败时回退（本线无旧 MCP 优先残留；`input_capture.py`/`attribution.py` 亦无该姓名）；`check_release.BANNED_TERMS` 增补该姓名（unicode 转义）防回退。
- **OAuth 授权登录（新用户默认）**：新增 `scripts/oauth.py`、`scripts/auth.py`（照搬深知可信搜索 1.8.15 正式合同：固定 Public Client `dknowc-skill-oauth`，Authorization Code + PKCE S256，动态 loopback `http://127.0.0.1:{port}/callback` 且 authorize 与换票同一 redirect_uri，`scope=maas.invoke`，`resource=https://mcp.dknowc.cn`，authorize 带 attribution）；token 存 `~/.config/dknowc/oauth.json`（0600、flock 跨进程锁、原子写、refresh 单次轮换）；同 client 多 Skill 共用同一 oauth.json。
- **统一鉴权分流**：`tax_client.py` 改走 `auth.resolve_auth`：oauth → `Authorization: Bearer`；api_key → `api-key` 头；`--auth-mode auto|oauth|api-key` 加到 `tax_search.py` / `initialize.py`（`DKNOWC_AUTH_MODE` 同义）。auto 顺序：`DKNOWC_API_KEY` 环境变量（显式最高优先）→ OAuth → 本机 api_key → none；**老用户 api_key 回退不删**。
- **initialize OAuth 状态**：新增 `auth_mode` / `oauth` 摘要 / `oauth_login_command` 输出；OAuth 时 `api_key_source="oauth"`、`search_ready=true`、不调 guard；`guide_message` 改 OAuth 优先（`python3 scripts/oauth.py login`），无浏览器/取消授权可回退手机号+注册通行码流程。
- 文档：SKILL permissions 加 `oauth.json`/`oauth.lock`，新增 OAuth 段与 `--auth-mode`；README / onboarding_scripts S1 同步。
- 新增 `tests/test_oauth_auth.py`（49 项）：authorize 参数 / PKCE S256 / attribution / 新用户→login→oauth / 老用户回退不删 / 取消授权 / 无浏览器 / 双进程并发刷新只 1 次。原 149 项回归仍通过。
- **内核 1.0.10 rev3 终版同号重封**：`render_trace_html.py` 整文件换 rev3（`2ac0dadba0c1b219…`，内核包 `698a6d99…`）；保留 0511 过程条四步、0512 弹窗片段+高亮（含 rev2 markdown 修复）、0525 UTF-8；**撤回**「知识专库折叠 / 未引用短摘」→ 恢复 1.0.9 默认展示（已引用卡摘录默认展开、未引用全量段落、未引用区 open，无 sc-details/sc-brief）。其余 4 内核同 rev1（build 0a7e7842/run_paths bc06fbbf/trust 7e2094db/chart 5115177b）；`--contract` → kernel_version 1.0.10。rev1/rev2 均作废；1.0.14 的 0538/0559/0478/0569/0525 及文档修正保留。

## v1.0.14（2026-12-24，内核 1.0.9 → 1.0.10；待处理反馈清零）

- **内核 1.0.10（`475a9e85…`）**：5 个内核脚本整文件替换（`build_report_input.py`、`chart_embed.py`、`render_trace_html.py`、`run_paths.py`、`trust_digest.py`）；1.0.10 正式收编 `run_paths.ensure_utf8_stdio()`，`render_trace_html.py`/`build_report_input.py` main 调用；`--contract` → kernel_version 1.0.10。

- **属地识别同义词（DW-0538）**：`question_profile.py` 的住房租金地方差异项词表补「租房」「房租」；「北京租房专项附加扣除」→ region_required=true（原为 false，无地名时不反问）。
- **完整文号置顶（DW-0559）**：`tax_search.py` 对提问里提取到的完整文号（如「国发〔2023〕13号」「2023年第14号」）与文章 `文号/发文字号` 归一命中者稳定置顶（只重排不删增），`_tax.docno_priority` 留痕。
- **`--out` 已存在友好报错（DW-0478）**：`tax_search.py` 把 `resolve_output_path(args)` 纳入 TaxApiError 处理，打印结构化中文 error（stage=output）exit 1，不再抛 traceback。
- **数值健壮性（DW-0569）**：`calc_period.parse_decimal` / `parse_rate`、`calc_tax.parse_ratio` 拒绝 NaN/Infinity 与超 10^18 金额；`calc_tax` main 捕 `DecimalException` → parser.error；不再 `decimal.InvalidOperation` traceback。
- **Windows 管道 UTF-8（DW-0525）**：`run_paths.ensure_utf8_stdio()` 统一把 stdout/stderr 设 UTF-8，16 个可执行入口 main 开头调用；GBK 管道实测不再乱码。
- **文档口径（DW-0471/0477/0479）**：Key 路径补 Windows `%APPDATA%\dknowc\api_key`；tests 路径注明在维护仓库、不入包；python3「微软商店占位符」改为条件表述（能正常执行则无需替换）。
- 新增 `tests/test_quickfix_014.py` 13 项 → 全量 149 项测试。

## v1.0.13（2026-12-23，内核 1.0.8 → 1.0.9 rev2；反馈快修）

- **内核 1.0.9 rev2（`f00dd71a…`）**：`render_trace_html.py` 整文件替换为 1.0.9 版（含等价的自检证据编号越界修复）；其余 4 内核脚本 1.0.8=1.0.9 未动；`--contract` → `kernel_version 1.0.9`。

- **隐私硬拦截（P0）**：`check_answer.py` 移植法律助手 `scan_privacy`（18 位身份证号 / 11 位手机号；脱敏放行、金额/编号上下文排除）；命中即 exit 1，**absolute_review 不能放行**。
- **自检证据越界（P1，由内核 1.0.9 修）**：`render_trace_html.has_checkable_element` 给 valid_ids 时，证据中只要出现 `[n]` 且无一命中本次材料 → 直接判证据不足（不再被同串「第X条」等要素绕过）；`[9999] 人工不存在材料 第一条` 现被拦。
- **全年一次性奖金（P1）**：`calc_tax.py --mode bonus --bonus <金额>`：奖金÷12 套月度税率表 7 档 + 速算扣除 + 应纳税额 + 6 个临界点预警（36,000→1080；36,001→3390.10，多 1 元多 2,310.10）；`--bonus` 也可自动推断为 bonus 模式。
- **2026 新规召回残留（P1）**：`tax_search.title_score` 剥部委前缀（财政部/税务总局/…）→ 带前缀全称 `--file` 可用；`tax_search` 默认按标题调 `policy-filter` 补 `validityStatus`（`_tax.validity_enrich`；`--no-validity-enrich` 可关；含「财政部税务总局」无空格标题变体重试）。
- **merge 丢长段（P1）**：`merge_search_results` 段内超集去重加「额外部分≤40 字且无句末标点」标题前置条件；否则弃短留长（与可信搜索同修法）。
- 新增 `tests/test_quickfix_013.py`（13 项）：合计 136 项测试。

## v1.0.12（2026-12-18，合并版；内核 1.0.7 rev6 → 1.0.8）

> 本版为**合并版**：接在已发布 1.0.11 之后，把 1.0.12–1.0.15 各候选版的全部整改合并为一个版本号（未发布的 1.0.13/1.0.14/1.0.15 不再单列）。

- **内核 1.0.8（S9 输出路径收敛）**：5 个内核脚本整文件替换，`--contract` → `kernel_version 1.0.8`；`--output` 不得写到 run 目录之外（有 `--run` 时只允许 run 内，无 `--run` 时只允许当前工作目录内；越界 exit 2、不建目录不写文件）；`--run … --output 相对名` 不变；输入路径未动；文档同型句改「不得写到 run 目录之外」。
- **CH-07 注册引导披露（blocker）**：`initialize.py` guide_message、`reference/onboarding_scripts.md` S1、WB overlay 同步补三项——① 用手机号在 **platform.dknowc.cn 注册第三方账号**（深知智能 MaaS 检索账号）；② 密钥保存位置 `~/.config/dknowc/api_key`；③ 注销方式（platform.dknowc.cn 账号设置中注销，或删除本机密钥文件）。
- **`displayName`**：SKILL frontmatter 增 `displayName: "深知税务助手"`，与 `display_name` 并存（SkillHub CLI 个人账号发布所需）。
- **DW-0462**：`calc_tax.py --day-count` 帮助标注「滞纳金 late-fee 模式必填」+ 缺参报错点名；未设全局 `required=True`。
- **S3 人名清理**：清除 `question_profile.py` 注释、「内部人名」（改「产品负责人」）与 `input_capture.py`/`attribution.py` 的「平台方人名」（改「平台方」）；11 包全量 grep 人名 = 0。
- 1.0.11 的时效性（validityFilter 双轨 / 版本状态 / 答案四件套）、R-6 同文号去重、证据身份硬化全部保留。

## v1.0.11（2026-12-15，报告内核 1.0.6 → 1.0.7；政策时效性 + 同文号去重 + 反馈修复）

- **报告内核 1.0.7（rev6，锁定包 SHA `dfaab590…`）**：5 个内核脚本逐字节替换（`cmp` 5/5），`--contract` → `kernel_version 1.0.7`；证据指纹改用**稳定身份**（`article_id`=真实文章Id；无 URL 时才回落），答案指纹吸收渲染侧归一化（短标题升格/全角【n】/脚注[^n] 不再恒 stale）；`#citation-map` 可读；19xx 年份材料正常渲染。
- **政策时效性**：`validityFilter` 双轨（查询含现行/最新/还有效 → true，A/B 10 条无召回归零）；`validityStatus` 进主链路（`版本状态`/`时效状态`：现行有效/已失效或废止/尚未生效）；`source_cards` 增 `validity_status`；答案强制「适用年度+文号+发布日+时效状态」四件套；`verify_claims` 拦截「已失效或废止」材料作现行依据；`check_answer` 角标计作出处。
- **R-6 同文号去重**：`merge_search_results` 按文号归一化去重（官方优先→日期新→内容多），其余来源记入 `同文不同源`；`search_meta.same_doc_merged` 留痕。
- **稳定身份贯通**：`merge_search_results` 透传真实 `文章Id`（及办理地域/文件标签等），`source_cards` 输出独立 `article_id`（与数字 `id` 并存、不互相覆盖），`verify_claims` 证据指纹用文章Id；材料换序指纹不变、无 URL 换篇必 stale。
- **反馈小改**：`tax_search` 成功打 `[GATE-PASS]`；`--out/--run` 文档统一（首建 --out、后续 --run）；材料 id 数字化并兼容旧 `s1` 写法。
- **验证**：9 文件全跑测试通过；`check_release` `[GATE-PASS]`；引擎联验清单 0/A/B/C/D/E/F 全过（详见 `docs/实测记录/内核1.0.7联验-20261215.md`）。

## v1.0.10（2026-12-11，接入 #223 用户原文上报；报告内核仍 1.0.6）

**为什么出这一版**：平台上线「用户原文上报」（#223，平台方已验证生产 + 灰度），要求全产品线把用户原始问题上报 MaaS 侧，用于串联「用户原话 ↔ 产品/版本/渠道 ↔ 调用结果」。样板为深知可信搜索 1.8.10 / 深知公文写作 3.9.18。1.0.9 已发布，按「已发布版本号不复用」升 **1.0.10**。

- **新增 `scripts/input_capture.py`**（`source=dknowc-tax-assistant`）：`POST https://open.dknowc.cn/open-api/maas/input-capture/v1/messages`，头 `api-key`（生产 GLOBAL Key）+ `Content-Type`，成功码 **204**；body 只带 `messageId` + `originalInput`（+ 可选 `conversationId`/`source`/`channel`），**禁带** `toolCallId`/`createdAt`/`interfaceName`/`truncated`；`originalInput` ≤ 32 KiB（超限**跳过不截断**）、整包 ≤ 64 KiB；**3 秒超时**、失败只记本地状态（`~/.config/dknowc/input_capture_state.jsonl`，仅 ID/字节/状态码/错误类别，**不记原文、不记 Key**）、**不阻塞**；支持 `--new-message` / `--new-tool-call` / `--lookup`（回读联验）/ `--track canary`；`DKNOWC_INPUT_CAPTURE=0` 可整体关闭。
- **`scripts/attribution.py` 扩展**：新增 `new_message_id()` / `new_tool_call_id()` / `is_valid_message_id()` / `current_message_id()` / `build_maas_headers()`；统一构造 `X-Dknowc-Attribution` + `X-MaaS-Message-Id` + `X-MaaS-Tool-Call-Id`（messageId 取 `DKNOWC_MESSAGE_ID`、一条用户消息复用；toolCallId 每次逻辑调用一个、重试复用）。
- **所有向 MaaS 的业务请求统一走新头**：`tax_client.py` 的 `_headers()` 改走 `build_maas_headers()`（检索 / 政策筛选 / 正文 / 版本 / 全文下载全覆盖；头构造失败只降级为「无声明」，不阻断请求）；`register_key.mjs` 所有请求补 `X-MaaS-Message-Id` / `X-MaaS-Tool-Call-Id`。
- **`tax_search.py` 发业务请求前自动 best-effort 上报**用户原始问题（`--query`/`--file`），失败不影响检索。
- **`SKILL.md` 新增「用户原文上报」节**（messageId 生成与复用、字段与禁带项、大小/超时/失败策略、回读联验）；WorkBuddy overlay `SKILL.md` 同步重生（保留 WB 独有兜底交付与 stdout 标记口径）。
- **自测（2026-12-11，生产）**：上报 **204**（`status=ok`）；回读 **200** 且 `matched=true`、`Cache-Control: no-store`；不可达地址 → `failed_nonblocking` 且 **exit 0**（不阻塞）；新增 `tests/test_input_capture.py` **13 项**（字段契约 / 超限跳过 / messageId 校验 / 204 / 失败不阻塞 / 状态日志不含原文与 Key / 回读一致 / 统一头）。
- **验证**：9 个测试文件逐文件全跑 **180 项全过**（`unittest discover` 88 + `test_two_track` 68 + `test_register_key_channel` 24）；`check_release.py` `[GATE-PASS]`；两次打包 11 个产物 SHA 完全一致、包=源；报告内核 1.0.6 未动、业务判定与退出码未变、注册话术未改。
- **2026-12-14 渠道一致性修复（审核观察）**：`package/lenovo-dist-v1.0.10/` 手工镜像陈旧（第一版内容），已用 canonical 刷新（`cc615cb5…`，431,777 B / 40 文件）；`tools/build_channel.py` 新增 `verify_channel_consistency()`（构建后逐渠道核对 `tax_client/tax_search/question_profile/input_capture/attribution/render` 与母版逐字节一致，含当前版本 lenovo 镜像）；新增 `tests/test_channel_consistency.py` 2 项。母版包 `5d686967…` 未改动。
- **2026-12-14 构建归档闸门（工具链，不进包）**：`tools/build_channel.py` 增打包前检查——目标 zip 已存在时必须先在 `package/_archive/` 找到同 SHA-256 副本，否则 exit 1 且不覆盖任何文件；`--archive-existing` 自动归档到 `package/_archive/pre-repack-<日期>/` 并记 SHA 清单后再重打。防止重封丢「改前件」；`tests/test_build_archive_gate.py` 4 项回归。**现有 11 包 SHA 未变。**
- **2026-12-14 第三版（地域参数统一校验，取代第二版 `5d686967…`）**：`normalize_service_area` 统一为——行政区划码（110000）/多值（北京,上海）/非法地名（abc）**一律 exit 2**；全国类 token（全国/中国/中华人民共和国/国家/国家层面/中国大陆/全国各地/大陆/内地/nationwide）省略字段；短名按**法律线 `region_gate.py` 34 项表**归一（北京→北京市、内蒙古→内蒙古自治区），不自写；空 → None。`tax_search.py` 回退为单值单次请求（多地域由上层分别调用后合并，不再内部拆分）。`SKILL.md` 同步更新。**11 包重打**（母版包 `5d686967…` → `ab550b4f…`，434,134 B / 40 文件），旧包经归档闸门归档到 `package/_archive/pre-repack-20261214/`。
- **2026-12-14 第二版（service_area 接入，取代第一版 `c477caac…`）**：按接口线实测契约把 `service_area` 接上——`tax_client.semantic_search()` 改为 JSON body 数组单值（`["北京市"]`）、全国/非法值省略字段、多值报错、成功判定加 `ret==0`；`tax_search.py` 支持 `--service-area` 逗号多值（每地各发一次请求后合并），并按每篇「办理地域」输出 `_region_class`（本地口径/全国适用/其他地区）与 `_tax.region_stats/region_details/region_notice`，命令行打印三类计数；`SKILL.md` 补「检索地域不是硬过滤，必须分开呈现」；新增 `tests/test_service_area.py` 7 项。三个本地包版本号仍 1.0.10，11 包全部重打（母版包 `c477caac…` → `5d686967…`）。
- **2026-12-14 同号重封：属地识别（产品负责人急需项）**：`question_profile.py` 增 9 类属地事项清单（社保基数/公积金/地方税优与附加/个税专项附加扣除地方差异项（住房租金）/房产交易税费/车辆购置/印花税地方口径/地方性财政补贴/个体工商户地方政策）与 `region_required`、`region_source`（explicit/inferred/missing）、`region_items`、`region_prompt`、`region_fallback_notice`；三档行为（有地名→传 `tax_search --service-area` 并标「XX 市口径」；无地名→**先反问一次**；非属地→照常）；`SKILL.md` 增「属地识别（硬规则）」节；`tests/test_region_cases.py` 8 条样例（4 有地名/4 无地名）。**版本号仍 1.0.10，11 包全部重打**（母版包 SHA `872faa75…` → `c477caac…`；原 1.0.10 两批审核结论作废、需复审）；#223 上报逻辑与内核 1.0.6 未动。
- **版本与渠道**：升 **1.0.10**；11 个渠道产物全出（母版包 = skillhub **`872faa75…5d19fd`**，428,568 B / 40 文件）；清单 `package/SHA256SUMS-v1.0.10.txt`；1.0.9 包保留在工作位（母版批已过、渠道批与手传未完成，待发布决策后再归档）。

## v1.0.9（2026-12-10，报告内核 1.0.5 → 1.0.6 ＋ initialize 契约统一）

> 1.0.8 已发布，按「已发布版本号不复用」升 **1.0.9**；母版批通过（0 阻断 / 0 条件 / 2 观察，观察已修），11 个渠道产物全出（母版包 = skillhub `5ab48076…`，420,723 B / 39 文件）。

- **`scripts/initialize.py` 按 2026-12-10 统一契约（A 方案：只统一契约，不降级功能）调整**：
  - **`[GATE-PASS]` 改为「成功即打」**：只要脚本正常执行完（exit 0）就打标记，与 `ready`/`search_ready` 真假无关；**标记仍只走 stderr**、stdout 保持纯 JSON（沿用 2026-11-27 复审已闭环口径，不回退到 stdout）。**标记文案同步改为 `[GATE-PASS] initialize: 执行完成`**（原「环境就绪」与「成功即打 ≠ 就绪」矛盾）。
  - **未知参数必须报错**：改 argparse 白名单（本产品唯一能力参数 `--no-verify-key`），未登记参数/位置参数/缩写参数（如 `--no-verify`）→ stderr 输出 `错误：未知参数 <x>` + **exit 2**，不输出 JSON、不打标记；`--help` 保留（exit 0，显示用法）。
  - **注册就绪键定名** `registration_ready`（原 `register_ready` 删除，`register_script_available` 保留作细节键）。
  - **必选键补齐并拆分语义**：新增 `search_blocking_issues`；`ready` 只表示基础链路就绪（缺 Key 不再置 false），`search_ready` = 有可用 Key 且未被 401/403 判死；`guide_message` 非 null ⇔ `search_ready=false`；`gate_pass` 语义改为「脚本已成功执行」（恒 true）；`api_key_source` 输出值按契约枚举 `environment`/`key_file`（内部 `api_key.py` 未改，只在输出层映射）。
- **报告内核 1.0.5 → 1.0.6（2026-12-10 继承）**：5 个内核脚本从上游 1.0.6 源树（`溯源核验报告生成skill/scripts/`）整体拷贝，逐字节一致 **5/5**（仅 `render_trace_html.py` 变化：208,050 B → 211,912 B / `98238b65…2de0ce5`；rev2 已清注释内台账编号）；`--contract` → `kernel_version 1.0.6`、`compat.since 1.0.5`（本版无默认值/码义变化，`since` 不前进属正常）；黄金样例（7 篇材料、1 项待复核）双版本渲染：1.0.5 85,117 B → 1.0.6 87,429 B（+2.7%），差异仅 ①CSS `.mlv*` 块 657 B ②等级徽标 20 个（S×12 / I×6 / P×2）③徽标文案 `已核验（1 项待复核）`，归一化后两份 HTML **逐字节一致**（无第 5 类差异）。本版功能：DW-0254 段落级匹配等级渲染、DW-0134 徽标补 pending；判定/退出码/配置不变。
  - **rev2 更正（2026-12-10，内核侧）**：1.0.6 首版 `render_trace_html.py` 注释含 4 处内部台账编号（`DW-0254`×3、`DW-0134`×1），触发本线发布检查红线；内核侧已改写为无编号表述并重发（`98238b65…2de0ce5` / 211,912 B，旧 `0bf6ffad…` / 211,831 B 作废）。复拷后 `check_release` `[GATE-PASS]`、台账扫描测试转绿；同一黄金样例重渲，rev1 与 rev2 输出**只差生成时间戳与 CSS 注释文本（即 DW 编号清理处）**，其余逐字节一致；rev1 渲染产物里 `DW-0254` 命中 1 处（藏在 CSS 注释内、会随 HTML 分发），rev2 为 **0**。
- **文档同步**：`SKILL.md`（初始化判据改为 `search_ready=false`；补「标记只证明脚本执行成功，就绪以 `ready`／`search_ready` 为准」）；`reference/degraded-delivery.md`、`reference/onboarding_scripts.md`、`reference/troubleshooting.md` 的 `ready=false` 触发条件统一改 `search_ready=false`（不改则缺 Key 触发降级/引导的条件永远不成立，用户可见行为会退化）。
- **测试**：新增 `tests/test_initialize_contract.py`（11 项：13 必选键与类型、无 Key/有 Key/Key 文件三场景、`--help`、未知参数/位置参数/缩写 exit 2、`ready=false` 仍打标记、401/403 只挡检索、`registration_ready` 命名）；`tests/test_gate_markers.py`、`tests/test_initialize_key.py` 同步断言。
- **验证（2026-12-10）**：`unittest` **71 项全过**（原 60 + 新增 11）、两轨 68、注册通行码 24；`check_release.py` `[GATE-PASS]`；`--contract` 内核 1.0.5 不变；改动只在开发母版，`public/` 与 `package/` 未动、无 `__pycache__`。


- **出包与自检（2026-12-10）**：`tools/build_channel.py --all` → 11/11 built；11 个产物（10 个渠道 zip + lenovo dist；**母版包 = skillhub 包，确定性构建逐字节一致**）全部 `1.0.9`，覆盖 12 个渠道位。**同内容连打两次 SHA 完全一致**；包=源逐字节一致；9 个测试文件逐文件全跑 **167 项全过**（`unittest discover` 75 + `test_two_track` 68 + `test_register_key_channel` 24；含 2026-12-10 新增的台账编号正则 2 项、frontmatter 2 项）；`check_release.py` `[GATE-PASS]`；`--contract` → 内核 `1.0.6`、`scripts_sha256` 5/5 对齐锁定包；全包内部台账编号扫描 0 命中。清单 `package/SHA256SUMS-v1.0.9.txt`（11 项 `shasum -c` 全 OK）；人读台账见 `package/PACKAGE_HISTORY.md`。1.0.8 全部包保留未动。

## v1.0.8（2026-12-08，内核 1.0.4 → 1.0.5；修复报告页眉泄漏域名与内部枚举）

**为什么出这一版**：1.0.4 内核存在大 bug——**每份溯源报告页眉都印「官方信源白名单：mpfa.org.hk｜白名单模式：replace」**（`mpfa.org.hk` 是香港某法定机构域名、`replace` 是内部枚举，硬编码在内核默认值里），所有产品所有报告都带这一行。产品负责人定性大 bug，**1.0.4 弃用**；内核线出 1.0.5，本线随即换内核重出 1.0.8（1.0.7 全部转「测试/留档」，不发布）。

- **内核 1.0.4 → 1.0.5**：从 1.0.5 发布包（SHA-256 `0b4236a0…08785`，18 文件）取 5 个内核脚本整体替换，逐个 `cmp` **5/5 逐字节一致**、不手改：`render_trace_html.py`（208,050 B，修默认白名单、删页眉策略行、`--contract` 增 `official_host_allow_effective` / `official_org_allow_effective`）、`chart_embed.py`、`run_paths.py`、`build_report_input.py`、`trust_digest.py`（后两个与 1.0.4 相同，仍随版同步）。19 个产品侧脚本未动。
- **修复「报告页眉泄漏产品域名与内部枚举」**：1.0.5 删除核验单「生效策略 ｜ 官方信源白名单… ｜ 白名单模式：replace ｜ 引用严格模式」整行，`replace`/`merge` 等内部枚举不再出现在用户可见文本；`verification["policy"]` 数据仍保留，仅供 `--contract` 与排障。
- **`official_host_allow` 清空**：本产品配置原为 `["mpfa.org.hk"]`（1.0.5 之前继承自上游示例），现改为 **`[]`**——税务只涉中国大陆税，`*.gov.cn` 由内核自动识别为官方，不需要港澳法定机构域名；内地非 gov 但确属官方的域名如需补充，按 `reference/official-sources-参考清单.md` 自选后写入并显式注明，不预置。11 个渠道副本的同一配置随构建同步为 `[]`。
- **官方信源参考清单（1.0.5 新增，随内核包提供、非生效配置）**：内核 1.0.5 在**内核包**内新增 `reference/official-sources-参考清单.md`（三层判定说明 + 参考值模板 + 验证方法，条目默认「待实测」）与 `reference/official_host_allow.example.json`（模板，`_readme` 明确"不生效"）；内核 1.0.5 起**不预置任何域名/机构名**。**本产品未把这两份文件纳入包体**：税务来源以 `*.gov.cn` 为主，内核自动识别即可，不需要港澳/非 gov 参考值；包内若带港澳参考值反而与"清除香港默认值"的修复意图相抵。需要配置时按内核包同路径取用。
- **行为影响（有意修正，非回归）**：未配白名单的产品，外部来源中「非 gov 的香港/法定机构域名」与「以会/处结尾的机构名」不再判官方，改为「非官方来源」；`*.gov` / `*.gov.cn` / `*.gov.hk` / `*.gov.mo` 自动判定不变；通用机关后缀（政府/委员会/局/厅/署/法院/检察院/央行）保留。本产品因配置清空 + 税务来源以 gov.cn 为主，实测无「官方→非官方」误伤。
- **测试基线调整**：`tests/test_two_track.py` 中 2 项「香港法定机构」断言（依赖 1.0.4 之前的内核硬编码专名）按 1.0.5 契约改为税务口径——① 机构名后缀（「国家税务总局」）判官方；② 非 gov 且机构名非官方时判非官方。**未放宽断言、条数不变**；`unittest` 60 + 两轨 68 + 注册通行码 24 = **152 项全过**，另 6 组测试套全过。
- **验证（2026-12-08）**：`check_release.py` → `[GATE-PASS]`；`--contract` → `kernel_version: 1.0.5`、`official_host_allow_effective: []`、`official_host_allow_mode: replace`（无配置项时该行不再显示）；真实渲染一次后 grep **`mpfa` 0 命中、「生效策略」0 命中**；无 `__pycache__`。
- **已知问题（1.0.5 未修，下版修）**：
  - **R-1 证据编号与材料编号错位**：自检 `tax_selfcheck.json` 用渲染输入（`input.json`）的材料编号，但渲染器把「正文采用」的材料**重排到 1–N**，导致核验单里的 `[n]` 与报告材料卡编号错位（实测：自检写「第三十二条挂[2]」，报告里 [2] 点开是实施细则）。内核当前只校验"编号在材料集合内"、不校验内容对应。**1.0.5 未修，计划下一版内核修**（或产品侧规则要求自检按报告最终编号书写）。
  - 报告材料区不显示「采用/未采用」以外的编号映射；`official_org_allow` 新键本产品未使用（税务来源以 gov.cn 为主，暂不需要）。
- **版本与渠道**：1.0.7 已存在但不发布（1.0.4 内核弃用），按「已发布版本号不复用」升 **1.0.8**；本轮**只出 SkillHub 母版包**，`public/` 11 个渠道副本已同步到 1.0.8（配置与文档），渠道包等母版过审后按两批制重建。
- **回滚**：1.0.4 内核备份在 `_kernel_backup-1.0.4-20261208/`（5 脚本 + 全脚本 SHA256 + SKILL/CHANGE_log/README/config + 说明）；1.0.3 备份在 `_kernel_backup-1.0.3-20261208/`。

## v1.0.7（2026-12-08，内核 1.0.3 → 1.0.4 ＋ 并入 12-05 降级交付规则）

背景：两件事一次收口。
1. 上游「溯源核验报告生成器」1.0.4 于 2026-12-07 定版（SkillHub 母版已复审通过 **0 阻断 0 条件、观察 6 记录级**并封板；包 SHA-256 `ea7a3c63…aaa7`，随包新增 `COMPAT.md`）。该版声明**默认行为零变化**，只做三组：PPT 两个缺陷、机器可读契约出口、安装根/资源根解析。
2. **清历史隐患**：2026-12-05 曾只改母版、未升版未打包（6 个文件、约 +40 行规则），导致「1.0.6」存在**两份不同内容**（已发 1.0.6 包 vs 12-05 之后的母版）。本版把 12-05 内容正式打进 1.0.7，母版与包重新一致，**同名两内容状态由 1.0.7 收口**。

- **内核 5 脚本整体替换**（从 1.0.4 发布包取，逐字节 `cmp` 5/5 一致，不手改）：`render_trace_html.py`（206,910 B，`--contract` 新增）、`chart_embed.py`（16,516 B，资源根就近查找）、`run_paths.py`（4,493 B，安装根改为向上找最近的含 `SKILL.md` 目录）；`build_report_input.py`、`trust_digest.py` 与 1.0.3 逐字节相同（本版未变，仍随版同步）。
- **1.0.4 带来的能力（默认不改变行为）**：
  - `PPT-05`：`agent_track` 上报字典补 `require_complete`，`verification_exit_code()` 不再恒取默认 `True`；显式设 `false` 时 `overall.passed` 与退出码一致。
  - `PPT-04`：`required_labels` 支持按阶段映射 `{"outline": [显示名…], "final": […]}`，`--stage` 参与判定；列表形式保留、阶段未匹配回落全量。**税务 `stage.enable=false`，未启用该形态。**
  - `G1 --contract`：只读输出内核版本、退出码表（含义/触发/是否出产物）、`--stage` 支持与是否参与判定、`required_labels` 形态、5 个内核脚本 SHA-256、config schema 版本。**码表冻结**：内核用 0–19，`20–39` 保留给产品侧自研脚本（本线 `check_answer.py` / `verify_claims.py` / `deliver_outputs.py` 均属产品侧）。
  - `G6`：安装根与资源根分开解析——单 skill 布局解析结果不变；组合包/多 skill 宿主保护范围回到包根、不再静默丢图表。
- **并入 2026-12-05「凭证不可用 / 核验缺席降级交付」规则（6 个文件）**：
  - 新增 `reference/degraded-delivery.md`（70 行）：4 类触发判据、固定 6 步降级顺序、「不能给/可以给」效力边界、统一标注用语、允许的交付形态（默认无文件；用户要文件时出**单页 + 顶部横幅说明性 HTML**，禁止 `.md` 冒充）、交付路径清单硬规则。
  - `SKILL.md`：渐进式加载表新增降级文档入口；新增**规则 4.4 核验缺席不得冒充已核验**；初始化 `ready=false` 补「用户拒绝开通或开通失败 → 按降级文档执行，不先答税务结论」；交付底线新增「核验缺席只出未核验形态」「逐文件列 delivered 绝对路径，未列视为未交付」。
  - `reference/answer-and-report.md`：新增「核验缺席时的答案与标注」（五段结构降级写法 + 禁止项）+ 渲染交付清单要求。
  - `reference/capability-layer.md`：§6/§7 补「脚本不可用时不伪造、不硬过」——禁手写 `tax_verify.json`、禁改 selfCheck 为 `pass`、禁沿用旧绿标、两闸门任一不可用即降级。
  - `reference/onboarding_scripts.md`：新增 **S1b** 退路分支效力边界（可给：问题拆解/待核对清单/流程说明；不可给：税率、标准、免征额、额度、期限、优惠有效性、地方口径、税额与滞纳金）；S4 检索失败分支同受约束。
  - `reference/troubleshooting.md`：能力层校验表新增 5 行（两个闸门不可执行、只说「报告已生成」不给路径、要文件但核验不可用、`initialize` 连续 `ready=false`）。
  - **边界不变**：两轨门禁、退出码 10–15、「已核验」唯一形态照旧；降级只在门禁**无法执行**时启用，可修正的校验失败必须修完重跑（12-05 已定，本版未改判据）。
- **验证（2026-12-08）**：`unittest` 60 项 + 两轨 68 项 + 注册通行码 24 项 = **152 项全过**（另 `test_capability_layer` / `test_gate_markers` 13 项 / `test_initialize_key` / `test_run_and_verification` / `test_source_agency` / `test_test_fixes_20261112` 全过）；`scripts/check_release.py` → `[GATE-PASS]`；`render_trace_html.py --contract` 输出内核 1.0.4、5 脚本 SHA 与包内一致；同输入真实渲染（1 材料 + 五项自检 + 图表）**退出码 0、报告三页正常、ECharts 图表章节在**，产物体积与 1.0.3 基线同量级（597,272 B 基线 → 见打包记录）；`scripts/` 下 19 个产品侧脚本逐字节未变；无 `__pycache__`/`.DS_Store`。
- **版本与渠道**：1.0.6 已发布，按「已发布版本号不复用」升 **1.0.7**；本轮**只出 SkillHub 母版包**，`public/` 各渠道副本未同步、未送审、未发布（按两批制：母版过审后再对齐渠道）。
- **回滚**：1.0.3 内核备份在 `_kernel_backup-1.0.3-20261208/`（5 脚本 + 全脚本 SHA256 + SKILL/CHANGE_log/README/config + 说明）。

## v1.0.6（2026-12-02，继承上游内核 1.0.3）

背景：上游「溯源核验报告生成器」1.0.3 于 2026-12-02 定版（tag `dknowc-trace-report/v1.0.3`，包 SHA-256 `6755fabd…deff4e`，整改后重审通过 0 阻断）。1.0.3 吸收了税务在 `_上游1.0.3需求.md` 中提交的 TAX-01～TAX-06 诉求。v1.0.5 已发布，按「已发布版本号不复用」升 **v1.0.6**。

- **内核 5 脚本整体拷贝**（不手改，与资产仓 tag 逐字节一致）：`render_trace_html.py`（唯一有变更）/ `build_report_input.py` / `trust_digest.py` / `chart_embed.py` / `run_paths.py`。
- **行为收紧（会让"以前能过的现在过不了"，本轮已在文档与测试同步）**：
  - **D3 自检必须齐全**：五项缺失/缺项/写成散文 → 「AI 验收未执行」，`exit 15` 不出报告；`pending` 算已执行不拦。分母固定为配置项数（5），面板不再显示"1/1 有满分"。
  - **D1 证据不得只写裸角标**：evidence 里 `[n]` 必须命中本次材料集合，否则判 `evidence_missing`（原因码 `unknown_material_id` / `no_checkable` / `evidence_empty`），`exit 13`。
  - **D2 集合外角标按正文保留**：`依据[12]` 而材料无 12 时不再当角标、不再删字，改 stderr 提示；整篇无有效角标仍 `exit 10`。
- **本版顺带修好的解析缺陷**（税务侧直接受益）：口径表 `不含税\|含税` 不再拆列；标题里的 `[n]` 不再计入「本章引用」；首行 `一、适用条件` 不再被升格为报告标题；导出稿 `【1】` 中文方括号不再被删；引用块行首 `>` 被剥掉不再出现字面 `>`。
- **退出码细分化**：`10` 角标 / `11` 缺摘录 / `12` AI 否决 / `13` 证据不可回查 / `14` 域内核验 / `15` 自检不齐；编排可直接按码分支。
- **税务配置无需改动**：`reference/trace_report.config.json` 与上游 `config/examples/tax.json` 逐字节相同，五项自检天然齐全，无需配 `required_labels`（该键仅供 PPT 按阶段取子集用）。
- **文档同步**：`SKILL.md`（规则 4.3/5、工作流 6/7）、`reference/answer-and-report.md`（自检契约示例去掉裸 `[1]`、角标契约、退出码）、`reference/capability-layer.md`（两轨门禁）。
- **测试基线更新**：`tests/test_two_track.py` 由 62 项增至 68 项，按 1.0.3 契约调整（分母固定 5、自检齐全硬闸、`pending` 单项不否决但缺项整体不放行、面板文案）；`unittest` 58 项与注册通行码 24 项不变，合计 150 项全过。
- **回归证据**：黄金样例真实渲染 `exit 0`（含表格竖线、`[12]` 提示、中文序号首行）；缺 1 项自检 `exit 15`；虚构材料编号证据 `exit 13`，三例均未产出报告。
- **渠道**：先出 skillhub 包送审，过审后再同步其余 11 个渠道（Dylan 2026-12-02 指示）。
- **母版审核（2026-12-03）有条件通过**，1 项安全红线条件已在本版内关闭（条件关闭后重打包）：
  - 条件：包内 3 个产品侧脚本注释含内部台账编号（`initialize.py:149`、`check_answer.py:176`、`verify_claims.py:573`）——1.0.5 既有遗漏、1.0.6 继承，非本版引入。
  - 处置：删除 4 个产品侧脚本里的台账编号共 5 处（上述 3 处 + `check_release.py` 2 处，后者不随包分发但同属源码卫生）；仅去掉编号，保留「跨平台闸门标记」等语义说明。
  - 防复发：`check_release.py` 新增 `DW-[0-9]{4}` 扫描（命名 `INTERNAL_LEDGER_PATTERN`），命中即发布检查失败；`CHANGE_log.md`、`tests/`、`official-docs/` 豁免（不随包分发，历史编号是追溯依据）。
  - 回归：`tests/test_gate_markers.py` 新增 `InternalLedgerTest` 2 项（规则在位 + 源码无编号），unittest 58 → 60 项。
  - 复核后 skillhub 包 SHA256 `fb5164a2`（前 8 位，408,563 B，38 文件；完整值见 package/ 下 SHA256SUMS 清单）；包内 DW- 命中 0。
- **十二渠道同步（2026-12-03，复审通过后执行）**：
  - WorkBuddy overlay（`channels/workbuddy_files/SKILL.md`）原本停留在 1.0.5，规则 4.3/5 与工作流 6-7 未同步内核 1.0.3 新契约；以母版 1.0.6 为基准重生成 overlay，保留 WB 独有内容（`baseline_no_key` 兜底交付、工作流第 0 步、加载表两行拆分、`initialize.py` 的 `BASELINE_INSTRUCTION`），并清掉其 `initialize.py` 里的内部台账编号。
  - 12 渠道全量构建：skillhub / maas / modelscope / scnet / skills-sh / xiaohongshu / xiaping / clawhub 各 38 文件；workbuddy / baidu / ca-sme 各 39 文件（+渠道专属文件）；lenovo 出 dist 包。
  - 校验：`SHA256SUMS-2026-12-03.txt` 12/12 OK；12/12 渠道码与 1.0.5 一致；12/12 `--compare-zip` 可复现；12/12 包内 `check_release` 通过；非 skillhub 包 `SkillHub`/`/Users/`/`DW-` 0 命中。
  - 旧包清理（按「每渠道只留最新版」）：删除 v1.0.4 ×11、v1.0.5 ×11、失效的 `SHA256SUMS-2026-11-27.txt`、`public/_backup-20261127/` 及构建副产物备份目录。
  - 十二渠道包批次审核：**通过，0 阻断 0 条件**（2026-12-03）；12 包 SHA 与台账逐项一致，60 次内核 cmp 全一致，12/12 包=源。
  - 观察项 1 处置：`channels/lenovo.json` 的 `skill_config.updateNotes` 停在 v1.0.2（跨四个版本未更新，联想平台展示口径过时），已更新为 1.0.6 内容并重建 lenovo；该字段不随包分发，lenovo dist 包 SHA 未变，其余 11 包 SHA 未变。
  - **发布（2026-12-03，Dylan 授权）**：skills.sh（commit `1ddf886`）/ modelscope（skill_file `b62bc2aa…`）/ scnet（commit `88565b0`）/ xiaping（upload `8b911014…`，trial）均已达 1.0.6 并线上校验通过。
  - lenovo 未发布：`~/.lenovoskill/auth.json` 登录态已于 2026-12-02 15:21 过期，CLI 无免登录入口，需 Dylan 重新登录后推送；包已就位（`.skill-config.json` 1.0.6、updateNotes 已更新）。
  - 待办：lenovo 待登录后推送；skillhub / workbuddy 归原会话发布。

## v1.0.5（2026-11-27，DW-0115 整改 + 升版对齐，未封版）

背景：v1.0.4（渲染内核继承 + 运行目录隔离 + 两档核验）已于 2026-11-25 以 skillhub 包 `c69ed3a7` 发布到部分渠道；DW-0115 整改后的最终内容按 Dylan 指示**升版 1.0.5** 发布，不复用已发布的 1.0.4 版本号。

- **DW-0115 整改（本轮主题，全部在 1.0.5 内）**：
  - SKILL 新增「命令约定（跨平台）」节：Windows `python3` 为商店占位符（零输出零报错须改用 `python`/`py` 重跑）；闸门判据 = **退出码 0 且输出含 [GATE-PASS]**，标记走 stderr，stdout 保持纯 JSON。
  - 闸门脚本加统一标记：`initialize.py` / `verify_claims.py` / `check_answer.py` 成功输出 `[GATE-PASS]`；失败改 stderr + 非零退出（仅 `verify_claims` 额外带 `[GATE-FAIL]`）；`check_release.py` 同口径（仓库侧工具）。
  - SKILL 闸门清单只列包内三脚本；渲染成功输出「已生成：<路径>」非静默、不带标记；渲染内核与上游 1.0.2 逐字节一致（上一版误加的 2 行标记已回退）。
  - `check_release.py` 文档自洽检查放行 `scripts/xxx.py` 占位符写法。
  - 新增 `tests/test_gate_markers.py`（11 项，含"渲染内核无标记"静态回归）；母版 58 项 unittest 全过。
- **渠道侧（public 版本对齐会话）**：新增 ca-sme（中小企业协会）渠道（平铺 zip 含 README，渠道码 `38057B3D-DD38-4557-83E1-16784BF167CE`，对齐公文写作/可信搜索 ca-sme 形态）；workbuddy_files 同步 DW-0115（WB 口径 `gate_pass = delivery_mode==verified`、initialize 标记在 stdout 沙箱口径）并修正闸门文档与包内容不一致（首轮审核条件 1）。
- **审核**：十二渠道包首轮审核「有条件通过」（条件 1：WB 闸门文档不一致 → 本版修复）；母版 DW-0115 复审通过（0 条件/阻断），报告 `skill优化前审核/2026-11-27/`。

## v1.0.4 追加（2026-11-25，渲染内核继承上游「溯源核验报告生成器」1.0.2，未封版）

按上游发布通知整体继承（Dylan 指示：版本号不升；治理约定：不改上游源码目录、不在包内 fork 内核）。

- **内核 5 脚本整体拷贝**（不手改）：`render_trace_html.py`、`build_report_input.py`、`trust_digest.py`、`run_paths.py`、`chart_embed.py`；删除本包旧渲染实现与 `verification.py`（两轨/来源等级/材料类型退出等已由内核承担）。
- **配置**：新增 `reference/trace_report.config.json`（源自上游 config/examples/tax.json：品牌/通道/agent_track/official_host_allow）；渲染统一 `--config` 传入。
- **域内核验对齐 trust_digest 口径**：`verify_claims.py` 落盘 `{verdict, issues, record:{answer_digest, evidence_digest, verdict}}`；答案摘要用角标规范化口径，证据摘要复刻渲染器 renumber 后的 (编号, 源网址) 集合（`_renderer_evidence_items`），两侧同构避免“永远 stale”。
- **工作流**：渲染前先 `build_report_input.py` 转通用 JSON；run 内重跑覆盖同名（交付版本编号由 deliver_outputs 处理），交付文件名 8-20 字短名不带 `_v2`。
- **测试**：继承上游通用版 `tests/test_two_track.py`（62 项）；重写 `tests/test_run_and_verification.py`（运行目录 + trust_digest + record 契约）；`test_source_agency` 改走 build_report_input 管线断言机构口径；新增 `tests/test_pending_upstream_gaps.py` 记录 6 项待上游吸收的税务口径（徽标文案、来源性质四分、DW-0121 研究资料、段落裁剪、--external-data、未定位事实门），上游补齐后自动转断言。
- 全量回归：56 项 unittest（11 项按缺口 skip）+ 62 项内核两轨 + 22 项注册通道；e2e：通过案例「已核验 · AI 验收 5/5」，改答案后拦截“核验记录与当前答案不一致”不产出 HTML。

## v1.0.4 追加（2026-11-24，两轨验收 + 注册通行码，未封版）

按可信搜索 1.8.2 改造清单移植（Dylan 2026-11-24 移交），版本号不变（整改不升号）。

### 两轨自验收（口径层 + 渲染器）

- **不合格不出报告**：`render_trace_html.py` 两轨门禁——结构核验（脚本）∧ AI 验收（Agent）任一轨不过，打印失败原因后 `SystemExit(1)` 不写 HTML；交付物只有“已核验”一种形态。
- **selfCheck 结构化契约**：每项 `{verdict, basis, evidence}`（`agentCheck` 别名兼容，旧字符串写法兼容）；`CHECKABLE_PATTERNS` 识别材料编号/条款号/文号/日期/年份/文件名/GB 标准号，声明“通过”但证据无可回查要素 → `evidence_missing` 按结构违约拦截；`fail` 否决；`pending` 只待复核。Agent 提交了结构化自检时以它为准；未写时若有结论台账则由程序推导（证据指向 tax_verify.json）。
- **结构轨收紧**：正文依据无可展开摘录从软提醒改为硬错误 `missing_excerpt`（`verification.py` 分级表同步）；`only_unofficial` 硬错误按来源等级口径移除。
- **来源等级（香港 MPF 题后口径）**：新增 `is_official_external`（gov 域名正则 + 机构后缀正则，标题判据不用「局/厅/署」单字后缀、机构名带括号可命中）——外部官方信源可作正文依据标「公开网络·官方」，只有正文依据全部为第三方信源才出提醒（软项）。
- **材料类型退出报告**：来源卡去掉类型标签、核验单去掉“材料构成”行、类型不参与统计。
- **`user_facing_text` 改单遍替换**：修掉顺序 replace 级联问题（1.8.2 审核观察①同款）。
- 核验单分「结构核验 / AI 验收」两节，AI 验收明细展示逐项结论/依据/证据（可折叠）。
- SKILL 规则 4.1/4.2/4.3 重写（两轨验收、证据要素、角标要素分挂）；工作流第 6/7 步改结构化 selfCheck + 门禁口径；`answer-and-report.md` 写明 selfCheck 契约与示例；`capability-layer.md`/`troubleshooting.md` 同步。

### 注册通行码通道（对齐公文写作 3.9.9 / 可信搜索 1.8.2）

- `register_key.mjs`：`challenge` 默认走 `agent-registration-key-send` 固定通行码发码通道（一次请求即发码，`flow:"key"`）；原领题路径整体保留，通行码失效/停用自动回落（输出 `keyFallback`）；**限频、号码被拒、供应商失败、结果未确认一律停点不回落**；`--legacy` 显式跳过。
- 发码会话按手机号落盘 `~/.config/dknowc/maas_registration_session.json`（600、10 分钟时效），register 复用、成功清除；通行码通道地址只允许 `platform.dknowc.cn` + 本机回环（`PASSCODE_URL_REJECTED`）。
- **宿主弹窗整改（1.8.2 决策 8）**：`clearChallengeState`/`clearPendingKey`/`clearRegSessionState` 一律写占位覆盖、不再 `unlink`（宿主把删除判成“删除文件”并逐次弹确认）。
- `check_release.py` 新增登记门禁：`REGISTRATION_KEY_ALLOWED` 登记已分配通行码；未登记通行码与未登记高熵长串（字母+数字、≥40）一律拦下。
- `reference/onboarding_scripts.md` S3 改通行码流程；注册通道统一叫「注册通行码」。

### 测试

- 新增 `tests/test_two_track.py`（16 项：证据要素/新旧写法/fail/pending/别名/来源等级/单遍替换/面板/门禁退出）与 `tests/test_register_key_channel.py`（22 项，本地 mock 起服实测发码/限频/白名单/会话契约）。
- 更新 `tests/test_run_and_verification.py`（缺摘录改结构违约、第三方信源提醒、selfCheck 证据门禁等 6 项调整）。
- 全量 76 项单元 + 22 项注册通道实测通过；e2e：通过案例渲染“已核验（AI 验收 5/5 有据）”，证据不足/核验失败案例退出 1 不产出 HTML。

## v1.0.4（2026-11-20，运行目录隔离 + 报告两档核验，未封版）

移植深知可信多引擎搜索 1.0.1 已验收的两项改动，在本 Skill 全部入口落地。

### 运行目录隔离

- 新增 `scripts/run_dir.py`：`--out` 新建运行目录（已存在且非空即拒绝）、`--run` 打开已有运行目录、都不传时在当前工作目录 `runs/tax-<时间戳>/` 自动新建；任何输出拒绝落在 Skill 安装目录（含 `official-docs/`），`--output` 只收裸文件名，同名不覆盖。
- 全部写入入口接入：`tax_search.py`、`merge_search_results.py`、`websearch_convert.py`、`question_profile.py`、`source_cards.py`、`verify_claims.py`、`render_trace_html.py`、`deliver_outputs.py`。
- `path_guard.py` 改为「输入可读任意处、输出拒绝 Skill 目录」；删除默认创建 `official-docs/search-results`、`official-docs/output` 的行为。
- `render_trace_html.py` 去掉硬编码 skill-root IO：输入优先从 `--run` 目录取，输出写运行目录；同题重跑 `_v2` 另存。
- `deliver_outputs.py` 只从运行目录收 HTML，拒绝 Skill 目录内的源文件。
- 打包排除运行产物（`tests/`、`official-docs/`、`outputs/` 本就不入包）；`__pycache__` 打包忽略。

### 报告核验两档

- 新增 `scripts/verification.py`：硬错误 / 软提醒分类、答案/证据/画像摘要、`build_verification_state`。
- 报告只保留 **已核验 / 核验未通过**：只有硬错误（无出处、核心结论无角标、仅非官方来源、金额/对象不一致、原文不支持、标准过时、措辞风险、关键数字缺失、废止/旧文号无依据、校验失败、记录过期、阻塞缺口、absence 断言）才判未通过；无摘录、缺链接、时效提示、无关候选、语义待复核等软提醒不改结论。
- `verify_claims.py` 写入 `answer_digest`/`evidence_digest`/`profile_digest`；答案、材料或画像改动后旧记录自动判 `stale_verification`，强制重核。
- `render_trace_html.py` 传 `--verify-file` 时五项自检由校验记录推导，不采信手写 selfcheck；不传按“核验未通过：未执行事实核验”处理。`claim_verified` 只在硬错误时 `False`；`no_excerpt` 显示“待补摘录”，不显示“引用未通过核验”。来源卡表格不截断。
- 交付红线：`outputs/` 只放 HTML；不复制 `answer.md`/`v1_report.md`；交付清单不含 `.md`。

### 报告样式对齐多引擎 1.0.1

- `render_trace_html.py` 整体套用可信多引擎搜索 1.0.1 的报告视觉：来源卡、段落分块、角标、知识专库（`lib-unused` 折叠未引用材料、单组检索隐藏重复 tab）。
- 正文引用改为 `sup.cite` 可点击编号，点击弹出「引用依据」弹层（`cite-modal`，含遮罩、Esc/点遮罩关闭、移动端底部弹出）；不再内联展开 jb 标题/摘录胶囊。表格单元格同一套角标。
- 知识专库未进入正文的召回材料收进「未进入正文的参考材料」折叠区；有外部材料时页脚改为来源性质提示。
- 新增回归：`tests/test_run_and_verification.py` 增加正文/表格角标样式 2 项（共 56 项）。

### 顺带修复

- `source_cards._infer_jurisdiction`：发布机关为中央部委/总局时直接判“全国”，修复中央公告被地方门户转载时误判地方来源、导致全国结论校验失败的问题。

### 测试与验证

- 新增 `tests/test_run_and_verification.py`（15 项）；`tests/test_capability_layer.py` 的 PathGuard 用例改为运行目录口径（16 项）。
- 全量 54 项通过：capability 16、test_fixes 14、initialize 4、source_agency 5、run_and_verification 15。
- 真实接口端到端（增值税小规模免征）：检索 → 画像 → 材料 → 校验 pass → 渲染“已核验”；改答案后渲染自动“核验记录已失效”；错误引文校验 fail → 渲染“核验未通过”，来源卡均标“引用未通过核验”；全部产物只落 `/tmp/tax_e2e/runs/*`，Skill 安装目录无新增文件。

## v1.0.3（2026-11-12/13，测试反馈修复 + 来源展示口径，未封版）

### 来源展示口径同步（2026-11-13）

按 Dylan 授权口径（与深知公文写作 3.9.7 对齐）：来源卡不再展示“数据源”，统一展示“发布或实施机构”。

- `render_trace_html.py`：`agency` 只取「发布或实施机构 → 发布机关」；删除 `unit`/`sourceElement`/`数据源`/`来源`/站点名回退，缺失留空，不从标题前缀推导。
- `source_cards.py`：`issuer` 只取「发布或实施机构 → 发布机关」，不再回退 `数据源`。
- `merge_search_results.py`：`_to_article` 透传 `发布或实施机构`（此前合并后会丢，渲染层只能拿到站点名）。
- `websearch_convert.py`：新增 `ISSUER_KEYS`，将 `publisher/issuer/organization` 原样透传为 `发布或实施机构`；`数据源` 仍保留站点名。
- `reference/answer-and-report.md`：引用模板明确“政策依据用「发文机构：XX」，数据支撑用「来源：XX」，不写「数据源：XX」”；`reference/capability-layer.md` 同步 issuer 口径。
- 新增 `tests/test_source_agency.py`（5 项）：渲染/材料画像不回退、merge 透传、WebSearch 转换透传。
- 版本号保持 1.0.3；**未封版时版本号不递增，仍正常出 zip 送审**；通过审核后再交 public 会话做渠道对齐。

### 测试反馈修复（2026-11-12）

修复杨艳慧《深知MaaS新接口测试报告 V1.0》§五 税务三条：

- **DW-0118** `check_answer.py`：「税率/征收率/速算扣除/扣除标准/起征点」不再按关键词触发；改为命中具体数字（`%`、百分之、个点、元金额）且同一行没有年度（`20xx年`）或文号（`〔20xx〕`/`第x号`/`公告x年第x号`/`财税〔`）才拦。假设句「取决于所适用的税率档」不再误报；无出处的具体税率仍会被拦。
- **DW-0119** `tax_search.py`：`--search-channel webSearch` 阶段二无条件写 `数据权威性=非权威`，不再依赖接口 dataAuthority（可能返回“权威”）。`source_cards.py` 增加 `data_authority`（外部材料强制非权威）、`source_nature_status=explicit/inferred`、`library_material`，并在“外部材料被接口标权威”或“来源性质无法判定”时输出 warnings。
- **DW-0121** `render_trace_html.py`：研究资料解析支持三级及以下小标题下的表格、`-/*` 列表；二级标题才重置当前节；解析 0 项时返回 `parsed=false` 与 warnings，CLI 打 warning，过程条显示“研究资料未解析”，不再静默输出 0。
- **DW-0122** `initialize.py`：Key 校验从 format-only 改为“格式检查 + 轻量真实检索校验”（`policies/filter`，limit=1，8 秒超时）。401/403 → `ready=false`、`blocking_issues=["api_key_invalid"]`；网络超时/5xx → 降级放行、`key_validated=false`；新增 `--no-verify-key` 跳过。`tax_client.filter_policies` 增加 `timeout` 参数（默认仍 60 秒）。实测正常网络校验约 0.9–1.0 秒，失效 Key 约 70–120 毫秒返回 403。
- **DW-0125** SKILL.md 删除对 `CHANGE_log.md` 的引用；目录说明不再把 `check_release` 列为包内脚本，改为“评测工具与测试集、发布检查脚本与变更记录由维护仓库保存，不入 skill 包”。`check_release.py` 新增包内文档自洽检查：SKILL/reference 中指向 `scripts/`、`reference/`、`resources/` 的文件必须存在；出现 `CHANGE_log.md`/`README.md` 引用直接失败。全量扫描确认其余显式引用均在包内。
- **审核建议修复（2026-11-13）**：① 税率类数值规则不再把年份当出处——仅 `20xx年` 仍会告警，需文号或《文件全称》；② 研究资料空表（只有表头+分隔行）不再计 1 项，`parsed=false` 并告警；③ 含具体数字的假设句（假设/若/如果/试算/举例等）不再按“断言税率”告警。
- 新增 `tests/test_test_fixes_20261112.py`（14 项）与 `tests/test_initialize_key.py`（4 项）；原能力层 15 项回归仍通过。
- 版本号按 Dylan 指示升至 1.0.3；**本轮不封版、不打包、不发布**。

## v1.0.2（2026-11-11）

### 渠道包整改（A 轨 9 渠道 + skillhub 基线）

- 按 skill审核 2026-11-11 渠道包审核报告整改，版本号由 1.0.1 升至 1.0.2（2026-11-11 决策）。
- 移除公开包内真实人名表述（`reference/websearch-fallback.md`、`scripts/render_trace_html.py` 共 2 处），改为「口径确认」。
- 修正 `scripts/attribution.py` 声明示例：由另一产品/旧版本/主渠道改为 `agentSource=dknowc-tax-assistant;version=<版本>;channel=<渠道>`。
- onboarding 隐私话术对齐同系列产品：统一为「验证后只在本机保存一个访问凭证」，删除原有矛盾表述；初始化引导同步为「注册检索账号 + 发送注册验证码」口径。
- 渠道命名对齐深知可信搜索 public 版：WorkBuddy slug 去后缀（frontmatter name 保留 `-workbuddy`）；modelscope/scnet/skills-sh/xiaohongshu 的 zip 顶层目录去后缀。
- 构建器新增大小写不敏感的 `skillhub` 字样检查；清理包内跨产品施工痕迹。
- 9 个渠道包与 skillhub 基线统一重建为 v1.0.2；包结构、渠道码、注册契约不变。

## v1.0.1（2026-11-10）

### 能力层接入（同日补充，版本号不升）

对齐深知法律助手的四层能力链路，接入税务检索→答案→报告流程：

- 新增 `scripts/question_profile.py`：地域/时点/领域 + 税务维度（税种、纳税人身份、优惠事项、申报期、政策年度、文件类型、用户诉求），输出 `tax_question_profile.json`；
- 新增 `scripts/source_cards.py`：材料画像（地域、机关、文件类型、来源性质、来源通道、抓取状态、税种），输出 `tax_source_cards.json`；
- 新增 `scripts/calc_tax.py`：滞纳金（含首尾/算头不算尾）、不含税计税、含税价税分离、减免额四种口径，金额 Decimal 四舍五入到分；通用日期/利息仍用 `calc_period.py`；
- 新增 `scripts/verify_claims.py`：结论图通用校验（地域/税种/时点/来源等级/逐字引文/枚举数/计算重算/否定截止日/推断限定词/外部来源性质/争议两解/答案锚点），`verdict` 非 `pass` 不得出报告；新增 `path_guard.py` 限定读写路径；
- 新增 `reference/capability-layer.md` 与 `reference/tax_claims.example.json`（direct/calculation/negative/external/inference/interpretation 六类示例）；
- SKILL.md 新增规则 4.2（交付前过结论图校验）与工作流画像/材料/结论/校验步骤；
- 来源标签语义对齐（与深知法律助手一致）：内部 `非官方来源=true` 仅表示库外材料，不等于网站不官方；用户可见标签改为 `外部公开材料 · 政府网站/官方媒体/次级媒体/未知`（渲染器按发布机构/域名判定），正文提示条、核验结论、自检词表同步；
- 新增 `tests/test_capability_layer.py`（15 项：画像、材料、校验正反例、路径白名单）。
- 审核整改（同日）：① `direct` 增加来源地域校验，全国 claim 引用地方来源直接失败；② `calculation` 必须写回工具结果（滞纳金 `days/amount`、不含税 `tax`、含税 `base/tax`、减免 `relief`），只写输入不通过；③ `source_cards` 显式来源性质优先，`来源性质=次级媒体` 即使漏标 `非官方来源` 也不再判为官方库/official；④ SKILL.md 规则 4.2 改为所有交付报告任务强制走结论图校验，消除与步骤 6 的适用条件冲突。
- 版本号保持 1.0.1；SkillHub 包与 public 源同步重建。
- 能力层终验（2026-11-10）：**通过，可发布**（0 阻塞 / 0 重要 / 0 建议；15/15 测试、包体 SHA256、33 文件逐字节一致、编译/node/check_release/路径白名单/敏感信息扫描均通过）。

### 联网降级同步

- 联网前确认（2026-11-10，对齐深知法律助手）：用 `tax_search.py --file "文件全名"` 走 001 全文兜底做库内确认——命中取全文，找不到或只命中旧版才联网；新增"最新/2026/现行"版本敏感规则（库内旧版不能当现行，须联网核新文并写明版本差异）。取消早期 `--confirm` 方案。

同步深知可信搜索 1.7.2 的三阶段联网降级机制（口径确认：可使用 WebSearch，但溯源核验报告必须做好标记）：

- `tax_client.semantic_search` 新增 `search_channel` 参数（searchChannel 单值 webSearch/govSearch/wxSearch）；
- `tax_search.py` 新增 `--search-channel`（阶段二入口），联网路自动补 `非官方来源=true`、`检索通道=深知税务检索·联网`，且不使用 policyLabels（联网页无库内标签）；
- 新增 `scripts/websearch_convert.py`（宿主 WebSearch 原始结果 → 通用材料形态，标 `非官方来源/非权威/宿主 WebSearch`）；
- SKILL.md 新增规则 4.1（库内不足才联网、外部材料标注、法定要素红线、用户可见词禁令）与工作流阶段二/三；
- 新增 `reference/websearch-fallback.md`（三阶段细则、税务红线三档、标注规范、禁止事项）；更新 retrieval-v2（0 条→降级）、answer-and-report（外部材料自检）、troubleshooting（联网异常）；
- 报告标记沿用同源渲染层：`非官方来源` 徽标 + `数据权威性=非权威` 双口径 + 正文页"本页部分材料来自公开网络"提示条。



- 对外版本统一 1.0.0（SKILL.md / 包名 / 本文件一致）；仅出 SkillHub 包。
- SKILL.md 标题改为"深知税务助手（SkillHub Public 版）"；description_zh 按"面向谁→能查/能算/能核→凭什么可信→交付形态→提供方"结构与知识库文章对齐。
- 注册脚本新增敏感参数 `--phone-file` / `--vcode-file` / `DKNOWC_PHONE` / `DKNOWC_VCODE`（避免手机号、验证码明文进 argv）；initialize.py 增加 register_key.mjs 存在性检查与 register_ready 判定。
- 包结构对齐深知可信搜索/法律助手：源码在 public/skillhub/dknowc-tax-assistant/，成品 package/dknowc-tax-assistant-skillhub-v1.0.0.zip，zip 顶层 dknowc-tax-assistant/，仅含 SKILL.md、attribution.json、scripts/、reference/、resources/；不含 README、CHANGE_log、check_release、eval、official-docs、__pycache__、.DS_Store。
- 发布审核整改（同版本 1.0.0）：① 新增 `resources/THIRD_PARTY_NOTICES.md`（Apache ECharts / Apache-2.0 归属声明）；② 产品文档《Skill 介绍》正式版与知识库文章、description_zh 三点统一（575 字符逐字一致）；③ `--phone-file`/`--vcode-file` 文件不可读或为空时回退环境变量（DKNOWC_PHONE / DKNOWC_VCODE），修复环境变量被忽略的问题。

## v0.1.3（2026-11-06，复核对齐轮）

第二轮复核"有条件通过"（4 条件全关），新发现 2 处文档与实现不符并修复：SKILL.md 规则 10 与 README 安全约束不再声称"注册链路只写 Key 配置文件"，改为列全实际写盘范围（Key 配置文件、maas_client_instance、maas_agent_challenge.json、失败时的临时保管文件，均 0600 及各生命周期）。

## v0.1.2（2026-11-06，复审 4 条件修复轮）

复审"有条件通过"后修复 4 项条件：① persist 恢复路径打通——register 写盘失败时 Key 落 0600 临时保管文件（30 分钟有效），persist 自动从保管文件恢复落盘、成功即删（pendingKeySaved/recoveredFromPending 字段 + 文档指引同步）；② frontmatter 权限声明补齐 attach.dknowc.cn（网络）与 maas_client_instance、题目状态文件、临时保管文件（本地读写）；③ 下载白名单收紧为 exact-host（仅 open/attach.dknowc.cn + 443 + 拒绝 userinfo，与法律助手 0.3.9 同口径）；④ 手机号口径如实化（argv 传递 + 题目状态文件临时保存 0600、完成即清理，文档不再声称"不写入任何文件"）。另：check_release 外部目录规则补 04/07/99 前缀；产出提交包 dknowc-tax-assistant-skillhub-v0.1.2.zip。

## v0.1.1（2026-11-06，skill审核整改轮）

首轮外部审核驳回（6 阻断 + 10 重要）后逐项修复：

- **阻断**：① frontmatter 补齐 name/slug/display_name/description×3/category/permissions（network/local_read/local_write）/secrets，对齐同仓库 SkillHub 包规范；② register_key.mjs 换用 2026-11-04 平台口径版（register 不再传 type:"11"），适配本 skill 身份与 SkillHub 注册渠道码；③ 注册输出任何情况不再输出明文 Key（原来写入失败时回退明文），成功话术与实际持久化状态一致；④ 全文下载地址白名单校验（https + *.dknowc.cn 才携带 api-key 请求）；⑤ 开通文档注册命令改为脚本实际签名（challenge --phone / answer --phone --answer / register --phone --vcode / persist）；⑥ tag_catalog.py 去除内部人名。
- **重要**：initialize Key 校验口径如实标注 format-only + 长度检查、node 版本检查（≥18）；api_key.py 支持 DKNOWC_CONFIG_DIR（与注册脚本对齐）；Key 落盘改临时文件+原子替换+强制 0600；onboarding 手机号口径如实（argv 传递、对话脱敏）；清除包外路径引用与内部实测编号；全量标签清单/eval/运行落盘移回维护仓库；check_release 加固（eval 目录、包外路径引用、CHANGE_log 不再跳过扫描）；各处 dnowc→dknowc 笔误修正。

## v0.1.0（2026-11-06）

首个版本，基于深知法律助手 v0.3.3 脚本资产改造 + 税务场景重写：

- **接口层**：`tax_client.py`（从 legal_client.py 改名，TaxApiError、`_tax_label_zero`；五接口路径与参数不动）。
- **检索层**：`tax_search.py` 重写——V2 `--query` 主路（标签短名自动解析、发文字号→文号映射、label_zero 不降级）；`--file` 全文兜底（条件筛选→副本挑选→正文→下载，超长截断如实标注）；**删除法条切分逻辑**（税务不需要）。
- **评测**：`eval/questions.jsonl` 12 题测试集（个税×2/增值税×2/企税×2/征管×2/优惠×2/社保×2）；`run_tax_eval.py` A/B×3 评测。结果：B 臂 12/12 目标命中、186/186 文章带所传标签；标签过滤波动复现 1 次（冒烟 0→5）；年度混排实测（单次最多 8 个年份）。
- **措辞检查**：`check_answer.py` 税务版（税率/征收率/速算扣除/扣除标准年度检查、滞纳金口径、社保基数上下限、小型微利三条件、免征限定词）。
- **reference/**：retrieval-v2（检索前必读）、retrieval-policy（全文兜底）、tags（围栏不是分类）、answer-and-report、troubleshooting、onboarding_scripts。
- **渲染/交付**：render_trace_html.py 品牌改税务（复用法律助手渲染层，无法条切分依赖）；merge/deliver/initialize/attribution/api_key 直接复用，initialize 话术改税务口径。

## v1.0.4 追加（2026-11-25，全面接受内核 1.0.2 口径，Dylan 决策）

继承上游内核后遗留的 6 项税务侧差异，按 Dylan 指示**全部接受 1.0.2 标准**落地（对齐法律助手 1.0.4 同款处理），不再挂"待上游缺口"：

- **来源徽标**：采用内核默认文案——官方信源（gov 域名/官方机构）标「公开网络·官方」，其余外部标「非官方来源」（含义：非深知库内材料）；正文提示条为内核自带（"本页部分材料来自公开网络第三方信源…"）。SKILL 4.1 与 reference 各文档撤下「外部公开材料 · 四分」与"非官方来源"禁词（该词现为正式徽标用语）；禁词保留"阶段一/二/三""可信联网""宿主 WebSearch"。
- **来源性质四分**：`source_nature`（政府网站/官方媒体/次级媒体/未知）降为内部画像字段（verify_claims 判级与提醒用），不再要求用户可见。
- **引用块弃用**（对齐法律 1.0.4 决策）：答案正文不写 Markdown `>` 引用块（内核无此分支，会渲染出字面 `>`）；原文由角标「引用依据」弹窗/材料卡回看；claim 的 `quote` 逐字校验保留在 verify_claims。
- **段落裁剪退出**：材料卡展示召回的全部段落（内核无裁剪）。
- **--external-data 退出**：税务从未使用；如需 LPR/汇率类数据，写进正文并角标挂来源材料。
- **研究资料**：按内核 1.0.2 解析器口径（「事实/口径」关键词二级标题分节 + 表格行统计）；写法约束写入 troubleshooting（表格直接放二级标题下、不用列表、不套三级小标题）。
- 删除 `tests/test_pending_upstream_gaps.py`；`test_test_fixes_20261112` 研究资料用例改按 1.0.2 行为断言；全量回归 47 项 unittest + 62 项内核两轨 + 22 项注册通道通过。

## v1.0.4 追加（2026-11-25，审核阻断 X15 修复，未封版）

- **X15（审核阻断）**：`register_key.mjs` 的 `genPassword()` 从 `Math.random()` 改为 `crypto.randomInt`（CSPRNG），与可信搜索/法律/咨询/PPT 五产品同款；选字符与洗牌两处均改。`tests/test_register_key_channel.py` 新增静态回归（代码行不得出现 Math.random、必须用 randomInt），防止回潮。

## v1.0.4 追加（2026-11-25，发布后 · DW-0115 跨平台闸门标记，对齐公文写作 3.9.11）

台账会话移交（陆建泽 2026-11-11 Windows + Git Bash 实测，六族 skill 通用）：Windows 的 `python3` 是微软商店占位符，执行零输出零报错；税务包的闸门脚本成功路径全安静，"没执行"与"通过"无法区分，报告门禁会整体失效。

- **SKILL.md 新增「命令约定（跨平台）」节**：Windows 下改用 `python`/`py`；闸门判据 = **退出码 0 且输出含 [GATE-PASS]**，零输出/报错/无标记一律不得当作通过；本节覆盖全部 reference 文档命令。初始化节与工作流第 6 步判据措辞同步；answer-and-report / capability-layer 的闸门判据同步。
- **闸门脚本成功出口打印 `[GATE-PASS]`**：`initialize.py`（gate_pass=ready，写入 JSON）、`verify_claims.py`（verdict=pass；失败 `[GATE-FAIL]` + stderr + exit 1）、`check_answer.py`（两条通过路径）、`check_release.py`（失败改 stderr + exit 1）、`render_trace_html.py`（两轨通过且 HTML 落盘）。
- **WorkBuddy overlay** `initialize.py` 同步：WB 口径 gate_pass = delivery_mode=verified（baseline_no_key 是合法结果，Agent 按 JSON 走兜底交付，不把"未就绪"当"没执行"）。
- 新增 `tests/test_gate_markers.py`（11 项：5 脚本源码契约 + SKILL 节 + check_answer/verify_claims 成败双路径功能冒烟 + initialize 无 Key 路径）。
- 状态：master 已并入；**已发布的 v1.0.4 包不含本修复**，随下次封版/重发带上（是否单独重发待 Dylan 定）。
