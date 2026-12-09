import type { NextConfig } from "next";

const apiBasePath = process.env.NEXT_PUBLIC_API_BASE_PATH ?? "/api";
const backendApiUrl = process.env.BACKEND_API_URL;

if (!backendApiUrl) {
  throw new Error(
    "BACKEND_API_URL is not set. Copy frontend/.env.example to frontend/.env.local.",
  );
}

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  poweredByHeader: false,
  async rewrites() {
    return [
      {
        source: `${apiBasePath}/:path*`,
        destination: `${backendApiUrl.replace(/\/$/, "")}/:path*`,
      },
    ];
  },
};

export default nextConfig;
