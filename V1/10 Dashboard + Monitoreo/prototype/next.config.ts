import type { NextConfig } from "next";

// Stage 10 V1 prototype. No rewrites, no remote images, no external
// origins: the browser consumes typed local fixtures only.
const nextConfig: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
};

export default nextConfig;
