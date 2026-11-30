import type { NextConfig } from "next";

const isDev = process.env.NODE_ENV === "development";
const apiHost = process.env.API_HOST?.replace(/^https?:\/\//, "").replace(/\/+$/, "");

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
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
    if (apiHost) {
      return [{ source: "/api/:path*", destination: `https://${apiHost}/api/:path*` }];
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
