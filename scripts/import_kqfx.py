#!/usr/bin/env python3
"""
把「政治理论」考情分析题库（research/政治理论题库_去重98题.csv）
写入 Supabase，挂在一张「虚拟试卷」下（source_paper_id=kqfx-zzll-gk-std）。
题干出处直接读 CSV 的「参考来源文献 / 官方链接 / 来源类型 / 来源说明」四列。

复用现有 papers / materials / questions 三表，不新建表：
  papers    : 一张 category='kqfx' 的已发布虚拟试卷（前端套卷列表按 category 排除）
  materials : 每道题的出处 → content 存 {"stem":[{name,url,type,note}], "options":[...]}
  questions : 98 道题（source_question_id = 年份序号 ID，如 2025-01）

用法:
  python3 scripts/import_kqfx.py --dry-run   # 只解析、校验，不写库
  python3 scripts/import_kqfx.py             # 写入（幂等 upsert）

密钥: scripts/.env 里的 SUPABASE_URL / SUPABASE_SERVICE_KEY（service_role，绕过 RLS）
"""
import argparse
import csv
import hashlib
import html
import json
import os
import sys
import urllib.request
import urllib.error

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SCRIPT_DIR)
RESEARCH = os.path.join(ROOT, "research")
CSV_PATH = os.path.join(RESEARCH, "政治理论题库_去重98题.csv")

KQ_SOURCE_ID = "kqfx-zzll-gk-std"
PAPER_TITLE = "国考行测 · 政治理论题库（2022—2027）"

# 题干/材料出处改为直接读取 CSV 的「参考来源文献 / 官方链接 / 来源类型 / 来源说明」四列。

# 选项出处：某几个选项另有实质来源（区别于题干/材料本身），只给有实质内容的选项附链接。
# 结构：{id: [{label, name, url}]}；无实质来源的选项不列，前端就不显示「选项出处」。
OPTION_SOURCES = {
    "2022-06": [
        {"label": "③", "name": "《法治政府建设实施纲要（2021—2025年）》",
         "url": "http://cpc.people.com.cn/n1/2021/0811/c64387-32189902.html"},
    ],
    "2022-08": [
        {"label": "D", "name": "《关于实现巩固拓展脱贫攻坚成果同乡村振兴有效衔接的意见》",
         "url": "https://www.gov.cn/zhengce/2021-03/22/content_5594969.htm"},
    ],
    "2023-01": [
        {"label": "①⑤", "name": "《扎实推动共同富裕》",
         "url": "https://www.dswxyjy.org.cn/BIG5/n1/2021/1015/c423712-32255094.html"},
        {"label": "①⑤", "name": "“七一”讲话（2021-07-01）",
         "url": "https://www.ccdi.gov.cn/toutiao/202107/t20210701_245332.html"},
    ],
    "2024-08": [
        {"label": "④⑤", "name": "党的十九大报告（党的建设总要求）",
         "url": "https://cpc.people.com.cn/n1/2017/1028/c64094-29613660-15.html"},
    ],
    "2026-05": [
        {"label": "A/D", "name": "中央全面依法治国工作会议讲话（2020-11-16）",
         "url": "http://chinapeace.gov.cn/app/c100078/2020-11/17/content_12415268.shtml"},
    ],
    "2026-12": [
        {"label": "B/C", "name": "《加快建设教育强国》（《求是》2025年第11期）",
         "url": "https://www.ccps.gov.cn/xxsxk/zyls/202505/t20250531_167231.shtml"},
        {"label": "D", "name": "二十届中央政治局第五次集体学习讲话",
         "url": "http://politics.people.com.cn/n1/2023/0530/c1024-40001653.html"},
    ],
    "2027-01": [
        {"label": "①", "name": "二十届三中全会《决定》第（58）条",
         "url": "https://www.12371.cn/2024/08/14/ARTI1723601239398987.shtml"},
    ],
    "2027-03": [
        {"label": "C", "name": "新华社报道《习近平总书记指引未来产业发展》",
         "url": "https://www.nmg.gov.cn/zwyw/qgyw/202602/t20260213_2862909.html"},
    ],
    "2027-05": [
        {"label": "A", "name": "《在加强基础研究座谈会上的讲话》（《求是》2026年第18期）",
         "url": "https://www.ccdi.gov.cn/toutiaon/202609/t20260915_512564_m.html"},
    ],
    "2027-10": [
        {"label": "B", "name": "《中华人民共和国生态环境法典》第119条",
         "url": "https://sthjj.weinan.gov.cn/zfxxgk/fdzdgknr/zcfg/2072859202275127298.html"},
        {"label": "C/D", "name": "《提高防灾减灾救灾能力》（《求是》2026年第16期）",
         "url": "https://www.ccdi.gov.cn/toutiaon/202608/t20260815_506893_m.html"},
    ],
    "2027-18": [
        {"label": "B", "name": "党的十九大报告",
         "url": "https://cpc.people.com.cn/n1/2017/1028/c64094-29613660-9.html"},
    ],
}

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

def build():
    with open(CSV_PATH, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    # 每年内按文件顺序编号（与 CSV/台账一致）
    seq = {}
    mapped = []
    for r in rows:
        y = r["年份"]
        seq[y] = seq.get(y, 0) + 1
        mapped.append((f"{y}-{seq[y]:02d}", r))

    # 按 年份升序、年内序号升序 分配 question_no
    mapped.sort(key=lambda x: x[0])
    letter = {"A": 0, "B": 1, "C": 2, "D": 3}

    # 材料（出处）：题干来源直接取 CSV 四列；选项出处取 OPTION_SOURCES。
    # content = {"stem":[{name,url,type,note}], "options":[{label,name,url}]}
    materials = {}
    srcmap = {}
    for qid, r in mapped:
        name = (r.get("参考来源文献") or "").strip()
        url = (r.get("官方链接") or "").strip()
        stype = (r.get("来源类型") or "").strip()
        note = (r.get("来源说明") or "").strip()
        if not name and not url:
            name = "出处未收录"
        stem = {"name": name, "url": url}
        if stype:
            stem["type"] = stype
        if note:
            stem["note"] = note
        stem_sources = [stem]
        opt_sources = OPTION_SOURCES.get(qid, [])
        content = json.dumps({"stem": stem_sources, "options": opt_sources}, ensure_ascii=False)
        title = name
        smid = "src-" + hashlib.sha1(f"{title}|{content}".encode()).hexdigest()[:16]
        key = (title, content)
        if key not in materials:
            materials[key] = {"source_material_id": smid, "title": title, "content": content}
        srcmap[qid] = materials[key]["source_material_id"]

    questions = []
    for no, (qid, r) in enumerate(mapped, start=1):
        smid = srcmap[qid]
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
