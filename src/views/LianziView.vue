<template>
  <header class="topbar">
    <router-link to="/" class="back-link" title="返回">‹</router-link>
    <span class="brand">练字</span>
  </header>

  <main class="wrap lianzi-main">
    <section class="lianzi-wrap">
      <div class="font-switch">
        <button
          v-for="f in FONTS"
          :key="f.key"
          type="button"
          class="font-btn"
          :class="{ active: fontKey === f.key }"
          @click="fontKey = f.key"
        >{{ f.label }}</button>
      </div>

      <div class="size-switch">
        <span class="size-label">字号</span>
        <input
          v-model.number="fontSize"
          type="range"
          class="size-range"
          min="14"
          max="40"
          step="1"
        />
        <span class="size-value">{{ fontSize }}px</span>
      </div>

      <textarea
        v-model="text"
        class="lianzi-input"
        placeholder="在此输入或粘贴要练习的文字，回车可分段……"
      ></textarea>

      <div class="sheet-paper">
        <div class="sheet-grid" :style="{ '--cols': COLS, '--sheet-font': fontSize + 'px', fontFamily: currentFont.family }">
          <div v-for="(row, ri) in rows" :key="ri" class="sheet-row">
            <div v-for="(ch, ci) in row" :key="ci" class="sheet-cell">{{ ch }}</div>
            <span v-if="(ri + 1) % 8 === 0" class="row-mark">{{ (ri + 1) * COLS }}字</span>
          </div>
        </div>
        <div class="sheet-foot">共 {{ charCount }} 字</div>
      </div>
    </section>
  </main>
</template>

<script setup>
import { computed, ref, watch } from "vue";

const FONTS = [
  { key: "shoushu", label: "手书体", size: 28, family: '"LianziShoushu", cursive' },
  { key: "hardpen", label: "硬笔行书", size: 32, family: '"LianziHardPen", "KaiTi", cursive' },
  { key: "zhushi", label: "竹石体", size: 28, family: '"LianziZhushi", cursive' },
  { key: "hanchan", label: "寒蝉体", size: 36, family: '"LianziHanchan", cursive' },
];

const COLS = 25; // 固定每行 25 字
const MIN_ROWS = 10;

const fontKey = ref("shoushu");
const text = ref("");
const fontSize = ref(FONTS[0].size); // 字号（px），滑块实时调整

const currentFont = computed(() => FONTS.find((f) => f.key === fontKey.value) || FONTS[0]);

// 切换字体时自动套用该字体的推荐字号
watch(fontKey, () => {
  fontSize.value = currentFont.value.size;
});

// 把文字排成「每行 COLS 个格子」，回车强制换行，不足补齐空格
const rows = computed(() => {
  const out = [];
  const paras = String(text.value || "").split("\n");
  for (const p of paras) {
    const chars = Array.from(p);
    if (chars.length === 0) {
      out.push(new Array(COLS).fill(""));
      continue;
    }
    for (let i = 0; i < chars.length; i += COLS) {
      const chunk = chars.slice(i, i + COLS);
      while (chunk.length < COLS) chunk.push("");
      out.push(chunk);
    }
  }
  while (out.length < MIN_ROWS) out.push(new Array(COLS).fill(""));
  return out;
});

const charCount = computed(
  () => Array.from(text.value || "").filter((c) => c !== "\n" && c !== " ").length
);
</script>
