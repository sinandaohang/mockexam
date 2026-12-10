<template>
  <header class="exam-top">
    <router-link class="exam-back" to="/papers" title="返回">‹</router-link>
    <div class="exam-title">{{ paper ? paper.title : "做题" }}</div>
    <div v-if="!submitted" class="exam-timer" :class="{ warn: timerWarn }">{{ timerText }}</div>
    <button
      class="exam-submit"
      :class="{ done: submitted }"
      type="button"
      :disabled="submitted"
      @click="askSubmit"
    >{{ submitted ? "已交卷" : "交卷" }}</button>
  </header>

  <main class="exam-main">
    <div v-if="loading" class="loading">加载中…</div>
    <div v-else-if="error" class="empty">{{ error }}</div>

    <template v-else>
      <!-- 成绩条 -->
      <div v-if="submitted" class="summary">
        <div class="score">{{ summary.right }}<small>/{{ summary.total }}</small></div>
        <div class="s-item">正确率 <b>{{ summary.pct }}%</b></div>
        <div class="s-item">用时 <b>{{ summary.timeText }}</b></div>
        <button class="redo" type="button" @click="redo">重做本卷</button>
      </div>

      <!-- PC：整卷纵向铺开，材料题左材料右题目 -->
      <template v-if="pcMode">
        <template v-for="b in pcBlocks" :key="b.key">
          <div v-if="b.type === 'section'" class="sec-title">{{ b.name }}</div>
          <div v-else-if="b.type === 'split'" class="mat-split">
            <aside class="mat-side"><MaterialCard :material="b.material" /></aside>
            <div class="q-side">
              <section v-for="it in b.items" :key="it.i" class="q-block" :id="'q-' + it.i">
                <QuestionCard
                  :question="it.q"
                  :index="it.i"
                  :answer="answers[it.q.question_no]"
                  :submitted="submitted"
                  @choose="(oi) => chooseByIndex(it.i, oi)"
                />
              </section>
            </div>
          </div>
          <section v-else class="q-block" :id="'q-' + b.i">
            <QuestionCard
              :question="b.q"
              :index="b.i"
              :answer="answers[b.q.question_no]"
              :submitted="submitted"
              @choose="(oi) => chooseByIndex(b.i, oi)"
            />
          </section>
        </template>
      </template>

      <!-- 移动端：单题翻页 -->
      <template v-else>
        <MaterialCard v-if="currentMaterial" :material="currentMaterial" />
        <section class="q-block">
          <QuestionCard
            :question="currentQ"
            :index="idx"
            :answer="answers[currentQ.question_no]"
            :submitted="submitted"
            @choose="(oi) => chooseByIndex(idx, oi)"
          />
        </section>
      </template>
    </template>
  </main>

  <footer class="exam-foot">
    <button class="foot-btn" id="btn-prev" type="button" :disabled="pcMode || idx <= 0" @click="go(idx - 1)">上一题</button>
    <button class="foot-btn" id="btn-sheet" type="button" @click="openSheet">答题卡</button>
    <button class="foot-btn" id="btn-next" type="button" :disabled="pcMode || idx >= questions.length - 1" @click="go(idx + 1)">下一题</button>
  </footer>

  <!-- 答题卡 -->
  <div v-if="sheetOpen" class="mask" @click="closeSheet"></div>
  <aside v-if="sheetOpen" class="sheet">
    <div class="sheet-head">
      <span>答题卡</span>
      <button class="sheet-close" type="button" @click="closeSheet">×</button>
    </div>
    <AnswerSheet
      :sections="sections"
      :questions="questions"
      :answers="answers"
      :submitted="submitted"
      :pc-mode="pcMode"
      :current-idx="idx"
      @jump="onJump"
    />
  </aside>

  <!-- 弹窗 -->
  <div v-if="modal.show" class="modal-mask" @click.self="closeModal">
    <div class="modal">
      <p v-html="modal.html"></p>
      <div class="row">
        <button class="cancel" type="button" @click="closeModal">取消</button>
        <button class="ok" type="button" @click="confirmModal">{{ modal.okText }}</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref } from "vue";
import { useRoute } from "vue-router";
import { supabase } from "../lib/supabase";
import { useMediaQuery } from "../composables/useMediaQuery";
import QuestionCard from "../components/QuestionCard.vue";
import MaterialCard from "../components/MaterialCard.vue";
import AnswerSheet from "../components/AnswerSheet.vue";

const route = useRoute();
const paperId = route.params.paperId;
const pcMode = useMediaQuery("(min-width: 760px)");

const paper = ref(null);
const sections = ref([]);
const questions = ref([]);
const materialsById = reactive({});
const sectionsById = reactive({});
const answers = reactive({});

const idx = ref(0);
const submitted = ref(false);
const startedAt = ref(Date.now());
const elapsedSec = ref(0);
const remain = ref(120 * 60);
const loading = ref(true);
const error = ref("");
const sheetOpen = ref(false);
const modal = reactive({ show: false, html: "", okText: "确定", onOk: null });

let durationSec = 120 * 60;
let timerId = null;
const storeKey = () => "mockexam_exam_" + paperId;

// ---------- 本地存储：续做 ----------
function save() {
  if (!paper.value) return;
  try {
    localStorage.setItem(
      storeKey(),
      JSON.stringify({
        answers: { ...answers },
        startedAt: startedAt.value,
        submitted: submitted.value,
        elapsed: elapsedSec.value,
      })
    );
  } catch (e) {}
}
function restore() {
  try {
    const r = JSON.parse(localStorage.getItem(storeKey()) || "null");
    if (!r) return;
    Object.keys(answers).forEach((k) => delete answers[k]);
    Object.assign(answers, r.answers || {});
    startedAt.value = r.startedAt || Date.now();
    submitted.value = !!r.submitted;
    elapsedSec.value = r.elapsed || 0;
  } catch (e) {}
}

// ---------- 加载 ----------
async function load() {
  loading.value = true;
  error.value = "";
  const { data: pArr, error: pe } = await supabase
    .from("papers")
    .select("id,title,total_questions,duration_minutes")
    .eq("id", paperId)
    .eq("status", "published")
    .limit(1);
  if (pe || !pArr || !pArr.length) {
    loading.value = false;
    error.value = "试卷不存在或未发布";
    return;
  }
  paper.value = pArr[0];
  durationSec = (paper.value.duration_minutes || 120) * 60;
  remain.value = durationSec;

  const [secRes, matRes, qRes] = await Promise.all([
    supabase.from("sections").select("id,name,sort").eq("paper_id", paperId).order("sort"),
    supabase.from("materials").select("id,title,content").eq("paper_id", paperId),
    supabase
      .from("questions")
      .select("id,question_no,section_id,material_id,stem,options,correct_options,analysis,question_type")
      .eq("paper_id", paperId)
      .order("question_no", { ascending: true }),
  ]);
  if (secRes.error || matRes.error || qRes.error || !qRes.data || !qRes.data.length) {
    loading.value = false;
    error.value = "题目加载失败";
    return;
  }
  sections.value = secRes.data || [];
  sections.value.forEach((s) => (sectionsById[s.id] = s));
  (matRes.data || []).forEach((m) => (materialsById[m.id] = m));
  questions.value = qRes.data;

  restore();
  document.title = paper.value.title + " · 做题";
  loading.value = false;
  if (!submitted.value) save(); // 记录开始时间，刷新可续时
  startTimer();
}

// ---------- 计时 ----------
const timerText = computed(() => {
  const r = Math.max(0, remain.value);
  const mm = Math.floor(r / 60);
  const ss = r % 60;
  return String(mm).padStart(2, "0") + ":" + String(ss).padStart(2, "0");
});
const timerWarn = computed(() => !submitted.value && remain.value <= 300);

function startTimer() {
  if (timerId) clearInterval(timerId);
  if (submitted.value) return;
  const tick = () => {
    const r = durationSec - Math.floor((Date.now() - startedAt.value) / 1000);
    if (r <= 0) {
      elapsedSec.value = durationSec;
      clearInterval(timerId);
      timerId = null;
      remain.value = 0;
      doSubmit(true);
      return;
    }
    remain.value = r;
  };
  tick();
  timerId = setInterval(tick, 1000);
}

// ---------- 作答 ----------
function chooseByIndex(i, oi) {
  if (submitted.value) return;
  const q = questions.value[i];
  answers[q.question_no] = oi;
  save();
  if (!pcMode.value) {
    const next = i + 1;
    if (next < questions.value.length) {
      setTimeout(() => {
        if (!submitted.value && next < questions.value.length) go(next);
      }, 240);
    }
  }
}

function go(n) {
  if (n < 0 || n >= questions.value.length) return;
  idx.value = n;
  if (pcMode.value) {
    nextTick(() => {
      const el = document.getElementById("q-" + n);
      if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  } else {
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
}

// ---------- PC 分组块 ----------
const pcBlocks = computed(() => {
  const qs = questions.value;
  const n = qs.length;
  const blocks = [];
  let lastSec = null;
  let i = 0;
  while (i < n) {
    const q = qs[i];
    if (q.section_id !== lastSec) {
      lastSec = q.section_id;
      const sec = sectionsById[q.section_id];
      if (sec) blocks.push({ type: "section", name: sec.name, key: "s" + i });
    }
    const mid = q.material_id;
    if (mid && materialsById[mid]) {
      let j = i;
      while (j < n && qs[j].material_id === mid && qs[j].section_id === q.section_id) j++;
      const items = [];
      for (let k = i; k < j; k++) items.push({ q: qs[k], i: k });
      blocks.push({ type: "split", material: materialsById[mid], items, key: "m" + i });
      i = j;
    } else {
      blocks.push({ type: "single", q, i, key: "q" + i });
      i++;
    }
  }
  return blocks;
});

const currentQ = computed(() => questions.value[idx.value]);
const currentMaterial = computed(() => {
  const q = currentQ.value;
  return q && q.material_id ? materialsById[q.material_id] : null;
});

// ---------- 汇总 ----------
const summary = computed(() => {
  const total = questions.value.length;
  let right = 0;
  questions.value.forEach((q) => {
    const ua = answers[q.question_no];
    if (ua != null && (q.correct_options || []).includes(ua)) right++;
  });
  const pct = total ? Math.round((right / total) * 1000) / 10 : 0;
  const mm = Math.floor(elapsedSec.value / 60);
  const ss = elapsedSec.value % 60;
  return { total, right, pct, timeText: `${mm}:${String(ss).padStart(2, "0")}` };
});

// ---------- 答题卡 ----------
function openSheet() {
  sheetOpen.value = true;
}
function closeSheet() {
  sheetOpen.value = false;
}
function onJump(i) {
  go(i);
  closeSheet();
}

// ---------- 交卷 ----------
function askSubmit() {
  if (submitted.value) return;
  const unanswered = questions.value.filter((q) => answers[q.question_no] == null).length;
  showModal(
    `确定交卷吗？${unanswered ? `还有 <b>${unanswered}</b> 题未作答。` : "全部题目已作答。"}`,
    "交卷",
    () => doSubmit(false)
  );
}
function doSubmit(auto) {
  if (submitted.value) return;
  submitted.value = true;
  if (timerId) {
    clearInterval(timerId);
    timerId = null;
  }
  elapsedSec.value = auto ? durationSec : Math.floor((Date.now() - startedAt.value) / 1000);
  save();
  idx.value = 0;
  window.scrollTo({ top: 0 });
}

function redo() {
  showModal("重做会清空本卷作答记录，确定吗？", "重做", () => {
    localStorage.removeItem(storeKey());
    Object.keys(answers).forEach((k) => delete answers[k]);
    submitted.value = false;
    idx.value = 0;
    elapsedSec.value = 0;
    startedAt.value = Date.now();
    remain.value = durationSec;
    if (timerId) {
      clearInterval(timerId);
      timerId = null;
    }
    save();
    startTimer();
    window.scrollTo({ top: 0 });
  });
}

// ---------- 弹窗 ----------
function showModal(html, okText, onOk) {
  modal.html = html;
  modal.okText = okText;
  modal.onOk = onOk;
  modal.show = true;
}
function closeModal() {
  modal.show = false;
  modal.onOk = null;
}
function confirmModal() {
  const fn = modal.onOk;
  closeModal();
  if (fn) fn();
}

onMounted(load);
onBeforeUnmount(() => {
  if (timerId) clearInterval(timerId);
});
</script>
