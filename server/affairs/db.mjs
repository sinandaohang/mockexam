import { currentAffairs } from "../../src/data/currentAffairs.js";
import { collect } from "./sources.mjs";

const seed = currentAffairs.flatMap(group =>
  group.items.map(item => ({ ...item, category: group.name }))
);

async function insert(db, items) {
  const { rowCount } = await db.query(`
    INSERT INTO current_affairs.articles (url, title, category, source, published)
    SELECT url, title, category, source, date
    FROM jsonb_to_recordset($1) AS a(url text, title text, category text, source text, date date)
    ON CONFLICT DO NOTHING`, [JSON.stringify(items)]);
  return rowCount;
}

async function transaction(pool, run) {
  const db = await pool.connect();
  try {
    await db.query("BEGIN");
    const value = await run(db);
    await db.query("COMMIT");
    return value;
  } catch (e) {
    await db.query("ROLLBACK").catch(() => {});
    throw e;
  } finally {
    db.release();
  }
}

export function initialize(pool) {
  return transaction(pool, async db => {
    await db.query(`
      SELECT pg_advisory_xact_lock(82651249);
      CREATE SCHEMA IF NOT EXISTS current_affairs;
      CREATE TABLE IF NOT EXISTS current_affairs.articles (
        url text PRIMARY KEY CHECK (url LIKE 'https://%'),
        title text NOT NULL,
        category text NOT NULL,
        source text NOT NULL,
        published date NOT NULL,
        created_at timestamptz NOT NULL DEFAULT now()
      );
      CREATE UNIQUE INDEX IF NOT EXISTS affairs_category_title
        ON current_affairs.articles (category, replace(title, ' ', ''));
      CREATE TABLE IF NOT EXISTS current_affairs.updates (
        id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        checked_at timestamptz NOT NULL DEFAULT now(),
        added integer NOT NULL,
        total integer NOT NULL,
        failed text[] NOT NULL
      );
    `);
    return insert(db, seed);
  });
}

export async function readAffairs(db) {
  const { rows: [data] } = await db.query(`
    SELECT
      (SELECT json_agg(a ORDER BY a.date DESC, a.title) FROM (
        SELECT url, title, category, source, to_char(published,'YYYY-MM-DD') AS date
        FROM current_affairs.articles
      ) a) AS items,
      (SELECT row_to_json(u) FROM (
        SELECT checked_at AS "checkedAt", added, total, failed
        FROM current_affairs.updates ORDER BY id DESC LIMIT 1
      ) u) AS latest`);
  return data;
}

export async function updateAffairs(pool, fetchItems = collect) {
  const { items, total, failed } = await fetchItems();
  return transaction(pool, async db => {
    await db.query("SELECT pg_advisory_xact_lock(82651249)");
    const added = await insert(db, items);
    await db.query(`
      INSERT INTO current_affairs.updates (added, total, failed)
      VALUES ($1, $2, $3)`, [added, total, failed]);
    return readAffairs(db);
  });
}
