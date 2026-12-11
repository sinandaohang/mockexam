<template>
  <Masthead>
    <span v-if="auth.user" class="mast-user">{{ auth.user.email }}</span>
    <button class="btn small" type="button" @click="onLogout">退出登录</button>
  </Masthead>

  <main class="wrap">
    <section class="app-view">
      <div class="hero">
        <p class="hero-kicker">行测在线模考</p>
        <h1 class="hero-title">循向而行，以题导学</h1>
        <p class="hero-lead">
          收拢历年模拟套卷、命题考情与硬笔练字。择其一而进，在练习里辨明方向。
        </p>
      </div>

      <div class="module-list">
        <ModuleCard title="模拟套卷" desc="行测模拟套卷，在线做题与解析" to="/papers">
          <template #icon>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 3h6a2 2 0 0 1 2 2v0M9 3a2 2 0 0 0-2 2H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-2a2 2 0 0 0-2-2z" /><path d="M9 12h6M9 16h4" /></svg>
          </template>
        </ModuleCard>
        <ModuleCard title="考情分析" desc="各科目、各地区题型分布与年度趋势" to="/analysis">
          <template #icon>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><line x1="3" y1="3" x2="3" y2="21" /><line x1="3" y1="21" x2="21" y2="21" /><rect x="7" y="12" width="3" height="6" /><rect x="12" y="8" width="3" height="10" /><rect x="17" y="4" width="3" height="14" /></svg>
          </template>
        </ModuleCard>
        <ModuleCard title="练字" desc="硬笔书法方格稿纸练习（建设中）" to="/lianzi">
          <template #icon>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19l7-7 3 3-7 7-3-3z" /><path d="M18 13l-1.5-7.5L2 2l3.5 14.5L13 18l5-5z" /><path d="M2 2l7.586 7.586" /><circle cx="11" cy="11" r="2" /></svg>
          </template>
        </ModuleCard>
      </div>
    </section>
  </main>
</template>

<script setup>
import { useRouter } from "vue-router";
import { useAuthStore } from "../stores/auth";
import Masthead from "../components/Masthead.vue";
import ModuleCard from "../components/ModuleCard.vue";

const auth = useAuthStore();
const router = useRouter();

async function onLogout() {
  await auth.signOut();
  router.replace("/login");
}
</script>
