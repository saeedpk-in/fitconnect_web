import { type NextRequest, NextResponse } from "next/server";
import { supabaseConfig } from "@/lib/supabase/config";
import { supabaseServer } from "@/lib/supabase/server";

export async function GET(request: NextRequest) {
  const redirect = (path: string) =>
    NextResponse.redirect(new URL(path, request.url), {
      headers: { "Cache-Control": "private, no-store" },
    });
  if (!supabaseConfig()) return redirect("/sign-in");
  const tokenHash = request.nextUrl.searchParams.get("token_hash");
  const code = request.nextUrl.searchParams.get("code");
  if (!tokenHash && !code) return redirect("/sign-in?confirmation=expired");
  const supabase = await supabaseServer({ writable: true });
  const { error } = tokenHash
    ? await supabase.auth.verifyOtp({ token_hash: tokenHash, type: "email" })
    : await supabase.auth.exchangeCodeForSession(code ?? "");
  return redirect(error ? "/sign-in?confirmation=expired" : "/");
}
