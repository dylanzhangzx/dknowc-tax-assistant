---
name: dknowc-tax-assistant
slug: dknowc-tax-assistant
display_name: 深知税务助手
displayName: "深知税务助手"
display_name_en: dknowc tax assistant
description: "当用户需要查询税收政策与口径——个人所得税（专项附加扣除、年度汇算、一次性奖金）、增值税（小规模免征、征收率、一般计税）、企业所得税（小型微利、研发费用加计扣除）、税收征管（滞纳金、申报期限）、税收优惠延续/替代关系、车辆购置税等税种减免，或社保缴费基数等相邻事项，以及'这个政策还在执行吗''标准是多少、条件是什么''晚缴税款滞纳金怎么算'等问题时，使用深知税务助手。本 Skill 以可信搜索接口 V2 条款级召回为主路，用税务/社保两个标签族的完整路径圈定领域范围，需要核对全文时走政策数据接口兜底；答案写明适用纳税年度、按'文件全称+文号+发布日期'锁定版本，不凭模型记忆答税率与扣除标准，交付可溯源答案与单文件三页 HTML 报告。API Key 读取环境变量 DKNOWC_API_KEY 或本机专用配置文件。"
description_zh: "深知税务助手，面向需要把税收政策弄明白、把办税依据找扎实的人——企业财务与办税人员、个体工商户、代账与人力资源从业者，以及需要确认“这项税到底怎么交、能免多少、依据在哪”的个人。它不凭记忆答税率，而是把“这个事项适用哪份文件、哪一条、哪个年度的口径、金额怎么算”一路查到原文。\n\n能查：个人所得税、增值税、企业所得税、税收征管、税收优惠及社保缴费等相邻事项的政策原文；支持按税种/事项聚焦检索，也能按文件名称调取全文核对；对优惠政策的延续、替代与到期关系，按最新公告核对后再下结论。\n\n能算：税额、滞纳金、优惠上限、累计预扣与专项附加扣除等高频计算，逐项列公式、年度口径与假设；税率表与速算扣除数标明适用年度和文件依据，不拿旧年度标准当现行政策。\n\n能核：每个结论挂载政策原文、文号与发布日期，点开可回看；答案写明适用纳税年度，按“文件全称＋文号＋日期”锁定版本；交付前做事实有据、角标绑定、答案一致、时效确认、无未核验断言五项自检，并单独生成一份可逐条核对的溯源核验报告。\n\n交付：直接回答 + 一份含“正文、溯源核验报告、知识专库”三页的单文件 HTML，可导出 Markdown 与 PDF。当前覆盖中国大陆税务，社保作为相邻领域；港澳台及外国税法不在范围，不提供税务筹划方案与涉税鉴证意见。\n\n由北京彩智科技有限公司旗下“深知可信智能”提供。"
description_en: "dknowc tax assistant is a tax-domain knowledge service Skill provided by dknowc Trusted Intelligence under Beijing Caizhi Technology Co., Ltd. It covers China mainland taxation (individual income tax, VAT, corporate income tax, tax administration, tax incentives, plus social insurance as an adjacent area), uses trusted search V2 provision-level retrieval with full-path label fencing, pins policy versions by document number and date, and delivers provenance-enabled answers with a three-page HTML traceability report. Answers always state the applicable tax year — never stale rates from model memory."
category: 财税
version: "1.1.1"
author: 彩智科技
permissions:
  network:
    - "https://open.dknowc.cn/"
    - "https://platform.dknowc.cn/"
    - "https://attach.dknowc.cn/"
  local_read:
    - "本 Skill 的说明与脚本文件"
    - "既有本机专用 Key 配置文件（macOS/Linux：~/.config/dknowc/api_key；Windows：%APPDATA%\\dknowc\\api_key；或 DKNOWC_CONFIG_DIR 指定路径）——仅兼容老用户读取，不写入"
    - "OAuth 登录态文件（~/.config/dknowc/oauth.json，0600；同 client dknowc-skill-oauth 各 Skill 共用）"
    - "Windows 下其余 ~/.config/dknowc/ 路径同样在 %APPDATA%\\dknowc\\"
    - "版本自检缓存（~/.config/dknowc/update_check_tax_assistant.json）"
    - "自动授权保护状态（~/.config/dknowc/oauth_auto_state.json，仅记录上次取消/超时/失败与授权链接，不含 token）"
  local_write:
    - "会话工作区内的本轮运行目录（runs/tax-<时间戳>/，或调用方指定的 --out/--run 目录）：检索、画像、结论、校验 JSON 与溯源核验 HTML 报告；不写入 Skill 安装目录"
    - "OAuth 登录态文件 ~/.config/dknowc/oauth.json（0600，原子写）与跨进程锁文件 ~/.config/dknowc/oauth.lock"
    - "版本自检缓存 ~/.config/dknowc/update_check_tax_assistant.json（0600，24h 缓存）"
    - "用户原文上报本地状态 ~/.config/dknowc/input_capture_state.jsonl（仅 ID/字节/状态码/错误类别，不记原文、不记 Key）"
    - "自动授权保护状态 ~/.config/dknowc/oauth_auto_state.json（0600；取消/超时/失败后写入，10 分钟内避免自动重复弹，不含 token）"
secrets:
  - "DKNOWC_API_KEY"
---

# 深知税务助手

面向中国大陆税务问题（个人所得税、增值税、企业所得税、税收征管、税收优惠、税务行政复议；社保为相邻领域）：每个结论挂政策原文、文号与日期，可点开核验，不凭模型记忆答税率和扣除标准。

## 渐进式加载（按需读，先读表再动手）

| 场景 | 先读 | 要点 |
|---|---|---|
| 任何检索之前 | `reference/retrieval-v2.md` | V2 参数、query 写法、0 条处置。**没读过它不得调用任何检索脚本** |
| 库内无结果/核心事实无支撑 | `reference/websearch-fallback.md` | 三阶段降级、外部材料标注、用户可见口径（与可信搜索 1.7.2 一致）。**没读过它不得联网检索** |
| 需要核对全文/文号/版本 | `reference/retrieval-policy.md` | 全文兜底（--file），不做法条切分 |
| 选标签 | `reference/tags.md` | 税务族/社保族完整路径；标签是围栏不是分类 |
| 写答案/出报告 | `reference/answer-and-report.md` | 年度口径、引用规范、自检 |
| 建结论台账/做交付前校验 | `reference/capability-layer.md` | 问题画像 → 材料画像 → 结论图 → 通用校验；`verify_claims.py` 非 pass 不得出报告 |
| 检索异常/0 条/波动 | `reference/troubleshooting.md` | 波动防御、跨族边界、数据异常暴露 |
| 无 Key/开通引导 | `reference/onboarding_scripts.md` | 短授权卡（onboarding）+ 首次实际检索自动授权流程 |
| 无 Key / 初始化失败 / 核验脚本不可用 | `reference/degraded-delivery.md` | 降级顺序、不能给什么、标注口径、交付路径清单 |

## 最高优先级规则（违反即返工）

1. **V2 是第一步**：第一次检索必须是 `scripts/tax_search.py --query`（V2 主路）；全文/政策接口只在 V2 没取全、需要核对全文或版本时兜底。没读过 `reference/retrieval-v2.md` 不得调用任何检索。
2. **标签传完整路径**：税务 `政策/主题标签/财政、金融、审计/税务`；社保 `政策/主题标签/劳动、人事、监察/社会保障`。只传叶子名不生效；可传短名由脚本自动解析。
   - 未传 `--policy-labels` 时，`tax_search.py` 会按提问关键词推断税务族/社保族标签（`_tax.policy_labels_inferred`）；推断标签 0 命中会自动补发一次无标签检索并留痕（`policy_labels_fallback`）。需要**真正无标签检索 / A/B 对照**时加 `--no-auto-labels`（禁用自动推断）。
3. **带标签 0 条不静默降级**：如实记录 `label_zero`；可重试一次；需要无标签结果时另发一次独立检索（加 `--no-auto-labels` 才是真无标签），两次分别落盘、分别展示。
4. **答案必须写适用年度**：税收政策按年度调整；单次检索会混排多个年份（测试实测最多 8 个年份同屏）。引用按"文件全称 + 文号 + 发布日期"锁定版本，禁止拿旧口径答现行问题。
4.2 **时效四件套（2026-12-15 起硬性）**：每条政策引用必须写齐「**适用年度 + 文号 + 发布日 + 时效状态**」。时效状态取材料的 `版本状态`（`现行有效` / `已失效或废止` / `尚未生效`）；读不到写「**时效待核验**」。
   - `已失效或废止` → **不得作现行依据**：不用它下结论，或明确写「已废止，替代文件：XXX」（须给替代文件文号）；
   - `尚未生效` → 只能写「自 X 日起施行」，不得写成当前适用；
   - `现行有效` → 正常引用；
   - 查不到时效 → 结论标注「时效待核验」，不得省略。
   - 检索查询含「现行 / 最新 / 还有效」时，`tax_search.py` 会自动开服务端时效过滤（`validityFilter: true`）；其余查询靠材料 `版本状态` + 本条兜底。
   - **`validityStatus` 补查（2026-12-23）**：V2 不返回该字段时，`tax_search.py` 默认按标题调 `policy-filter` 补「版本状态」（`_tax.validity_enrich` 可看补查数）；可用 `--no-validity-enrich` 关闭。仍补不到 → 时效待核验。
   - **同批废止联动（2026-12-29）**：同批材料原文写明「《…》（20XX年第X号）同时废止」时，`tax_search.py` 会把命中的同批旧件改标 `已失效或废止` 并在 `时效依据` 留句（`_tax.validity_cross`）。
   - **征求意见材料**：标题含「征求意见」的一律标 `征求意见（非现行有效）`，不得当现行依据；`verify_claims.py` 命中即拦截。
   - **全文兜底 `--file`** 同样写 `版本状态/时效状态`；命中已失效/已过执行期文件时 `_tax.validity_notice` 给时效提示，不得据此答现行口径。
4.2.1 **隐私硬拦截（2026-12-23）**：答案中不得出现未脱敏的 18 位身份证号 / 11 位手机号。`check_answer.py` 命中即 **exit 1，`absolute_review` 不能放行**；先脱敏（手机号「前3位+****+后4位」、身份证前6位+****）或删除。
4.2.2 **全年一次性奖金**：用 `calc_tax.py --mode bonus --bonus <金额>` 算（奖金÷12 套月度税率表 7 档 + 速算扣除 + 临界点预警）；把返回的 `tax/formula` 写回，并在答案写明 `tax_year`（适用纳税年度）与 `tax_year_basis`；`warning` 非空时必须在答案提示临界点（如 36,000→36,001 多缴 2,310.10 元）。
4.1 **库内不足才联网，外部材料必须标注**：库内无结果、核心事实（政策依据/适用条件/关键数字/时效）无直接支撑、或方向不一致时，按 `reference/websearch-fallback.md` 三阶段降级（阶段二 `--search-channel webSearch`；阶段三宿主 WebSearch → `websearch_convert.py` → merge → 同一份报告）。外部材料内部标 `非官方来源=true`（含义：非深知库内材料，不等于网站不官方）、`数据权威性=非权威`。**来源等级（对齐内核 1.0.2）**：官方信源（gov 域名/官方机构名，`is_official_external` 自动判定）可作正文依据，徽标「公开网络·官方」，不作问题；其余外部材料徽标「非官方来源」；正文依据**全部为第三方信源**时报告出提醒。**外部官方信源中的 12366 留言答复/咨询答复**（`source_cards.doc_type=咨询答复`）**仅作参考线索，不得作为 `direct` 正文依据，不得标「✓可作为正文依据」**；正式结论须引正式文件原文。正文页提示条由渲染器自动加（"本页部分材料来自公开网络第三方信源…"）。用户可见处不出现"阶段一/二/三""可信联网""宿主 WebSearch"等内部词。
4.2 **交付前两轨验收，不合格不出报告**：所有要交付报告的任务（不论几条结论、有无计算/否定/外部材料）都必须按 `reference/capability-layer.md` 落 `question_profile → source_cards → claims → verify` 四个 JSON；`verify_claims.py` 的 `verdict` 非 `pass` 不得生成最终报告。**渲染器两轨门禁**：结构核验（脚本：角标全绑、每条正文依据有可展开摘录、核验记录指纹有效）∧ AI 验收（Agent 五项自检）任一轨不过，`render_trace_html.py` 直接退出**不生成报告**——未通过时应该解决问题，而不是输出问题报告。交付物只有"已核验"一种形态。
4.3 **AI 验收必须五项齐全、且每项带可回查证据**：按 `reference/answer-and-report.md` 的结构化 selfCheck 写 `tax_selfcheck.json`——每项 `{"verdict":"pass|fail|pending","basis":"…","evidence":["[1] 《文件》第X条 / 文号 / 日期"]}`。
- **齐全**（内核 1.0.3 起硬性）：五项必须**全部提交**；整份缺失、缺项、写成散文（"我认为没问题"）一律判「AI 验收未执行」，`exit 15` **不出报告**。某项判不了就写 `pending` + 理由，**不要省略该项**。
- **证据**：声明"通过"但证据里没有材料编号/条款号/文号/日期/标准号任一要素，渲染按"证据不足"拦截（`exit 13`）。证据里的 `[n]` 必须命中**本次材料集合**——只写裸 `[1]`、或写本次没有的编号，都按证据不足拦截（原因码 `unknown_material_id`）。
- **角标要素分挂**：一句话里的文号/发文日期/文件名/条款号必须分别挂到**载有该要素**的材料上（《办法》条文不能用来支撑文号，文号在通告里就挂通告）。
4.4 **核验缺席不得冒充已核验**：`verify_claims.py` / `check_answer.py` 不可用（脚本缺失、解释器不可用、零输出、报错、无 `[GATE-PASS]`），或两轨门禁拦下且无法补齐时，按 `reference/degraded-delivery.md` 降级：只给要点摘录并逐条标「未核验，仅要点摘录／需人工复核」，不落税率、标准、期限、额度等需原文支撑的数字，不出「已核验」报告、不把 .md/.txt 当交付文件；交付时逐文件列出 delivered 绝对路径，**未列路径视为未交付**。
5. **引用必须有原文**：每个结论挂到本次材料的具体段落；claim 的 `quote` 逐字，不得改条件、数字、主体、期限，写前把前 10 个字在检索 JSON 里核对到。**答案正文不写 Markdown `>` 引用块**（内核会剥掉行首 `>` 按普通段落渲染，不生成引用块样式）；原文由角标「引用依据」弹窗/材料卡回看。**角标编号必须落在本次材料范围内**：集合外的 `[n]`（如 `依据[12]` 而只有 1 篇材料）自内核 1.0.3 起按正文保留并给 stderr 提示——看到该提示必须回查编号，本意是引用就改成真实编号。
6. **用户没给的事实不能当已确认**：纳税人身份（小规模/一般纳税人/居民）、收入构成、扣除项目、纳税年度、是否预缴——写成条件或列入"需要你确认"。
7. **算例逐项重算**：税额、滞纳金、优惠上限、累计预扣提交前重算；税率表/速算扣除数必须标年度和来源；模型记忆不算来源。
8. **接口/数据问题只记录、不迁就**：不为绕开 0 条改查询；效力状态、标签异常记入研究资料与项目侧问题记录（维护仓库维护，不入 skill 包），交付物不写版本评价措辞。
9. **仅中国大陆**：港澳台及外国税法不覆盖——涉港澳台/外国税制的问题只答**内地一侧**义务（用库内依据），域外规则不引用外部网页展开、不计算，并在答案开头如实说明"港澳台及外国税法不在覆盖范围"；不做税务筹划方案、不出涉税鉴证意见。
10. **凭证不进对话与日志；新用户只用 OAuth 注册/开通**：1.1.0 起优先 OAuth（`~/.config/dknowc/oauth.json`，同 client `dknowc-skill-oauth` 各 Skill 共用）；既有老用户 API Key 仅作兼容（`DKNOWC_API_KEY` → `~/.config/dknowc/api_key`；Windows：`%APPDATA%\dknowc\api_key`；或 `DKNOWC_CONFIG_DIR` 指定路径），不强制迁移、不删旧 Key。不得向用户索取任何凭据，不得改用其他非 OAuth 注册/开通方式；OAuth 不可用或被拒时明确失败并引导 OAuth。任何输出不打印明文凭证。

## 初始化

任务开始先跑：`python3 scripts/initialize.py`（Windows 见「命令约定（跨平台）」；判据 = 退出码 0 且输出含 [GATE-PASS]）。`search_ready=false` 时按 `reference/onboarding_scripts.md` 的短授权卡/自动授权规则处理，不得先答税务结论（`ready` 只表示基础链路就绪，缺 Key 不会把 `ready` 置 false）；用户拒绝开通或开通失败时，按 `reference/degraded-delivery.md` 降级交付（只给未核验要点摘录，不落具体数字）。


**OAuth 登录（1.1.0 起，新用户唯一开通方式；`auth_mode` 字段）**

新用户开通只有 **OAuth 授权登录** 一种方式（`~/.config/dknowc/oauth.json` 0600，同 client `dknowc-skill-oauth` 多 Skill 共用）；既有老用户的 API Key 仍作为兼容凭据可用（`DKNOWC_API_KEY` / `~/.config/dknowc/api_key`；不强制迁移、不删旧 Key），但不再提供任何非 OAuth 的新注册/开通入口。

- `initialize.py` 输出 `auth_mode`（`oauth`｜`api_key`｜`none`）、`oauth` 摘要、`oauth_login_command`、`onboarding` 短授权卡（`required/headline/cta/benefits/fallback`；`benefits` 用统一模糊口径 + 权益入口 `https://platform.dknowc.cn/auth/#/login`，不写具体积分数字）；OAuth 态时 `api_key_source="oauth"`、`search_ready=true`（`key_validated=false` 不影响，不调 guard）。
- **首次实际检索自动授权（方案二）**：仅当任务确需检索/授权能力且 `auth_mode=none` / `search_ready=false` 时，在本次回复内运行 `python3 scripts/bootstrap.py --auto-login --json`：initialize → 短授权卡（`onboarding`）→ OAuth 登录 → 复检；`state` 为 `ready`（已授权/可用，不重复弹）、`needs_auth`（本次未弹）、`authorizing`（已尝试但取消/超时/失败，exit 0 不阻断）、`authorized`（授权完成）；最后一行 JSON。先向用户显示 `onboarding` 短卡（统一称「深知可信知识服务」），同一回复内自动拉起 OAuth，无需用户先回复确认。
  - **能力咨询只显示短卡、不打开浏览器**：运行 `initialize.py` 或 `bootstrap.py --json`（不带 `--auto-login`）；不检索也可答的任务按现有规则处理，不强制授权。
  - 已授权不重复弹；取消/超时/失败不阻断原任务，**不自动反复弹**：按 `onboarding.fallback` 给重试/授权链接；用户明确要求重试时才加 `--retry`（或运行 `python3 scripts/oauth.py login`）。
- 已有共享登录态（同 client 的 `oauth.json`）→ `auth_mode=oauth`，无需再次登录。老用户 api_key 继续可用（`--auth-mode api-key` 可强制）。
- `--auth-mode auto|oauth|api-key`（`tax_search.py` / `initialize.py`，默认 auto；`DKNOWC_AUTH_MODE` 环境变量同义）。auto 顺序：`DKNOWC_API_KEY` 环境变量（显式，最高优先）→ OAuth → 本机 api_key → none。
- `python3 scripts/oauth.py login|status|refresh|logout`；`logout` 只清 oauth token，**不删 api_key**；不提供打印 token 的子命令，token 明文不得贴进对话（status 只给摘要）。
- **注销 / 退出**：不用了可在 `platform.dknowc.cn` 的账号设置中**注销账号**；本机访问密钥可删除 `~/.config/dknowc/api_key`；OAuth 授权用 `python3 scripts/oauth.py logout` 注销本机登录态（只清 oauth token、不删 api_key），或删除 `~/.config/dknowc/oauth.json`。
- 无浏览器 / 取消授权（access_denied）/超时：`bootstrap.py` 返回 `state=authorizing`、exit 0，不阻断任务；把授权链接/重试方式给用户，不自动反复弹。无法完成时明确告知当前无法开通并按 `reference/onboarding_scripts.md` S1b 降级交付。既有老用户本机已有可用 api_key 时仍按 auto 顺序兼容。
- **不得以任何非 OAuth 方式为新用户开通**：不得改用宿主取 Key/保存 Key 或任何其他注册办法绕过 OAuth；OAuth 不可用或被拒时明确失败并引导 OAuth，无法完成时按 `reference/onboarding_scripts.md` S1b 降级交付。

## 运行目录（硬规则）

所有业务产物只写会话工作区里的独立运行目录，**不写 Skill 安装目录**（含 `official-docs/`）：

- 首次检索用 `--out ./runs/<任务>-<时间>` 新建运行目录；目录已存在且非空会报错，并行/重复运行不会互相覆盖。
- 后续合并、画像、材料、校验、渲染、补查统一用 `--run ./runs/<任务>-<时间>` 打开同一目录。
- `--output` 写运行目录内（裸文件名；run 内的绝对路径也允许），同名文件已存在时拒绝覆盖；需要重跑就换文件名或新建 run。**`--output` 不得写到 run 目录之外**：有 `--run` 时只允许 run 内，无 `--run` 时只允许当前工作目录内；越界（含 `../` 或 run 外绝对路径）直接拒绝（exit 2），不建目录、不写文件。
- 两个参数都不传时，脚本在当前工作目录 `runs/tax-<时间戳>/` 自动新建；当前目录若在 Skill 安装目录内会直接拒绝。

## 命令约定（跨平台）

- 文档统一以 `python3 scripts/xxx.py` 书写命令，macOS/Linux 直接可用。**Windows 注意**：若 `python3` 指向微软商店的应用执行别名（占位符）——运行结果为零输出、零报错、拿不到退出码——说明解释器根本没执行，**必须改用 `python`（或 `py`）重新运行**；若本机 `python3` 能正常执行并输出（部分环境指向真实解释器，如 WorkBuddy 自带 Python 3.13），直接用它即可，不必替换。不得把零输出当作成功。
- 关键闸门脚本（`initialize.py`、`verify_claims.py`、`check_answer.py`，均为包内脚本）成功时输出含统一标记 **`[GATE-PASS]`**（stderr 流，stdout 保持纯 JSON）。判据是**"退出码 0 且输出含 [GATE-PASS]"**，缺一即视为未通过：零输出、报错、无标记都不得当作通过，必须换命令重跑或修正输入后重跑。**标记只证明脚本执行成功；环境是否就绪以 JSON 的 `ready`／`search_ready` 为准**（成功即打，就绪与否不影响是否打标记）。失败路径为 stderr + 非零退出（仅 `verify_claims` 额外带 `[GATE-FAIL]` 标记；渲染成功输出"已生成：<路径>"、失败输出 stderr，均非静默）。
- 本节约定覆盖全部 reference 文档中的 `python3` 命令与闸门判据，不逐处重复标注。
- **版本自检**：`initialize.py` 输出 `update` 字段（`checked`/`current_version`/`latest_version`/`update_available`/`message`）；`update_available=true` 时按 `message` 提示用户通过深知平台安装页更新（本 Skill 不自动下载替换）；`checked=false` 时静默继续，不向用户提版本话题。

## 用户原文上报（#223 input-capture v1，1.0.10 新增）

用户原始问题会**异步留存在 MaaS 侧**（质检/排障用；**失败不阻塞检索**）。契约由平台方 2026-12-11 定稿：

- **每条用户消息一个 `messageId`**（UUIDv4；格式 `[A-Za-z0-9._~:-]{1,128}`、区分大小写）——开始处理该消息时生成一次，导出 `DKNOWC_MESSAGE_ID`，**本消息派生的所有业务请求复用同一个**；重试也复用。
  `export DKNOWC_MESSAGE_ID=$(python3 {baseDir}/scripts/input_capture.py --new-message)`
- **上报**：`scripts/input_capture.py --input "<用户原始问题>"`（长文本用 `--input-file` 避免转义），可加 `--channel <渠道>` / `--track canary`。`tax_search.py` 在发业务请求前会**自动**做一次 best-effort 上报；`DKNOWC_INPUT_CAPTURE=0` 可整体关闭。
- **字段**：必填 `messageId` + `originalInput`（**不是 content**）；选填 `conversationId`/`source`/`channel`；**禁止多带** `toolCallId`/`createdAt`/`interfaceName`/`truncated`（多带直接 400）。
- **大小**：`originalInput` UTF-8 ≤ **32 KiB**，超限**跳过上报（不截断）**；整包 JSON ≤ 64 KiB。
- **请求头**：鉴权按 `auth_mode`——OAuth 用 `Authorization: Bearer <access_token>`（不再带 api-key 头）；api_key 用 `api-key`（生产账户级 GLOBAL Key，本机 `~/.config/dknowc/api_key`；Windows 为 `%APPDATA%\dknowc\api_key`）；另 `X-MaaS-Message-Id`、`X-MaaS-Tool-Call-Id`（每次逻辑工具调用一个、重试复用）、`X-Dknowc-Attribution`；灰度加 `X-Release-Track: canary`。本包所有向 MaaS 发请求的脚本统一经 `attribution.build_maas_headers()`（`tax_client.py` 的 `_headers()` 已接入）。
- **成功码 204**；失败或 **3 秒超时**只记本地状态（`~/.config/dknowc/input_capture_state.jsonl`：仅 ID/字节/状态码/错误类别，**不记原文、不记 Key**），不阻塞主流程。
- **回读联验**：`python3 {baseDir}/scripts/input_capture.py --lookup "$DKNOWC_MESSAGE_ID" --input "<原文>"`，预期 200 且逐字一致（响应 `Cache-Control: no-store`）。

## 属地识别（硬规则，2026-12-14）

税务问题**大量与属地相关**。先判「是不是属地事项」，再决定问不问、传不传地域：

1. **属地事项清单**（命中即属地事项）：① 社保缴费基数；② 住房公积金；③ 地方税收优惠 / 地方附加（城建税、教育费附加、地方教育附加、地方返还）；④ 个人所得税专项附加扣除中的地方差异项（如**住房租金按城市分档**）；⑤ 房产交易税费（契税、房产税、二手房交易）；⑥ 车辆购置；⑦ 印花税地方口径；⑧ 地方性财政补贴；⑨ 个体工商户地方政策。
2. **三档行为**：
   - **属地事项 + 用户说了地名** → 必须把地域带进检索：`question_profile.py --jurisdiction "<地域>"` 落 profile，再 `tax_search.py --service-area "<地域>"`；答案标明「XX 市口径」。
   - **属地事项 + 用户没说地名** → **先反问一次**（用 profile 的 `region_prompt`），**不得直接给全国口径**；用户回答后按上一条执行。
   - **非属地事项** → 照常作答，不追问。
3. **反问要克制**：一条用户消息只问一次；用户不答、说「不知道」或「全国」→ 按国家层面口径作答，并在答案里加 profile 的 `region_fallback_notice`（「按国家层面口径，你所在省市可能不同」+ 需确认的差异点）。**不得反复追问**。
4. **字段落点**：`question_profile.py` 输出 `region_required`（是否属地事项）、`region_source`（`explicit` 用户明说 / `inferred` 从上下文补 / `missing` 缺失）、`region_items`、`region_prompt`、`region_fallback_notice`；`region_required=true` 且 `region_source=missing` 时必须反问。
5. **全国统一项不追问**：如子女教育/赡养老人等专项附加扣除的全国统一标准、增值税税率等，按全国口径直接答。
6. **检索地域不是硬过滤（2026-12-14 接口实测）**：给 `tax_search.py --service-area` 传地名后，接口仍会返回全国适用文件；**必须逐篇看「办理地域」，把「本地口径」与「全国适用」分开呈现**（JSON 里每篇带 `_region_class`，`_tax.region_stats` 给出三类计数）。答案里要让用户一眼看出哪些是本地口径、哪些是全国通用。
7. **地域参数只接受单值**（2026-12-14 统一口径）：`--service-area` 只传一个地名，**多地域请分别调用 `tax_search.py` 各一次后合并**（脚本对多值直接 `exit 2`，不内部拆分）；短名会自动归一（「北京」→「北京市」、「内蒙古」→「内蒙古自治区」）；**行政区划码（110000）、非法地名（非中文/格式不对）一律 `exit 2`**，不会静默按全国处理；`全国`/`中国`/`国家层面`等表示全国（省略字段）。
8. 接口成功判定：V2 主路须同时满足 HTTP 200 + `ret==0` + `content.code==200`；policy-data 三接口（policy-filter / policy-versions / policy-content，2026-12-25 接口调整）须 HTTP 200 + `code==200` + **`ret in (0,1)`**（旧文档写 ret=1，新实测 ret=0 同样成功；失败 `ret=-1/code=400` 仍判错）。任一不满足按接口失败处理，**不得吞成「未找到」**。
9. 回归样例在维护仓库 `tests/`（测试集不入包）：`test_region_cases.py`（有地名 4 / 无地名 4）+ `test_service_area.py`（传参形态、全国省略、多地分请求、本地/全国分类）。

## 工作流

1. 判断任务：一税种/一事项一条聚焦短 query；缺纳税人身份/年度/地域等关键变量先追问。先建运行目录 `--out ./runs/<任务>-<时间>`，跑 `scripts/question_profile.py` 落 `tax_question_profile.json`（地域/时点/税种/纳税人身份/优惠/申报期），并保存用户原话 `tax_question.txt`。
2. V2 检索并**立即落盘**（同目录 `--run` + `--output tax_search_<路名>.json`，未校验不发下一次）：
   - 税务问题默认带税务主题标签；社保细则切社保族；跨域话题（如"减税降费"）用税务族。
   - 带标签 0 条：重试一次；仍 0 → 另发无标签检索（加 `--no-auto-labels`），两次都落盘，答案里如实写"带标签本次未召回"。
3. 材料不足时换 query 措辞补搜（加分年份词收敛年度混排）；需要全文核对走 `--file`。**联网前先用 `--file "文件全名"` 做库内确认**（001 全文兜底）：命中取全文；找不到或只命中旧版才联网；"最新/2026/现行"遇库内旧版属版本敏感，必须联网核新文并写明"库内为 X 版、外部为新版"。仍无支撑时按三阶段降级：阶段二 `--search-channel webSearch`（独立落盘、不传标签），阶段三宿主 WebSearch（有工具时）→ `websearch_convert.py` → merge；外部材料按 `reference/websearch-fallback.md` 标注与限用。
4. 多路结果用 `scripts/merge_search_results.py --run` 合并（答案角标 `[n]` 用合并产物里的 `编号` 字段）；合并后跑 `scripts/source_cards.py --run` 落 `tax_source_cards.json`（地域/文件类型/来源性质/抓取状态）。
5. 按 `reference/answer-and-report.md` 写答案：结论 → 适用条件（含身份/年度/例外）→ 政策依据（全称/文号/日期/条款）→ 待确认清单。同步写 `tax_claims.json`：每条结论标明类型（direct/calculation/negative/inference/external/interpretation）、来源、地域、税种与时点；计算必须用 `calc_tax.py` 并写入输入与结果。
6. 生成报告前强制跑 `scripts/verify_claims.py --run` 与 `scripts/check_answer.py`，判据均为**"退出码 0 且输出含 [GATE-PASS]"**（零输出/报错/无标记一律不得当作通过，见「命令约定（跨平台）」）；**写结构化 selfCheck**：`tax_selfcheck.json` 五项（事实有据/角标绑定/答案一致/时效确认/无未核验断言），**五项必须齐全**（缺项/散文 → `exit 15` 不出报告），每项 `{verdict, basis, evidence}`，evidence 必须含命中本次材料的可回查要素（见规则 4.3）；未通过先改规则/答案，不输出报告。
7. 渲染（内核来自上游「溯源核验报告生成器」，整体继承不改内核）：先 `scripts/tax_report_input.py <merge产物> --run <运行目录> --output input.json` 转通用 JSON（包装内核 build_report_input：不改内核，额外清洗外部网页短标题/去站点 chrome，并给 12366 咨询答复标「可引用=false + 不可引用原因」），再 `scripts/render_trace_html.py input.json --run <运行目录> --output <短文件名>.html --config reference/trace_report.config.json --verify-file tax_verify.json --self-check-file tax_selfcheck.json` 生成单文件三页 HTML（正文／溯源核验报告／知识专库）。**两轨门禁**：结构核验或 AI 验收任一不过，脚本直接退出且不写 HTML，按 stderr 原因修正后重跑；通过则报告只呈现"已核验"。**退出码**（内核 1.0.3 起细分为可直接分支的码）：`10` 角标绑不上/无有效角标、`11` 正文依据缺摘录或不可引用、`12` AI 显式 `fail`、`13` 证据不可回查、`14` 域内核验失败或指纹失效、`15` 自检缺失或缺项。run 内重跑直接覆盖同名（交付版本编号由 deliver_outputs 在用户目录处理），交付文件名用答案标题的 8-20 字短名、不带 `_v2`/时间戳。交付用 `scripts/deliver_outputs.py --run <运行目录>`，只交付 HTML。

## 交付底线

- 两份交付：直接答案 + 一份单文件 HTML。用户明确说不要文件时才跳过。
- **文件交付只允许 HTML**：`deliver_outputs.py` 只收 `.html/.htm`；答案原文、校验 JSON 保留在运行目录备查，不作为交付文件，也不复制成 `.md` 混进 `present_files`。
- **核验缺席时只出「未核验」形态**：凭证不可用、核验脚本不可用或门禁无法补齐时，按 `reference/degraded-delivery.md` 只交付要点摘录（或带横幅的说明性 HTML）并逐条标注「未核验，仅要点摘录／需人工复核」；**不得把未核验结论当已核实**，也不得只口头说「报告已生成」。
- **交付必须逐文件列 delivered 绝对路径**：一个文件一行；**未列路径视为未交付**。
- 正文页不出现内部字段名（label_zero、validityStatus 等）与版本评价措辞；异常用用户语言（如"本次带标签未召回到结果，以下为无标签检索结果"）。
- 每个数字可溯源；找不到依据就写"未检索到直接依据，待核验"，不用模型知识补。

## 目录

`scripts/`（tax_client 接口客户端、tax_search 检索、tag_catalog 标签解析、question_profile 问题画像、source_cards 材料画像、verify_claims 结论校验、calc_tax/calc_period 计算、check_answer 措辞检查、merge/render/deliver/initialize/bootstrap/oauth/auth）｜`reference/`（按需加载文档 + policy_tags.json 标签目录 + tax_claims.example.json）。检索、画像、结论、校验与报告一律写在会话工作区的运行目录（`runs/<任务>-<时间>/`，运行期生成，见「运行目录」）。评测工具与测试集、发布检查脚本与变更记录由维护仓库保存，不入 skill 包。
