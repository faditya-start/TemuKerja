"use client";

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { ListChecks, SlidersHorizontal } from "lucide-react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import { EmptyState, ErrorState, ResultSkeleton } from "@/components/states";
import { api, ApiError } from "@/lib/api";
import { int, METHOD_LABEL } from "@/lib/format";
import type { Filters, Method, SearchResponse, TopK } from "@/lib/types";
import { buildSearchHref } from "@/lib/search-url";
import { useDebounced } from "@/lib/use-debounced";
import { ExplainPanel } from "./explain-panel";
import { FilterPanel } from "./filter-panel";
import { JudgePanel } from "./judge-panel";
import { ResultCard } from "./result-card";
import { SearchForm, type SearchFormValue } from "./search-form";

const METHODS: Method[] = ["vsm", "bm25", "boolean"];

function loadJudgments(key: string): Record<string, number> {
  if (typeof window === "undefined") return {};
  try {
    return JSON.parse(sessionStorage.getItem(key) ?? "{}");
  } catch {
    return {};
  }
}

function parseParams(sp: URLSearchParams) {
  const m = sp.get("m") as Method;
  const k = Number(sp.get("k"));
  return {
    query: sp.get("q") ?? "",
    method: METHODS.includes(m) ? m : "vsm",
    k: (k === 5 ? 5 : 10) as TopK,
    filters: {
      bidang: (sp.get("bidang") ?? "").split(",").filter(Boolean),
      job_type: sp.get("tipe"),
      education: sp.get("pendidikan"),
      location: sp.get("lokasi"),
    } satisfies Filters,
  };
}

export function SearchView() {
  const sp = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();
  const { query, method, k, filters: urlFilters } = useMemo(() => parseParams(new URLSearchParams(sp)), [sp]);

  const [filters, setFilters] = useState<Filters>(urlFilters);
  const debouncedFilters = useDebounced(filters, 350);
  // URL terakhir yang kita tulis sendiri: jangan timpa input filter yang sedang diketik.
  const pushed = useRef<string | null>(null);
  useEffect(() => {
    if (`${pathname}?${sp}` !== pushed.current) setFilters(urlFilters);
  }, [urlFilters, pathname, sp]);

  const replaceUrl = (href: string) => {
    pushed.current = href;
    router.replace(href, { scroll: false });
  };
  const navigate = (v: SearchFormValue, f: Filters = filters) => replaceUrl(buildSearchHref(v, f));

  useEffect(() => {
    const href = buildSearchHref({ query, method, k }, debouncedFilters);
    if (query && href !== `${pathname}?${sp}`) replaceUrl(href);
    // hanya bereaksi pada perubahan filter yang sudah di-debounce
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [debouncedFilters]);

  const search = useQuery({
    queryKey: ["search", query, method, k, urlFilters],
    queryFn: () => api.search(query, method, k, urlFilters),
    enabled: query.trim().length > 0,
    placeholderData: keepPreviousData,
  });

  const [selected, setSelected] = useState<string | null>(null);
  const [judging, setJudging] = useState(false);
  const judgeKey = `tk-judge:${method}:${query.toLowerCase().trim()}`;
  // Penilaian disimpan per (metode, query) di sessionStorage; state lokal hanya cache-nya.
  const [judgeCache, setJudgeCache] = useState<{ key: string; data: Record<string, number> }>({ key: "", data: {} });
  const judgments = judgeCache.key === judgeKey ? judgeCache.data : loadJudgments(judgeKey);
  const saveJudgments = (data: Record<string, number>) => {
    sessionStorage.setItem(judgeKey, JSON.stringify(data));
    setJudgeCache({ key: judgeKey, data });
  };
  // Updater fungsional: beberapa klik sebelum render ulang tetap tercatat semua.
  const updateJudgment = (doc: string, grade: number | undefined) => {
    setJudgeCache((prev) => {
      const next = { ...(prev.key === judgeKey ? prev.data : loadJudgments(judgeKey)) };
      if (grade === undefined) delete next[doc];
      else next[doc] = grade;
      sessionStorage.setItem(judgeKey, JSON.stringify(next));
      return { key: judgeKey, data: next };
    });
  };

  const data = search.data;
  const results = data?.results ?? [];
  const maxScore = Math.max(0, ...results.map((r) => r.score ?? 0));
  const selectedResult = results.find((r) => r.doc_id === selected) ?? null;
  const syntaxError = search.error instanceof ApiError && search.error.code === "BOOLEAN_SYNTAX" ? search.error : null;
  const filterCount = filters.bidang.length + (filters.job_type ? 1 : 0) + (filters.education ? 1 : 0) + (filters.location ? 1 : 0);
  const detailFrom = encodeURIComponent(`${pathname}?${sp}`);

  return (
    <div className="mx-auto max-w-6xl px-4 py-6 sm:px-6 sm:py-8">
      <h1 className="sr-only">Cari lowongan</h1>
      <div data-help-id="search-form">
        <SearchForm
          key={`${query}|${method}|${k}`}
          initial={{ query, method, k }}
          onSubmit={(v) => navigate(v)}
          errorPosition={syntaxError?.position ?? null}
        />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1fr)_19rem] xl:grid-cols-[13rem_minmax(0,1fr)_20rem]">
        <aside data-help-id="search-filters" aria-label="Filter hasil" className="lg:col-span-2 xl:col-span-1">
          <details className="group xl:hidden" open={filterCount > 0}>
            <summary className="flex cursor-pointer items-center gap-2 rounded-lg border border-line bg-surface px-3 py-2 text-sm font-medium">
              <SlidersHorizontal size={15} aria-hidden /> Filter{filterCount > 0 ? ` (${filterCount})` : ""}
            </summary>
            <div className="mt-3">
              <FilterPanel value={filters} onChange={setFilters} />
            </div>
          </details>
          <div className="sticky top-20 hidden xl:block">
            <FilterPanel value={filters} onChange={setFilters} />
          </div>
        </aside>

        <section data-help-id="search-results" aria-label="Hasil pencarian" className="min-w-0">
          {!query ? (
            <EmptyState title="Ketik kata kunci untuk mulai mencari">
              Misalnya posisi dan lokasi: &ldquo;admin gudang bekasi&rdquo; atau &ldquo;barista part time&rdquo;. Tekan
              <kbd className="mx-1 rounded border border-line bg-surface px-1.5 font-mono text-xs">/</kbd>untuk langsung ke kolom
              pencarian.
            </EmptyState>
          ) : search.isPending ? (
            <ResultSkeleton />
          ) : search.isError ? (
            syntaxError ? (
              <ErrorState title="Query Boolean belum lengkap" message={`${syntaxError.message} di posisi ${(syntaxError.position ?? 0) + 1}. Bagian yang bermasalah ditandai di bawah kolom pencarian.`} />
            ) : search.error instanceof ApiError && search.error.code === "EMPTY_QUERY" ? (
              <EmptyState title="Query tidak menyisakan kata kunci">{search.error.message}</EmptyState>
            ) : (
              <ErrorState
                title="Pencarian gagal"
                message={search.error instanceof Error ? search.error.message : "Terjadi kesalahan."}
                onRetry={() => search.refetch()}
              />
            )
          ) : data ? (
            <>
              <QuerySummary data={data} fetching={search.isFetching} />
              {results.length === 0 ? (
                <EmptyState title="Tidak ada lowongan yang cocok">
                  {method === "boolean"
                    ? "Boolean hanya mengembalikan lowongan yang memenuhi semua syarat. Coba hapus NOT, ganti AND dengan OR, atau pakai VSM untuk kecocokan sebagian."
                    : filterCount > 0
                      ? "Coba kurangi filter, atau pakai kata yang lebih umum."
                      : "Coba kata yang lebih umum atau sinonim, misalnya “staff” alih-alih “karyawan”."}
                </EmptyState>
              ) : (
                <ol className="mt-4 flex flex-col gap-3">
                  {results.map((r) => (
                    <li key={r.doc_id}>
                      <ResultCard
                        r={r}
                        method={method}
                        maxScore={maxScore}
                        selected={selected === r.doc_id}
                        onSelect={() => setSelected(selected === r.doc_id ? null : r.doc_id)}
                        detailHref={`/lowongan/${r.doc_id}?dari=${detailFrom}`}
                        judging={judging}
                        judgment={judgments[r.doc_id]}
                        onJudge={(g) => updateJudgment(r.doc_id, g)}
                      />
                    </li>
                  ))}
                </ol>
              )}
            </>
          ) : null}
        </section>

        <aside data-help-id="search-explain" aria-label="Penjelasan dan penilaian" className="flex flex-col gap-4">
          <div className="sticky top-20 flex flex-col gap-4">
            <button
              data-help-id="search-judge"
              type="button"
              onClick={() => setJudging((j) => !j)}
              aria-pressed={judging}
              disabled={!results.length}
              className={`flex items-center justify-center gap-2 rounded-lg px-3 py-2 text-sm font-semibold ring-1 transition-colors disabled:opacity-40 ${
                judging ? "bg-primary text-primary-ink ring-primary" : "bg-surface ring-line hover:ring-primary"
              }`}
            >
              <ListChecks size={16} aria-hidden />
              {judging ? "Selesai menilai" : "Nilai hasil ini (P@5, P@10)"}
            </button>
            {judging && results.length > 0 && (
              <JudgePanel ranked={results.map((r) => r.doc_id)} judgments={judgments} onReset={() => saveJudgments({})} />
            )}
            {selectedResult ? (
              <ExplainPanel r={selectedResult} method={method} />
            ) : (
              results.length > 0 &&
              method !== "boolean" && (
                <p className="rounded-xl border border-dashed border-line p-4 text-sm text-ink-muted">
                  Pilih &ldquo;Kenapa peringkat ini?&rdquo; di salah satu hasil untuk melihat sumbangan setiap istilah ke skornya.
                </p>
              )
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}

function QuerySummary({ data, fetching }: { data: SearchResponse; fetching: boolean }) {
  const a = data.query_analysis;
  return (
    <div className={`flex flex-col gap-2 text-sm transition-opacity ${fetching ? "opacity-60" : ""}`} aria-live="polite">
      <p>
        <span className="font-semibold tabular">{int(data.total_matches)} lowongan cocok</span>
        <span className="text-ink-muted">
          {" "}
          dengan {METHOD_LABEL[data.method]}, ditampilkan {data.results.length}, diproses dalam{" "}
          <span className="tabular">{data.took_ms.toLocaleString("id-ID", { maximumFractionDigits: 1 })} ms</span>
        </span>
      </p>
      {data.boolean ? (
        <p className="text-ink-muted">
          Dibaca sebagai (postfix):{" "}
          {data.boolean.postfix.map((t, i) => (
            <code
              key={i}
              className={`mr-1 rounded px-1.5 py-0.5 font-mono text-xs ${
                ["AND", "OR", "NOT"].includes(t) ? "bg-primary/12 font-semibold text-primary" : "bg-surface ring-1 ring-line"
              }`}
            >
              {t}
            </code>
          ))}
        </p>
      ) : (
        <p className="text-ink-muted">
          Istilah setelah preprocessing:{" "}
          {a.terms.map((t) => (
            <code key={t} className="mr-1 rounded bg-surface px-1.5 py-0.5 font-mono text-xs ring-1 ring-line">
              {t}
            </code>
          ))}
        </p>
      )}
      {(a.removed_stopwords.length > 0 || a.normalization_hits.length > 0 || data.boolean?.warnings.length) && (
        <ul className="flex flex-col gap-0.5 text-xs text-ink-muted">
          {a.removed_stopwords.length > 0 && (
            <li>
              Diabaikan karena stopword: <span className="font-mono">{a.removed_stopwords.join(", ")}</span>
            </li>
          )}
          {a.normalization_hits.map((h, i) => (
            <li key={i}>
              Dinormalisasi: <span className="font-mono">{h.from}</span> menjadi <span className="font-mono">{h.to}</span>
            </li>
          ))}
          {data.boolean?.warnings.map((w) => <li key={w}>{w}</li>)}
          {a.ignored_terms.length > 0 && (
            <li>
              Tidak ada di kosakata korpus: <span className="font-mono">{a.ignored_terms.join(", ")}</span>
            </li>
          )}
        </ul>
      )}
    </div>
  );
}
