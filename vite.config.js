import { defineConfig } from "vite";
import { affairsPlugin } from "./server/affairs/api.mjs";
import vue from "@vitejs/plugin-vue";

// GitHub Pages 部署在 https://<user>.github.io/mockexam/ 子路径下，
// base 必须与仓库名一致，否则静态资源 404。
export default defineConfig({
  base: "/mockexam/",
  plugins: [vue(), affairsPlugin()],
});
