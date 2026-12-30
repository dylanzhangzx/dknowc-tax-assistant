# 深知税务助手

> 版本 v1.1.1（2026-12-29，内核 1.0.11）｜中国大陆税务领域的可信政策检索与问答 Skill

**入口**：`SKILL.md`（路由与底线规则）→ 按需读 `reference/` 下各文档。

## 安装

```bash
npx -y skills add dylanzhangzx/dknowc-tax-assistant -g --all
```

装好后在 Agent 中即可调用 `/dknowc-tax-assistant`（也可只装本项目：去掉 `-g --all`）。
按需指定要装的 skill：`--skill dknowc-tax-assistant`；更新到最新版：`npx skills update`。

## 快速开始

```bash
python3 scripts/initialize.py          # 凭证与环境检查
python3 scripts/oauth.py login         # OAuth 授权登录（新用户唯一开通方式；浏览器点「同意」）
python3 scripts/tax_search.py --query "增值税 小规模纳税人 免征增值税 月销售额 标准 2023" \
  --policy-labels "政策/主题标签/财政、金融、审计/税务" \
  --out ./runs/demo-$(date +%Y%m%d-%H%M%S) --output tax_search.json
```

## 鉴权（1.1.0 起：OAuth 优先）

- 新用户默认 **OAuth 授权登录**（统一称「深知可信知识服务」）：仅当任务确需检索/授权能力且 `auth_mode=none` 时，在本次回复内运行 `python3 scripts/bootstrap.py --auto-login --json`（initialize → 短授权卡 `onboarding` → OAuth 登录 → 复检）；取消/超时/失败 exit 0 不阻断，能力咨询只显示短卡不弹浏览器，已授权不重复弹，取消/超时后不自动反复弹（用户明确要求重试才加 `--retry`）。授权后 token 存 `~/.config/dknowc/oauth.json`（0600；同 client `dknowc-skill-oauth` 的多 Skill 共用，一次登录全通用）。
- **新用户只用 OAuth 注册/开通**，不提供其他注册入口；OAuth 不可用或被拒时明确失败并引导 OAuth。既有老用户 **API Key 仅作兼容，不删 Key**：`DKNOWC_API_KEY` 环境变量 → `~/.config/dknowc/api_key` 仍可用。
- `--auth-mode auto|oauth|api-key`（`tax_search.py` / `initialize.py`，默认 auto）；auto 顺序：`DKNOWC_API_KEY` 环境变量 → OAuth → 本机 api_key → none。
- `oauth.py status|refresh|logout`；`logout` 只清 oauth token、不删 api_key。
- 注销：在 `platform.dknowc.cn` 账号设置中注销账号；删除本机访问密钥 `~/.config/dknowc/api_key`；OAuth 授权可用 `python3 scripts/oauth.py logout` 注销本机登录态（或删 `~/.config/dknowc/oauth.json`）。

## 结构

```
SKILL.md                 路由 + 底线（约 100 行）
scripts/
  tax_client.py          五接口客户端（可信搜索 V2 主路 + 政策数据四接口）
  tax_search.py          检索：--query（V2 主路）/ --file（全文兜底，不切条）
  tag_catalog.py         标签短名→完整路径解析、返回标签校验
  question_profile.py    问题画像（地域/时点/税种/纳税人身份/优惠/申报期）
  source_cards.py        材料画像（地域/文件类型/来源性质/抓取状态）
  calc_tax.py            滞纳金/税额/价税分离/减免额计算
  calc_period.py         日期区间与利息计算
  verify_claims.py       结论图通用校验（交付前闸门，写摘要绑定）
  run_dir.py             运行目录管理（--out/--run；拒绝写入 Skill 安装目录）
  path_guard.py          读写路径守卫（输入可读任意处，输出拒绝 Skill 目录）
  render_trace_html.py / build_report_input.py / trust_digest.py /
  run_paths.py / chart_embed.py   渲染内核（上游「溯源核验报告生成器」整体继承，不改内核）
  check_answer.py        措辞检查（税务版）
  web_clean.py           外部网页标题/正文清洗 + 12366 咨询答复识别（仅参考、不可作正文依据）
  tax_report_input.py    渲染前通用 JSON 包装（内核 build_report_input + 外部清洗/不可引用原因）
  merge_search_results.py / render_trace_html.py / deliver_outputs.py
  initialize.py / bootstrap.py / api_key.py / attribution.py
  oauth.py / auth.py     OAuth 登录（固定 client、PKCE S256、动态 loopback）与鉴权分流
reference/               retrieval-v2（检索前必读）/ retrieval-policy / tags /
                         answer-and-report / capability-layer / troubleshooting /
                         onboarding_scripts / policy_tags.json / tax_claims.example.json
（运行目录）             会话工作区 runs/<任务>-<时间>/：检索、画像、结论、校验与 HTML 报告，运行期生成

评测工具（run_tax_eval.py）与测试集（12 题 questions.jsonl、逐题结果）由维护仓库保存，不入 skill 包。
```

## 硬约束（详见 SKILL.md）

- 第一次检索必须是 V2 `--query`；没读过 `reference/retrieval-v2.md` 不得调用任何检索。
- 标签传完整路径；带标签 0 条不静默降级。
- 答案写适用年度；引用按"文件全称+文号+发布日期"锁定版本。
- 所有产物只写会话工作区的运行目录（`--out` 新建 / `--run` 续跑），不写 Skill 安装目录，重复运行不覆盖。
- 报告核验只有「已核验 / 核验未通过」两档；核验记录绑定答案与材料摘要，改动后自动失效；软提醒不改结论。
- 仅中国大陆税务；社保为相邻领域、单独标签族。
- 凭证不进对话与日志；OAuth 登录态 `oauth.json` 与既有 api_key 均 0600；本机只写 OAuth 登录态及锁文件、版本自检缓存与 input-capture 状态文件，不提供任何非 OAuth 的注册或 Key 落盘链路。

## 测试证据

测试记录与原始证据由维护仓库保存（不入 skill 包）：最小验证记录、12 题 A/B 测试报告、WorkBuddy 10 题实测记录与 74 份原始检索 JSON。
