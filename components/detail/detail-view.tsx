"use client";

import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Briefcase, Clock, GraduationCap, MapPin, Wallet } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { use } from "react";
import { ErrorState } from "@/components/states";
import { api, ApiError } from "@/lib/api";
import { bidangColor } from "@/lib/bidang";
import { educationLabel, experienceLabel, jobTypeLabel, num, postedAgo } from "@/lib/format";

export function DetailView({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const sp = useSearchParams();
  const from = sp.get("dari");
  // hanya izinkan kembali ke halaman internal
  const back = from && from.startsWith("/") && !from.startsWith("//") ? from : "/cari";

  const doc = useQuery({ queryKey: ["doc", id], queryFn: () => api.document(id) });

  if (doc.isPending) {
    return <div data-help-id="detail-overview" className="mx-auto max-w-6xl px-4 py-10 text-ink-muted sm:px-6">Memuat lowongan {id}…</div>;
  }
  if (doc.isError) {
    const notFound = doc.error instanceof ApiError && doc.error.status === 404;
    return (
      <div data-help-id="detail-overview" className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
        <ErrorState
          title={notFound ? "Lowongan tidak ditemukan" : "Gagal memuat lowongan"}
          message={notFound ? `Tidak ada lowongan dengan nomor ${id} di korpus.` : doc.error.message}
          onRetry={notFound ? undefined : () => doc.refetch()}
        />
        <Link href={back} className="mt-4 inline-flex items-center gap-1 text-sm font-medium text-primary hover:underline">
          <ArrowLeft size={15} aria-hidden /> Kembali ke hasil
        </Link>
      </div>
    );
  }

  const d = doc.data;
  const maxW = d.top_terms[0]?.weight || 1;
  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <Link href={back} className="inline-flex items-center gap-1 text-sm font-medium text-primary hover:underline">
        <ArrowLeft size={15} aria-hidden /> Kembali ke hasil
      </Link>

      <div className="mt-6 grid gap-8 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <article data-help-id="detail-overview" className="relative rounded-2xl border border-line bg-surface p-6 shadow-paper sm:p-8">
          <span className="absolute inset-x-8 top-0 h-1 rounded-b-full" style={{ background: bidangColor(d.bidang) }} aria-hidden />
          <p className="flex flex-wrap items-center gap-x-3 text-sm text-ink-muted">
            <span className="font-medium" style={{ color: bidangColor(d.bidang) }}>
              {d.bidang_label}
            </span>
            <span className="font-mono text-xs">{d.doc_id}</span>
          </p>
          <h1 className="mt-2 font-display text-3xl font-bold leading-tight tracking-tight sm:text-4xl">{d.title}</h1>
          <p className="mt-1 text-lg text-ink-muted">{d.company}</p>

          <ul className="mt-5 grid gap-2 text-sm sm:grid-cols-2">
            <li className="flex items-center gap-2">
              <MapPin size={16} className="text-ink-muted" aria-hidden /> {d.location}
            </li>
            <li className="flex items-center gap-2">
              <Briefcase size={16} className="text-ink-muted" aria-hidden /> {jobTypeLabel(d.job_type)}, {experienceLabel(d.experience)}
            </li>
            <li className="flex items-center gap-2">
              <GraduationCap size={16} className="text-ink-muted" aria-hidden /> Minimal {educationLabel(d.education)}
            </li>
            <li className="flex items-center gap-2">
              <Wallet size={16} className="text-ink-muted" aria-hidden /> {d.salary ?? "Gaji tidak dicantumkan"}
            </li>
            <li className="flex items-center gap-2 sm:col-span-2">
              <Clock size={16} className="text-ink-muted" aria-hidden /> {postedAgo(d.posted_at)}
            </li>
          </ul>

          {d.skills.length > 0 && (
            <div className="mt-6">
              <h2 className="text-sm font-semibold">Keahlian yang dicari</h2>
              <ul className="mt-2 flex flex-wrap gap-2">
                {d.skills.map((s) => (
                  <li key={s} className="rounded-full bg-surface-2 px-3 py-1 text-sm ring-1 ring-line">
                    {s}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div data-help-id="detail-description" className="mt-6 border-t border-line pt-6">
            <h2 className="text-sm font-semibold">Deskripsi</h2>
            <p className="mt-2 max-w-[70ch] whitespace-pre-line leading-relaxed text-ink/90">{d.description}</p>
          </div>
          <p className="mt-6 text-xs text-ink-muted">
            Kontak perusahaan dihapus dari teks demi privasi. Lowongan asli dimuat di Glints.
          </p>
        </article>

        <aside aria-labelledby="istilah" className="flex flex-col gap-4">
          <section data-help-id="detail-terms" className="rounded-2xl border border-line bg-surface p-5 shadow-paper">
            <h2 id="istilah" className="font-display text-base font-semibold">
              Istilah paling khas di lowongan ini
            </h2>
            <p className="mt-1 text-sm text-ink-muted">
              Bobot TF-IDF tertinggi: sering muncul di sini, jarang di lowongan lain.
            </p>
            <ol className="mt-4 flex flex-col gap-2.5">
              {d.top_terms.map((t) => (
                <li key={t.term}>
                  <div className="flex items-baseline justify-between gap-2 text-sm">
                    <span className="font-mono">{t.term}</span>
                    <span className="font-mono text-xs text-ink-muted tabular">
                      {t.tf} × {num(t.idf, 2)} = {num(t.weight, 2)}
                    </span>
                  </div>
                  <div className="mt-1 h-1.5 rounded-full bg-surface-2">
                    <div className="h-full rounded-full bg-primary" style={{ width: `${(t.weight / maxW) * 100}%` }} />
                  </div>
                </li>
              ))}
            </ol>
          </section>
          <dl className="grid grid-cols-2 gap-3 text-sm">
            <div className="rounded-xl border border-line bg-surface p-4">
              <dt className="text-xs text-ink-muted">Panjang setelah preprocessing</dt>
              <dd className="font-mono text-xl tabular">{d.length}</dd>
              <dd className="text-xs text-ink-muted">istilah</dd>
            </div>
            <div className="rounded-xl border border-line bg-surface p-4">
              <dt className="text-xs text-ink-muted">Istilah unik</dt>
              <dd className="font-mono text-xl tabular">{d.unique_terms}</dd>
              <dd className="text-xs text-ink-muted">dalam kosakata</dd>
            </div>
          </dl>
        </aside>
      </div>
    </div>
  );
}
