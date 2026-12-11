<template>
  <header class="topbar">
    <router-link to="/" class="back-link" title="返回">‹</router-link>
    <span class="brand">考情分析</span>
  </header>

  <main class="wrap kq-main">
    <section class="kq-wrap">
      <!-- 步骤一：选择科目 -->
      <template v-if="!subjectKey">
        <header class="app-head">
          <div class="app-heading">
            <h2 class="app-h2">选择科目</h2>
            <p class="app-sub">查看各科目的题型分布与年度趋势</p>
          </div>
        </header>
        <div class="kq-choice-list">
          <button
            v-for="s in subjects"
            :key="s.key"
            type="button"
            class="kq-choice"
            @click="selectSubject(s)"
          >
            <span class="kq-choice-name">{{ s.name }}</span>
            <span class="kq-choice-desc">{{ s.desc }}</span>
            <span class="kq-choice-arrow">›</span>
          </button>
        </div>
      </template>

      <!-- 步骤二：选择试卷类别 -->
      <template v-else-if="!regionKey">
        <nav class="kq-crumb">
          <button type="button" class="kq-crumb-link" @click="backToSubjects">科目</button>
          <span class="kq-crumb-sep">›</span>
          <span class="kq-crumb-cur">{{ subject.name }}</span>
        </nav>
        <header class="app-head">
          <div class="app-heading">
            <h2 class="app-h2">选择试卷类别</h2>
            <p class="app-sub">当前支持：{{ subject.name }}</p>
          </div>
        </header>
        <div class="kq-choice-list">
          <button
            v-for="r in subject.regions"
            :key="r.key"
            type="button"
            class="kq-choice"
            @click="selectRegion(r)"
          >
            <span class="kq-choice-name">{{ r.name }}</span>
            <span class="kq-choice-desc">{{ r.note }}</span>
            <span class="kq-choice-arrow">›</span>
          </button>
        </div>
      </template>

      <!-- 步骤三：分布报告 -->
      <template v-else>
        <nav class="kq-crumb">
          <button type="button" class="kq-crumb-link" @click="backToSubjects">科目</button>
          <span class="kq-crumb-sep">›</span>
          <button type="button" class="kq-crumb-link" @click="backToRegions">{{ subject.name }}</button>
          <span class="kq-crumb-sep">›</span>
          <span class="kq-crumb-cur">{{ region.name }}</span>
        </nav>

        <header class="app-head">
          <div class="app-heading">
            <h2 class="app-h2">{{ subject.name }} · {{ region.name }}</h2>
            <p class="app-sub">{{ region.note }}</p>
          </div>
        </header>

        <!-- 年份切换 -->
        <div class="kq-years">
          <button
            v-for="y in yearOptions"
            :key="y"
            type="button"
            class="kq-year"
            :class="{ active: year === y }"
            @click="selectYear(y)"
          >
            {{ y === "汇总" ? "汇总" : y + " 年" }}
          </button>
        </div>

        <div class="kq-summary">
          <span>共 <strong>{{ activeStats.total }}</strong> 题</span>
          <button type="button" class="kq-view-btn" @click="toggleQuestions">
            {{ showQuestions ? "收起题目" : "查看题目" }}
          </button>
        </div>

        <!-- 题目明细 -->
        <section v-if="showQuestions" class="kq-card kq-qcard">
          <h3 class="kq-card-title">题目明细</h3>
          <div v-if="questionsLoading" class="kq-empty">加载中…</div>
          <div v-else-if="questionsError" class="kq-empty">加载失败：{{ questionsError }}</div>
          <div v-else-if="!questions.length" class="kq-empty">暂无题目</div>
          <div v-else class="kq-qlist">
            <article v-for="(q, idx) in questions" :key="q.source_question_id" class="kq-q">
              <div class="kq-q-body">
                <span class="kq-q-no">{{ idx + 1 }}.</span>
                <div class="kq-q-stem" v-html="q.stem"></div>
              </div>
              <ul class="kq-q-opts">
                <li v-for="(opt, i) in q.options" :key="i">
                  <span class="kq-q-opt-label">{{ "ABCD"[i] }}</span>
                  <span class="kq-q-opt-text" v-html="opt"></span>
                </li>
              </ul>
              <div class="kq-q-src">
                <span class="kq-q-src-label">材料出处：</span>
                <template v-if="q.material && q.material.sources.length">
                  <template v-for="(s, si) in q.material.sources" :key="si">
                    <a
                      v-if="s.url"
                      :href="s.url"
                      target="_blank"
                      rel="noopener noreferrer"
                    >{{ s.name || s.url }}</a>
                    <span v-else class="kq-q-src-title">{{ s.name }}</span>
                    <span v-if="si < q.material.sources.length - 1" class="kq-q-src-sep">、</span>
                  </template>
                </template>
                <span v-else>—</span>
              </div>
              <div
                v-for="grp in q.material && q.material.optionGroups"
                :key="grp.label"
                class="kq-q-src"
              >
                <span class="kq-q-src-label">{{ grp.label }}：</span>
                <template v-for="(s, si) in grp.items" :key="si">
                  <span v-if="s.label" class="kq-q-optsrc-label">{{ s.label }}</span>
                  <a
                    v-if="s.url"
                    :href="s.url"
                    target="_blank"
                    rel="noopener noreferrer"
                  >{{ s.name || s.url }}</a>
                  <span v-else class="kq-q-src-title">{{ s.name }}</span>
                  <span v-if="si < grp.items.length - 1" class="kq-q-src-sep">；</span>
                </template>
              </div>
            </article>
          </div>
        </section>

        <!-- 知识板块分布 -->
        <section class="kq-card">
          <h3 class="kq-card-title">知识板块分布</h3>
          <div class="kq-bars">
            <div v-for="row in sectorRows" :key="row.name" class="kq-bar-row">
              <span class="kq-bar-label">{{ row.name }}</span>
              <span class="kq-bar-track">
                <span
                  class="kq-bar-fill"
                  :style="{ width: Math.max(row.pct, 1.5) + '%', background: sectorColor(row.name) }"
                ></span>
              </span>
              <span class="kq-bar-val">{{ row.count }} 题<em>{{ fmtPct(row.count, activeStats.total) }}</em></span>
            </div>
          </div>
        </section>

        <!-- 命题载体分布 -->
        <section class="kq-card">
          <h3 class="kq-card-title">命题载体分布</h3>
          <div v-if="!carrierRows.length" class="kq-empty">该年无数据</div>
          <div v-else class="kq-bars">
            <div v-for="row in carrierRows" :key="row.name" class="kq-bar-row">
              <span class="kq-bar-label">{{ row.name }}</span>
              <span class="kq-bar-track">
                <span
                  class="kq-bar-fill"
                  :style="{ width: Math.max(row.pct, 1.5) + '%', background: carrierColor(row.name) }"
                ></span>
              </span>
              <span class="kq-bar-val">{{ row.count }} 题<em>{{ fmtPct(row.count, activeStats.total) }}</em></span>
            </div>
          </div>
        </section>

        <!-- 年度趋势 -->
        <section class="kq-card">
          <h3 class="kq-card-title">知识板块 · 年度趋势</h3>
          <div class="kq-legend">
            <span v-for="s in region.sectors" :key="s" class="kq-legend-item">
              <i :style="{ background: sectorColor(s) }"></i>{{ s }}
            </span>
          </div>
          <div class="kq-chart">
            <div v-for="col in trend" :key="col.year" class="kq-col">
              <div class="kq-col-total">{{ col.total }}</div>
              <div class="kq-col-stack" :style="{ height: stackHeight(col.total) }">
                <span
                  v-for="seg in col.segments.filter((x) => x.count > 0)"
                  :key="seg.name"
                  class="kq-col-seg"
                  :style="{ flexGrow: seg.count, background: seg.color }"
                  :title="seg.name + ' ' + seg.count + ' 题'"
                ></span>
              </div>
              <div class="kq-col-year">{{ col.year }}</div>
            </div>
          </div>
        </section>
      </template>
    </section>
  </main>
</template>

<script setup>
import { computed, ref } from "vue";
import { SUBJECTS, SECTOR_COLORS } from "../data/kqfx";
import { supabase } from "../lib/supabase";

const KQ_SOURCE_ID = "kqfx-zzll-gk-std";

const subjects = SUBJECTS;
const subjectKey = ref("");
const regionKey = ref("");
const year = ref("汇总");

const showQuestions = ref(false);
const questions = ref([]);
const questionsLoading = ref(false);
const questionsError = ref("");
const kqPaperId = ref("");
const qCache = new Map(); // 缓存已加载的题目：key → 题目数组

const subject = computed(() => subjects.find((s) => s.key === subjectKey.value) || null);
const region = computed(
  () => subject.value?.regions.find((r) => r.key === regionKey.value) || null
);
const yearOptions = computed(() => ["汇总", ...(region.value?.years || [])]);

const activeStats = computed(() => {
  if (!region.value) return null;
  return year.value === "汇总" ? region.value.aggregate : region.value.perYear[year.value];
});

function sectorColor(name) {
  return SECTOR_COLORS[name] || "#94a3b8";
}
const CARRIER_COLORS = {
  重要讲话: "#1f6feb",
  重要文件: "#3b82f6",
  重要报告: "#7c3aed",
  案例材料: "#0e9f9f",
  重要会议: "#8b5cf6",
  纯理论: "#f59e0b",
  时政载体: "#10b981",
  周年纪念: "#ef4444",
  人物事迹: "#6b7280",
};
function carrierColor(name) {
  return CARRIER_COLORS[name] || "#94a3b8";
}

function fmtPct(count, total) {
  if (!total) return "0%";
  return (Math.round((count / total) * 1000) / 10).toFixed(1) + "%";
}

const sectorRows = computed(() => {
  const st = activeStats.value;
  if (!st) return [];
  return region.value.sectors
    .map((name) => ({ name, count: st.sector[name] || 0 }))
    .map((r) => ({ ...r, pct: st.total ? (r.count / st.total) * 100 : 0 }))
    .sort((a, b) => b.count - a.count);
});

const carrierRows = computed(() => {
  const st = activeStats.value;
  if (!st) return [];
  return region.value.carriers
    .map((name) => ({ name, count: st.carrier[name] || 0 }))
    .filter((r) => r.count > 0)
    .map((r) => ({ ...r, pct: st.total ? (r.count / st.total) * 100 : 0 }))
    .sort((a, b) => b.count - a.count);
});

const maxTotal = computed(() => {
  if (!region.value) return 1;
  return Math.max(...region.value.years.map((y) => region.value.perYear[y].total), 1);
});

const trend = computed(() => {
  const r = region.value;
  if (!r) return [];
  return r.years.map((y) => {
    const st = r.perYear[y];
    return {
      year: y,
      total: st.total,
      segments: r.sectors.map((s) => ({ name: s, count: st.sector[s] || 0, color: sectorColor(s) })),
    };
  });
});

function stackHeight(total) {
  // 柱高按题量缩放（最高柱固定 150px），避免与上下标签挤占高度
  return (total / maxTotal.value) * 150 + "px";
}

function resetQuestions() {
  showQuestions.value = false;
  questions.value = [];
  questionsError.value = "";
  qCache.clear();
}

function questionCacheKey() {
  return `${subjectKey.value}|${regionKey.value}|${year.value}`;
}

function parseSources(arr) {
  if (!Array.isArray(arr)) return [];
  return arr
    .map((x) =>
      typeof x === "string" ? { name: "", url: x } : { name: x?.name || "", url: x?.url || "" }
    )
    .filter((s) => s.url || s.name);
}

// 选项出处分两类：题干中的分项（①②③…）和 A/B/C/D 选项
const STEM_ITEM_RE = /^[①②③④⑤⑥⑦⑧⑨⑩\s]+$/;

function buildOptionGroups(options) {
  const list = (Array.isArray(options) ? options : [])
    .map((x) => ({ label: x?.label || "", name: x?.name || "", url: x?.url || "" }))
    .filter((s) => s.url || s.name);
  const stemItems = list.filter((s) => STEM_ITEM_RE.test(s.label));
  const choiceItems = list.filter((s) => !STEM_ITEM_RE.test(s.label));
  const groups = [];
  if (stemItems.length) groups.push({ label: "题干分项出处", items: stemItems });
  if (choiceItems.length) groups.push({ label: "选项出处", items: choiceItems });
  return groups;
}

// 出处：materials.content 存 {stem:[{name,url}], options:[{label,name,url}]} 的 JSON
// 兼容旧的扁平数组 [{name,url}] / 单条 URL
function parseMaterial(content) {
  if (!content) return { sources: [], optionGroups: [] };
  try {
    const obj = JSON.parse(content);
    if (obj && !Array.isArray(obj)) {
      return { sources: parseSources(obj.stem), optionGroups: buildOptionGroups(obj.options) };
    }
    if (Array.isArray(obj)) return { sources: parseSources(obj), optionGroups: [] };
  } catch (e) {
    /* 旧格式：单条 URL */
  }
  return { sources: [{ name: "", url: content }], optionGroups: [] };
}

async function fetchKqQuestions() {
  const cacheKey = questionCacheKey();
  const cached = qCache.get(cacheKey);
  if (cached) {
    // 收起/展开或切回已加载过的年份时直接复用，不重复请求
    questions.value = cached;
    questionsError.value = "";
    return;
  }
  questionsLoading.value = true;
  questionsError.value = "";
  try {
    if (!kqPaperId.value) {
      const { data, error } = await supabase
        .from("papers")
        .select("id")
        .eq("source_paper_id", KQ_SOURCE_ID)
        .maybeSingle();
      if (error) throw error;
      if (!data) throw new Error("题库尚未配置");
      kqPaperId.value = data.id;
    }
    let query = supabase
      .from("questions")
      .select("source_question_id,stem,options,material:materials(title,content)")
      .eq("paper_id", kqPaperId.value)
      .order("question_no", { ascending: true });
    if (year.value !== "汇总") {
      query = query.like("source_question_id", year.value + "-%");
    }
    const { data, error } = await query;
    if (error) throw error;
    const list = (data || []).map((q) => {
      if (q.material) {
        const { sources, optionGroups } = parseMaterial(q.material.content);
        q.material = { ...q.material, sources, optionGroups };
      }
      return q;
    });
    qCache.set(cacheKey, list);
    questions.value = list;
  } catch (e) {
    questionsError.value = e.message || String(e);
  } finally {
    questionsLoading.value = false;
  }
}

async function toggleQuestions() {
  if (showQuestions.value) {
    showQuestions.value = false;
    return;
  }
  showQuestions.value = true;
  await fetchKqQuestions();
}

function selectYear(y) {
  if (year.value === y) return;
  year.value = y;
  if (showQuestions.value) fetchKqQuestions();
}

function selectSubject(s) {
  subjectKey.value = s.key;
  regionKey.value = "";
  year.value = "汇总";
  resetQuestions();
}
function selectRegion(r) {
  regionKey.value = r.key;
  year.value = "汇总";
  resetQuestions();
}
function backToSubjects() {
  subjectKey.value = "";
  regionKey.value = "";
  resetQuestions();
}
function backToRegions() {
  regionKey.value = "";
  resetQuestions();
}
</script>
