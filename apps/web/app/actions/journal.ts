"use server";

import { createHash } from "node:crypto";
import { revalidatePath } from "next/cache";
import { validTimezone } from "@/lib/data";
import { eventTime } from "@/lib/event-time";
import { journalInput } from "@/lib/journal-validation";
import { supabaseConfig } from "@/lib/supabase/config";
import { supabaseServer } from "@/lib/supabase/server";

export async function saveJournalEntry(input: unknown) {
  const parsed = journalInput.safeParse(input);
  if (!parsed.success) return { error: "Check the date and the values you entered." };
  if (!supabaseConfig()) return { error: "Persistent journal saving is unavailable." };
  const supabase = await supabaseServer({ writable: true });
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) return { error: "Sign in again to save this entry." };
  const profile = await supabase
    .from("profiles")
    .select("timezone")
    .eq("user_id", user.id)
    .maybeSingle();
  if (profile.error) return { error: "Couldn't load your profile. Try saving again." };
  const { request_id, ...normalized } = parsed.data;
  const now = new Date();
  const eventAt = eventTime(normalized.day, validTimezone(profile.data?.timezone), now);
  if (eventAt === undefined) return { error: "Choose an available journal date." };
  // Hash the selected calendar date before applying the default event timestamp.
  const requestHash = createHash("sha256").update(JSON.stringify(normalized)).digest("hex");
  const logged_at = eventAt ?? now.toISOString();
  const unavailable = "Couldn't save the entry. Try again.";
  const conflict = "This request already has different details.";
  if (normalized.kind === "meal") {
    const { error } = await supabase.rpc("log_meal_with_items", {
      p_request_id: request_id,
      p_request_hash: requestHash,
      p_logged_at: logged_at,
      p_meal_slot: normalized.meal_slot,
      p_items: normalized.items,
    });
    if (error) return { error: error.code === "23505" ? conflict : unavailable };
  } else {
    const common = { user_id: user.id, request_id, request_hash: requestHash, logged_at };
    const table = normalized.kind === "workout" ? "workout_logs" : "weight_logs";
    const { error } =
      normalized.kind === "workout"
        ? await supabase.from("workout_logs").insert({
            ...common,
            title: normalized.title,
            duration_min: normalized.duration_min,
            exercises: normalized.exercises,
          })
        : await supabase.from("weight_logs").insert({ ...common, weight_kg: normalized.weight_kg });
    if (error?.code === "23505") {
      const existing = await supabase
        .from(table)
        .select("request_hash")
        .eq("user_id", user.id)
        .eq("request_id", request_id)
        .maybeSingle();
      if (existing.error || !existing.data) return { error: unavailable };
      if (existing.data.request_hash !== requestHash) return { error: conflict };
    } else if (error) {
      return { error: unavailable };
    }
  }
  revalidatePath("/", "layout");
  return { saved: true };
}
