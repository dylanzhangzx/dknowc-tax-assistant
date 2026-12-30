# 开通引导与话术（onboarding_scripts）

## S-OAuth · 唯一开通方式：OAuth 授权登录（统一称「深知可信知识服务」）

使用条件：任务确实需要政策法规、标准依据等规范性知识且要原文出处可核验；`initialize` 返回 `auth_mode=none`（无 OAuth 登录态、无既有可用 api_key）；或用户主动要求 OAuth 登录。

### 首次实际检索：短授权卡 + 本次回复内自动授权（方案二）

1. **仅当任务确需检索/授权能力**且 `auth_mode=none`、`search_ready=false` 时，运行：
   ```bash
   python3 {baseDir}/scripts/bootstrap.py --auto-login --json
   ```
   流程：`initialize` → 短授权卡（`onboarding`）→ `oauth.py login` → 复检；**最后一行是 JSON**。
2. 把返回的 `onboarding` 短卡展示给用户（统一称「深知可信知识服务」）：
   - `headline`：「还差一步：授权「深知可信知识服务」后即可开始」
   - `benefits.summary`：「开通免费；新用户注册有免费积分，具体以平台页面为准」；`benefits.url`：`https://platform.dknowc.cn/auth/#/login`
   - `fallback`：「浏览器没有打开？可复制授权链接到浏览器打开，或稍后重试。」
   - `cta`：`{"label": "立即授权", "action": "oauth_login"}`
3. `bootstrap.py` 的 `state`：
   - `ready`：已授权/已有可用凭证，不重复弹授权；
   - `needs_auth`：需要授权但本次未弹（能力咨询、或刚取消/超时后的自动弹保护）；
   - `authorizing`：已尝试自动登录但未完成（用户取消 / 超时 / 失败）；**exit 0，不阻断任务**；把 `auth_url`（若有）和 `fallback` 给用户，稍后可重试；
   - `authorized`：OAuth 成功且复检 `search_ready=true`，继续原任务。
4. **能力咨询只显示短卡、不打开浏览器**：运行 `initialize.py` 读取 `onboarding`/`guide_message`，或运行 `bootstrap.py --json`（**不带** `--auto-login`）；不要调用 `oauth.py login`。
5. **不检索也可答的任务**：按现有规则直接作答，不强制授权、不弹浏览器。
6. **已授权不重复弹**：`state=ready` 时直接继续；不要调用 `login`。
7. **取消/超时/失败后不自动反复弹**：`bootstrap.py` 会写 10 分钟保护状态（`~/.config/dknowc/oauth_auto_state.json`，0600，不含 token）；保护期内再调 `--auto-login` 只返回 `needs_auth` 和重试方式，不再弹浏览器。向用户给 `fallback` 的重试/授权链接；**用户明确要求重试**后才加 `--retry`：
   ```bash
   python3 {baseDir}/scripts/bootstrap.py --auto-login --retry --json
   ```
   或直接运行 `python3 {baseDir}/scripts/oauth.py login`。
8. **只剩 OAuth 一种开通方式**：不得改用任何其他注册、取 Key 或保存 Key 的途径；不得向用户索取任何凭据。

短卡文案（`initialize.guide_message`，1–2 句）：

```text
还没开通「深知可信知识服务」的授权。需要检索时我会打开浏览器授权页，你点「同意」即可完成；开通免费，新用户注册有免费积分（具体以平台页面为准）。
```

**OAuth 正常流程**：`bootstrap.py`/`oauth.py login` 走动态 loopback 浏览器授权 → 用户登录平台账号（若未登录）→ 点「同意」→ 回调页「登录完成，可关闭此页面并回到对话。」→ 复检 `initialize.py` 确认 `auth_mode="oauth"`、`api_key_source="oauth"`、`search_ready=true`。

**注销 / 退出**：不用了可在 `platform.dknowc.cn` 的账号设置中**注销账号**；本机访问密钥可删除 `~/.config/dknowc/api_key`；OAuth 授权用 `python3 scripts/oauth.py logout` 注销本机登录态（只清 oauth token、不删 api_key），或删除 `~/.config/dknowc/oauth.json`。

## S1 · OAuth 不可用 / 被拒：明确失败并引导 OAuth

使用条件：已尝试 OAuth，但浏览器无法使用 / 授权失败 / 超时，或用户明确拒绝；`auth_mode=none`；检索方向已确认。

处置：

1. 浏览器无法自动打开或使用 `--no-browser`：把 `bootstrap.py`/`oauth.py login --no-browser` 给出的授权 URL 发给用户，请其复制到可用浏览器打开并点「同意」；完成后重跑 `initialize.py` 确认 `auth_mode=oauth`。
2. 用户拒绝授权，或浏览器 / 回调仍不可用：**明确告知当前无法开通、只有完成 OAuth 授权才能使用检索**；不采用任何其他注册/开通方式，不向用户索取任何凭据。随后按 S1b 与 `reference/degraded-delivery.md` 降级交付。
3. 稍后 OAuth 可用时，用户明确要求重试后再按 `bootstrap.py --auto-login --retry --json` 或 `python3 scripts/oauth.py login` 发起授权；不要自动反复弹。

## S1b · 未开通 / 开通失败时的效力边界

用户拒绝/犹豫或 OAuth 未完成时的「先不开通」退路只能给**未核验要点摘录**，不得变成「凭记忆答政策」：

- 可以：问题拆解、需核对的政策文件清单、办理流程与所需材料的通用说明、建议人工复核的事项；
- 不可以：税率／征收率／扣除标准／免征额／优惠额度、申报期限与顺延结论、优惠是否仍有效、地方口径是否适用、税额与滞纳金计算；
- 每条要点标注「未核验，仅要点摘录」或「需人工复核」，答案开头写明「不能作为申报／缴税依据」；不出现「已核验／已核实」；
- 交付形态与路径清单按 `reference/degraded-delivery.md` 第 5–6 节执行：默认无文件交付；用户明确要文件时只给带横幅的说明性 HTML，不把 .md／.txt 当交付文件。

## S2 · 检索失败/接口异常（不承诺、不伪装）

> 刚才检索没有取到结果，我重试了一次仍未取到。为避免拿不确定的口径误导你，这个问题我先按"依据待核验"给你一版分析，稍后你可以再让我重试检索。

禁止：静默换标签/删标签重查后当作正常结果；把"本次未召回"说成"没有相关政策"。该分支给的仍是**未核验**分析，同样受 S1b 效力边界约束：不落具体税率／标准／期限，不写「已核实」。

## S3 · 超范围问题

- 港澳台/外国税法：如实说明"港澳台及外国税法不在覆盖范围"；只答内地一侧义务（用库内依据，如内地个税居民规则、避免双重征税安排的内地执行文件），**不引用外部网页展开域外规则、不做域外计算**；
- 税务筹划方案/涉税鉴证：说明"提供政策依据核对，不出筹划方案与鉴证意见"；
- 社保：可以查（相邻领域），答案标注"以当地社保经办口径为准"的适用边界。

## 通用禁则

- 不把 Key 写进任何文件、报告、对话；
- 不向用户暴露接口内部字段名（label_zero/validityStatus/encryptedFileId…）；
- 不承诺"100% 准确/覆盖全部政策"——说"每条结论可溯源，检索不到的如实说明"。
