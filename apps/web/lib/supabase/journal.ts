import { isAuthSessionMissingError } from "@supabase/supabase-js";
import { redirect } from "next/navigation";
import { dayOf, type Journal, type Item, validTimezone } from "@/lib/data";
import { exerciseInput } from "@/lib/journal-validation";
import { supabaseServer } from "./server";

async function allRows<T>(
  query: (from: number, to: number) => PromiseLike<{ data: T[] | null; error: unknown }>,
) {
  const rows: T[] = [];
  const pageSize = 500;
  for (let offset = 0; ; offset += pageSize) {
    const { data, error } = await query(offset, offset + pageSize - 1);
    if (error || !data) throw new Error("Couldn't load your journal");
    rows.push(...data);
    if (data.length < pageSize) return rows;
  }
}

export async function loadJournal() {
  const supabase = await supabaseServer();
  const {
    data: { user },
    error,
  } = await supabase.auth.getUser();
  if (error && !isAuthSessionMissingError(error) && error.status !== 401 && error.status !== 403) {
    throw new Error("Couldn't verify your session");
  }
  if (!user) redirect("/sign-in");
  const id = user.id;
  const [profile, goals, mealRows, workoutRows, weights, sleep] = await Promise.all([
    supabase.from("profiles").select("timezone").eq("user_id", id).maybeSingle(),
    supabase
      .from("nutrition_goals")
      .select("daily_target_kcal,protein_g,carbs_g,fat_g")
      .eq("user_id", id)
      .maybeSingle(),
    allRows((from, to) =>
      supabase
        .from("meal_logs")
        .select(
          "id,logged_at,meal_slot,meal_items(id,line_no,food_name,portion_description,quantity_g,source,energy_kcal,protein_g,carbs_g,fat_g)",
        )
        .eq("user_id", id)
        .order("logged_at", { ascending: false })
        .order("id")
        .range(from, to),
    ),
    allRows((from, to) =>
      supabase
        .from("workout_logs")
        .select("id,logged_at,title,duration_min,exercises")
        .eq("user_id", id)
        .order("logged_at", { ascending: false })
        .order("id")
        .range(from, to),
    ),
    allRows((from, to) =>
      supabase
        .from("weight_logs")
        .select("id,logged_at,weight_kg")
        .eq("user_id", id)
        .order("logged_at", { ascending: false })
        .order("id")
        .range(from, to),
    ),
    allRows((from, to) =>
      supabase
        .from("sleep_logs")
        .select("id,started_at,ended_at")
        .eq("user_id", id)
        .order("ended_at", { ascending: false })
        .order("id")
        .range(from, to),
    ),
  ]);
  if (profile.error || goals.error) throw new Error("Couldn't load your profile");
  const timezone = validTimezone(profile.data?.timezone);
  const data: Journal = {
    timezone,
    goals: goals.data,
    meals: mealRows.map(({ meal_items, ...meal }) => ({
      ...meal,
      items: meal_items
        .sort((a, b) => a.line_no - b.line_no)
        .map((item) => ({ ...item, source: item.source as Item["source"] })),
    })),
    workouts: workoutRows.map(({ exercises, ...workout }) => ({
      ...workout,
      exercises: Array.isArray(exercises)
        ? exercises.flatMap((exercise) => {
            const result = exerciseInput.safeParse(exercise);
            return result.success
              ? [
                  {
                    ...result.data,
                    sets: result.data.sets.map(({ reps, weight_kg }) => ({
                      reps,
                      weight_kg: weight_kg ?? undefined,
                    })),
                  },
                ]
              : [];
          })
        : [],
    })),
    weights,
    sleep,
  };
  return { data, today: dayOf(new Date(), timezone), email: user.email ?? "FitConnect account" };
}
