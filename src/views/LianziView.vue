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

      <textarea
        v-model="text"
        class="lianzi-input"
        placeholder="在此输入或粘贴要练习的文字，回车可分段……"
      ></textarea>

      <div class="sheet-paper">
        <div class="sheet-grid" :style="{ '--cols': COLS, fontFamily: currentFont.family }">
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

const FONTS = [
  { key: "kaishu", label: "方正楷体", family: '"LianziKai", "KaiTi", serif' },
  { key: "jiangxi", label: "江西拙楷", family: '"LianziJiangxi", "KaiTi", serif' },
  { key: "youran", label: "悠然小楷", family: '"LianziYouran", "KaiTi", serif' },
  { key: "chunfeng", label: "春风楷", family: '"LianziChunfeng", "KaiTi", serif' },
  { key: "qiuhong", label: "秋鸿楷", family: '"LianziQiuhong", "KaiTi", serif' },
  { key: "xingkai", label: "夏行楷", family: '"LianziXingKai", "KaiTi", cursive' },
  { key: "xingshu", label: "志莽行书", family: '"LianziXingShu", cursive' },
  { key: "shoushu", label: "手书体", family: '"LianziShoushu", cursive' },
  { key: "muyaoSoft", label: "沐瑶软笔", family: '"LianziMuyaoSoft", cursive' },
  { key: "muyaoFree", label: "沐瑶随心", family: '"LianziMuyaoFree", cursive' },
  { key: "foxi", label: "佛系体", family: '"LianziFoxi", cursive' },
];

const COLS = 25; // 固定每行 25 字
const MIN_ROWS = 10;

const fontKey = ref("kaishu");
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
