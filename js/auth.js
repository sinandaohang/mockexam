(function () {
  const $ = (s) => document.querySelector(s);

  const url = (window.SUPABASE_URL || "").trim();
  const key = (window.SUPABASE_ANON_KEY || "").trim();
  const configured =
    /^https:\/\/.+\.supabase\.co$/.test(url) && key.length > 20 && !key.includes("YOUR-ANON");

  if (!configured) {
    const w = document.getElementById("config-warning");
    if (w) {
      w.classList.remove("hidden");
      w.innerHTML = "尚未配置 Supabase：请打开 <code>js/config.js</code> 填入 Project URL 与 anon key。";
    }
    return;
  }

  // 找回密码后的回跳地址（发布到 GitHub Pages 时记得加入 Supabase 允许的 Redirect URLs）
  const baseDir = location.origin + location.pathname.replace(/[^/]*$/, "");
  const redirectTo = baseDir + "update-password.html";

  const client = window.supabase.createClient(url, key, {
    flowType: "implicit",
    auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true },
  });

  function setMsg(text, type) {
    const el = document.getElementById("auth-msg");
    if (!el) return;
    el.textContent = text || "";
    el.className = "msg" + (type ? " " + type : "");
  }

  function showAuth() {
    $("#auth-view")?.classList.remove("hidden");
    $("#app-view")?.classList.add("hidden");
  }
  function showApp(user) {
    $("#auth-view")?.classList.add("hidden");
    const app = $("#app-view");
    if (!app) return;
    app.classList.remove("hidden");
    const em = $("#user-email");
    if (em) em.textContent = (user && user.email) || "";
  }

  // 三个面板切换
  const panes = { login: $("#login-form"), signup: $("#signup-form"), forgot: $("#forgot-form") };
  const tabs = document.querySelectorAll(".tab");
  function showPane(name) {
    ["login", "signup", "forgot"].forEach((n) => panes[n]?.classList.toggle("active", n === name));
    tabs.forEach((t) => t.classList.toggle("active", t.dataset.tab === name));
    setMsg("");
  }
  tabs.forEach((t) => t.addEventListener("click", () => showPane(t.dataset.tab)));
  $("#to-forgot")?.addEventListener("click", () => showPane("forgot"));
  $("#back-login")?.addEventListener("click", () => showPane("login"));

  // 登录
  $("#login-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = e.target;
    setMsg("登录中…");
    const { error } = await client.auth.signInWithPassword({
      email: f.email.value.trim(),
      password: f.password.value,
    });
    if (error) setMsg(translate(error.message), "error");
    else setMsg("");
  });

  // 注册（关闭 Confirm email 后可直接登录）
  $("#signup-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = e.target;
    if ((f.password.value || "").length < 6) {
      setMsg("密码至少 6 位", "error");
      return;
    }
    setMsg("注册中…");
    const { data, error } = await client.auth.signUp({
      email: f.email.value.trim(),
      password: f.password.value,
    });
    if (error) {
      setMsg(translate(error.message), "error");
      return;
    }
    if (data.session) setMsg("注册成功，已登录", "ok");
    else setMsg("注册成功，请查收邮件完成验证后再登录。", "ok");
  });

  // 找回密码
  $("#forgot-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = e.target;
    setMsg("发送中…");
    const { error } = await client.auth.resetPasswordForEmail(f.email.value.trim(), { redirectTo });
    if (error) setMsg(translate(error.message), "error");
    else setMsg("重置邮件已发送，请到邮箱查收（含垃圾箱）。", "ok");
  });

  // 退出登录
  $("#logout-btn")?.addEventListener("click", async () => {
    await client.auth.signOut();
  });

  // 登录态
  client.auth.getSession().then(({ data }) => {
    if (data.session && data.session.user) showApp(data.session.user);
    else showAuth();
  });
  client.auth.onAuthStateChange((_evt, session) => {
    if (session && session.user) showApp(session.user);
    else showAuth();
  });

  function translate(m) {
    if (!m) return "操作失败";
    const pairs = [
      ["Invalid login credentials", "邮箱或密码错误"],
      ["Email not confirmed", "邮箱未验证（请在 Supabase 关闭 Confirm email）"],
      ["User already registered", "该邮箱已注册"],
      ["Password should be at least", "密码至少 6 位"],
      ["Unable to validate email address", "邮箱格式不正确"],
      ["Email rate limit exceeded", "发送过于频繁，请稍后再试"],
    ];
    for (const [k, v] of pairs) if (m.includes(k)) return v;
    return m;
  }
})();
