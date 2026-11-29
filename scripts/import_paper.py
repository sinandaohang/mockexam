#!/usr/bin/env python3
"""
把启禾模考 API 的单行 JSON（一份试卷）导入 Supabase。

用法:
  python3 scripts/import_paper.py <试卷.txt> [选项]

选项:
  --img=supabase|hotlink   图片处理: 镜像到 Supabase Storage(默认) 或 保留外链
  --status=published|draft 入库后状态(默认 published，前端才可见)
  --dry-run                只解析、不联网、不入库，打印统计

密钥:
  从环境变量或脚本同目录的 .env 读取:
    SUPABASE_URL=https://xxxx.supabase.co
    SUPABASE_SERVICE_KEY=eyJ...   (service_role，切勿提交)
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
from datetime import datetime

import requests

BUCKET = "question-images"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(SCRIPT_DIR, ".cache", "images")
IMG_RE = re.compile(r'<img[^>]+src="([^"]+)"')


# ---------------- 配置 ----------------
def load_env():
    """优先环境变量，其次 scripts/.env。"""
    env = dict(os.environ)
    env_path = os.path.join(SCRIPT_DIR, ".env")
    if os.path.exists(env_path):
        for line in open(env_path, encoding="utf-8"):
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


# ---------------- Supabase REST / Storage ----------------
def rest_upsert(table, rows, on_conflict, retries=3):
    url = f"{URL}/rest/v1/{table}"
    headers = {**AUTH, "Content-Type": "application/json",
               "Prefer": "resolution=merge-duplicates,return=representation"}
    params = {"on_conflict": on_conflict}
    last = None
    for attempt in range(retries):
        r = requests.post(url, headers=headers, params=params, json=rows, timeout=120)
        if r.status_code in (200, 201):
            return r.json()
        last = r
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(1.5 * (attempt + 1))
            continue
        break
    raise RuntimeError(f"{table} upsert 失败: {last.status_code} {last.text[:400]}")


def storage_upload(path, content, content_type):
    url = f"{URL}/storage/v1/object/{BUCKET}/{path}"
    headers = {"Authorization": f"Bearer {KEY}", "Content-Type": content_type, "x-upsert": "true"}
    r = requests.post(url, headers=headers, data=content, timeout=120)
    return r.status_code in (200, 201)


def public_url(path):
    return f"{URL}/storage/v1/object/public/{BUCKET}/{path}"


# ---------------- 图片处理 ----------------
def _img_ext(url, content_type=""):
    path = url.split("?")[0]
    ext = os.path.splitext(path)[1].lower()
    if ext in (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".svg"):
        return ext
    if "jpeg" in content_type:
        return ".jpg"
    if "png" in content_type:
        return ".png"
    return ".png"


def mirror_images(urls, paper_key):
    """下载并上传到 Storage，返回 {原URL: 新公开URL}。失败的 URL 不出现在映射里。"""
    os.makedirs(CACHE_DIR, exist_ok=True)
    mapping = {}
    total = len(urls)
    for i, u in enumerate(sorted(urls), 1):
        try:
            h = hashlib.sha1(u.encode()).hexdigest()
            # 先探一次拿内容类型/字节（用本地缓存避免重复下载）
            cache_probe = os.path.join(CACHE_DIR, h)
            ct = "application/octet-stream"
            if os.path.exists(cache_probe + ".bin"):
                content = open(cache_probe + ".bin", "rb").read()
                ct = open(cache_probe + ".ct").read().strip() if os.path.exists(cache_probe + ".ct") else ct
            else:
                resp = requests.get(u, timeout=60)
                if resp.status_code != 200:
                    print(f"    [跳过] 图片下载失败 {resp.status_code}: {u[:80]}")
                    continue
                content = resp.content
                ct = resp.headers.get("Content-Type", ct)
                open(cache_probe + ".bin", "wb").write(content)
                open(cache_probe + ".ct", "w").write(ct)

            ext = _img_ext(u, ct)
            path = f"papers/{paper_key}/{h[:20]}{ext}"
            if storage_upload(path, content, ct):
                mapping[u] = public_url(path)
            else:
                print(f"    [跳过] 上传失败: {u[:80]}")
        except Exception as e:
            print(f"    [跳过] 图片异常 {e}: {u[:80]}")
        if i % 50 == 0 or i == total:
            print(f"    图片 {i}/{total}")
    return mapping


def rewrite_html(html, mapping):
    if not html or not mapping:
        return html
    for old, new in mapping.items():
        html = html.replace(f'src="{old}"', f'src="{new}"')
    return html


def collect_image_urls(paper):
    urls = set()
    for q in paper["questions"]:
        for field in (q.get("stem"), q.get("analysis")):
            if isinstance(field, str):
                urls.update(IMG_RE.findall(field))
        for o in (q.get("options") or []):
            if isinstance(o, str):
                urls.update(IMG_RE.findall(o))
        for m in (q.get("materials") or []):
            if isinstance(m, dict) and isinstance(m.get("content"), str):
                urls.update(IMG_RE.findall(m["content"]))
    return urls


# ---------------- 解析 ----------------
def parse_paper(path):
    data = json.load(open(path, encoding="utf-8"))["data"]
    title = data.get("source_title") or "未命名试卷"
    year_m = re.search(r"(\d{4})年", title)
    region_m = re.search(r"\d{4}年(.+?)(行测|申论)", title)
    duration = None
    try:
        s = datetime.strptime(data["exam_start_at"], "%Y-%m-%d %H:%M:%S")
        e = datetime.strptime(data["exam_end_at"], "%Y-%m-%d %H:%M:%S")
        duration = int((e - s).total_seconds() // 60)
    except Exception:
        pass
    return {
        "source_paper_id": str(data["paper_id"]),
        "exam_id": str(data.get("exam_id", "")),
        "title": title,
        "year": int(year_m.group(1)) if year_m else None,
        "region": region_m.group(1) if region_m else None,
        "category": "行测",
        "total_questions": len(data["questions"]),
        "duration_minutes": duration,
        "sections": data["sections"],
        "questions": data["questions"],
    }


# ---------------- 主流程 ----------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--img", choices=["supabase", "hotlink"], default="supabase")
    ap.add_argument("--status", choices=["published", "draft"], default="published")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    paper = parse_paper(args.file)
    urls = collect_image_urls(paper)
    print(f"试卷: {paper['title']}  (paper_id={paper['source_paper_id']})")
    print(f"  模块 {len(paper['sections'])} | 题目 {len(paper['questions'])} | 图片 {len(urls)}")

    if args.dry_run:
        q = paper["questions"][0]
        print("  dry-run 示例题: qno=%s type=%s 选项=%d 正确项=%s 题干=%r"
              % (q["question_no"], q["question_type"], len(q.get("options") or []),
                 q.get("answer_options"), (q.get("stem") or "")[:40]))
        return

    if not URL or not KEY:
        sys.exit("缺少 SUPABASE_URL / SUPABASE_SERVICE_KEY（见 scripts/.env）")

    t0 = time.time()
    # 1) 图片镜像（可选）
    mapping = {}
    if args.img == "supabase" and urls:
        print("  上传图片…")
        mapping = mirror_images(urls, paper["source_paper_id"])
        print(f"  图片完成: 成功 {len(mapping)}/{len(urls)}")
    rw = lambda h: rewrite_html(h, mapping)

    # 2) 试卷
    prow = {k: v for k, v in paper.items() if k not in ("sections", "questions")}
    prow["status"] = args.status
    paper_id = rest_upsert("papers", [prow], "source_paper_id")[0]["id"]

    # 3) 模块
    sec_rows = [{
        "paper_id": paper_id,
        "source_section_id": str(s["id"]),
        "name": s["name"],
        "sort": s["sort"],
        "question_count": s.get("question_count"),
        "start_question_no": s.get("start_question_no"),
    } for s in paper["sections"]]
    sec_res = rest_upsert("sections", sec_rows, "paper_id,sort")
    sec_map = {r["source_section_id"]: r["id"] for r in sec_res}

    # 4) 材料
    mat_by_src = {}
    for q in paper["questions"]:
        for m in (q.get("materials") or []):
            if isinstance(m, dict):
                mat_by_src[m["id"]] = m
    mat_map = {}
    if mat_by_src:
        mat_rows = [{
            "paper_id": paper_id,
            "source_material_id": mid,
            "title": m.get("title"),
            "content": rw(m.get("content")),
        } for mid, m in mat_by_src.items()]
        mat_res = rest_upsert("materials", mat_rows, "paper_id,source_material_id")
        mat_map = {r["source_material_id"]: r["id"] for r in mat_res}

    # 5) 题目
    q_rows = []
    for q in paper["questions"]:
        mats = q.get("materials") or []
        mat_id = mat_map.get(mats[0]["id"]) if mats and isinstance(mats[0], dict) else None
        q_rows.append({
            "paper_id": paper_id,
            "section_id": sec_map.get(str(q.get("section_id"))),
            "material_id": mat_id,
            "source_question_id": q.get("id"),
            "question_no": q["question_no"],
            "question_type": q.get("question_type", 1),
            "stem": rw(q.get("stem")),
            "options": [rw(o) for o in (q.get("options") or [])],
            "correct_options": q.get("answer_options") or [],
            "analysis": rw(q.get("analysis")),
            "correct_rate": q.get("correct_rate"),
            "is_objective": q.get("is_objective", True),
        })
    rest_upsert("questions", q_rows, "paper_id,question_no")

    print(f"  ✓ 已完成 paper_id={paper_id}，用时 {time.time()-t0:.1f}s，"
          f"模块 {len(sec_map)}、材料 {len(mat_map)}、题目 {len(q_rows)}")


if __name__ == "__main__":
    main()
