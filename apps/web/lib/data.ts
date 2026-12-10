export const nutrients = ["energy_kcal", "protein_g", "carbs_g", "fat_g"] as const;
export type Nutrient = (typeof nutrients)[number];
export const labels = {
  energy_kcal: "Calories",
  protein_g: "Protein",
  carbs_g: "Carbs",
  fat_g: "Fat",
};
export const sources = {
  manual: "Manual",
  package_label: "Package label",
  agent_estimate: "Agent estimate",
  food_catalog: "Catalog",
  unknown: "Unknown",
};
export type Item = Record<Nutrient, number | null> & {
  food_name: string;
  portion_description: string;
  quantity_g?: number | null;
  source: keyof typeof sources;
};
export type Meal = { id?: string; logged_at: string; meal_slot: string; items: Item[] };
export type Exercise = { name: string; sets: { reps: number; weight_kg?: number }[] };
export type Workout = {
  id?: string;
  logged_at: string;
  title: string;
  duration_min: number;
  exercises: Exercise[];
};
export type Weight = { id?: string; logged_at: string; weight_kg: number };
export type Sleep = { id?: string; started_at: string; ended_at: string };
type Goals = Record<Exclude<Nutrient, "energy_kcal"> | "daily_target_kcal", number | null>;
export type Journal = {
  timezone: string;
  meals: Meal[];
  workouts: Workout[];
  weights: Weight[];
  sleep: Sleep[];
  goals: Goals | null;
};

export const demoTimezone = "Asia/Kolkata";
export function validTimezone(timezone: string | undefined) {
  if (!timezone) return "Etc/UTC";
  try {
    new Intl.DateTimeFormat("en", { timeZone: timezone });
    return timezone;
  } catch {
    return "Etc/UTC";
  }
}
const dayFormatters = new Map<string, Intl.DateTimeFormat>();
export function dayOf(timestamp: string | Date, timezone: string) {
  let formatter = dayFormatters.get(timezone);
  if (!formatter) {
    formatter = new Intl.DateTimeFormat("en-CA", {
      timeZone: timezone,
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    });
    dayFormatters.set(timezone, formatter);
  }
  const parts = formatter.formatToParts(new Date(timestamp));
  return ["year", "month", "day"]
    .map((type) => parts.find((p) => p.type === type)?.value)
    .join("-");
}
export function shift(date: string, days: number) {
  const base = new Date(`${date}T12:00:00Z`);
  base.setUTCDate(base.getUTCDate() + days);
  return base.toISOString().slice(0, 10);
}
export function formatDate(
  date: string,
  options: Intl.DateTimeFormatOptions = { month: "short", day: "numeric" },
) {
  return new Date(`${date}T00:00:00Z`).toLocaleDateString("en-US", { ...options, timeZone: "UTC" });
}
export function time(timestamp: string, timezone: string) {
  return new Date(timestamp).toLocaleTimeString("en-US", {
    timeZone: timezone,
    hour: "numeric",
    minute: "2-digit",
  });
}
export function at(day: string, hour: string) {
  return new Date(`${day}T${hour}:00+05:30`).toISOString();
}
export function number(value: number) {
  return value.toLocaleString("en-US", { maximumFractionDigits: 2 });
}
export function duration(minutes: number) {
  return `${Math.floor(minutes / 60)}h ${minutes % 60}m`;
}
export function total(items: Item[], key: Nutrient) {
  const known = items.flatMap((item) => (item[key] === null ? [] : [item[key]]));
  return {
    value: known.length ? known.reduce((sum, n) => sum + n, 0) : null,
    partial: known.length > 0 && known.length < items.length,
  };
}
export function sleepMinutes(entry: Sleep) {
  return Math.round((Date.parse(entry.ended_at) - Date.parse(entry.started_at)) / 60000);
}

export function dailySummary(data: Journal, day: string) {
  const meals = data.meals.filter((meal) => dayOf(meal.logged_at, data.timezone) === day);
  const items = meals.flatMap((meal) => meal.items);
  const latestWeight = data.weights.find(
    (weight) => dayOf(weight.logged_at, data.timezone) === day,
  );
  const workouts = data.workouts.filter(
    (workout) => dayOf(workout.logged_at, data.timezone) === day,
  );
  const intervals = data.sleep
    .filter((sleep) => dayOf(sleep.ended_at, data.timezone) === day)
    .map((sleep) => ({ start: Date.parse(sleep.started_at), end: Date.parse(sleep.ended_at) }))
    .sort((a, b) => a.start - b.start);
  let slept = 0;
  let coveredUntil = -Infinity;
  for (const interval of intervals) {
    slept += Math.max(0, interval.end - Math.max(coveredUntil, interval.start));
    coveredUntil = Math.max(coveredUntil, interval.end);
  }
  return {
    meals,
    nutrition: {
      energy_kcal: total(items, "energy_kcal"),
      protein_g: total(items, "protein_g"),
      carbs_g: total(items, "carbs_g"),
      fat_g: total(items, "fat_g"),
    },
    weightKg: latestWeight?.weight_kg ?? null,
    workoutCount: workouts.length,
    workoutMinutes: workouts.reduce((minutes, workout) => minutes + workout.duration_min, 0),
    sleepMinutes: intervals.length ? Math.round(slept / 60000) : null,
  };
}
function food(
  food_name: string,
  portion_description: string,
  energy_kcal: number,
  protein_g: number,
  carbs_g: number,
  fat_g: number,
  source: Item["source"],
): Item {
  return { food_name, portion_description, energy_kcal, protein_g, carbs_g, fat_g, source };
}

export function fixture(today: string): Journal {
  const weights = [
    74.3, 74.5, 74.2, 74.1, 73.9, 74.2, 73.8, 73.7, 73.9, 73.6, 73.8, 73.5, 73.4, 73.6, 73.4, 73.2,
    73.5, 73.3, 73.1, 73.2, 73.4, 73.2, 73, 73.2, 72.9, 72.8, 73, 72.6, 72.7, 72.4,
  ];
  const nights = [418, 460, 394, 491, 450, 402, 470, 430, 378, 468, 413, 480, 395, 462];
  const sessions = [
    ["Upper body strength", 45, 0],
    ["Morning run", 30, 1],
    ["Lower body strength", 50, 3],
    ["Evening cycling", 40, 4],
    ["Full body strength", 55, 6],
    ["Morning run", 25, 8],
  ] as const;
  return {
    timezone: demoTimezone,
    goals: { daily_target_kcal: 2400, protein_g: 150, carbs_g: 300, fat_g: 80 },
    meals: [
      {
        meal_slot: "snack",
        logged_at: at(today, "16:00"),
        items: [food("Greek yogurt with berries", "1 bowl", 280, 20, 32, 8, "package_label")],
      },
      {
        meal_slot: "lunch",
        logged_at: at(today, "13:15"),
        items: [food("Grilled chicken and rice", "1 plate", 880, 68, 96, 25, "manual")],
      },
      {
        meal_slot: "breakfast",
        logged_at: at(today, "08:00"),
        items: [food("Banana protein oats", "1 bowl", 680, 36, 82, 19, "food_catalog")],
      },
      {
        meal_slot: "dinner",
        logged_at: at(shift(today, -1), "19:00"),
        items: [food("Vegetable wrap", "1 wrap", 450, 14, 58, 18, "agent_estimate")],
      },
    ],
    workouts: sessions.map(([title, duration_min, offset]) => ({
      title,
      duration_min,
      logged_at: at(shift(today, -offset), "07:30"),
      exercises: [],
    })),
    weights: weights
      .map((weight_kg, i) => ({ weight_kg, logged_at: at(shift(today, i - 29), "06:45") }))
      .filter((_, index) => index !== 18)
      .reverse(),
    sleep: nights
      .map((minutes, i) => {
        const ended_at = at(shift(today, i - 13), "06:30");
        return {
          ended_at,
          started_at: new Date(Date.parse(ended_at) - minutes * 60000).toISOString(),
        };
      })
      .reverse(),
  };
}
