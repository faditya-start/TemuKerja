import type { BidangCode } from "./types";

// Label mengikuti data/resources/bidang_map.json. Warna di app/globals.css (--b-KODE).
export const BIDANG: { code: BidangCode; label: string; short: string }[] = [
  { code: "ADM", label: "Administrasi & SDM", short: "Admin & SDM" },
  { code: "SLS", label: "Sales & Business Development", short: "Sales" },
  { code: "MKT", label: "Marketing & Konten", short: "Marketing" },
  { code: "FIN", label: "Akuntansi & Keuangan", short: "Keuangan" },
  { code: "CSR", label: "Layanan Pelanggan & Ritel", short: "CS & Ritel" },
  { code: "FNB", label: "Makanan & Minuman", short: "F&B" },
  { code: "LOG", label: "Logistik & Gudang", short: "Logistik" },
  { code: "PRD", label: "Produksi & Teknik", short: "Produksi" },
  { code: "KES", label: "Kesehatan & Kecantikan", short: "Kesehatan" },
  { code: "EDU", label: "Pendidikan & Pelatihan", short: "Pendidikan" },
];

export const bidangColor = (code: string) => `var(--b-${code})`;
