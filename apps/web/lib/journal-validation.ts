import { z } from "zod";

const nutrient = z.number().min(0).max(999999.99).multipleOf(0.01).nullable();
const item = z
  .object({
    food_name: z.string().trim().min(1).max(120),
    portion_description: z.string().trim().min(1).max(80),
    source: z.enum(["manual", "package_label", "agent_estimate", "unknown"]),
    quantity_g: z.number().min(0.01).max(999999.99).multipleOf(0.01).nullable().default(null),
    energy_kcal: nutrient,
    protein_g: nutrient,
    carbs_g: nutrient,
    fat_g: nutrient,
  })
  .refine(
    (value) =>
      value.source !== "unknown" ||
      [value.energy_kcal, value.protein_g, value.carbs_g, value.fat_g].every((n) => n === null),
    "Use blank nutrients for an unknown source.",
  );

export const exerciseInput = z.object({
  name: z.string().trim().min(1).max(100),
  sets: z
    .array(
      z.object({
        reps: z.number().int().min(1).max(9999),
        weight_kg: z.number().min(0).max(9999).multipleOf(0.01).nullable().optional(),
      }),
    )
    .min(1)
    .max(50),
});

const writeFields = {
  request_id: z.uuid(),
  day: z.iso.date().refine((day) => day >= "2000-01-01"),
};
const mealInput = z.object({
  ...writeFields,
  kind: z.literal("meal"),
  meal_slot: z.enum(["breakfast", "lunch", "dinner", "snack", "other"]),
  items: z.array(item).min(1).max(20),
});
const workoutInput = z.object({
  ...writeFields,
  kind: z.literal("workout"),
  title: z.string().trim().min(1).max(120),
  duration_min: z.number().int().min(1).max(1440),
  exercises: z.array(exerciseInput).max(30),
});
const weightInput = z.object({
  ...writeFields,
  kind: z.literal("weight"),
  weight_kg: z.number().min(0.01).max(9999.99).multipleOf(0.01),
});
export const journalInput = z.discriminatedUnion("kind", [mealInput, workoutInput, weightInput]);
