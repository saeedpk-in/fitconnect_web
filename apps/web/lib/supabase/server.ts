import { createServerClient } from "@supabase/ssr";
import { cookies } from "next/headers";
import type { Database } from "../../../../packages/contracts/database.types";
import { sessionCookies, supabaseConfig } from "./config";

export async function supabaseServer({ writable = false } = {}) {
  const config = supabaseConfig();
  if (!config) throw new Error("Supabase is not configured");
  const jar = await cookies();
  return createServerClient<Database>(config.url, config.key, {
    cookieOptions: sessionCookies,
    global: { fetch: (input, init) => fetch(input, { ...init, cache: "no-store" }) },
    cookies: {
      getAll: () => jar.getAll(),
      setAll(cookiesToSet) {
        if (!writable) return;
        for (const { name, value, options } of cookiesToSet) jar.set(name, value, options);
      },
    },
  });
}
