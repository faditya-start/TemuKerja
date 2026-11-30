import type { Metadata } from "next";
import { Suspense } from "react";
import { SearchView } from "@/components/search/search-view";
import { ResultSkeleton } from "@/components/states";

export const metadata: Metadata = { title: "Cari lowongan" };

export default function CariPage() {
  return (
    // useSearchParams di SearchView membutuhkan batas Suspense (Next 16 + Cache Components).
    <Suspense
      fallback={
        <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
          <div className="mb-6 h-14 animate-pulse rounded-2xl bg-surface" />
          <ResultSkeleton />
        </div>
      }
    >
      <SearchView />
    </Suspense>
  );
}
