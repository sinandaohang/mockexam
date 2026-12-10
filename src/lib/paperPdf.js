// 题目 PDF（原卷）：按「模考N期」映射到 public/papers/ 下的文件
const PAPER_PDF = {
  2: "papers/mockexam-2.pdf",
  3: "papers/mockexam-3.pdf",
  4: "papers/mockexam-4.pdf",
  5: "papers/mockexam-5.pdf",
};

const BASE = import.meta.env.BASE_URL;

export function paperPdf(title) {
  const m = String(title || "").match(/模考\s*([2-9])\s*期/);
  return m && PAPER_PDF[m[1]] ? BASE + PAPER_PDF[m[1]] : null;
}
