import { createApp } from "vue";
import { createPinia } from "pinia";
import App from "./App.vue";
import router from "./router";
import { useAuthStore } from "./stores/auth";
import "./styles/style.css";
import "./styles/exam.css";
import "./styles/lianzi.css";
import "./styles/analysis.css";

const app = createApp(App);
app.use(createPinia());

const auth = useAuthStore();
// 先完成初始 session（会消费 URL hash 里的重置 token 并清理地址栏），再挂载路由
auth.init().then(() => {
  app.use(router);
  app.mount("#app");
});
