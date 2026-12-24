# 司南导航 · 在线模拟题库

一个部署在 GitHub Pages 的在线行测模拟考试站点。登录后进入 **首页模块入口**：

- **模拟套卷**：选择套卷 → 在线做题 → 计时 / 答题卡 / 交卷判分 / 解析，并支持下载原卷 PDF。
- **练字**：预留模块（当前为占位页）。

认证与找回密码邮件由 [Supabase](https://supabase.com) 提供，无需自建服务器。

## 技术栈

- Vue 3 + Vite
- Vue Router（hash 模式）
- Pinia（登录态）
- @supabase/supabase-js

## 目录结构

```
index.html                 Vite 入口
vite.config.js             base: '/mockexam/'（GitHub Pages 子路径）
public/papers/*.pdf        原卷 PDF（保持 URL 不变）
src/
  main.js                  入口：先初始化 session 再挂载路由
  App.vue                  <router-view> + 做题页背景切换 + 重置密码跳转
  router/index.js          路由与登录守卫
  lib/supabase.js          Supabase 客户端（含重置回跳检测）
  lib/paperPdf.js          「模考N期」→ PDF 映射
  stores/auth.js           登录态 / 注册 / 找回 / 改密
  views/
    AuthView.vue           登录 / 注册 / 找回
    HomeView.vue           首页：模块入口（模拟套卷 / 练字）
    PapersView.vue         二级：套卷列表
    ExamView.vue           二级：做题页
    LianziView.vue         二级：练字（占位）
    UpdatePasswordView.vue 设置新密码
  components/              PaperCard / QuestionCard / MaterialCard / AnswerSheet / ModuleCard
  composables/useMediaQuery.js
  styles/                  style.css + exam.css
scripts/import_paper.py    题库导入脚本（启禾 JSON → Supabase）
scripts/schema.sql         数据库 schema / RLS / Storage
.github/workflows/deploy.yml  构建并发布到 GitHub Pages
```

## 本地开发

```bash
npm install
npm run dev      # http://localhost:5173/mockexam/
npm run build    # 产物在 dist/
npm run preview  # 预览构建产物
```

## 政治理论 · 最新时政

登录[政治理论](https://sinandaohang.github.io/mockexam/#/analysis?subject=zzll)，在「最新时政 → 设置」查看上次检查时间。管理员点「立即更新」后，其他用户刷新列表即可看到新资料。

GitHub Pages 从独立的 Vercel 时政接口读取公开资料。服务端用 Supabase Auth 验证更新请求的身份，并将用户 ID 与生产环境中的 `AFFAIRS_ADMIN_ID` 比对。专用连接 `AFFAIRS_DB_URL` 仅需时政表的 SELECT、INSERT 和相关 schema、序列的 USAGE 权限。两个变量均在服务端配置。数据库接口不可用时展示内置资料或保留已加载的列表。

本机维护时，在项目的 `.env.local` 中配置服务端 `DATABASE_URL`，与常识题库共用 Neon 连接。运行 `npm run dev`，登录后进入「考情分析 → 政治理论 → 最新时政 → 设置」，点击「立即更新」。也可直接运行 `npm run affairs:update`。首次更新会建立独立的 `current_affairs` schema，导入内置资料。打开页面只读取数据库，点击按钮才会联网拉取。本机写入接口仅接受本机同源请求。

更新范围包括《求是》当期目录、中央全会公报、全国两会政府工作报告、新华网考察调研以及上海、湖北两地统计公报。收录目录中可识别的 2024 年以来的链接，《求是》新增文章按当期目录发布日期展示。数据表 `articles` 保存分类、标题、来源、日期和网址，按网址或同类别去空格标题去重，保留已有记录。`updates` 保存每次检查的时间、新增数及失败来源。个别来源不可用时可稍后重试。

前端随现有 Pages 工作流部署。修改线上 API 后，运行 `node scripts/stage_affairs.mjs`，进入其输出的临时目录，执行 `vercel link --project sinandaohang-affairs --yes` 并确认目标项目后执行 `vercel deploy --prod`。运行 `node --test server/affairs/*.test.mjs` 可离线检查解析、权限和接口行为。

## Supabase 配置

1. 公开的 Project URL 与 publishable/anon 密钥填在 `src/lib/supabase.js`（可放前端；**切勿**把 service_role 写进前端）。
2. **Authentication → Providers → Email**：关闭 **Confirm email**（注册后免验证）。
3. **Authentication → URL Configuration**：
   - **Site URL**：`https://sinandaohang.github.io/mockexam/`
   - **Redirect URLs** 需要包含重置密码回跳地址（本站用「应用根地址」回跳）：
     - 线上：`https://sinandaohang.github.io/mockexam/`
     - 本地：`http://localhost:5173/mockexam/`
4. （可选）配置国内 SMTP 以改善找回密码邮件送达率。

> 重置密码流程：邮件链接回到应用根地址（带 `#access_token…&type=recovery`），
> 应用检测到后自动跳到 `#/update-password` 设置新密码。

## 部署到 GitHub Pages

- 仓库 **Settings → Pages → Build and deployment → Source** 选择 **GitHub Actions**。
- 推送到 `main` 会自动触发 `.github/workflows/deploy.yml`：`npm ci && npm run build` 后发布 `dist/`。
- 若仓库名不是 `mockexam`，请同步修改 `vite.config.js` 的 `base`。
