import type { Metadata } from "next";
import { Suspense } from "react";
import { DetailView } from "@/components/detail/detail-view";

export const metadata: Metadata = { title: "Detail lowongan" };

export default function LowonganPage({ params }: PageProps<"/lowongan/[id]">) {
  return (
    <Suspense fallback={<DetailSkeleton />}>
      <DetailView params={params} />
    </Suspense>
  );
}

function DetailSkeleton() {
  return (
    <div className="mx-auto max-w-6xl animate-pulse px-4 py-10 sm:px-6">
      <div className="h-4 w-40 rounded bg-surface" />
      <div className="mt-6 h-10 w-2/3 rounded bg-surface" />
      <div className="mt-4 h-64 rounded-xl bg-surface" />
    </div>
  );
}
