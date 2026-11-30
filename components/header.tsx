"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Suspense } from "react";
import { api } from "@/lib/api";
import { ThemeToggle } from "./theme-toggle";

const NAV = [
  { href: "/", label: "Beranda" },
  { href: "/cari", label: "Cari" },
  { href: "/bandingkan", label: "Bandingkan" },
  { href: "/lab", label: "Lab" },
  { href: "/hitung", label: "Hitung" },
  { href: "/evaluasi", label: "Evaluasi" },
  { href: "/dataset", label: "Dataset" },
  { href: "/tentang", label: "Tentang" },
];

export function Header() {
  // Ping /api/health sekaligus "membangunkan" Python Function di Vercel (warm-up).
  const health = useQuery({ queryKey: ["health"], queryFn: api.health, staleTime: 60_000 });

  const status = health.isPending
    ? { color: "bg-warning", text: "Menghubungkan ke server pencarian" }
    : health.isError
      ? { color: "bg-danger", text: "Server pencarian tidak aktif" }
      : { color: "bg-success", text: `Server aktif, ${health.data.docs} lowongan terindeks` };

  return (
    <header className="sticky top-0 z-40 border-b border-line bg-bg/85 backdrop-blur-md">
      <div className="mx-auto flex h-14 max-w-6xl items-center gap-6 px-4 sm:px-6">
        <Link href="/" className="flex items-center gap-2 font-display text-lg font-bold tracking-tight">
          <Logo />
          <span>TemuKerja</span>
        </Link>
        <Suspense fallback={<NavLinks pathname={null} />}>
          <ActiveNav />
        </Suspense>
        <div className="ml-auto flex items-center gap-3">
          <span className="flex items-center gap-2 text-xs text-ink-muted" title={status.text}>
            <span className={`h-2 w-2 rounded-full ${status.color}`} aria-hidden />
            <span className="sr-only sm:not-sr-only">{health.isSuccess ? "Server aktif" : health.isError ? "Server mati" : "Menghubungkan"}</span>
          </span>
          <ThemeToggle />
        </div>
      </div>
    </header>
  );
}

// usePathname adalah data URL: di Next 16 harus di dalam <Suspense> agar tidak memblokir prerender.
function ActiveNav() {
  return <NavLinks pathname={usePathname()} />;
}

function NavLinks({ pathname }: { pathname: string | null }) {
  return (
    <nav aria-label="Navigasi utama" className="flex items-center gap-1 overflow-x-auto text-sm">
      {NAV.map((item) => {
        const active = pathname != null && (item.href === "/" ? pathname === "/" : pathname.startsWith(item.href));
        return (
          <Link
            key={item.href}
            href={item.href}
            aria-current={active ? "page" : undefined}
            className={`shrink-0 rounded-md px-2.5 py-1.5 transition-colors sm:px-3 ${
              active ? "bg-surface font-semibold text-ink shadow-paper" : "text-ink-muted hover:text-ink"
            }`}
          >
            {item.label}
          </Link>
        );
      })}
    </nav>
  );
}

function Logo() {
  // Lingkaran stabilo di atas garis teks: kebiasaan menandai iklan loker di koran.
  return (
    <svg width="26" height="26" viewBox="0 0 26 26" aria-hidden>
      <rect x="3" y="7" width="20" height="2.2" rx="1.1" fill="currentColor" opacity=".35" />
      <rect x="3" y="12" width="20" height="2.2" rx="1.1" fill="currentColor" opacity=".35" />
      <rect x="3" y="17" width="12" height="2.2" rx="1.1" fill="currentColor" opacity=".35" />
      <ellipse cx="13" cy="13" rx="11" ry="6.5" fill="none" stroke="var(--marker)" strokeWidth="3" transform="rotate(-8 13 13)" />
    </svg>
  );
}
