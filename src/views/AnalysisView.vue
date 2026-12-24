<template>
  <Masthead back="/" />

  <main class="wrap kq-main">
    <section class="kq-wrap">
      <!-- 步骤一：选择科目 -->
      <template v-if="!subjectKey">
        <header class="app-head">
          <div class="app-heading">
            <h2 class="app-h2">选择科目</h2>
            <p class="app-sub">查看题型分布、年度趋势与最新时政</p>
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
            <h2 class="app-h2">{{ subject.name }}</h2>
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
            <span class="kq-choice-desc">查看真题、题型分布与年度趋势</span>
            <span class="kq-choice-arrow">›</span>
          </button>
        </div>
        <CurrentAffairs v-if="subject.key === 'zzll'" />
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
              <div v-if="TEXTBOOK_NOTES[q.source_question_id]" class="kq-q-note">
                <span class="kq-q-note-label">
                  教材要点 · 《马克思主义基本原理》2023 版 ·
                  {{ TEXTBOOK_NOTES[q.source_question_id].chapter }}
                </span>
                <p class="kq-q-note-text">{{ TEXTBOOK_NOTES[q.source_question_id].text }}</p>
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

        <!-- 知识地图（板块/维度 × 年份；仅汇总视图显示） -->
        <KnowledgeMap v-if="year === '汇总'" />

        <!-- 命题规律（仅汇总视图显示） -->
        <section v-if="year === '汇总'" class="kq-card">
          <h3 class="kq-card-title">命题规律</h3>
          <ul class="kq-rule-trend">
            <li v-for="(t, i) in TREND_RULES" :key="i">{{ t }}</li>
          </ul>
          <div class="kq-rule-list">
            <div v-for="row in ruleRows" :key="row.year" class="kq-rule-row">
              <div class="kq-rule-year">
                <strong>{{ row.year }}</strong>
                <span>{{ row.total }} 题</span>
              </div>
              <div>
                <div class="kq-rule-chips">
                  <span v-for="s in row.sectors" :key="s.name" class="kq-rule-chip">
                    <i :style="{ background: sectorColor(s.name) }"></i>{{ s.name }} {{ s.count }}
                  </span>
                </div>
                <p class="kq-rule-carrier">
                  主力载体：<template v-for="(c, ci) in row.carriers" :key="c.name"
                    ><b>{{ c.name }} {{ c.count }}</b
                    ><span v-if="ci < row.carriers.length - 1">、</span></template
                  >
                </p>
                <p class="kq-rule-focus">{{ row.focus }}</p>
              </div>
            </div>
          </div>
        </section>
      </template>
    </section>
  </main>
</template>

<script setup>
import { computed, ref } from "vue";
import { useRoute } from "vue-router";
import { SUBJECTS, SECTOR_COLORS } from "../data/kqfx";
import { TEXTBOOK_NOTES } from "../data/kqfx-textbook-notes";
import { supabase } from "../lib/supabase";
import Masthead from "../components/Masthead.vue";
import CurrentAffairs from "../components/CurrentAffairs.vue";
import KnowledgeMap from "../components/KnowledgeMap.vue";

const KQ_SOURCE_ID = "kqfx-zzll-gk-std";

const subjects = SUBJECTS;
const subjectKey = ref(useRoute().query.subject === "zzll" ? "zzll" : "");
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
// 传统颜料配色（石青 / 花青 / 藤黄 / 石绿 / 黛 / 朱砂 / 赭石 / 绛 / 灰青）
const CARRIER_COLORS = {
  重要讲话: "#2F6C8F",
  重要文件: "#3A4E8C",
  重要报告: "#C39A34",
  案例材料: "#3E7C6A",
  重要会议: "#5A6470",
  纯理论: "#B4342A",
  时政载体: "#A9663A",
  周年纪念: "#8A3A55",
  人物事迹: "#7C8290",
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

// 命题规律（按年）：逐年重心（编辑整理）+ 跨年主线
const YEAR_FOCUS = {
  2022: "「党史＋时政」过渡年：建党百年经验、新民主主义革命、党指挥枪、脱贫攻坚与十四五规划，理论性偏弱。",
  2023: "确立「新思想为主体」：围绕二十大报告（中国式现代化、两步走、全过程人民民主、共同富裕），政策文件题密集。",
  2024: "新思想近乎垄断：出现「两个结合」、人民至上、文明创新性等理论命题；经济＋生态＋党建并举，首现案例材料题。",
  2025: "题量定型、首次系统考马原（唯物史观/辩证法/政治经济学/认识论）；经济高密度；答案 A/B/C/D 各 5 题。",
  2026: "理论化加深：六个必须坚持、战略思维、问题导向＝矛盾；「强国系列」＋城市/安全/人口/规划；抗战 80 周年。",
  2027: "前瞻＋案例化：十五五规划、未来产业/新质生产力、基础研究、全球安全倡议；案例材料与纯理论明显增多。",
};
const TREND_RULES = [
  "三次转型：2022「党史＋时政」→ 2023–2024「新思想独大」→ 2025 起定型「新思想＋马原」双板块、稳定 20 题。",
  "载体规律：重要讲话为主力（约 54%），政策文件次之；近两年纯理论、案例材料上升，由「文件记忆」转向「原理理解＋材料分析」。",
  "答案均衡：2025 年起严格 A/B/C/D 各 5 题，反猜题、更均衡。",
  "主题迁移：经济恒为第一，社会建设走高（就业/健康/教育/人口/应急）；文化—教育—科技「强国」系列在 2026–2027 集中出现。",
  "原理加深：马原 2025 进入并逐年稳定，2027 偏辩证法与认识论；干扰项常「偷换主体/概念」或「另引他文原句」。",
];

const ruleRows = computed(() => {
  const r = region.value;
  if (!r) return [];
  return r.years.map((y) => {
    const st = r.perYear[y];
    const sectors = r.sectors
      .map((name) => ({ name, count: st.sector[name] || 0 }))
      .filter((x) => x.count > 0);
    const carriers = r.carriers
      .map((name) => ({ name, count: st.carrier[name] || 0 }))
      .filter((x) => x.count > 0)
      .sort((a, b) => b.count - a.count)
      .slice(0, 3);
    return { year: y, total: st.total, sectors, carriers, focus: YEAR_FOCUS[y] || "" };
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

// 一条来源里可能用「；配套参考：」并排了两个文献（主文献 + 配套原文），拆成两条分别展示；
// 官方链接对应最后一条（配套原文），其余（如教材）无链接、以纯文本呈现。
const SUBREF_SEP = /[；;]\s*配套参考[：:]\s*/;

function parseSources(arr) {
  if (!Array.isArray(arr)) return [];
  return arr
    .map((x) =>
      typeof x === "string" ? { name: "", url: x } : { name: x?.name || "", url: x?.url || "" }
    )
    .flatMap((s) => {
      if (s.name && SUBREF_SEP.test(s.name)) {
        const parts = s.name.split(SUBREF_SEP).map((p) => p.trim()).filter(Boolean);
        const last = parts.length - 1;
        return parts.map((name, i) => ({ name, url: i === last ? s.url : "" }));
      }
      return [s];
    })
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
