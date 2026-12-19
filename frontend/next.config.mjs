/** @type {import('next').NextConfig} */
const backendOrigin = process.env.BACKEND_ORIGIN || "http://127.0.0.1:8000";

const nextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${backendOrigin}/api/:path*`,
      },
      {
        source: "/docs",
        destination: `${backendOrigin}/docs`,
      },
      {
        source: "/docs/:path*",
        destination: `${backendOrigin}/docs/:path*`,
      },
      {
        source: "/redoc",
        destination: `${backendOrigin}/redoc`,
      },
      {
        source: "/openapi.json",
        destination: `${backendOrigin}/openapi.json`,
      },
    ];
  },
};

export default nextConfig;
