import type { NextConfig } from "next";

const API = process.env.MARGIN_API_URL || "http://127.0.0.1:8000";

const config: NextConfig = {
  output: process.env.MARGIN_STANDALONE ? "standalone" : undefined, // self-contained server for the Docker image
  agentRules: false, // no notes for coding tools in the repository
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
  // Next cuts proxied uploads at 10 MB by default, and the request then hangs. Keep this above MARGIN_MAX_UPLOAD_MB.
  experimental: { proxyTimeout: 600_000, proxyClientMaxBodySize: "110mb" },
};
export default config;
