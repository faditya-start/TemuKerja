export function Footer() {
  return (
    <footer className="mt-16 border-t border-line">
      <div className="mx-auto flex max-w-6xl flex-col gap-2 px-4 py-6 text-sm text-ink-muted sm:flex-row sm:justify-between sm:px-6">
        <p>
          TemuKerja, proyek UAS Sistem Temu Kembali Informasi, UPN &ldquo;Veteran&rdquo; Jakarta.
        </p>
        <p>
          Data:{" "}
          <a
            className="underline decoration-line underline-offset-4 hover:text-ink"
            href="https://huggingface.co/datasets/alflax77/glints-job-scraping"
            target="_blank"
            rel="noreferrer"
          >
            Glints Job Postings (Hugging Face, MIT)
          </a>
          , untuk keperluan akademik.
        </p>
      </div>
    </footer>
  );
}
