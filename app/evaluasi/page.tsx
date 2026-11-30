import type { Metadata } from "next";
import { EvalView } from "@/components/eval/eval-view";

export const metadata: Metadata = {
  title: "Evaluasi — TemuKerja",
  description: "Evaluasi 15 query uji: perbandingan Boolean, VSM, BM25, ablasi preprocessing, dan heatmap BM25.",
};

export default function EvaluasiPage() {
  return <EvalView />;
}
