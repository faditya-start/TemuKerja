import type { Metadata } from "next";
import { CompareView } from "@/components/compare/compare-view";

export const metadata: Metadata = {
  title: "Bandingkan Model — TemuKerja",
  description: "Bandingkan hasil Boolean Retrieval, VSM (TF-IDF + Cosine), dan Okapi BM25 berdampingan.",
};

export default function BandingkanPage() {
  return <CompareView />;
}
