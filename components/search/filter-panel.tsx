"use client";

import { BIDANG, bidangColor } from "@/lib/bidang";
import { EDUCATIONS, JOB_TYPES } from "@/lib/format";
import type { Filters } from "@/lib/types";

interface Props {
  value: Filters;
  onChange: (f: Filters) => void;
}

export function FilterPanel({ value, onChange }: Props) {
  const toggle = (code: string) => {
    const set = new Set(value.bidang);
    if (set.has(code)) set.delete(code);
    else set.add(code);
    onChange({ ...value, bidang: BIDANG.map((b) => b.code).filter((c) => set.has(c)) });
  };
  const active = value.bidang.length + (value.job_type ? 1 : 0) + (value.education ? 1 : 0) + (value.location ? 1 : 0);

  return (
    <div className="grid gap-5 text-sm sm:grid-cols-3 xl:grid-cols-1">
      <fieldset className="sm:col-span-3 xl:col-span-1">
        <legend className="mb-2 font-semibold">Bidang</legend>
        <div className="grid gap-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-1">
          {BIDANG.map((b) => (
            <label key={b.code} className="flex cursor-pointer items-center gap-2 rounded-md px-1.5 py-1 hover:bg-surface">
              <input
                type="checkbox"
                checked={value.bidang.includes(b.code)}
                onChange={() => toggle(b.code)}
                className="h-4 w-4 accent-[var(--primary)]"
              />
              <span className="h-2.5 w-2.5 rounded-[3px]" style={{ background: bidangColor(b.code) }} aria-hidden />
              <span>{b.label}</span>
            </label>
          ))}
        </div>
      </fieldset>

      <label className="flex flex-col gap-1">
        <span className="font-semibold">Tipe pekerjaan</span>
        <select
          value={value.job_type ?? ""}
          onChange={(e) => onChange({ ...value, job_type: e.target.value || null })}
          className="rounded-md border border-line bg-surface px-2 py-1.5"
        >
          <option value="">Semua tipe</option>
          {JOB_TYPES.map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </select>
      </label>

      <label className="flex flex-col gap-1">
        <span className="font-semibold">Pendidikan minimal</span>
        <select
          value={value.education ?? ""}
          onChange={(e) => onChange({ ...value, education: e.target.value || null })}
          className="rounded-md border border-line bg-surface px-2 py-1.5"
        >
          <option value="">Semua jenjang</option>
          {EDUCATIONS.map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </select>
      </label>

      <label className="flex flex-col gap-1">
        <span className="font-semibold">Lokasi</span>
        <input
          value={value.location ?? ""}
          onChange={(e) => onChange({ ...value, location: e.target.value || null })}
          placeholder="mis. Bekasi"
          maxLength={60}
          className="rounded-md border border-line bg-surface px-2 py-1.5"
        />
      </label>

      {active > 0 && (
        <button
          type="button"
          onClick={() => onChange({ bidang: [] })}
          className="justify-self-start font-medium text-primary hover:underline sm:col-span-3 xl:col-span-1"
        >
          Hapus {active} filter
        </button>
      )}
      <p className="text-xs text-ink-muted sm:col-span-3 xl:col-span-1">
        Filter hanya menyaring daftar hasil. IDF dan skor tetap dihitung dari seluruh 400 lowongan, jadi skor sebuah lowongan
        tidak berubah.
      </p>
    </div>
  );
}
