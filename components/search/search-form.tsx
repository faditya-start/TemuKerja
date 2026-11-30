"use client";

import { Search } from "lucide-react";
import { useId, useRef, useState } from "react";
import { useHotkey } from "@/lib/use-hotkey";
import type { Method, TopK } from "@/lib/types";

const METHODS: { value: Method; label: string; hint: string }[] = [
  { value: "vsm", label: "VSM", hint: "TF-IDF + Cosine: peringkat menurut kemiripan" },
  { value: "bm25", label: "BM25", hint: "Probabilistik: tf jenuh, panjang dokumen dinormalisasi" },
  { value: "boolean", label: "Boolean", hint: "AND, OR, NOT: cocok atau tidak, tanpa peringkat" },
];

export const EXAMPLES: Record<Method, string[]> = {
  vsm: ["admin gudang", "barista part time", "staff akuntansi pajak", "content creator tiktok"],
  bm25: ["kurir motor", "perawat klinik", "magang marketing digital", "kasir minimarket"],
  boolean: ["kurir AND motor", "(magang OR intern) AND marketing", "admin AND NOT gudang", '"customer service" DAN onlineshop'],
};

export interface SearchFormValue {
  query: string;
  method: Method;
  k: TopK;
}

interface Props {
  initial: SearchFormValue;
  onSubmit: (v: SearchFormValue) => void;
  onQueryChange?: (q: string) => void;
  size?: "hero" | "compact";
  errorPosition?: number | null;
}

export function SearchForm({ initial, onSubmit, onQueryChange, size = "compact", errorPosition }: Props) {
  const [query, setQuery] = useState(initial.query);
  const [method, setMethod] = useState<Method>(initial.method);
  const [k, setK] = useState<TopK>(initial.k);
  const inputRef = useRef<HTMLInputElement>(null);
  const id = useId();
  useHotkey("/", () => inputRef.current?.focus());

  const hero = size === "hero";
  const submit = (q = query, m = method) => {
    if (q.trim()) onSubmit({ query: q.trim(), method: m, k });
  };

  return (
    <form
      role="search"
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
      className="flex flex-col gap-3"
    >
      <label htmlFor={`${id}-q`} className="sr-only">
        Kata kunci lowongan
      </label>
      <div
        className={`flex items-center gap-2 rounded-2xl border border-line bg-surface shadow-paper focus-within:border-primary ${
          hero ? "p-2 pl-5" : "p-1.5 pl-4"
        }`}
      >
        <Search size={hero ? 22 : 18} className="shrink-0 text-ink-muted" aria-hidden />
        <input
          ref={inputRef}
          id={`${id}-q`}
          value={query}
          maxLength={300}
          autoComplete="off"
          spellCheck={false}
          onChange={(e) => {
            setQuery(e.target.value);
            onQueryChange?.(e.target.value);
          }}
          placeholder={method === "boolean" ? "mis. kurir AND motor AND NOT malam" : "mis. admin gudang bekasi"}
          className={`min-w-0 flex-1 bg-transparent text-ink outline-none placeholder:text-ink-muted/70 ${
            method === "boolean" ? "font-mono text-[0.95em]" : ""
          } ${hero ? "py-2 text-lg sm:text-xl" : "py-1.5 text-base"}`}
          aria-describedby={errorPosition != null ? `${id}-err` : undefined}
        />
        <button
          type="submit"
          className={`shrink-0 rounded-xl bg-primary font-semibold text-primary-ink transition-transform active:scale-[0.97] ${
            hero ? "px-6 py-3 text-base" : "px-4 py-2 text-sm"
          }`}
        >
          Cari
        </button>
      </div>

      {errorPosition != null && query && (
        <p id={`${id}-err`} className="font-mono text-sm text-ink-muted" aria-live="polite">
          {query.slice(0, errorPosition)}
          <span className="rounded-sm bg-danger/15 px-0.5 text-danger underline decoration-wavy decoration-danger underline-offset-4">
            {query.slice(errorPosition, errorPosition + 1) || "␣"}
          </span>
          {query.slice(errorPosition + 1)}
        </p>
      )}

      <div className="flex flex-wrap items-center gap-x-5 gap-y-2 text-sm">
        <fieldset className="flex items-center gap-2">
          <legend className="sr-only">Metode pencarian</legend>
          <span className="text-ink-muted" aria-hidden>
            Metode
          </span>
          <div className="flex rounded-lg border border-line bg-surface p-0.5">
            {METHODS.map((m) => (
              <label
                key={m.value}
                title={m.hint}
                className={`cursor-pointer rounded-md px-3 py-1 transition-colors has-focus-visible:outline-3 has-focus-visible:outline-primary ${
                  method === m.value ? "bg-ink text-bg" : "text-ink-muted hover:text-ink"
                }`}
              >
                <input
                  type="radio"
                  name={`${id}-method`}
                  value={m.value}
                  checked={method === m.value}
                  onChange={() => setMethod(m.value)}
                  className="sr-only"
                />
                {m.label}
              </label>
            ))}
          </div>
        </fieldset>
        <fieldset className="flex items-center gap-2">
          <legend className="sr-only">Jumlah hasil (Top-k)</legend>
          <span className="text-ink-muted" aria-hidden>
            Tampilkan
          </span>
          <div className="flex rounded-lg border border-line bg-surface p-0.5">
            {([5, 10] as TopK[]).map((v) => (
              <label
                key={v}
                className={`cursor-pointer rounded-md px-3 py-1 tabular transition-colors has-focus-visible:outline-3 has-focus-visible:outline-primary ${
                  k === v ? "bg-ink text-bg" : "text-ink-muted hover:text-ink"
                }`}
              >
                <input
                  type="radio"
                  name={`${id}-k`}
                  value={v}
                  checked={k === v}
                  onChange={() => setK(v)}
                  className="sr-only"
                />
                Top {v}
              </label>
            ))}
          </div>
        </fieldset>
      </div>

      <p className="text-xs text-ink-muted">{METHODS.find((m) => m.value === method)?.hint}</p>

      <div className="flex flex-wrap items-center gap-2 text-sm">
        <span className="text-ink-muted">Coba:</span>
        {EXAMPLES[method].map((ex) => (
          <button
            key={ex}
            type="button"
            onClick={() => {
              setQuery(ex);
              onQueryChange?.(ex);
              submit(ex, method);
            }}
            className={`rounded-full border border-line bg-surface px-3 py-0.5 text-ink-muted transition-colors hover:border-primary hover:text-ink ${
              method === "boolean" ? "font-mono text-xs" : ""
            }`}
          >
            {ex}
          </button>
        ))}
      </div>

      {method === "boolean" && (
        <p className="text-xs leading-relaxed text-ink-muted">
          Operator: <code className="font-mono text-ink">AND</code> / <code className="font-mono text-ink">DAN</code>,{" "}
          <code className="font-mono text-ink">OR</code> / <code className="font-mono text-ink">ATAU</code>,{" "}
          <code className="font-mono text-ink">NOT</code> / <code className="font-mono text-ink">BUKAN</code> /{" "}
          <code className="font-mono text-ink">-kata</code>, kurung, dan frasa dalam tanda kutip. Dua kata tanpa operator dibaca
          sebagai AND. Urutan kekuatan: NOT, lalu AND, lalu OR.
        </p>
      )}
    </form>
  );
}
