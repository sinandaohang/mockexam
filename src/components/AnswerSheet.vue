<template>
  <div class="sheet-legend">
    <span><i class="lg done"></i>已答</span>
    <span><i class="lg empty"></i>未答</span>
    <span><i class="lg ok"></i>答对</span>
    <span><i class="lg bad"></i>答错</span>
  </div>
  <div class="sheet-body">
    <div v-for="g in groups" :key="g.id" class="sheet-sec">
      <h4>{{ g.name }}</h4>
      <div class="sheet-grid">
        <button
          v-for="it in g.items"
          :key="it.i"
          :class="cellClass(it)"
          type="button"
          @click="$emit('jump', it.i)"
        >{{ it.i + 1 }}</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  sections: { type: Array, default: () => [] },
  questions: { type: Array, default: () => [] },
  answers: { type: Object, required: true },
  submitted: { type: Boolean, default: false },
  pcMode: { type: Boolean, default: false },
  currentIdx: { type: Number, default: 0 },
});
defineEmits(["jump"]);

const groups = computed(() =>
  props.sections
    .map((s) => ({
      id: s.id,
      name: s.name,
      items: props.questions
        .map((q, i) => ({ q, i }))
        .filter((x) => x.q.section_id === s.id),
    }))
    .filter((g) => g.items.length)
);

function cellClass(it) {
  const q = it.q;
  const ua = props.answers[q.question_no];
  let cls = "cell";
  if (props.submitted) {
    const ok = ua != null && (q.correct_options || []).includes(ua);
    cls += ua == null ? " empty" : ok ? " ok" : " bad";
  } else {
    if (ua != null) cls += " done";
    if (!props.pcMode && it.i === props.currentIdx) cls += " cur";
  }
  return cls;
}
</script>
