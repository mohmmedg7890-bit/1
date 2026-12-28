import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  async rewrites() {
    // Browser calls relative /api/*; the Next server proxies to the backend.
    const backend = process.env.API_INTERNAL_BASE || "http://localhost:8000";
    return [{ source: "/api/:path*", destination: `${backend}/:path*` }];
  },
};

export default nextConfig;
