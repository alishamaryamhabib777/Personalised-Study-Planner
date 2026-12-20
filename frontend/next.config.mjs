// The browser calls /api on this site; Next.js passes it on to Flask, so no CORS setup is needed.
const api = process.env.API_URL ?? "http://127.0.0.1:5000";

export default {
  output: "standalone",
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${api}/api/:path*` }];
  },
};
