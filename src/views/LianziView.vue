<template>
  <header class="topbar">
    <router-link to="/" class="back-link" title="返回">‹</router-link>
    <span class="brand">练字</span>
  </header>

  <main class="wrap lianzi-main">
    <section class="lianzi-wrap">
      <div class="lianzi-toolbar">
        <label class="lianzi-field">字体
          <select v-model="fontKey">
            <option v-for="f in FONTS" :key="f.key" :value="f.key">{{ f.label }}</option>
          </select>
        </label>
        <label class="lianzi-field">每行字数
          <select v-model.number="columns">
            <option :value="20">20</option>
            <option :value="25">25</option>
            <option :value="30">30</option>
          </select>
        </label>
      </div>

      <textarea
        v-model="text"
        class="lianzi-input"
        placeholder="在此输入或粘贴要练习的文字，回车可分段……"
      ></textarea>

      <div class="sheet-paper">
        <div class="sheet-title">申论答题纸</div>
        <div class="sheet-sub">请用「{{ currentFont.label }}」作答</div>
        <div class="sheet-info">
          <span>姓名：<i></i></span>
          <span>准考证号：<i></i></span>
        </div>

        <div class="sheet-grid" :style="{ '--cols': columns, fontFamily: currentFont.family }">
          <div v-for="(row, ri) in rows" :key="ri" class="sheet-row">
            <div v-for="(ch, ci) in row" :key="ci" class="sheet-cell">{{ ch }}</div>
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
  { key: "kaishu", label: "楷书", family: '"LianziKai", "KaiTi", serif' },
  { key: "xingkai", label: "行楷", family: '"LianziXingKai", "KaiTi", cursive' },
  { key: "xingshu", label: "行书", family: '"LianziXingShu", cursive' },
];

const MIN_ROWS = 10;

const fontKey = ref("kaishu");
const columns = ref(20);
const text = ref("");

const currentFont = computed(() => FONTS.find((f) => f.key === fontKey.value) || FONTS[0]);

// 把文字排成「每行 columns 个格子」，回车强制换行，不足补齐空格
const rows = computed(() => {
  const cols = columns.value;
  const out = [];
  const paras = String(text.value || "").split("\n");
  for (const p of paras) {
    const chars = Array.from(p);
    if (chars.length === 0) {
      out.push(new Array(cols).fill(""));
      continue;
    }
    for (let i = 0; i < chars.length; i += cols) {
      const chunk = chars.slice(i, i + cols);
      while (chunk.length < cols) chunk.push("");
      out.push(chunk);
    }
  }
  while (out.length < MIN_ROWS) out.push(new Array(cols).fill(""));
  return out;
});

const charCount = computed(
  () => Array.from(text.value || "").filter((c) => c !== "\n" && c !== " ").length
);
</script>
