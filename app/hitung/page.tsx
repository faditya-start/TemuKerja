import type { Metadata } from "next";
import { CalcView } from "@/components/calc/calc-view";

export const metadata: Metadata = {
  title: "Hitung Manual — TemuKerja",
  description: "Lembar kerja perhitungan TF-IDF, Cosine Similarity, dan Okapi BM25 langkah demi langkah.",
};

export default function HitungPage() {
  return <CalcView />;
}
