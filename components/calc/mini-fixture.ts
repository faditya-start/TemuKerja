import type { ExplainBm25Response, ExplainVsmResponse } from "@/lib/types";

// Fixture validasi PRD §7: D1..D3, query "admin gudang".
const MINI_DOCS: { doc_id: string; title: string; tokens: string[] }[] = [
  { doc_id: "D1", title: "D1: admin, gudang, shift, malam", tokens: ["admin", "gudang", "shift", "malam"] },
  { doc_id: "D2", title: "D2: staff, admin, kantor", tokens: ["staff", "admin", "kantor"] },
  { doc_id: "D3", title: "D3: kurir, gudang", tokens: ["kurir", "gudang"] },
];

const fmt = (x: number) => x.toFixed(6).replace(".", ",");

export function buildMiniVsmExplain(): ExplainVsmResponse {
  const N = MINI_DOCS.length;
  const queryTerms = ["admin", "gudang"];
  const allTerms = ["admin", "gudang", "shift", "malam", "staff", "kantor", "kurir"];

  const df: Record<string, number> = {};
  for (const t of allTerms) {
    df[t] = MINI_DOCS.filter((d) => d.tokens.includes(t)).length;
  }
  const idf: Record<string, number> = {};
  for (const t of allTerms) {
    idf[t] = Math.log10(N / df[t]);
  }

  const wq: Record<string, number> = { admin: idf.admin, gudang: idf.gudang };
  const normQ = Math.sqrt(wq.admin ** 2 + wq.gudang ** 2);

  const docs = MINI_DOCS.map((d) => {
    const tf: Record<string, number> = {};
    const weights: Record<string, number> = {};
    for (const t of d.tokens) {
      tf[t] = (tf[t] ?? 0) + 1;
    }
    for (const t of Object.keys(tf)) {
      weights[t] = tf[t] * idf[t];
    }
    const products: Record<string, number> = {
      admin: wq.admin * (weights.admin ?? 0),
      gudang: wq.gudang * (weights.gudang ?? 0),
    };
    const dot = products.admin + products.gudang;
    const normD = Math.sqrt(Object.values(weights).reduce((s, w) => s + w * w, 0));
    const cosine = dot / (normQ * normD);
    return {
      doc_id: d.doc_id,
      title: d.title,
      length: d.tokens.length,
      tf,
      weights,
      products,
      dot,
      dot_formula: `${fmt(wq.admin)}×${fmt(weights.admin ?? 0)} + ${fmt(wq.gudang)}×${fmt(weights.gudang ?? 0)} = ${fmt(dot)}`,
      norm_d: normD,
      norm_q: normQ,
      cosine,
      formula: `${fmt(dot)} / (${fmt(normQ)} × ${fmt(normD)}) = ${fmt(cosine)}`,
      rank: 0,
      engine_score: cosine,
      matches_engine: true,
    };
  });

  const sorted = [...docs].sort((a, b) => b.cosine - a.cosine || a.doc_id.localeCompare(b.doc_id));
  sorted.forEach((d, i) => {
    d.rank = i + 1;
  });

  return {
    model: "vsm",
    config: { tf: "raw", idf: "log" },
    N,
    query_terms: queryTerms,
    ignored_terms: [],
    norm_q: normQ,
    terms: allTerms.map((t) => ({
      term: t,
      df: df[t],
      idf: idf[t],
      tf_q: queryTerms.includes(t) ? 1 : 0,
      w_q: wq[t] ?? 0,
      in_query: queryTerms.includes(t),
    })),
    docs,
  };
}

export function buildMiniBm25Explain(k1 = 1.5, b = 0.75): ExplainBm25Response {
  const N = MINI_DOCS.length;
  const avgdl = MINI_DOCS.reduce((s, d) => s + d.tokens.length, 0) / N;
  const queryTerms = ["admin", "gudang"];

  const df: Record<string, number> = {
    admin: 2,
    gudang: 2,
  };
  const idf: Record<string, number> = {
    admin: Math.log(1 + (N - df.admin + 0.5) / (df.admin + 0.5)),
    gudang: Math.log(1 + (N - df.gudang + 0.5) / (df.gudang + 0.5)),
  };

  const docs = MINI_DOCS.map((d) => {
    const dl = d.tokens.length;
    const lengthNorm = k1 * (1 - b + (b * dl) / avgdl);
    const rows = queryTerms.map((t) => {
      const tf = d.tokens.filter((tok) => tok === t).length;
      const numerator = tf * (k1 + 1);
      const denominator = tf + lengthNorm;
      const contribution = tf > 0 ? (idf[t] * numerator) / denominator : 0;
      return {
        term: t,
        tf,
        qtf: 1,
        idf: idf[t],
        numerator,
        denominator,
        contribution,
        formula: `${fmt(idf[t])} × ${tf}×${k1 + 1} / (${tf} + ${fmt(lengthNorm)}) = ${fmt(contribution)}`,
      };
    });
    const score = rows.reduce((s, r) => s + r.contribution, 0);
    return {
      doc_id: d.doc_id,
      title: d.title,
      length: dl,
      length_ratio: dl / avgdl,
      length_norm: lengthNorm,
      terms: rows,
      score,
      formula: `${rows.map((r) => fmt(r.contribution)).join(" + ")} = ${fmt(score)}`,
      rank: 0,
      engine_score: score,
      matches_engine: true,
    };
  });

  const sorted = [...docs].sort((a, b2) => b2.score - a.score || a.doc_id.localeCompare(b2.doc_id));
  sorted.forEach((d, i) => {
    d.rank = i + 1;
  });

  return {
    model: "bm25",
    k1,
    b,
    N,
    avgdl,
    query_terms: queryTerms,
    ignored_terms: [],
    terms: queryTerms.map((t) => ({ term: t, df: df[t], idf: idf[t], qtf: 1 })),
    docs,
  };
}
