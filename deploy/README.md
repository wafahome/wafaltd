# 华发 WafaHome 双站同步｜第二阶段

目标：海外 `wafahomedecor.com` 托管 ChatGPT Sites；中国大陆 `wafa.ltd` 使用腾讯云的现有 Caddy/库存/ERP 链路。备用 `wafacrafts.com` 暂不调整。

**重要结论：当前准备的是下游自动发布机制，尚未接上 Sites 原生“发布成功”事件，也尚未启用腾讯云生产部署。** OpenAI 公共帮助文档说明可以由 Codex 导出 Sites 源码，但没有提供可直接使用的 Sites 发布 Webhook。若用户在 Sites 页面**单独点击发布**，本仓库当前不会知道这次发布。不要把此工具描述成已完成的端到端自动同步。

## 核心设计

发布过程分为三个步骤：

1. **可信上游，尚需联调**：由具有 Sites 发布权限的 Codex/Work 流程发布网站，并从官方 Sites 工具读取同一次成功部署的项目 ID、部署 ID、版本 ID、版本号和源码提交；导出该提交对应的完整静态构建。没有官方成功记录不得制作正式回执，不能用网页抓取结果假装源码。
2. **GitHub 发布分支**：调用现有 `WafaHome-Sync/sync.py` 产出 `public/`、`release.json`、`SHA256SUMS`、`paths.caddy.example`。完成静态和业务接口验证后，作为独立提交放入 `wafahome/wafaltd` 的 `sites-published` 分支 `published/current/`。之后从**独立主分支工具目录**执行 `python3 "$TOOLING/deploy/dispatch_published.py" --repo "$PUBLISHED_REPO" --send`，用 `gh` 登录态发出 `wafahome_sites_published` 事件；该程序**不能替代第 1 步**。正式调用之前必须先用不带 `--send` 的只读演练。
3. **腾讯云自动同步**：主分支的 GitHub Actions 在 `repository_dispatch` 到达后，读取特定 SHA 的发布分支提交，复核分支归属、Sites 回执字段、文件 SHA256、危险内容、业务入口和正式版本号。检查通过且仓库变量 `WAFA_DEPLOY_ENABLED=true` 时，才用受限 SSH 部署到独立目录；原子切换、核对线上文件实际字节，失败自动回退；拒绝版本倒退和同版本不同内容。

**为何不只监听分支 Push？** GitHub 的 Push 工作流依赖工作流文件存在于对应分支；初始配置可能不在 `sites-published` 分支。另外 GitHub `GITHUB_TOKEN` 推送后不一定会再触发 Push 工作流。改用由可信发布方主动发出的 `repository_dispatch` 可以让主分支作为唯一受信任的脚本执行源。此做法的前提仍然是第 1 步的发布方能够自动完成导出、提交和通知。

## 已实现（草稿 PR）

- `.github/workflows/wafahome-site-sync.yml`：仅支持 `repository_dispatch`；`tooling/` 取自主分支；`candidate/` 固定为通知指定的不可变 Git SHA；未设置仓库 `WAFA_DEPLOY_ENABLED` 时**不连接腾讯云**。
- `deploy/check_dispatch.py`：校验发布通知的类型和字段，与发布包的项目号、部署号、版本号一致。
- `deploy/check_release.py`：严格校验静态生产包，并拒绝第 5 版及更早的演示源。
- `deploy/dispatch_published.py`：在可信发布流程结束后，验证本地 `sites-published` 分支工作区干净、GitHub 远端归属和发布包，并检查远端当前 SHA 与本地 SHA 完全一致，然后使用 `gh api` 发出通知。默认只读演练，`--send` 才会外发。
- `deploy/ship.sh`：受限独立目录、固定主机公钥、远端摘要核对、原子切换、线上字节核验和回滚。旧版本或同版本不同文件被阻止。
- `deploy/tests/`：测试正常和错误的模拟通知；测试静态发布拦截逻辑。模拟通过**不代表** Sites 与腾讯云已联通。

## 一次性上线条件（缺一不可）

1. 在 Sites 设置中绑定 `wafahomedecor.com`，根据 Sites 实际显示的 DNS/TXT 记录设置解析，不能臆造 CNAME 值。完成 HTTPS、海外用户访客访问验证。保留 `wafa.hk` 既有邮箱及其他业务 DNS。
2. 将原第 5 版演示数据替换为真实公开数据和同源 API 适配。当前 `assets/wafa/wholesale/catalog-bridge.js` 与 `stock-center.js` 明确只认可 `wafa.ltd` 和 `www.wafa.ltd` 的 `location.origin`；在 `wafahomedecor.com` 上直接复制页面，真实目录、库存和询价不会自动工作。必须在 Sites 源代码中实现受审查的海外 API 接入方案（同源代理或需要登录时整体跳转至国内业务域名），并测试授权、缓存及跨域；不能简单将域名加入白名单就认为数据库已连通。原有 SKU、公开产品图片、询价去重和价格权限须回归检查。国内营销页目前为英文与繁中两套，简中官网内容如需统一，应另行完整补齐。
3. 对 `wafa.ltd` 正式站和云端 Caddy 路由做备份，预发布验证后仅把**明确的静态 GET/HEAD 页面**映射至独立发布目录（示例 `/srv/wafahome-site/current/public`）。保留 `/catalog/api/`、库存服务、客户登录、订单、OAuth、员工、PMM、ERP 的现有路由。服务端确认可回退后才创建 `.route-verified` 标记；缺少该标记发布脚本拒绝部署。
4. 完成腾讯云部署账号权限隔离，GitHub 仓库的 `tencent-production` Environment 设置 `TENCENT_SSH_HOST`、`TENCENT_SSH_USER`、`TENCENT_SSH_PRIVATE_KEY`、`TENCENT_SSH_KNOWN_HOSTS` 四个 Secrets，和 `TENCENT_DEPLOY_ROOT` Variable。SSH 主机公钥必须经独立渠道核验；所有凭据只能在 GitHub Secret 设置或服务器侧输入，**不可在 ChatGPT 聊天/仓库提交明文**。
5. 第一次端到端测试需确认：从 Sites 发布成功→源码导出→特定 Git SHA→dispatch→CI→腾讯云静态路径→生产页面实测→回退。再核对中国大陆移动/联通/电信与海外访问，测试登录、询价、价格、库存、目录 PDF/Excel、主站语言与规范网址。
6. 通过验收后在 GitHub **仓库级**变量设置 `WAFA_DEPLOY_ENABLED=true`。不需要给 Environment 添加每次必须人工批准的规则，否则就不再是全自动。自动部署不得涉及 ERP 或数据库迁移。

## 关键安全边界

`wafahome/wafaltd` 目前是公开 GitHub 仓库。这里只能放公开营销网站静态构建和无凭据代码，不得上传内部数据、完整 SKU 价格权限、客户记录、原图、环境变量或历史备份。上线前应审查全部生成资源与公开访问边界，必要时将网站构建仓库转为私有。

当前发布回执的检查是**格式与内部一致性检查**，不是直接向 OpenAI Sites 验证成功的证明。这个信任边界须由第 1 步的授权发布程序补足。Sites 网页编辑器的人工“发布”动作尚不能可靠触发本仓库，除非以后获得官方事件订阅机制，或将正式发布操作统一交给可运行完整工作流的 Codex/Work 流程。

## 使用示例（在受信任的发布环境，非本聊天）

完成 Sites 发布且已经取得同版本可信成功回执后：
```sh
python3 WafaHome-Sync/sync.py --repo "$SITES_SOURCE_REPO" --source "$WAFA_PUBLIC_BUILD_SOURCE" --receipt "$SITES_SUCCESS_RECEIPT" --out "$UNIQUE_RELEASE_OUTPUT"
# 对生成文件执行原有静态测试，并将发布包提交、推送至 sites-published 分支的 published/current/
python3 "$TOOLING/deploy/dispatch_published.py" --repo "$WAFA_GITHUB_CHECKOUT"     # 只读预检
python3 "$TOOLING/deploy/dispatch_published.py" --repo "$WAFA_GITHUB_CHECKOUT" --send
```

**当前状态**：PR 保持 Draft；未绑定新域名、未操作腾讯云正式 Caddy、未更改产品目录 API、未推送生产发布包、未开通生产 Secrets 或部署开关。不能宣称“自动同步已启用”。


## 新域名绑定后检查（2026-12-13）

用户已报告 `wafahomedecor.com` 绑定到其 WafaHome ChatGPT Site。现有运行环境无法独立确认该域名的 DNS / HTTPS 及 Sites 控制台状态，暂不把“已报告绑定”当作“跨地域访问验收通过”。

使用最新 Site 导出的 `public/` 目录执行：

```sh
python3 deploy/audit_overseas.py /path/to/exported-site/public
```

报告会检出旧版前端仍只许可 `wafa.ltd` 的正式库存/目录脚本、旧域名规范链接、演示资源等问题；**静态扫描不能完成需实际登录、询盘及 HTTPS 的人工在线验证。**

原第 5 版静态源码包的独立审计记录参见 `deploy/OVERSEAS_DOMAIN_AUDIT_20261213.md`。该版 136 个静态文件中尚未使用新海外域名，89 个文件包含 `www.wafa.ltd` 引用，不能对其中的导航/登录/询盘/SEO 地址执行无差别替换。

启用生产自动同步之前，必须获得 Sites 发布后的可信版本来源、海外站业务 API 适配、生产 Caddy 原站备份及回退通道，并确认 GitHub Secret 与部署开关按上线顺序完成。保持 PR Draft。
