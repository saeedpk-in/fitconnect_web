import { createHmac, randomInt } from "node:crypto";
import { createClient } from "@supabase/supabase-js";
import type { NextRequest } from "next/server";
import { z } from "zod";
import { reply, withSession } from "@/lib/mcp-server";
import type { Database } from "../../../../../../packages/contracts/database.types";

export async function POST(request: NextRequest) {
  return withSession(request, async (_, userId) => {
    const secret = process.env.PAIRING_CODE_HMAC_SECRET;
    const key = process.env.SUPABASE_SECRET_KEY;
    const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
    if (!url || !key?.startsWith("sb_secret_") || !secret || !/^[a-f0-9]{64}$/i.test(secret))
      return reply({ error: "Pairing is unavailable until server setup is complete." }, 503);
    const code = randomInt(1_000_000).toString().padStart(6, "0");
    const hash = createHmac("sha256", secret).update(code, "utf8").digest("hex");
    const admin = createClient<Database>(url, key, {
      auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false },
    });
    const { data, error } = await admin.rpc("store_pairing_code_hash", {
      p_user_id: userId,
      p_code_hash: hash,
      p_ttl_seconds: 300,
    });
    if (error?.code === "P0001")
      return reply({ error: "Too many codes. Wait five minutes before trying again." }, 429);
    const result = z.object({ expires_at: z.iso.datetime({ offset: true }) }).safeParse(data);
    if (error || !result.success)
      return reply({ error: "Could not generate a code. Try again." }, 500);
    return reply({ code, expires_at: result.data.expires_at, ttl_seconds: 300 });
  });
}
