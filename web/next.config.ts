import type { NextConfig } from "next";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:5001";

const nextConfig: NextConfig = {
  output: "standalone",
  typescript: {
    // Disable type checking during build to reduce memory usage
    ignoreBuildErrors: true,
  },
  async rewrites() {
    return [
      {
        source: "/api/v1/:path*",
        destination: `${API_URL}/api/v1/:path*`,
      },
      {
        source: "/api/v2/:path*",
        destination: `${API_URL}/api/v2/:path*`,
      },
    ];
  },
};

export default nextConfig;
