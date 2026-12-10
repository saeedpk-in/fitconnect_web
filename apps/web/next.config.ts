import type { NextConfig } from "next";

if (process.env.VERCEL_ENV === "production") {
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY;
  const site = process.env.NEXT_PUBLIC_SITE_URL;
  if (!url || !key?.startsWith("sb_publishable_") || !site) {
    throw new Error("Production requires a Supabase URL, publishable key and site URL.");
  }
  for (const origin of [url, site]) {
    const parsed = new URL(origin);
    if (parsed.protocol !== "https:" || parsed.origin !== origin.replace(/\/$/, "")) {
      throw new Error("Production URLs must be HTTPS origins.");
    }
  }
}

const config: NextConfig = {
  devIndicators: false,
  experimental: { cpus: 2 },
};
export default config;
