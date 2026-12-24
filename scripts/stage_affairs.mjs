// 仅打包时政接口所需文件。部署目录须位于项目之外。
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";

const output = mkdtempSync(join(tmpdir(), "sinan-affairs-"));
const files = [
  "api/current-affairs.js", "server/postgres.mjs", "server/affairs/db.mjs",
  "server/affairs/sources.mjs", "src/data/currentAffairs.js", "src/lib/supabaseConfig.js",
];
for (const file of files) {
  mkdirSync(join(output, dirname(file)), { recursive: true });
  copyFileSync(new URL("../" + file, import.meta.url), join(output, file));
}
const { packages } = JSON.parse(readFileSync(new URL("../package-lock.json", import.meta.url), "utf8"));
const dependencies = { pg: packages["node_modules/pg"].version, parse5: packages["node_modules/parse5"].version };
writeFileSync(join(output, "package.json"), JSON.stringify({
  name: "sinandaohang-affairs", private: true, type: "module", dependencies,
}));
writeFileSync(join(output, "vercel.json"), JSON.stringify({
  functions: { "api/current-affairs.js": { maxDuration: 60 } },
}));
mkdirSync(join(output, "public"));
writeFileSync(join(output, "public/index.html"), "Current affairs API");
console.log(output);
