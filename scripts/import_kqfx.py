#!/usr/bin/env python3
"""
把「政治理论」考情分析题库（research/政治理论题库_去重98题.csv + 出处台账）
写入 Supabase，挂在一张「虚拟试卷」下（source_paper_id=kqfx-zzll-gk-std）。

复用现有 papers / materials / questions 三表，不新建表：
  papers    : 一张 category='kqfx' 的已发布虚拟试卷（前端套卷列表按 category 排除）
  materials : 每道题的「出处」→ 文献名称 + 链接（content 存 URL）
  questions : 98 道题（source_question_id = 年份序号 ID，如 2025-01）

用法:
  python3 scripts/import_kqfx.py --dry-run   # 只解析、校验，不写库
  python3 scripts/import_kqfx.py             # 写入（幂等 upsert）

密钥: scripts/.env 里的 SUPABASE_URL / SUPABASE_SERVICE_KEY（service_role，绕过 RLS）
"""
import argparse
import csv
import glob
import hashlib
import html
import json
import os
import re
import sys
import urllib.request
import urllib.error

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SCRIPT_DIR)
RESEARCH = os.path.join(ROOT, "research")
CSV_PATH = os.path.join(RESEARCH, "政治理论题库_去重98题.csv")

KQ_SOURCE_ID = "kqfx-zzll-gk-std"
PAPER_TITLE = "国考行测 · 政治理论题库（2022—2027）"
URL_RE = re.compile(r"https?://[^\s；;，、。|)>\]]+")


def load_env():
    env = dict(os.environ)
    path = os.path.join(SCRIPT_DIR, ".env")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    return env


ENV = load_env()
URL = (ENV.get("SUPABASE_URL") or "").rstrip("/")
KEY = ENV.get("SUPABASE_SERVICE_KEY") or ""
AUTH = {"apikey": KEY, "Authorization": f"Bearer {KEY}"}


def rest_upsert(table, rows, on_conflict, retries=3):
    """批量 upsert，返回 representation（含 id）。"""
    import time
    url = f"{URL}/rest/v1/{table}?on_conflict={on_conflict}"
    headers = {
        **AUTH,
        "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates,return=representation",
    }
    body = json.dumps(rows, ensure_ascii=False).encode("utf-8")
    last = ""
    for i in range(retries):
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last = f"{e.code} {e.read().decode('utf-8', 'replace')[:300]}"
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(1.5 * (i + 1))
                continue
            raise RuntimeError(f"{table} upsert 失败: {last}")
        except Exception as e:  # noqa
            last = str(e)
            time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"{table} upsert 重试失败: {last}")


def rest_delete(table, filt, retries=3):
    """按过滤条件删除（service_role 绕过 RLS）。"""
    import time
    url = f"{URL}/rest/v1/{table}?{filt}"
    headers = {**AUTH, "Prefer": "return=minimal"}
    last = ""
    for i in range(retries):
        req = urllib.request.Request(url, headers=headers, method="DELETE")
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status
        except urllib.error.HTTPError as e:
            last = f"{e.code} {e.read().decode('utf-8', 'replace')[:200]}"
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(1.5 * (i + 1))
                continue
            raise RuntimeError(f"{table} delete 失败: {last}")
        except Exception as e:  # noqa
            last = str(e)
            time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"{table} delete 重试失败: {last}")


def esc_paras(text):
    """纯文本 → 每个换行一段 <p>…</p>（转义 HTML）。"""
    parts = [html.escape(x.strip()) for x in (text or "").split("\n") if x.strip()]
    return "".join(f"<p>{p}</p>" for p in parts)


def parse_ledgers():
    """返回 {id: {title, org, urls}}，ID 形如 2025-01；urls 为该题的全部出处链接。"""
    src = {}
    for fp in sorted(glob.glob(os.path.join(RESEARCH, "出处台账_20*.md"))):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line.startswith("|"):
                continue
            cells = [c.strip() for c in line.strip("|").split("|")]
            if len(cells) < 7:
                continue
            qid = cells[0]
            if not re.fullmatch(r"20\d\d-\d{2}", qid):
                continue
            urls = URL_RE.findall(cells[5])
            src[qid] = {
                "title": cells[1],
                "org": cells[2],
                "urls": urls,
            }
    return src


def mat_key(title, urls):
    return (title, tuple(urls))


def mat_id(title, urls):
    """材料稳定 ID：title + 全部 URL。"""
    return "src-" + hashlib.sha1(f"{title}|{'|'.join(urls)}".encode()).hexdigest()[:16]


def build():
    src = parse_ledgers()
    with open(CSV_PATH, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    # 每年内按文件顺序编号（与出处台账一致）
    seq = {}
    mapped = []
    for r in rows:
        y = r["年份"]
        seq[y] = seq.get(y, 0) + 1
        mapped.append((f"{y}-{seq[y]:02d}", r))

    # 按 年份升序、年内序号升序 分配 question_no
    mapped.sort(key=lambda x: x[0])
    letter = {"A": 0, "B": 1, "C": 2, "D": 3}

    # 材料（出处）去重：key=(title, urls)；content 存 URL 的 JSON 数组（可能多条）
    materials = {}
    for qid, r in mapped:
        s = src.get(qid, {})
        title = s.get("title", "").strip()
        urls = [u for u in s.get("urls", []) if u]
        if not title and not urls:
            title = "出处未收录"
        key = mat_key(title, urls)
        if key not in materials:
            materials[key] = {
                "source_material_id": mat_id(title, urls),
                "title": title,
                "content": json.dumps(urls, ensure_ascii=False),
            }

    questions = []
    for no, (qid, r) in enumerate(mapped, start=1):
        s = src.get(qid, {})
        title = s.get("title", "").strip()
        urls = [u for u in s.get("urls", []) if u]
        if not title and not urls:
            title = "出处未收录"
        smid = materials[mat_key(title, urls)]["source_material_id"]
        ans = (r["正确答案"] or "").strip().upper()
        rate = r["正确率(%)"].strip()
        questions.append({
            "qid": qid,
            "question_no": no,
            "source_question_id": qid,
            "stem": esc_paras(r["题干"]),
            "options": [esc_paras(r["选项A"]), esc_paras(r["选项B"]),
                        esc_paras(r["选项C"]), esc_paras(r["选项D"])],
            "correct_options": [letter[ans]] if ans in letter else [],
            "analysis": esc_paras(r["解析"]),
            "correct_rate": float(rate) if rate else None,
            "source_material_id": smid,
        })
    return mapped, materials, questions


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--reset", action="store_true", help="先删除该虚拟试卷下的旧题目/材料再导入")
    args = ap.parse_args()

    if not URL or not KEY:
        sys.exit("缺少 SUPABASE_URL / SUPABASE_SERVICE_KEY（scripts/.env）")

    mapped, materials, questions = build()
    years = {}
    for q in questions:
        years[q["qid"][:4]] = years.get(q["qid"][:4], 0) + 1
    print(f"题目 {len(questions)} 道；材料 {len(materials)} 条；年份 {years}")

    if args.dry_run:
        print("dry-run，未写库。示例：")
        print(json.dumps(questions[0], ensure_ascii=False, indent=2)[:600])
        return

    # 1) 虚拟试卷
    [paper] = rest_upsert("papers", [{
        "source_paper_id": KQ_SOURCE_ID,
        "title": PAPER_TITLE,
        "region": "国考",
        "category": "kqfx",
        "total_questions": len(questions),
        "is_free": True,
        "status": "published",
        "source": "kqfx",
    }], "source_paper_id")
    pid = paper["id"]
    print("试卷 id:", pid)

    if args.reset:
        rest_delete("questions", f"paper_id=eq.{pid}")
        rest_delete("materials", f"paper_id=eq.{pid}")
        print("已清空旧题目/材料")

    # 2) 材料
    mat_rows = [{"paper_id": pid, **m} for m in materials.values()]
    mat_res = rest_upsert("materials", mat_rows, "paper_id,source_material_id")
    smid_to_id = {m["source_material_id"]: m["id"] for m in mat_res}
    print("材料 upsert:", len(mat_res))

    # 3) 题目
    q_rows = []
    for q in questions:
        q_rows.append({
            "paper_id": pid,
            "question_no": q["question_no"],
            "question_type": 1,
            "source_question_id": q["source_question_id"],
            "stem": q["stem"],
            "options": q["options"],
            "correct_options": q["correct_options"],
            "analysis": q["analysis"],
            "correct_rate": q["correct_rate"],
            "is_objective": True,
            "material_id": smid_to_id.get(q["source_material_id"]),
        })
    q_res = rest_upsert("questions", q_rows, "paper_id,question_no")
    print("题目 upsert:", len(q_res))
    print("完成。")


if __name__ == "__main__":
    main()
