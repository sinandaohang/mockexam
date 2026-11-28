(function () {
  const url = (window.SUPABASE_URL || "").trim();
  const key = (window.SUPABASE_ANON_KEY || "").trim();
  const configured =
    /^https:\/\/.+\.supabase\.co$/.test(url) && key.length > 20 && !key.includes("YOUR-ANON");

  const msg = document.getElementById("msg");
  const form = document.getElementById("pw-form");
  const submitBtn = form ? form.querySelector("button[type=submit]") : null;

  function setMsg(text, type) {
    if (!msg) return;
    msg.textContent = text || "";
    msg.className = "msg" + (type ? " " + type : "");
  }

  if (!configured) {
    setMsg("尚未配置 Supabase，请先填写 js/config.js。", "error");
    if (submitBtn) submitBtn.disabled = true;
    return;
  }

  const client = window.supabase.createClient(url, key, {
    flowType: "implicit",
    auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true },
  });

  // 重置链接会带上会话；没有会话说明链接失效
  client.auth.getSession().then(({ data }) => {
    if (!data.session) {
      setMsg("链接已失效，请回到登录页重新申请找回密码。", "error");
      if (submitBtn) submitBtn.disabled = true;
    }
  });

  form?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const pw = form.password.value;
    const pw2 = form.password2.value;
    if ((pw || "").length < 6) {
      setMsg("密码至少 6 位", "error");
      return;
    }
    if (pw !== pw2) {
      setMsg("两次输入的密码不一致", "error");
      return;
    }
    setMsg("更新中…");
    const { error } = await client.auth.updateUser({ password: pw });
    if (error) {
      setMsg(error.message, "error");
      return;
    }
    setMsg("密码已更新，正在跳转登录页…", "ok");
    const baseDir = location.origin + location.pathname.replace(/[^/]*$/, "");
    setTimeout(() => {
      location.href = baseDir + "index.html";
    }, 1200);
  });
})();
