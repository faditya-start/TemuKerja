import { CircleX, RotateCw, Search } from "lucide-react";

export function ResultSkeleton({ count = 4 }: { count?: number }) {
  return (
    <div className="flex flex-col gap-3" aria-busy="true" aria-label="Memuat hasil">
      {Array.from({ length: count }, (_, i) => (
        <div key={i} className="animate-pulse rounded-xl border border-line bg-surface p-5">
          <div className="flex gap-4">
            <div className="h-8 w-8 rounded-md bg-surface-2" />
            <div className="flex-1 space-y-2.5">
              <div className="h-3 w-24 rounded bg-surface-2" />
              <div className="h-5 w-2/3 rounded bg-surface-2" />
              <div className="h-3 w-1/3 rounded bg-surface-2" />
              <div className="h-3 w-full rounded bg-surface-2" />
              <div className="h-3 w-5/6 rounded bg-surface-2" />
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}

export function ErrorState({
  title,
  message,
  onRetry,
}: {
  title: string;
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div role="alert" className="rounded-xl border border-danger/40 bg-danger/5 p-5">
      <div className="flex gap-3">
        <CircleX className="mt-0.5 shrink-0 text-danger" size={20} aria-hidden />
        <div>
          <p className="font-semibold">{title}</p>
          <p className="mt-1 text-sm text-ink-muted">{message}</p>
          {onRetry && (
            <button
              type="button"
              onClick={onRetry}
              className="mt-3 inline-flex items-center gap-1.5 rounded-md bg-surface px-3 py-1.5 text-sm font-medium ring-1 ring-line hover:ring-ink-muted"
            >
              <RotateCw size={14} aria-hidden /> Coba lagi
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

export function EmptyState({ title, children }: { title: string; children?: React.ReactNode }) {
  return (
    <div className="rounded-xl border border-dashed border-line bg-surface/60 p-8 text-center">
      <Search className="mx-auto text-ink-muted" size={28} aria-hidden />
      <p className="mt-3 font-display text-lg font-semibold">{title}</p>
      {children && <div className="mx-auto mt-2 max-w-md text-sm text-ink-muted">{children}</div>}
    </div>
  );
}
