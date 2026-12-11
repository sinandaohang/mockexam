import { createRouter, createWebHashHistory } from "vue-router";
import { useAuthStore } from "../stores/auth";

const routes = [
  { path: "/", name: "home", component: () => import("../views/HomeView.vue") },
  { path: "/papers", name: "papers", component: () => import("../views/PapersView.vue") },
  { path: "/exam/:paperId", name: "exam", component: () => import("../views/ExamView.vue") },
  { path: "/lianzi", name: "lianzi", component: () => import("../views/LianziView.vue") },
  { path: "/analysis", name: "analysis", component: () => import("../views/AnalysisView.vue") },
  {
    path: "/login",
    name: "login",
    component: () => import("../views/AuthView.vue"),
    meta: { public: true },
  },
  {
    path: "/update-password",
    name: "update-password",
    component: () => import("../views/UpdatePasswordView.vue"),
    meta: { public: true },
  },
  { path: "/:pathMatch(.*)*", redirect: "/" },
];

const router = createRouter({
  history: createWebHashHistory(import.meta.env.BASE_URL),
  routes,
});

router.beforeEach((to) => {
  const auth = useAuthStore();
  if (!to.meta.public && !auth.session) {
    return {
      path: "/login",
      query: to.fullPath !== "/" ? { redirect: to.fullPath } : {},
    };
  }
  if (to.path === "/login" && auth.session) return "/";
});

export default router;
