# 启禾模考 · 在线做模拟题

一个纯静态（GitHub Pages）站点，当前只实现 **邮箱 + 密码登录 / 注册 / 找回密码**，其余功能留白。
认证与找回密码邮件由 [Supabase](https://supabase.com) 提供，无需自建服务器。

## 目录结构
```
index.html            登录 / 注册 / 找回密码 + 登录后占位页
update-password.html  点击「重置密码」邮件后设置新密码的页面
css/style.css         样式
js/config.js          Supabase 配置（需你填写）
js/auth.js            登录 / 注册 / 登出 / 找回密码逻辑
js/update-password.js 重置密码逻辑
```

## 一、Supabase 配置（约 5 分钟）
1. 用邮箱在 https://supabase.com 注册并 **新建项目**（免费）。
2. 进入 **Settings → API**，复制：
   - **Project URL**（形如 `https://xxxxxxxx.supabase.co`）
   - **anon public key**
   填入 `js/config.js` 对应的两行。
3. 进入 **Authentication → Providers → Email**，把 **「Confirm email」关闭**（这样注册后免验证、可直接登录）。
4. 进入 **Authentication → URL Configuration**：
   - **Site URL** 填：`https://sinandaohang.github.io/mockexam/`
   - **Redirect URLs** 添加：`https://sinandaohang.github.io/mockexam/update-password.html`
5. （可选）**Authentication → Emails / SMTP** 填国内邮箱（QQ/163/阿里企业邮）的 SMTP 授权码，
   可显著改善「找回密码邮件」在国内邮箱的送达率。

> `anon key` 是公开密钥，放在前端是安全的；**不要**把 `service_role` 密钥写进前端。

## 二、部署到 GitHub Pages
本仓库推到 `main` 分支后，在 **Settings → Pages** 选择 `main` 分支、`/ (root)` 目录即可。
访问地址：`https://sinandaohang.github.io/mockexam/`

## 三、本地预览
```bash
python3 -m http.server 8000
# 打开 http://localhost:8000
```
（本地测试时，找回密码邮件里的回跳地址会是 `http://localhost:8000/update-password.html`，
需要在 Supabase 的 Redirect URLs 里也加上它，或改回线上地址测试。）
