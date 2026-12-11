import { createServerClient } from "@supabase/ssr";
import { type NextRequest, NextResponse } from "next/server";
import { sessionCookies, supabaseConfig } from "@/lib/supabase/config";

export async function proxy(request: NextRequest) {
  let response = NextResponse.next({ request });
  const config = supabaseConfig();
  if (!config) return response;
  const supabase = createServerClient(config.url, config.key, {
    cookieOptions: sessionCookies,
    cookies: {
      getAll: () => request.cookies.getAll(),
      setAll(cookiesToSet, headers) {
        for (const { name, value } of cookiesToSet) request.cookies.set(name, value);
        const refreshed = NextResponse.next({ request });
        for (const cookie of response.cookies.getAll()) refreshed.cookies.set(cookie);
        for (const { name, value, options } of cookiesToSet) {
          refreshed.cookies.set(name, value, options);
        }
        for (const name of ["Cache-Control", "Expires", "Pragma"]) {
          const value = response.headers.get(name);
          if (value) refreshed.headers.set(name, value);
        }
        for (const [name, value] of Object.entries(headers ?? {})) {
          refreshed.headers.set(name, value);
        }
        response = refreshed;
      },
    },
  });
  await supabase.auth.getClaims();
  response.headers.set("Cache-Control", "private, no-store");
  return response;
}

export const config = {
  matcher: [
    "/",
    "/diet",
    "/workouts",
    "/weight",
    "/sleep",
    "/connect",
    "/api/mcp/:path*",
    "/sign-in",
    "/sign-up",
  ],
};
