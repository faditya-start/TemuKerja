import type { Metadata } from "next";
import { LabView } from "@/components/lab/lab-view";

export const metadata: Metadata = {
  title: "Lab Preprocessing — TemuKerja",
  description: "Inspeksi 6 tahap preprocessing teks secara langsung: pembersihan, case folding, normalisasi, tokenisasi, stopword, dan stemming.",
};

export default function LabPage() {
  return <LabView />;
}
