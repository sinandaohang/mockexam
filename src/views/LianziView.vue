<template>
  <Masthead back="/" />

  <main class="wrap lianzi-main">
    <section class="lianzi-wrap">
      <header class="app-head">
        <div class="app-heading">
          <h2 class="app-h2">硬笔练字</h2>
          <p class="app-sub">选一款字体，输入文字，即得方格稿纸</p>
        </div>
      </header>

      <div class="font-switch">
        <button
          v-for="f in FONTS"
          :key="f.key"
          type="button"
          class="font-btn"
          :class="{ active: fontKey === f.key }"
          :style="{ fontFamily: f.family }"
          @click="fontKey = f.key"
        >{{ f.label }}</button>
      </div>

      <textarea
        v-model="text"
        class="lianzi-input"
        placeholder="在此输入或粘贴要练习的文字，回车可分段……"
      ></textarea>

      <div class="sheet-paper">
        <div class="sheet-grid" :style="{ '--cols': COLS, '--sheet-font': currentFont.size + 'px', fontFamily: currentFont.family }">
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
import { computed, ref } from "vue";
import Masthead from "../components/Masthead.vue";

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

const currentFont = computed(() => FONTS.find((f) => f.key === fontKey.value) || FONTS[0]);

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
