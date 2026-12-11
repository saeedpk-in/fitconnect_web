import { NextResponse, type NextRequest } from "next/server";
import { supabaseConfig } from "@/lib/supabase/config";
import { supabaseServer } from "@/lib/supabase/server";

export function reply(body: unknown, status = 200) {
  return NextResponse.json(body, { status, headers: { "Cache-Control": "private, no-store" } });
}

export async function withSession(
  request: NextRequest,
  run: (db: Awaited<ReturnType<typeof supabaseServer>>, userId: string) => Promise<NextResponse>,
) {
  try {
    if (request.method !== "GET") {
      const origin = request.headers.get("origin");
      if (!origin || origin !== `${request.nextUrl.protocol}//${request.headers.get("host")}`)
        return reply({ error: "Invalid origin." }, 403);
    }
    if (!supabaseConfig()) return reply({ error: "Sign in to use MCP." }, 401);
    const db = await supabaseServer({ writable: true });
    const {
      data: { user },
      error,
    } = await db.auth.getUser();
    if (error || !user) return reply({ error: "Sign in again to manage connections." }, 401);
    return await run(db, user.id);
  } catch {
    return reply({ error: "Could not reach FitConnect. Please try again." }, 503);
  }
}
