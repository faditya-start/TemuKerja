// Format angka & label berbahasa Indonesia.

export function num(x: number, digits = 4): string {
  return x.toLocaleString("id-ID", { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

export function int(x: number): string {
  return x.toLocaleString("id-ID");
}

const JOB_TYPE: Record<string, string> = {
  FULL_TIME: "Penuh waktu",
  PART_TIME: "Paruh waktu",
  CONTRACT: "Kontrak",
  INTERNSHIP: "Magang",
  PROJECT_BASED: "Proyek",
};

const EDUCATION: Record<string, string> = {
  PRIMARY_SCHOOL: "SD",
  SECONDARY_SCHOOL: "SMP",
  HIGH_SCHOOL: "SMA/SMK",
  DIPLOMA: "Diploma",
  BACHELOR_DEGREE: "S1",
  MASTER_DEGREE: "S2",
  DOCTORATE: "S3",
  PROFESSIONAL_EDUCATION: "Profesi",
};

export const jobTypeLabel = (v: string) => JOB_TYPE[v] ?? v;
export const educationLabel = (v: string) => EDUCATION[v] ?? v;
export const JOB_TYPES = Object.entries(JOB_TYPE);
export const EDUCATIONS = Object.entries(EDUCATION).filter(([k]) =>
  ["HIGH_SCHOOL", "DIPLOMA", "BACHELOR_DEGREE"].includes(k),
);

export function postedAgo(iso: string, now = new Date()): string {
  const t = Date.parse(iso);
  if (Number.isNaN(t)) return "";
  const days = Math.max(0, Math.round((now.getTime() - t) / 86_400_000));
  if (days === 0) return "diposting hari ini";
  if (days < 31) return `diposting ${days} hari lalu`;
  const months = Math.round(days / 30);
  if (months < 12) return `diposting ${months} bulan lalu`;
  return `diposting ${Math.round(months / 12)} tahun lalu`;
}

export function experienceLabel(v: string): string {
  const m = v.match(/^(\d+)-(\d+) years$/);
  if (!m) return v;
  return m[1] === "0" ? `0–${m[2]} tahun pengalaman` : `${m[1]}–${m[2]} tahun pengalaman`;
}

export const TIE_RULE: Record<string, string> = {
  b: "lebih banyak kata query yang cocok",
  c: "lowongan lebih baru",
  d: "nomor dokumen lebih kecil",
};

export const METHOD_LABEL: Record<string, string> = {
  vsm: "VSM",
  bm25: "BM25",
  boolean: "Boolean",
};
