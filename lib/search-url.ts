import type { Filters, Method, TopK } from "./types";

export interface SearchUrlValue {
  query: string;
  method: Method;
  k: TopK;
}

/** URL halaman Cari: /cari?q=&m=&k=&bidang=&tipe=&pendidikan=&lokasi= (PRD §12.4.2). */
export function buildSearchHref(v: SearchUrlValue, f?: Filters): string {
  const p = new URLSearchParams({ q: v.query, m: v.method, k: String(v.k) });
  if (f?.bidang.length) p.set("bidang", f.bidang.join(","));
  if (f?.job_type) p.set("tipe", f.job_type);
  if (f?.education) p.set("pendidikan", f.education);
  if (f?.location) p.set("lokasi", f.location);
  return `/cari?${p}`;
}
