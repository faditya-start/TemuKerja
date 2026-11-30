"use client";

import { CircleHelp, ChevronLeft, ChevronRight, X } from "lucide-react";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState, type KeyboardEvent } from "react";

interface HelpStep {
  target: string;
  title: string;
  description: string;
}

interface TargetRect {
  top: number;
  right: number;
  bottom: number;
  left: number;
}

interface PopoverPosition {
  top: number;
  left: number;
  width: number;
}

interface TargetLayout {
  target: string;
  rect: TargetRect;
  popover: PopoverPosition;
}

const TOURS: Record<string, HelpStep[]> = {
  "/": [
    {
      target: "home-search",
      title: "Mulai dari kata kunci",
      description: "Ketik posisi atau keahlian, pilih metode pencarian dan jumlah hasil, lalu tekan Cari.",
    },
    {
      target: "home-preview",
      title: "Lihat contoh hasil langsung",
      description: "Kartu ini memperlihatkan lowongan teratas, skor BM25, dan kata yang cocok saat query berubah.",
    },
    {
      target: "home-workflow",
      title: "Kenali alur mesin pencari",
      description: "Teks lowongan dibersihkan, istilah diberi bobot, lalu dokumen diurutkan berdasarkan skor.",
    },
    {
      target: "home-fields",
      title: "Jelajahi bidang pekerjaan",
      description: "Pilih salah satu dari 10 bidang untuk langsung membuka pencarian dengan filter bidang tersebut.",
    },
  ],
  "/cari": [
    {
      target: "search-form",
      title: "Atur pencarian",
      description: "Masukkan query, pilih Boolean, VSM, atau BM25, lalu tentukan Top-5 atau Top-10.",
    },
    {
      target: "search-filters",
      title: "Saring lowongan",
      description: "Batasi hasil menurut bidang, tipe pekerjaan, pendidikan, atau lokasi.",
    },
    {
      target: "search-results",
      title: "Baca urutan hasil",
      description: "Hasil ditampilkan dari peringkat tertinggi. Buka kartu untuk melihat detail lowongan.",
    },
    {
      target: "search-explain",
      title: "Periksa alasan peringkat",
      description: "Pilih hasil untuk melihat kontribusi istilah ke skor. Boolean menampilkan kecocokan tanpa skor.",
    },
    {
      target: "search-judge",
      title: "Coba Mode Penilaian",
      description: "Tandai hasil relevan atau tidak untuk menghitung metrik query secara langsung.",
    },
  ],
  "/bandingkan": [
    {
      target: "compare-query",
      title: "Pilih query pembanding",
      description: "Gunakan contoh atau masukkan query sendiri. Query Boolean dapat disesuaikan terpisah.",
    },
    {
      target: "compare-overlap",
      title: "Lihat irisan hasil",
      description: "Diagram ini menunjukkan dokumen yang ditemukan bersama dan yang hanya muncul pada model tertentu.",
    },
    {
      target: "compare-correlation",
      title: "Bandingkan urutan",
      description: "Kendall tau merangkum kesamaan urutan VSM dan BM25 pada dokumen yang sama.",
    },
    {
      target: "compare-results",
      title: "Telusuri hasil per model",
      description: "Bandingkan Boolean, VSM, dan BM25 berdampingan; di layar kecil, pilih tab model.",
    },
  ],
  "/lab": [
    {
      target: "lab-input",
      title: "Masukkan contoh teks",
      description: "Tempel teks lowongan, pilih salah satu contoh, atau muat dokumen acak dari korpus.",
    },
    {
      target: "lab-toggles",
      title: "Ubah tahap preprocessing",
      description: "Nyalakan atau matikan pembersihan, normalisasi, stopword, dan stemming untuk melihat perbedaannya.",
    },
    {
      target: "lab-pipeline",
      title: "Ikuti perubahan token",
      description: "Kartu-kartu ini menunjukkan keluaran pada tiap tahap, dari teks awal sampai istilah akhir.",
    },
    {
      target: "lab-effects",
      title: "Hubungkan ke retrieval",
      description: "Bagian ini menjelaskan bagaimana tiap tahap dapat mengubah kecocokan pencarian.",
    },
  ],
  "/hitung": [
    {
      target: "calc-mode",
      title: "Pilih sumber contoh",
      description: "Gunakan fixture mini untuk angka yang mudah dihitung, atau pilih dokumen sungguhan dari korpus.",
    },
    {
      target: "calc-controls",
      title: "Atur query dan dokumen",
      description: "Masukkan query dan pilih satu sampai lima dokumen yang ingin diperiksa.",
    },
    {
      target: "calc-model-tabs",
      title: "Pilih model dan format",
      description: "Beralih antara VSM dan BM25; tersedia kontrol untuk rumus dan menyalin atau mengunduh hasil.",
    },
    {
      target: "calc-explanation",
      title: "Telusuri hitungannya",
      description: "Periksa DF, IDF, bobot, kontribusi istilah, dan skor akhir per dokumen.",
    },
    {
      target: "calc-bm25-tab",
      title: "Uji parameter BM25",
      description: "Pilih Okapi BM25 untuk menampilkan slider k1 dan b, lalu amati perubahan kontribusi dan ranking.",
    },
    {
      target: "calc-bm25-parameters",
      title: "Sesuaikan skor BM25",
      description: "Setelah memilih Okapi BM25, geser k1 dan b untuk mengamati perubahan skor setiap dokumen.",
    },
  ],
  "/evaluasi": [
    {
      target: "eval-metrics",
      title: "Ringkasan metrik",
      description: "Bandingkan MAP, P@5, P@10, R@10, MRR, dan nDCG@10 antar model.",
    },
    {
      target: "eval-query-chart",
      title: "Bandingkan tiap query",
      description: "Pilih satu query untuk melihat kualitas hasilnya secara lebih rinci.",
    },
    {
      target: "eval-ablation",
      title: "Pahami hasil ablasi",
      description: "Tabel ini membandingkan pengaruh preprocessing dan varian pembobotan.",
    },
    {
      target: "eval-bm25-grid",
      title: "Uji sensitivitas BM25",
      description: "Heatmap menunjukkan perubahan MAP saat nilai k1 dan b diubah.",
    },
    {
      target: "eval-details",
      title: "Periksa dokumen per query",
      description: "Buka query untuk melihat Top-10 tiap model dan label relevansinya.",
    },
  ],
  "/dataset": [
    {
      target: "dataset-kpis",
      title: "Ringkasan korpus",
      description: "Lihat jumlah dokumen, kosakata, rata-rata panjang dokumen, serta sumber data.",
    },
    {
      target: "dataset-pipeline",
      title: "Ikuti pembentukan korpus",
      description: "Diagram corong menunjukkan jumlah lowongan pada setiap tahap sampai menjadi korpus final.",
    },
    {
      target: "dataset-samples",
      title: "Bandingkan sebelum dan sesudah",
      description: "Contoh ini memperlihatkan teks asli dan istilah hasil preprocessing.",
    },
    {
      target: "dataset-explorer",
      title: "Jelajahi dokumen",
      description: "Filter menurut bidang, buka detail lowongan, dan pindah halaman tabel dokumen.",
    },
  ],
  "/tentang": [
    {
      target: "about-team",
      title: "Kenali pembagian peran",
      description: "Bagian ini merangkum peran dan modul yang dikerjakan dalam proyek.",
    },
    {
      target: "about-methods",
      title: "Ringkasan metode",
      description: "Lihat cara kerja Boolean Retrieval, VSM TF-IDF, dan BM25.",
    },
    {
      target: "about-ai",
      title: "Pengungkapan AI dan library",
      description: "Baca alat bantu yang digunakan serta bagian algoritma yang diimplementasikan sendiri.",
    },
    {
      target: "about-references",
      title: "Referensi",
      description: "Daftar sumber teori dan dataset yang digunakan.",
    },
  ],
};

const DETAIL_TOUR: HelpStep[] = [
  {
    target: "detail-overview",
    title: "Ringkasan lowongan",
    description: "Periksa jabatan, perusahaan, bidang, lokasi, tipe pekerjaan, pendidikan, dan informasi gaji.",
  },
  {
    target: "detail-description",
    title: "Baca deskripsi pekerjaan",
    description: "Deskripsi menjelaskan tanggung jawab dan persyaratan lowongan; kontak pribadi telah dihapus.",
  },
  {
    target: "detail-terms",
    title: "Pahami istilah khas",
    description: "Bobot TF-IDF membantu menunjukkan istilah yang lebih khas pada lowongan ini dibanding dokumen lain.",
  },
];

function getTour(pathname: string): HelpStep[] | null {
  if (pathname.startsWith("/lowongan/")) return DETAIL_TOUR;
  return TOURS[pathname] ?? null;
}

export function HelpTour() {
  const pathname = usePathname();
  const steps = getTour(pathname);
  const [openPathname, setOpenPathname] = useState<string | null>(null);
  const [stepIndex, setStepIndex] = useState(0);
  const [targetLayout, setTargetLayout] = useState<TargetLayout | null>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const closeRef = useRef<HTMLButtonElement>(null);
  const dialogRef = useRef<HTMLDivElement>(null);

  const open = openPathname === pathname;
  const step = steps?.[stepIndex];
  const targetRect = step && targetLayout?.target === step.target ? targetLayout.rect : null;
  const popover = step && targetLayout?.target === step.target ? targetLayout.popover : null;

  useEffect(() => {
    if (!open || !step) return;

    let target: HTMLElement | null = null;
    let frame = 0;
    let timer = 0;
    const updatePosition = () => {
      if (!target) return;
      window.cancelAnimationFrame(frame);
      frame = window.requestAnimationFrame(() => {
        if (!target) return;
        const bounds = target.getBoundingClientRect();
        const rect = {
          top: Math.max(0, bounds.top - 8),
          right: Math.min(window.innerWidth, bounds.right + 8),
          bottom: Math.min(window.innerHeight, bounds.bottom + 8),
          left: Math.max(0, bounds.left - 8),
        };
        const width = Math.min(360, window.innerWidth - 32);
        const left = Math.max(16, Math.min(rect.left, window.innerWidth - width - 16));
        const maxTop = Math.max(12, window.innerHeight - 240);
        const below = rect.bottom + 14;
        const top = below <= maxTop ? below : Math.max(12, rect.top - 240);
        setTargetLayout({ target: step.target, rect, popover: { top, left, width } });
      });
    };

    const findTarget = () => {
      const found = document.querySelector<HTMLElement>(`[data-help-id="${step.target}"]`);
      if (found === target) return;
      target = found;
      if (!target) {
        setTargetLayout((current) => (current?.target === step.target ? null : current));
        return;
      }

      target.scrollIntoView({
        behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth",
        block: "center",
        inline: "nearest",
      });
      window.clearTimeout(timer);
      timer = window.setTimeout(updatePosition, 250);
    };

    findTarget();
    const observer = new MutationObserver(findTarget);
    observer.observe(document.body, { childList: true, subtree: true });
    window.addEventListener("resize", updatePosition);
    window.addEventListener("scroll", updatePosition, true);
    return () => {
      window.clearTimeout(timer);
      window.cancelAnimationFrame(frame);
      observer.disconnect();
      window.removeEventListener("resize", updatePosition);
      window.removeEventListener("scroll", updatePosition, true);
    };
  }, [open, pathname, step]);

  useEffect(() => {
    if (!open) return;
    const timer = window.setTimeout(() => closeRef.current?.focus(), 0);
    return () => window.clearTimeout(timer);
  }, [open, stepIndex]);

  if (!steps || !step) return null;
  const totalSteps = steps.length;

  function closeTour() {
    setOpenPathname(null);
    setTargetLayout(null);
    triggerRef.current?.focus();
  }

  function moveStep(direction: -1 | 1) {
    const next = stepIndex + direction;
    if (next < 0) return;
    if (next >= totalSteps) {
      closeTour();
      return;
    }
    setTargetLayout(null);
    setStepIndex(next);
  }

  function handleDialogKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.preventDefault();
      closeTour();
      return;
    }
    if (event.key !== "Tab" || !dialogRef.current) return;

    const focusable = Array.from(
      dialogRef.current.querySelectorAll<HTMLElement>(
        'button:not([disabled]), a[href], input:not([disabled]), [tabindex]:not([tabindex="-1"])',
      ),
    );
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (!first || !last) return;
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  }

  const hole = targetRect
    ? {
        top: targetRect.top,
        right: targetRect.right,
        bottom: targetRect.bottom,
        left: targetRect.left,
      }
    : null;

  return (
    <>
      <button
        ref={triggerRef}
        type="button"
        onClick={() => {
          setStepIndex(0);
          setTargetLayout(null);
          setOpenPathname(pathname);
        }}
        aria-label={`Buka panduan halaman (${steps.length} langkah)`}
        aria-haspopup="dialog"
        aria-expanded={open}
        className="fixed bottom-5 right-5 z-40 inline-flex min-h-11 items-center gap-2 rounded-full bg-primary px-4 py-2.5 text-sm font-semibold text-primary-ink shadow-lg transition-transform hover:scale-[1.03] focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary"
      >
        <CircleHelp size={18} aria-hidden />
        <span>Panduan</span>
      </button>

      {open && (
        <>
          <div className="fixed inset-0 z-[60]" aria-hidden="true">
            {!hole ? (
              <div className="absolute inset-0 bg-slate-950/65" />
            ) : (
              <>
                <div
                  className="absolute left-0 top-0 w-full bg-slate-950/65"
                  style={{ height: hole.top }}
                />
                <div
                  className="absolute left-0 bg-slate-950/65"
                  style={{ top: hole.top, width: hole.left, height: hole.bottom - hole.top }}
                />
                <div
                  className="absolute bg-slate-950/65"
                  style={{
                    top: hole.top,
                    left: hole.right,
                    right: 0,
                    height: hole.bottom - hole.top,
                  }}
                />
                <div
                  className="absolute bottom-0 left-0 w-full bg-slate-950/65"
                  style={{ top: hole.bottom }}
                />
                <div
                  className="pointer-events-none absolute rounded-xl border-2 border-primary shadow-[0_0_0_2px_rgba(255,255,255,0.8)]"
                  style={{
                    top: hole.top,
                    left: hole.left,
                    width: hole.right - hole.left,
                    height: hole.bottom - hole.top,
                  }}
                />
              </>
            )}
          </div>

          <div
            ref={dialogRef}
            role="dialog"
            aria-modal="true"
            aria-labelledby="help-tour-title"
            aria-describedby="help-tour-description"
            onKeyDown={handleDialogKeyDown}
            className={`fixed z-[62] max-h-[calc(100dvh-1.5rem)] overflow-y-auto rounded-2xl border border-line bg-surface p-5 text-ink shadow-2xl ${
              popover ? "" : "left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2"
            }`}
            style={popover ?? { width: "min(360px, calc(100vw - 2rem))" }}
          >
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="font-mono text-[11px] font-semibold uppercase tracking-wider text-primary">
                  Panduan · Langkah {stepIndex + 1} dari {totalSteps}
                </p>
                <h2 id="help-tour-title" className="mt-1 font-display text-lg font-bold">
                  {step.title}
                </h2>
              </div>
              <button
                ref={closeRef}
                type="button"
                onClick={closeTour}
                aria-label="Tutup panduan"
                className="rounded-md p-1.5 text-ink-muted hover:bg-surface-2 hover:text-ink focus-visible:outline-2 focus-visible:outline-primary"
              >
                <X size={18} aria-hidden />
              </button>
            </div>

            <p id="help-tour-description" className="mt-2 text-sm leading-relaxed text-ink-muted">
              {step.description}
            </p>
            {!targetRect && (
              <p className="mt-3 rounded-lg bg-warning-bg p-2.5 text-xs text-ink-muted">
                Komponen yang dijelaskan belum terlihat. Halaman mungkin masih memuat; Anda tetap bisa lanjut ke langkah berikutnya.
              </p>
            )}

            <div
              className="mt-4 h-1.5 overflow-hidden rounded-full bg-surface-2"
              role="progressbar"
              aria-label="Progres panduan"
              aria-valuemin={1}
              aria-valuemax={totalSteps}
              aria-valuenow={stepIndex + 1}
            >
              <div
                className="h-full rounded-full bg-primary transition-[width]"
                style={{ width: `${((stepIndex + 1) / totalSteps) * 100}%` }}
              />
            </div>

            <div className="mt-4 flex items-center justify-between gap-2">
              <button
                type="button"
                onClick={closeTour}
                className="rounded-md px-2.5 py-2 text-xs font-medium text-ink-muted hover:bg-surface-2 hover:text-ink"
              >
                Lewati
              </button>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => moveStep(-1)}
                  disabled={stepIndex === 0}
                  className="inline-flex items-center gap-1 rounded-lg border border-line px-3 py-2 text-sm font-medium disabled:opacity-40"
                >
                  <ChevronLeft size={15} aria-hidden />
                  Sebelumnya
                </button>
                <button
                  type="button"
                  onClick={() => moveStep(1)}
                  className="inline-flex items-center gap-1 rounded-lg bg-primary px-3 py-2 text-sm font-semibold text-primary-ink"
                >
                  {stepIndex === totalSteps - 1 ? "Selesai" : "Berikutnya"}
                  {stepIndex < totalSteps - 1 && <ChevronRight size={15} aria-hidden />}
                </button>
              </div>
            </div>
          </div>
        </>
      )}
    </>
  );
}
