# WafaHome 海外站 v5 离线适配记录 · 2026-12-13

本记录仅描述从此前已交付的 **WafaHome 第 5 版正式静态候选** 在本地导出的 **Phase 1 海外营销 + 国内业务服务跳转** 包，绝非已经修改线上 ChatGPT Site、自动同步已生效或已经部署腾讯云的证明。

## 检查结果

- 转换源：`WafaHome_双语产品中心_20261213.zip` → `WafaHome/public/`。
- SEO 主域名：`https://wafahomedecor.com`；所有 84 个页面的 canonical、Open Graph URL、hreflang 已在候选包中调整，网站地图更新为 78 条链接。
- 原官网 8 个产品中心动态入口改成明确的官方采购目录/库存/询价跳转；6 个仅用于跳转的页面设置 `noindex,follow`，并从网站地图去除（原 quote-list 本就未收录）。
- 原海外站 4 个使用 `/catalog/api/inquiries` 的询价表单改为明确跳转到 `https://www.wafa.ltd/{lang}/wholesale/quote/`，移除当前域名的表单提交逻辑。
- 移除仅供旧站动态目录使用的前端脚本引用；不会从 Sites 站点发送 AJAX 请求到不存在的同源 `/catalog/api/`。
- SKU 跳转仅允许 `^[A-Z0-9][A-Z0-9._-]{0,79}$`；通过正常 SKU、缺少 URL 查询参数、繁体语言、恶意 SKU、附带邮箱/数量/令牌等多组 Node VM 测试。不会转移私人字段。
- 交付包共有 134 个网站静态文件，静态验证发现 0 个缺失本地资源；98 处跨域业务链接均明确指向公司既有 wafa.ltd 业务站；SHA256SUMS 文件清单摘要：`f6e791217e796935e4135ef0d34b1fd6d97f874dbe079f408fbc1f3c8f2729e6`。
- 包括转换工具 `prepare_overseas_snapshot.py`、验证工具 `verify_overseas.py`、待发布网页，以及操作说明，用户可在本次对话中下载 `WafaHome_海外域名适配_待发布_20261213.zip`。

## 不能宣称完成的事项

1. 当前对话没有能够直接修改和发布用户现有 ChatGPT Sites 项目的工具。这一份是独立候选，需要在拥有该项目编辑权限的 Work/Codex 环境内审查和应用；不能把候选包直接解压替换正在服务的线上站点。
2. DNS/HTTPS 和海外客户实际访问未能独立验证；本次容器没有外部 DNS，网页检索也无法获取正式域名页面，不能推断已经成功或失败。
3. 真实登录、询盘提交、PDF/Excel 下载、库存数据时效与权限没有进行在线交易联调；本版本明确将这些功能保留在既有 wafa.ltd 业务站，不等同于海外同源 API 已接通。
4. GitHub PR #1 仍为 Draft，下游部署代码尚未启用；官方 Sites UI 单独点击“发布”仍不会触发 Github 自动同步（缺少官方发布事件到 GitHub 的完整接入）。
5. 腾讯云正式 Caddy、业务 API、ERP、数据库、生产部署开关与 DNS **都没有修改**。

## 推荐真实联调顺序

先在 Sites 编辑环境试用本地候选、逐页比对外观及配图；继而访问国外网络确认海外域名 HTTPS、静态资源和业务跳转；使用测试账号核对 wafa.ltd 的库存、询盘、导出和权限；最终在可信发布流程中取得官方 Sites 成功部署回执、同版本完整静态源码，在同源预发布环境执行腾讯云路由及回滚验证，再打开生产自动同步开关。

正式全球同源体验（无需跳往 wafa.ltd）属于 Phase 2，需要在 Sites 的受信任服务端实现可审计 API 代理或采用现有云端同源前端，不能仅修改 JavaScript 的域名白名单。

## 迭代修复

在离线回归中还发现，当询价页面没有 `sku` URL 参数时，初版跳转脚本会提前返回，导致详情页中的 `data-quote-sku` 无法跳转。已修复并重做完整包。与候选版相同的 `overseas-handoff.js` 已提交至本 PR 的 `deploy/static/`，相关回归测试在 `deploy/tests/overseas_handoff.test.cjs`，并接入 CI。更新后的用户交付 ZIP 的 SHA256 为 `745f8641acf22ffcc7266f8cf7d839fdf8a83c86aad38512ded7196e4dbf3b24`。
