export const won = (n: number | null | undefined) => `${Math.round(n ?? 0).toLocaleString("ko-KR")}원`;

/** 1234567 → "123.5만" (요약 타일용) */
export const man = (n: number) => {
  const a = Math.abs(n);
  if (a >= 1e8) return `${(n / 1e8).toFixed(2)}억`;
  if (a >= 1e4) return `${Math.round(n / 1e4).toLocaleString("ko-KR")}만`;
  return Math.round(n).toLocaleString("ko-KR");
};

export const pct = (n: number | null | undefined) => (n == null ? "-" : `${n.toFixed(1)}%`);

export const COST_COLORS: Record<string, string> = {
  자재비: "var(--c1)", 외주비: "var(--c2)", 경비: "var(--c3)", 인건비: "var(--c4)",
};
