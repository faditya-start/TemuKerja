import type { Metadata } from "next";
import { DatasetView } from "@/components/dataset/dataset-view";

export const metadata: Metadata = {
  title: "Dataset & Korpus — TemuKerja",
  description: "Profil korpus 400 lowongan level pemula, diagram corong pipeline, contoh preprocessing, dan penjelajah dokumen.",
};

export default function DatasetPage() {
  return <DatasetView />;
}
