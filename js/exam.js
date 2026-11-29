(function () {
  const $ = (s) => document.querySelector(s);
  const mainEl = $("#exam-main");
  const url = (window.SUPABASE_URL || "").trim();
  const key = (window.SUPABASE_ANON_KEY || "").trim();
  const configured =
    /^https:\/\/.+\.supabase\.co$/.test(url) && key.length > 20 && !key.includes("YOUR-ANON");
  if (!configured) { mainEl.innerHTML = '<div class="empty">尚未配置 Supabase</div>'; return; }

  const client = window.supabase.createClient(url, key, {
    flowType: "implicit",
    auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true },
  });

  const paperId = new URLSearchParams(location.search).get("paper");
  const LETTERS = "ABCDEFG";

  let paper = null;
  let sections = [], sectionsById = {}, materialsById = {}, questions = [];
  let answers = {}, marks = new Set();
  let idx = 0, submitted = false, startedAt = Date.now(), elapsedSec = 0;
  let durationSec = 120 * 60, timerId = null;

  const storeKey = () => "mockexam_exam_" + paperId;

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"]/g, (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  }
  function save() {
    if (!paper) return;
    try {
      localStorage.setItem(storeKey(), JSON.stringify({ answers, marks: [...marks], startedAt, submitted, elapsed: elapsedSec }));
    } catch (e) {}
  }
  function restore() {
    try {
      const r = JSON.parse(localStorage.getItem(storeKey()) || "null");
      if (!r) return;
      answers = r.answers || {};
      marks = new Set(r.marks || []);
      startedAt = r.startedAt || Date.now();
      submitted = !!r.submitted;
      elapsedSec = r.elapsed || 0;
    } catch (e) {}
  }

  async function boot() {
    const { data: sess } = await client.auth.getSession();
    if (!sess.session) { location.href = "index.html"; return; }
    if (!paperId) { mainEl.innerHTML = '<div class="empty">缺少试卷参数</div>'; return; }

    const { data: pArr, error: pe } = await client.from("papers")
      .select("id,title,total_questions,duration_minutes")
      .eq("id", paperId).eq("status", "published").limit(1);
    if (pe || !pArr || !pArr.length) { mainEl.innerHTML = '<div class="empty">试卷不存在或未发布</div>'; return; }
    paper = pArr[0];
    durationSec = (paper.duration_minutes || 120) * 60;

    const [secRes, matRes, qRes] = await Promise.all([
      client.from("sections").select("id,name,sort").eq("paper_id", paperId).order("sort"),
      client.from("materials").select("id,title,content").eq("paper_id", paperId),
      client.from("questions").select("id,question_no,section_id,material_id,stem,options,correct_options,analysis,question_type")
        .eq("paper_id", paperId).order("question_no", { ascending: true }),
    ]);
    if (secRes.error || matRes.error || qRes.error || !qRes.data || !qRes.data.length) {
      mainEl.innerHTML = '<div class="empty">题目加载失败</div>'; return;
    }
    sections = secRes.data || [];
    sections.forEach((s) => (sectionsById[s.id] = s));
    (matRes.data || []).forEach((m) => (materialsById[m.id] = m));
    questions = qRes.data;

    restore();
    document.title = paper.title + " · 做题";
    $("#exam-title").textContent = paper.title;

    bindStatic();
    if (submitted) {
      const sb = $("#exam-submit");
      sb.classList.add("done"); sb.textContent = "已交卷"; sb.disabled = true;
    } else {
      save(); // 记录开始时间，刷新可续时
    }
    render();
    startTimer();
  }

  function bindStatic() {
    $("#btn-prev").addEventListener("click", () => go(idx - 1));
    $("#btn-next").addEventListener("click", () => go(idx + 1));
    $("#btn-mark").addEventListener("click", toggleMark);
    $("#btn-sheet").addEventListener("click", openSheet);
    $("#sheet-close").addEventListener("click", closeSheet);
    $("#sheet-mask").addEventListener("click", closeSheet);
    $("#exam-submit").addEventListener("click", askSubmit);
    $("#modal-mask").addEventListener("click", (e) => { if (e.target.id === "modal-mask") closeModal(); });
  }

  function go(n) {
    if (n < 0 || n >= questions.length) return;
    idx = n;
    render();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function toggleMark() {
    if (submitted) return;
    const q = questions[idx];
    if (marks.has(q.question_no)) marks.delete(q.question_no); else marks.add(q.question_no);
    save();
    updateFoot();
    if (!$("#sheet").classList.contains("hidden")) renderSheet();
  }

  // ---------- 渲染 ----------
  function render() {
    const q = questions[idx];
    const sec = sectionsById[q.section_id];
    let html = "";
    if (submitted) html += summaryHtml();

    if (q.material_id && materialsById[q.material_id]) {
      const m = materialsById[q.material_id];
      html += `<div class="material-card"><div class="material-title">${esc(m.title || "材料")}</div><div class="material-content">${m.content || ""}</div></div>`;
    }
    html += `<div class="q-head"><span class="q-no">第 ${idx + 1} 题</span><span class="q-badge">${esc(sec ? sec.name : "")} · ${q.question_type === 1 ? "单选" : "主观"}</span></div>`;
    html += `<div class="q-stem">${q.stem || ""}</div><div class="opts">`;
    (q.options || []).forEach((opt, oi) => {
      html += `<button class="opt" data-oi="${oi}" ${submitted ? "disabled" : ""}><span class="opt-letter">${LETTERS[oi] || oi + 1}</span><span class="opt-content">${opt}</span></button>`;
    });
    html += `</div>`;

    if (submitted) {
      const correct = q.correct_options || [];
      const ua = answers[q.question_no];
      const ok = ua != null && correct.indexOf(ua) !== -1;
      const letters = correct.map((i) => LETTERS[i] || i + 1).join("");
      html += `<div class="analysis ${ok ? "ok" : "wrong"}"><div class="analysis-head">${ua == null ? "未作答" : ok ? "回答正确" : "回答错误"} · 正确答案：${letters}</div><div class="analysis-body">${q.analysis || "暂无解析"}</div></div>`;
    }
    mainEl.innerHTML = html;
    if (submitted) bindRedo();

    mainEl.querySelectorAll(".opt").forEach((b, oi) => {
      if (submitted) {
        const correct = q.correct_options || [];
        if (correct.indexOf(oi) !== -1) b.classList.add("correct");
        else if (answers[q.question_no] === oi) b.classList.add("wrong");
      } else {
        if (answers[q.question_no] === oi) b.classList.add("selected");
        b.addEventListener("click", () => choose(oi));
      }
    });
    updateFoot();
  }

  function summaryHtml() {
    const total = questions.length;
    let right = 0;
    questions.forEach((q) => {
      const ua = answers[q.question_no];
      if (ua != null && (q.correct_options || []).indexOf(ua) !== -1) right++;
    });
    const pct = total ? Math.round((right / total) * 1000) / 10 : 0;
    const mm = Math.floor(elapsedSec / 60), ss = elapsedSec % 60;
    return `<div class="summary"><div class="score">${right}<small>/${total}</small></div>
      <div class="s-item">正确率 <b>${pct}%</b></div>
      <div class="s-item">用时 <b>${mm}:${String(ss).padStart(2, "0")}</b></div>
      <button class="redo" id="redo-btn" type="button">重做本卷</button></div>`;
  }

  function choose(oi) {
    if (submitted) return;
    const q = questions[idx];
    answers[q.question_no] = oi;
    save();
    mainEl.querySelectorAll(".opt").forEach((b, i) => b.classList.toggle("selected", i === oi));
    updateFoot();
    if (!$("#sheet").classList.contains("hidden")) renderSheet();
  }

  function updateFoot() {
    $("#btn-prev").disabled = idx <= 0;
    $("#btn-next").disabled = idx >= questions.length - 1;
    const q = questions[idx];
    const marked = marks.has(q.question_no);
    const mb = $("#btn-mark");
    mb.classList.toggle("marked", marked);
    mb.innerHTML = `<span class="mark-ico">${marked ? "★" : "☆"}</span> ${marked ? "已标记" : "标记"}`;
    mb.disabled = submitted;
  }

  // ---------- 答题卡 ----------
  function openSheet() { renderSheet(); $("#sheet").classList.remove("hidden"); $("#sheet-mask").classList.remove("hidden"); }
  function closeSheet() { $("#sheet").classList.add("hidden"); $("#sheet-mask").classList.add("hidden"); }
  function renderSheet() {
    const bySec = {};
    questions.forEach((q, i) => { (bySec[q.section_id] = bySec[q.section_id] || []).push(i); });
    let html = "";
    sections.forEach((s) => {
      const list = bySec[s.id];
      if (!list || !list.length) return;
      html += `<div class="sheet-sec"><h4>${esc(s.name)}</h4><div class="sheet-grid">`;
      list.forEach((i) => {
        const q = questions[i];
        const ua = answers[q.question_no];
        let cls = "cell";
        if (submitted) {
          const ok = ua != null && (q.correct_options || []).indexOf(ua) !== -1;
          cls += ua == null ? " empty" : ok ? " ok" : " bad";
        } else {
          if (ua != null) cls += " done";
          if (marks.has(q.question_no)) cls += " mark";
        }
        if (i === idx) cls += " cur";
        html += `<button class="${cls}" data-idx="${i}">${i + 1}</button>`;
      });
      html += `</div></div>`;
    });
    const body = $("#sheet-body");
    body.innerHTML = html;
    body.querySelectorAll(".cell").forEach((c) => c.addEventListener("click", () => {
      go(parseInt(c.dataset.idx, 10));
      closeSheet();
    }));
  }

  // ---------- 计时 ----------
  function setTimerText(remain, done) {
    const el = $("#exam-timer");
    if (done || submitted) { el.classList.remove("warn"); el.textContent = "已交卷"; return; }
    const mm = Math.floor(Math.max(0, remain) / 60), ss = Math.max(0, remain) % 60;
    el.textContent = String(mm).padStart(2, "0") + ":" + String(ss).padStart(2, "0");
    el.classList.toggle("warn", remain <= 300);
  }
  function startTimer() {
    if (timerId) clearInterval(timerId);
    if (submitted) { setTimerText(0, true); return; }
    const tick = () => {
      const remain = durationSec - Math.floor((Date.now() - startedAt) / 1000);
      if (remain <= 0) { elapsedSec = durationSec; clearInterval(timerId); setTimerText(0); doSubmit(true); return; }
      setTimerText(remain);
    };
    tick();
    timerId = setInterval(tick, 1000);
  }

  // ---------- 交卷 ----------
  function askSubmit() {
    if (submitted) return;
    const unanswered = questions.filter((q) => answers[q.question_no] == null).length;
    showModal(`确定交卷吗？${unanswered ? `还有 <b>${unanswered}</b> 题未作答。` : "全部题目已作答。"}`, "交卷", () => doSubmit(false));
  }
  function doSubmit(auto) {
    if (submitted) return;
    submitted = true;
    if (timerId) clearInterval(timerId);
    elapsedSec = auto ? durationSec : Math.floor((Date.now() - startedAt) / 1000);
    save();
    const sb = $("#exam-submit");
    sb.classList.add("done"); sb.textContent = "已交卷"; sb.disabled = true;
    setTimerText(0, true);
    idx = 0;
    render();
    window.scrollTo({ top: 0 });
  }
  function bindRedo() {
    const b = document.getElementById("redo-btn");
    if (b) b.addEventListener("click", () => {
      showModal("重做会清空本卷作答记录，确定吗？", "重做", () => {
        localStorage.removeItem(storeKey());
        location.reload();
      });
    });
  }

  // ---------- 弹窗 ----------
  function showModal(html, okText, onOk) {
    const m = $("#modal");
    m.innerHTML = `<p>${html}</p><div class="row"><button class="cancel" type="button">取消</button><button class="ok" type="button">${okText}</button></div>`;
    $("#modal-mask").classList.remove("hidden");
    m.querySelector(".cancel").addEventListener("click", closeModal);
    m.querySelector(".ok").addEventListener("click", () => { closeModal(); onOk && onOk(); });
  }
  function closeModal() { $("#modal-mask").classList.add("hidden"); }

  boot();
})();
