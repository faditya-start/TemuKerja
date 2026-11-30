"use client";

import { useEffect, useState } from "react";

export function KatexFormula({ tex, display = false }: { tex: string; display?: boolean }) {
  const [html, setHtml] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    import("katex").then((katex) => {
      if (!active) return;
      setHtml(
        katex.default.renderToString(tex, {
          displayMode: display,
          output: "mathml",
          throwOnError: false,
        }),
      );
    });
    return () => {
      active = false;
    };
  }, [tex, display]);

  if (!html) {
    return <code className="font-mono text-xs text-ink-muted">{tex}</code>;
  }

  return (
    <span
      className={display ? "block overflow-x-auto py-1" : "inline-block"}
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
}
