<template>
  <header class="topbar">
    <router-link to="/" class="back-link" title="返回">‹</router-link>
    <span class="brand">模拟套卷</span>
  </header>

  <main class="wrap">
    <section class="app-view">
      <header class="app-head">
        <div class="app-heading">
          <h2 class="app-h2">选择套卷</h2>
          <p class="app-sub">点击套卷，进入做题</p>
        </div>
      </header>

      <div v-if="loading" class="loading">加载中…</div>
      <div v-else-if="error" class="empty">加载失败：{{ error }}</div>
      <div v-else-if="!papers.length" class="empty">暂无套卷</div>
      <div v-else class="paper-list">
        <PaperCard
          v-for="p in papers"
          :key="p.id"
          :paper="p"
          :done="paperDone(p.id)"
          @open="open(p)"
        />
      </div>
    </section>
  </main>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { supabase } from "../lib/supabase";
import PaperCard from "../components/PaperCard.vue";

const router = useRouter();
const papers = ref([]);
const loading = ref(true);
const error = ref("");

function paperDone(id) {
  try {
    const r = JSON.parse(localStorage.getItem("mockexam_exam_" + id) || "null");
    return !!(r && r.submitted);
  } catch (e) {
    return false;
  }
}

function open(p) {
  router.push("/exam/" + encodeURIComponent(p.id));
}

onMounted(async () => {
  const { data, error: err } = await supabase
    .from("papers")
    .select("id,source_paper_id,title,year,region,total_questions,duration_minutes")
    .eq("status", "published")
    .or("category.is.null,category.neq.kqfx")
    .order("source_paper_id", { ascending: false });
  loading.value = false;
  if (err) {
    error.value = err.message;
    return;
  }
  papers.value = data || [];
});
</script>
