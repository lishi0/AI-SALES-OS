function isAbsoluteUrl(value) {
  return /^https?:\/\//i.test(value);
}

const nextConfig = {
  output: "standalone",
  reactStrictMode: true,
  async rewrites() {
    const publicBase = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
    const raw =
      process.env.BACKEND_INTERNAL_URL ||
      (publicBase && isAbsoluteUrl(publicBase) ? publicBase : undefined) ||
      "http://localhost:8000";
    const base = raw.replace(/\/+$/, "");
    return [{ source: "/api/:path*", destination: `${base}/api/:path*` }];
  }
};

export default nextConfig;
