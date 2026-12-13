# WafaHome 双域名自动同步 · 部署适配

**站点分工**：`wafahomedecor.com` 对应 ChatGPT Sites（海外），`wafa.ltd` 对应腾讯云（国内）；`wafacrafts.com` 是待配置的品牌跳转域名。两站共享现有业务 API，不复制 PostgreSQL、简道云资料、客户数据或客户登录令牌。

## 本分支已准备

- `.github/workflows/wafahome-site-sync.yml`：当 `sites-published` 分支的 `published/current/**` 更新时触发；先核验再部署。
- `deploy/check_release.py`：按现有 **WafaHome-Sync** 工具的输出格式，校验部署记录、Sites 项目 ID、版本、摘要和关键业务页面。第 5 版演示来源会被拒绝。
- `deploy/ship.sh`：SSH + rsync 上传到**独立发布目录**，远端校验 SHA256，使用软链接原子切换；若线上实际页面与发布包不一致，则自动回滚。不会修改 Caddy 或任何 ERP、目录 API。
- `workflow_dispatch`：用于对上传的发布包运行只读校验，不直接触发生产部署。

## 仍未打通的上游触发（关键）

OpenAI Sites 官方文档介绍了用 Codex 导出源码及保存/部署版本，但**没有承诺一个可订阅的发布成功 webhook**。因此，单独在 ChatGPT Sites 页面点击发布，目前不会自动触发此 GitHub 工作流。

预期的“完整自动模式”必须通过一个经授权的 Sites 发布适配器实现：Codex/Work 在 Sites 发布成功后获取**该次成功部署的项目 ID、部署 ID、版本号和源码提交**，用相同提交产出纯静态正式发布包，经现有 `WafaHome-Sync/sync.py` 核验，并把 `published/current/` 推送到此仓库的 `sites-published` 分支。GitHub Actions 随即自动更新腾讯云。必须验证适配器真的在每次发布后运行，并防止重复/乱序部署；没有这个步骤不能宣称“发布即同步已上线”。**不要将公开网站抓取结果当成完整源码镜像。**

目前可用的华发 Sites 第 5 版仍包含演示库存和模拟询价，自动发布规则明确禁止直接上线这一版。

## 腾讯云一次性准备（全部完成前请勿推送正式发布包）

1. 在已确认的云机上设定一个独立目录（示例 `/srv/wafahome-site`），先备份现有 Caddy 配置、站点文件和回退路径。
2. 对照此前交付的 `paths.caddy.example`，只将核对过的静态 GET/HEAD 路由指向独立目录的 `current/public`。不能覆盖 `/catalog/api/`、库存 8012、登录、员工、询盘、原图片、ERP、OAuth 等路径。
3. 在**同源预发布域名**核对中文/英文页面、商品登录、询价、价格权限、静态资源、站点地图以及 Caddy 配置有效性；大陆电信/联通/移动与海外分别验证。保留一个已核验的初始版本和 `current` 软链接。
4. 仅在路由及回退路径验证成功后，由运维创建独立目录的 `.route-verified` 标记。缺少标记或已有 `current` 链接时，自动发布会拒绝执行。

在 GitHub 的 `tencent-production` Environment 中设置（**不要上传或在对话里发送密钥**）：

| 配置名称 | 类型 | 用途 |
| --- | --- | --- |
| `TENCENT_SSH_HOST` | Secret | 已确认的腾讯云主机地址 |
| `TENCENT_SSH_USER` | Secret | 权限受限的部署用户 |
| `TENCENT_SSH_PRIVATE_KEY` | Secret | 仅用于部署目录的 SSH 私钥 |
| `TENCENT_SSH_KNOWN_HOSTS` | Secret | 独立渠道核实的服务器 SSH 主机公钥 |
| `TENCENT_DEPLOY_ROOT` | Variable | 示例 `/srv/wafahome-site`；仅允许 `/srv/wafahome-*` |

GitHub 仓库 `wafahome/wafaltd` **目前是公开仓库**，只能放公开营销静态文件与无凭据的工具；严禁加入私钥、ERP 凭据、员工资源、客户资料或内部配置。如果准备将源码也放入仓库，应先决定是否需要改为私有仓库。

## 发布检查说明

`published/current` 使用原双站同步工具的四项输出：`public/`、`release.json`、`SHA256SUMS` 和 `paths.caddy.example`。发布到 GitHub 前，必须由可信发布流程生成成功部署回执。校验脚本验证回执的结构与静态输出，但无法独立查询 Sites 服务端来鉴别回执真伪。

每次成功的发布包更新后，将分支 `sites-published` 的 `published/current` 原子替换并提交。主分支合并此 PR 后，发布适配器才能开始推送到该分支。正式环境的 SSH、Caddy 路由以及真实 API 联调在本 PR 中**均未实施**。
