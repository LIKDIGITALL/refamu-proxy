import type { NextConfig } from "next";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:5001";
const MQ_CONSUMER_URL = process.env.MQ_CONSUMER_URL || "http://refamu-rmq-consumer:8081";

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
  env: {
    MQ_CONSUMER_URL,
  },
};

export default nextConfig;
