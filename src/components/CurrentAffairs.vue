<template>
  <section class="kq-card affairs" aria-labelledby="affairs-title">
    <header class="affairs-head">
      <h3 id="affairs-title">最新时政</h3>
      <span aria-live="polite">共 {{ visibleItems.length }} 篇<span class="hint-open"> · 新窗口打开原文</span></span>
      <button class="btn small settings" type="button" :aria-expanded="settingsOpen"
              aria-controls="affairs-settings" @click="toggleSettings">设置</button>
    </header>
    <div v-show="settingsOpen" id="affairs-settings">
      <template v-if="canUpdate">
        <p>从《求是》当期目录、中央全会、全国两会、考察调研和沪鄂统计公报中查找新资料，去重后存入数据库。</p>
        <button type="button" class="btn primary" :disabled="loading || updating" @click="refresh(true)">
          {{ updating ? "正在拉取…" : "立即更新" }}
        </button>
      </template>
      <p v-else>{{ permissionStatus }}</p>
      <p v-if="latest">上次检查 {{ new Date(latest.checkedAt).toLocaleString("zh-CN", { timeZone: "Asia/Shanghai" }) }}
        · 成功 {{ latest.total - latest.failed.length }}/{{ latest.total }} 个来源 · 新增 {{ latest.added }} 篇
      </p>
      <p v-if="latest?.failed.length">未能读取{{ latest.failed.join("、") }}，已保留历史资料。</p>
      <button v-if="!canUpdate" type="button" class="btn small" :disabled="loading" @click="refresh(false)">刷新列表</button>
    </div>
    <p v-if="status" role="status">{{ status }}</p>
    <div class="filters" role="group" aria-label="按资料类别筛选">
      <button
        v-for="name in categories"
        :key="name"
        type="button"
        :aria-pressed="active === name"
        @click="active = name"
      >{{ name }}</button>
    </div>
    <ul>
      <li v-for="item in visibleItems.slice(0, limit)" :key="item.url">
        <a :href="item.url" target="_blank" rel="noopener noreferrer">
          <span class="entry">
            <span class="title">{{ item.title }}</span>
            <span class="meta">
              <span v-if="active === '全部'" class="category">{{ item.category }}</span>
              <span>{{ item.source }}</span>
              <time :datetime="item.date">{{ item.date }}</time>
            </span>
          </span>
          <span class="arrow" aria-hidden="true">↗</span>
        </a>
      </li>
    </ul>
    <button v-if="limit < visibleItems.length" type="button" class="btn more" @click="limit += pageSize">
      查看更多（剩余 {{ visibleItems.length - limit }} 篇）
    </button>
    <footer>
      更多资料
      <a href="https://www.qstheory.cn/" target="_blank" rel="noopener noreferrer">求是网</a>
      <a href="https://www.12371.cn/special/lczgzyqh/" target="_blank" rel="noopener noreferrer">历次中央全会</a>
      <a href="https://www.news.cn/politics/leaders/xijinping/kcdy.htm" target="_blank" rel="noopener noreferrer">考察调研</a>
    </footer>
  </section>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import { currentAffairs } from "../data/currentAffairs";
import { supabase } from "../lib/supabase";

const categories = ["全部", ...currentAffairs.map(group => group.name)];
const active = ref("全部");
const pageSize = 25;
const limit = ref(pageSize);
watch(active, () => { limit.value = pageSize; });
const items = ref(currentAffairs
  .flatMap(group => group.items.map(item => ({ ...item, category: group.name })))
  .sort((a, b) => b.date.localeCompare(a.date)));
const visibleItems = computed(() =>
  active.value === "全部" ? items.value : items.value.filter(item => item.category === active.value)
);

const local = ["localhost", "127.0.0.1", "[::1]"].includes(location.hostname);
const endpoint = local ? import.meta.env.BASE_URL + "api/current-affairs"
  : "https://sinandaohang-affairs.vercel.app/api/current-affairs";
const canUpdate = ref(local);
const permissionStatus = ref("");
const settingsOpen = ref(false);
const loading = ref(false);
const updating = ref(false);
const latest = ref(null);
const status = ref("");

async function authHeaders() {
  if (local) return {};
  const { data: { session } } = await supabase.auth.getSession();
  return session ? { Authorization: "Bearer " + session.access_token } : {};
}

async function toggleSettings() {
  settingsOpen.value = !settingsOpen.value;
  if (!settingsOpen.value || local) return;
  canUpdate.value = false;
  permissionStatus.value = "正在确认更新权限…";
  try {
    const response = await fetch(endpoint + "?permissions=1", {
      headers: await authHeaders(), redirect: "error", signal: AbortSignal.timeout(15000),
    });
    if (!response.ok) throw new Error();
    canUpdate.value = (await response.json()).canUpdate === true;
    permissionStatus.value = "仅管理员可拉取新资料。";
  } catch {
    permissionStatus.value = "无法确认更新权限，请稍后重新打开设置。";
  }
}

async function refresh(update) {
  if (loading.value || updating.value) return;
  const busy = update ? updating : loading;
  busy.value = true;
  status.value = update ? "正在检查官方目录…" : "正在读取数据库…";
  try {
    const response = await fetch(endpoint, {
      redirect: "error", signal: AbortSignal.timeout(update ? 65000 : 20000),
      ...(update ? {
        method: "POST", headers: { "Content-Type": "application/json", ...await authHeaders() }, body: "{}",
      } : {}),
    });
    const data = await response.json();
    if (!response.ok || !data.items?.length) {
      status.value = (data.error || "读取失败。") + "已保留当前列表。";
      return;
    }
    items.value = data.items;
    latest.value = data.latest;
    status.value = "";
    if (update) {
      const { added, total, failed } = data.latest;
      const result = failed.length === total ? "所有来源均未能读取" :
        failed.length ? "部分来源更新完成" : "更新完成";
      status.value = result + "，新增 " + added + " 篇，数据库共 " + data.items.length + " 篇。";
    }
  } catch {
    status.value = "未能连接更新服务，已保留当前列表。";
  } finally {
    busy.value = false;
  }
}

onMounted(() => refresh(false));
</script>

<style scoped>
.affairs { margin-top: 20px; }
.affairs-head, .meta, footer {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 3px 14px;
  color: var(--muted);
  font-size: 13px;
}
.affairs-head h3 { font-size: 22px; }
.settings { margin-left: auto; }
#affairs-settings {
  margin-top: 12px;
  padding: 14px;
  background: var(--surface-2);
  border-radius: var(--r);
}
.affairs p { margin: 8px 0; font-size: 14px; color: var(--ink-2); }
.affairs p:first-child { margin-top: 0; }
.affairs p:last-child { margin-bottom: 0; }
.more { display: block; margin: 0 auto 16px; }
.filters { display: flex; flex-wrap: wrap; gap: 8px; margin: 14px 0 18px; }
.filters button {
  padding: 6px 12px;
  border: 1px solid var(--line);
  border-radius: var(--r);
  background: transparent;
  color: var(--ink-2);
  font: inherit;
  font-size: 14px;
  cursor: pointer;
}
.filters button:hover { border-color: var(--jade); }
.filters button[aria-pressed="true"] {
  color: white;
  background: var(--jade);
  border-color: var(--jade);
}
ul { list-style: none; padding: 0; margin: 0; }
li, footer { border-top: 1px solid var(--line); }
li a {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 0;
  text-decoration: none;
}
.entry { flex: 1; }
.title { font-weight: 600; }
.meta { margin-top: 4px; }
.category { color: var(--jade); }
time { margin-left: auto; font-variant-numeric: tabular-nums; }
.arrow { color: var(--seal); font-size: 18px; }
li a:hover .title, li a:focus-visible .title { color: var(--seal); text-decoration: underline; }
footer { padding-top: 16px; }
footer a { color: var(--seal); text-underline-offset: 3px; }
@media (max-width: 560px) {
  .affairs { padding: 16px; }
  .hint-open { display: none; }
  .affairs-head { align-items: center; }
  .filters button { padding: 7px 9px; font-size: 13px; }
  .meta { gap: 2px 10px; font-size: 12px; }
  time { margin-left: 0; }
}
</style>
