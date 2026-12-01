import type { NextConfig } from "next";

const isDev = process.env.NODE_ENV === "development";
// API_HOST: hostname saja (Render, mis. temukerja-api.onrender.com -> https) atau origin lengkap
// (mis. http://127.0.0.1:8000 untuk menguji build produksi di laptop).
const rawApiHost = process.env.API_HOST?.trim();
const apiOrigin = rawApiHost
  ? (/^https?:\/\//.test(rawApiHost) ? rawApiHost : `https://${rawApiHost}`).replace(/\/+$/, "")
  : undefined;

// Rewrite dikunci saat `next build`. Bila API_HOST kosong di Render, semua /api/* di frontend
// akan 404 walau layanan API hidup. Beri tahu sejak build, bukan setelah deploy.
if (!isDev && process.env.RENDER && !apiOrigin) {
  console.warn(
    "[temukerja] API_HOST kosong saat build di Render, jadi /api/* tidak diteruskan ke layanan API. " +
      "Isi API_HOST dengan hostname API tanpa https:// (mis. temukerja-api.onrender.com), lalu deploy ulang frontend.",
  );
}

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  experimental: {
    // Layanan gratis Render tidur setelah 15 menit idle dan butuh ±1 menit untuk bangun.
    // Bawaan Next hanya menunggu 30 detik, sehingga permintaan pertama setelah idle gagal.
    proxyTimeout: 120_000,
  },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  // Lokal meneruskan ke uvicorn :8000; Render memakai host API dari Blueprint.
  async rewrites() {
    if (isDev) {
      return [{ source: "/api/:path*", destination: "http://127.0.0.1:8000/api/:path*" }];
    }
    if (apiOrigin) {
      return [{ source: "/api/:path*", destination: `${apiOrigin}/api/:path*` }];
    }
    return [];
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
        ],
      },
    ];
  },
};

export default nextConfig;
