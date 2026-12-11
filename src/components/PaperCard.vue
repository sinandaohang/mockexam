<template>
  <div class="paper-card" @click="$emit('open')">
    <div class="pc-top">
      <h3 class="pc-title">{{ paper.title }}</h3>
      <div class="pc-side">
        <span class="pc-seal" :class="{ done }">{{ done ? "已做" : "未做" }}</span>
        <a
          v-if="pdf"
          class="pc-dl"
          :href="pdf"
          :download="paper.title + '.pdf'"
          title="下载试卷 PDF"
          aria-label="下载试卷 PDF"
          @click.stop
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><polyline points="7 10 12 15 17 10" /><line x1="12" y1="15" x2="12" y2="3" /></svg>
        </a>
      </div>
    </div>
    <div class="pc-meta">
      <span v-if="paper.region">{{ paper.region }}</span>
      <span>{{ paper.total_questions || "-" }} 题</span>
      <span>{{ paper.duration_minutes || "-" }} 分钟</span>
    </div>
    <div class="pc-foot">
      <span>{{ done ? "查看解析" : "开始做题" }}</span>
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 6l6 6-6 6" /></svg>
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { paperPdf } from "../lib/paperPdf";

const props = defineProps({
  paper: { type: Object, required: true },
  done: { type: Boolean, default: false },
});
defineEmits(["open"]);

const pdf = computed(() => paperPdf(props.paper.title));
</script>
