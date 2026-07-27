import type { NextConfig } from "next";

const githubPages = process.env.GITHUB_PAGES === "true";
const basePath = githubPages ? "/meterboard" : "";

const nextConfig: NextConfig = {
  output: githubPages ? "export" : "standalone",
  basePath,
  assetPrefix: basePath,
  images: { unoptimized: githubPages },
  poweredByHeader: false,
};

export default nextConfig;
