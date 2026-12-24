import { makePool, settings } from "../postgres.mjs";
import { initialize, updateAffairs } from "./db.mjs";

const pool = makePool(settings().DATABASE_URL);
try {
  const seeded = await initialize(pool);
  const { items, latest } = await updateAffairs(pool);
  console.log("导入初始资料", seeded, "篇，数据库共", items.length, "篇", latest);
  if (latest.failed.length) process.exitCode = 1;
} catch (e) {
  console.error("时政更新失败", e.code || e.name);
  process.exitCode = 1;
} finally {
  await pool.end();
}
