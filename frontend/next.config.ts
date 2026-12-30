import type { NextConfig } from "next";

const isGithubPages = process.env.GITHUB_PAGES === "1";
const backendUrl = process.env.BACKEND_URL || "http://127.0.0.1:8765";

const nextConfig: NextConfig = isGithubPages
  ? {
      output: "export",
      basePath: "/dava-uzdaub",
      assetPrefix: "/dava-uzdaub/",
      trailingSlash: true,
      images: { unoptimized: true },
    }
  : {
      async rewrites() {
        return [
          {
            source: "/api/:path*",
            destination: `${backendUrl}/api/:path*`,
          },
        ];
      },
    };

export default nextConfig;
