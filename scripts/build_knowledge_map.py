#!/usr/bin/env python3
"""
从「政治理论题库_去重98题.csv」预聚合出前端「知识地图」快照：
  src/data/kqfx-map.js  →  export const KNOWLEDGE_MAP

结构：板块 → 维度/门类 → 逐年题量(byYear) + 逐年细分考点(points)
  points[年份] = [{t:细分考点, core:核心考点, rate:正确率(%), wrong:易错项}]

用法:
  python3 scripts/build_knowledge_map.py            # 读 research/ 下的 CSV，写前端快照
  python3 scripts/build_knowledge_map.py --csv PATH # 指定 CSV
题库更新后重新运行即可（幂等、纯覆盖）。
"""
import argparse
import csv
import json
import os
from collections import Counter, defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SCRIPT_DIR)
DEFAULT_CSV = os.path.join(ROOT, "research", "政治理论题库_去重98题.csv")
OUT_PATH = os.path.join(ROOT, "src", "data", "kqfx-map.js")

SECTORS = ["新思想", "马克思主义", "时事政治", "党史国史"]
DASH = {"", "—", "-", "－", "–", "——"}


def g(row, key):
    return (row.get(key) or "").strip()


def dim_of(row):
    d = g(row, "维度/门类")
    return "时政热点" if d in DASH else d


def rate_of(row):
    try:
        return round(float(g(row, "正确率(%)")), 1)
    except ValueError:
        return None


def build(rows):
    years = sorted({g(r, "年份") for r in rows})
    # 保留 CSV 原始顺序（= 年内文件顺序，与题库 ID 映射一致）
    rows = [dict(r, _idx=i) for i, r in enumerate(rows)]

    grouped = defaultdict(lambda: defaultdict(list))
    for r in rows:
        grouped[g(r, "知识板块")][dim_of(r)].append(r)

    out_rows = []
    for sector in SECTORS:
        dims = sorted(grouped[sector].items(), key=lambda kv: (-len(kv[1]), kv[0]))
        for dim, rs in dims:
            by_year = Counter(g(r, "年份") for r in rs)
            points = {}
            for y in years:
                pts = [
                    {
                        "t": g(r, "细分考点"),
                        "core": g(r, "核心考点") or g(r, "细分考点"),
                        "rate": rate_of(r),
                        "wrong": g(r, "易错项"),
                    }
                    for r in sorted(
                        [x for x in rs if g(x, "年份") == y], key=lambda x: x["_idx"]
                    )
                ]
                if pts:
                    points[y] = pts
            out_rows.append(
                {
                    "sector": sector,
                    "dim": dim,
                    "total": len(rs),
                    "byYear": {y: by_year.get(y, 0) for y in years},
                    "points": points,
                }
            )

    return {
        "years": years,
        "sectors": SECTORS,
        "total": len(rows),
        "dimCount": len(out_rows),
        "pointCount": len({g(r, "细分考点") for r in rows}),
        "rows": out_rows,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=DEFAULT_CSV)
    args = ap.parse_args()

    with open(args.csv, encoding="utf-8-sig") as f:
        snap = build(list(csv.DictReader(f)))

    js = "// 知识地图快照（由 research/政治理论题库_去重98题.csv 预聚合，随题库更新重新生成）\n"
    js += "// 结构：板块 → 维度/门类 → 逐年题量(byYear) 与逐年细分考点(points)\n"
    js += "// 生成脚本：scripts/build_knowledge_map.py\n"
    js += "export const KNOWLEDGE_MAP = " + json.dumps(snap, ensure_ascii=False, indent=2) + ";\n"

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(js)

    print(
        f"写入 {os.path.relpath(OUT_PATH, ROOT)}："
        f"{snap['total']} 题 · {len(snap['sectors'])} 板块 · "
        f"{snap['dimCount']} 维度 · {snap['pointCount']} 细分考点"
    )


if __name__ == "__main__":
    main()
