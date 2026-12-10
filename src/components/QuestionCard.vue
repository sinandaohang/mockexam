<template>
  <div class="q-head"><span class="q-no">第 {{ index + 1 }} 题</span></div>
  <div class="q-stem" v-html="question.stem"></div>
  <div class="opts">
    <button
      v-for="(opt, oi) in question.options || []"
      :key="oi"
      class="opt"
      :class="optClass(oi)"
      :disabled="submitted"
      type="button"
      @click="$emit('choose', oi)"
    >
      <span class="opt-letter">{{ LETTERS[oi] || oi + 1 }}</span>
      <span class="opt-content" v-html="opt"></span>
    </button>
  </div>

  <div v-if="submitted" class="analysis" :class="analysis.ok ? 'ok' : 'wrong'">
    <div class="analysis-head">{{ analysis.head }}</div>
    <div class="analysis-body" v-html="question.analysis || '暂无解析'"></div>
  </div>
</template>

<script setup>
import { computed } from "vue";

const LETTERS = "ABCDEFG";

const props = defineProps({
  question: { type: Object, required: true },
  index: { type: Number, required: true },
  answer: { type: Number, default: null },
  submitted: { type: Boolean, default: false },
});
defineEmits(["choose"]);

function optClass(oi) {
  const correct = props.question.correct_options || [];
  const ua = props.answer;
  if (props.submitted) {
    if (correct.includes(oi)) return "correct";
    if (ua === oi) return "wrong";
    return "";
  }
  return ua === oi ? "selected" : "";
}

const analysis = computed(() => {
  const correct = props.question.correct_options || [];
  const ua = props.answer;
  const ok = ua != null && correct.includes(ua);
  const letters = correct.map((x) => LETTERS[x] || x + 1).join("");
  const result = ua == null ? "未作答" : ok ? "回答正确" : "回答错误";
  return { ok, head: `${result} · 正确答案：${letters}` };
});
</script>
