<template>
  <section class="kq-card kq-map-card">
    <div class="kq-map-head">
      <h3 class="kq-card-title">知识地图 · 按年份</h3>
      <span class="kq-map-meta">
        {{ data.total }} 题 · {{ data.sectors.length }} 板块 · {{ data.dimCount }} 维度 ·
        {{ data.pointCount }} 细分考点
      </span>
    </div>
    <p class="kq-map-tip">行为维度、列为年份；色块深浅表示题量，点格查看该维度该年的细分考点。</p>

    <div class="kq-map-scroll">
      <div class="kq-map-grid" :style="{ gridTemplateColumns: `minmax(108px, 1.1fr) repeat(${years.length}, 1fr) 54px` }">
        <!-- 表头 -->
        <div class="kq-map-corner"></div>
        <div v-for="y in years" :key="'h' + y" class="kq-map-year">{{ y }}</div>
        <div class="kq-map-year kq-map-sumh">合计</div>

        <!-- 板块分组 + 维度行 -->
        <template v-for="grp in groups" :key="grp.sector">
          <div class="kq-map-sec" :style="{ '--c': grp.color }">
            <span class="kq-map-sec-name"><i></i>{{ grp.sector }}</span>
            <span class="kq-map-sec-total">{{ grp.total }} 题</span>
          </div>
          <template v-for="row in grp.rows" :key="row.ri">
            <div class="kq-map-dim" :class="{ active: sel.ri === row.ri }">{{ row.dim }}</div>
            <template v-for="y in years" :key="row.ri + y">
              <span v-if="!row.byYear[y]" class="kq-map-cell empty">·</span>
              <button
                v-else
                type="button"
                class="kq-map-cell"
                :class="{ on: sel.ri === row.ri && sel.year === y }"
                :style="cellStyle(grp.color, row.byYear[y])"
                @click="pick(row.ri, y)"
              >{{ row.byYear[y] }}</button>
            </template>
            <div class="kq-map-rowsum">{{ row.total }}</div>
          </template>
        </template>

        <!-- 年合计 -->
        <div class="kq-map-dim kq-map-footlbl">年合计</div>
        <div v-for="y in years" :key="'f' + y" class="kq-map-foot">{{ yearTotals[y] }}</div>
        <div class="kq-map-foot kq-map-footall">{{ data.total }}</div>
      </div>
    </div>

    <!-- 选中格的细分考点 -->
    <div v-if="selPoints.length" class="kq-map-detail" :style="{ '--c': selColor }">
      <div class="kq-map-detail-head">
        <span class="kq-map-detail-title">{{ selRow.dim }} · {{ sel.year }}</span>
        <span class="kq-map-detail-sub">{{ selPoints.length }} 个细分考点</span>
      </div>
      <ul class="kq-map-points">
        <li v-for="(p, i) in selPoints" :key="i" class="kq-map-point">
          <span class="kq-map-pt-name">{{ p.t }}</span>
          <span class="kq-map-pt-core">{{ p.core }}</span>
          <span v-if="p.rate != null" class="kq-map-rate" :class="rateClass(p.rate)">{{ p.rate }}%</span>
          <span v-if="p.wrong" class="kq-map-wrong">易错 {{ p.wrong }}</span>
        </li>
      </ul>
    </div>
  </section>
</template>

<script setup>
import { computed, ref } from "vue";
import { KNOWLEDGE_MAP } from "../data/kqfx-map";
import { SECTOR_COLORS } from "../data/kqfx";

const data = KNOWLEDGE_MAP;
const years = data.years;
const rows = data.rows.map((r, ri) => ({ ...r, ri }));

const groups = computed(() =>
  data.sectors.map((sector) => {
    const rs = rows.filter((r) => r.sector === sector);
    return {
      sector,
      color: SECTOR_COLORS[sector] || "#94a3b8",
      rows: rs,
      total: rs.reduce((a, r) => a + r.total, 0),
    };
  })
);

const yearTotals = computed(() => {
  const t = {};
  for (const y of years) t[y] = rows.reduce((a, r) => a + r.byYear[y], 0);
  return t;
});

const maxCell = Math.max(1, ...rows.flatMap((r) => years.map((y) => r.byYear[y])));

// 初始选中题量最高的格
let best = { ri: 0, year: years[0], c: 0 };
rows.forEach((r) => {
  for (const y of years) {
    if (r.byYear[y] > best.c) best = { ri: r.ri, year: y, c: r.byYear[y] };
  }
});
const sel = ref({ ri: best.ri, year: best.year });

const selRow = computed(() => rows[sel.value.ri] || rows[0]);
const selPoints = computed(() => selRow.value?.points?.[sel.value.year] || []);
const selColor = computed(() => SECTOR_COLORS[selRow.value?.sector] || "#94a3b8");

function pick(ri, y) {
  sel.value = { ri, year: y };
}

function hexToRgb(h) {
  let s = h.replace("#", "");
  if (s.length === 3) s = s.split("").map((c) => c + c).join("");
  const n = parseInt(s, 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}
function cellStyle(color, c) {
  const [r, g, b] = hexToRgb(color);
  const a = 0.1 + 0.4 * (c / maxCell); // 0.10 → 0.50
  return { background: `rgba(${r}, ${g}, ${b}, ${a.toFixed(3)})` };
}

function rateClass(rate) {
  if (rate >= 75) return "hi";
  if (rate >= 50) return "mid";
  return "lo";
}
</script>
