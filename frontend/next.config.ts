import type { NextConfig } from "next";

const API = process.env.MARGIN_API_URL || "http://127.0.0.1:8000";

const config: NextConfig = {
  // The browser only ever talks to this origin; /api is proxied to FastAPI so the session cookie stays first-party.
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API}/api/:path*` }];
  },
  async headers() {
    return [{ source: "/(.*)", headers: [
      { key: "X-Content-Type-Options", value: "nosniff" },
      { key: "X-Frame-Options", value: "DENY" },
      { key: "Referrer-Policy", value: "same-origin" },
    ] }];
  },
  experimental: { proxyTimeout: 600_000 },
};
export default config;
