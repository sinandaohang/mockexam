import pg from "pg";
import { readFileSync } from "node:fs";
import { parseEnv } from "node:util";

export function settings() {
  let file = {};
  try { file = parseEnv(readFileSync(new URL("../.env.local", import.meta.url), "utf8")); }
  catch (e) { if (e.code !== "ENOENT") throw e; }
  return { ...file, ...process.env };
}

export function makePool(connectionString) {
  if (!connectionString) throw new Error("DATABASE_URL is required");
  const url = new URL(connectionString);
  if (!["postgres:", "postgresql:"].includes(url.protocol)) throw new Error("Invalid database configuration");
  // 远端连接始终验证证书，不允许连接串降级 TLS。
  const local = ["localhost","127.0.0.1","[::1]"].includes(url.hostname);
  if (!local) {
    for (const name of ["sslmode","ssl","sslcert","sslkey","sslrootcert"]) url.searchParams.delete(name);
  }
  const pool = new pg.Pool({
    connectionString:url.href, ssl:local ? undefined : { rejectUnauthorized:true },
    enableChannelBinding:true, max:4, connectionTimeoutMillis:12000, idleTimeoutMillis:15000,
    allowExitOnIdle:true,
  });
  pool.on("error", () => console.error("数据库连接中断"));
  return pool;
}
