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
    document.body.classList.remove("mode-app");
    $("#auth-view")?.classList.remove("hidden");
    $("#app-view")?.classList.add("hidden");
  }
  function showApp(user) {
    document.body.classList.add("mode-app");
    $("#auth-view")?.classList.add("hidden");
    const app = $("#app-view");
    if (!app) return;
    app.classList.remove("hidden");
    const em = $("#user-email");
    if (em) em.textContent = (user && user.email) || "";
    loadPapers();
  }

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"]/g, (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  }
  function paperDone(id) {
    try {
      const r = JSON.parse(localStorage.getItem("mockexam_exam_" + id) || "null");
      return !!(r && r.submitted);
    } catch (e) { return false; }
  }
  // 题目 PDF（原卷）：按“模考N期”映射到 papers/ 下的文件
  const PAPER_PDF = {
    2: "papers/mockexam-2.pdf",
    3: "papers/mockexam-3.pdf",
    4: "papers/mockexam-4.pdf",
    5: "papers/mockexam-5.pdf",
  };
  const DL_SVG =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>';
  function paperPdf(title) {
    const m = String(title || "").match(/模考\s*([2-9])\s*期/);
    return m ? PAPER_PDF[m[1]] || null : null;
  }

  let papersLoaded = false;
  async function loadPapers() {
    const list = document.getElementById("paper-list");
    if (!list || papersLoaded) return;
    papersLoaded = true;
    list.innerHTML = '<div class="loading">加载中…</div>';
    const { data, error } = await client
      .from("papers")
      .select("id,source_paper_id,title,year,region,total_questions,duration_minutes")
      .eq("status", "published")
      .order("source_paper_id", { ascending: false });
    if (error) {
      papersLoaded = false;
      list.innerHTML = '<div class="empty">加载失败：' + esc(error.message) + "</div>";
      return;
    }
    if (!data.length) { list.innerHTML = '<div class="empty">暂无套卷</div>'; return; }
    list.innerHTML = data.map((p) => {
      const done = paperDone(p.id);
      const pdf = paperPdf(p.title);
      const dl = pdf
        ? `<a class="paper-dl" href="${pdf}" download="${esc(p.title)}.pdf" title="下载试卷 PDF" aria-label="下载试卷 PDF">${DL_SVG}</a>`
        : "";
      return `<div class="paper-card" data-id="${p.id}">
        <div class="paper-card-top">
          <div class="paper-name">${esc(p.title)}</div>
          <div class="paper-side">
            <span class="paper-tag${done ? " done" : ""}">${done ? "已做" : "未做"}</span>
            ${dl}
          </div>
        </div>
        <div class="paper-meta">
          ${p.region ? `<span>${esc(p.region)}</span>` : ""}
          <span>${p.total_questions || "-"} 题</span>
          <span>${p.duration_minutes || "-"} 分钟</span>
        </div>
        <div class="paper-cta">${done ? "查看解析" : "开始做题"} ›</div>
      </div>`;
    }).join("");
    list.querySelectorAll(".paper-card").forEach((el) => {
      el.addEventListener("click", () => {
        location.href = "exam.html?paper=" + encodeURIComponent(el.dataset.id);
      });
    });
    list.querySelectorAll(".paper-dl").forEach((a) => {
      a.addEventListener("click", (e) => e.stopPropagation());
    });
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
