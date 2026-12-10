import { useRef, useState, type FormEvent } from "react";
import { Plus, X } from "lucide-react";
import {
  at,
  formatDate,
  labels,
  nutrients,
  sources,
  type Item,
  type Journal,
  type Exercise,
} from "@/lib/data";
import { useJournal } from "@/lib/journal";
import { useRouter } from "next/navigation";
import { saveJournalEntry } from "@/app/actions/journal";
import { Button } from "./ui";
import type { Screen } from "./dashboard";

function MealItem({ remove, live }: { remove?: () => void; live: boolean }) {
  const [unknown, setUnknown] = useState(false);
  return (
    <fieldset>
      <div className="fields">
        <label>
          Food name
          <input name="food" required pattern=".*[^ ].*" maxLength={120} placeholder="Idli" />
        </label>
        <label>
          Portion
          <input name="portion" required pattern=".*[^ ].*" maxLength={80} placeholder="2 pieces" />
        </label>
      </div>
      <label>
        Source
        <select name="source" onChange={(e) => setUnknown(e.target.value === "unknown")}>
          {Object.entries(sources)
            .filter(([key]) => !live || key !== "food_catalog")
            .map(([key, value]) => (
              <option key={key} value={key}>
                {value}
              </option>
            ))}
        </select>
      </label>
      {live && (
        <label>
          Portion weight (g, optional)
          <input name="quantity_g" type="number" min="0.01" max="999999.99" step="0.01" />
        </label>
      )}
      <small>Optional nutrients for this portion</small>
      <div className="fields nutrients">
        {nutrients.map((key) => (
          <label key={key}>
            {labels[key]} ({key === "energy_kcal" ? "kcal" : "g"})
            <input
              name={key}
              type="number"
              min="0"
              max="999999.99"
              step="0.01"
              disabled={unknown}
              placeholder="—"
            />
          </label>
        ))}
      </div>
      {remove && (
        <Button type="button" variant="ghost" onClick={remove}>
          <X size={15} />
          Remove item
        </Button>
      )}
    </fieldset>
  );
}
function readItem(fieldset: HTMLFieldSetElement): Item & { quantity_g: number | null } {
  const value = (name: string) =>
    (fieldset.elements.namedItem(name) as HTMLInputElement | null)?.value.trim() ?? "";
  const source = value("source") as Item["source"];
  const nutrient = (name: string) =>
    source === "unknown" || !value(name) ? null : Number(value(name));
  return {
    food_name: value("food"),
    portion_description: value("portion"),
    quantity_g: value("quantity_g") ? Number(value("quantity_g")) : null,
    source,
    energy_kcal: nutrient("energy_kcal"),
    protein_g: nutrient("protein_g"),
    carbs_g: nutrient("carbs_g"),
    fat_g: nutrient("fat_g"),
  };
}
function ExerciseFields({ remove }: { remove: () => void }) {
  const [sets, setSets] = useState(["initial"]);
  return (
    <fieldset>
      <label>
        Exercise
        <input name="exercise" required pattern=".*[^ ].*" maxLength={100} placeholder="Squats" />
      </label>
      {sets.map((id, i) => (
        <div key={id} className="flex items-end gap-2">
          <label>
            Set {i + 1} reps
            <input type="number" min="1" max="9999" name="reps" required />
          </label>
          <label>
            Load (kg)
            <input
              type="number"
              min="0"
              step="0.01"
              max="9999"
              name="load"
              placeholder="Optional"
            />
          </label>
          {sets.length > 1 && (
            <Button
              type="button"
              variant="ghost"
              aria-label={`Remove set ${i + 1}`}
              onClick={() => setSets(sets.filter((key) => key !== id))}
            >
              <X size={16} />
            </Button>
          )}
        </div>
      ))}
      <div className="flex justify-between">
        <Button
          type="button"
          variant="outline"
          disabled={sets.length >= 50}
          onClick={() => setSets([...sets, crypto.randomUUID()])}
        >
          Add set
        </Button>
        <Button type="button" variant="ghost" onClick={remove}>
          Remove exercise
        </Button>
      </div>
    </fieldset>
  );
}
function readExercise(fieldset: HTMLFieldSetElement): Exercise {
  const name = fieldset.querySelector<HTMLInputElement>("[name=exercise]")?.value.trim() ?? "";
  const loads = fieldset.querySelectorAll<HTMLInputElement>("[name=load]");
  const sets = Array.from(
    fieldset.querySelectorAll<HTMLInputElement>("[name=reps]"),
    (input, i) => ({
      reps: Number(input.value),
      weight_kg: loads[i].value ? Number(loads[i].value) : undefined,
    }),
  );
  return { name, sets };
}

export function LogForm({
  screen,
  saved,
}: {
  screen: Exclude<Screen, "Sleep">;
  saved: (message: string) => void;
}) {
  const { update, date, data, liveEmail } = useJournal();
  const router = useRouter();
  const meal = screen === "Diet" || screen === "Overview";
  const kind = meal ? "meal" : screen === "Weight" ? "weigh-in" : "workout";
  const [rows, setRows] = useState<string[]>(meal ? ["initial"] : []);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const pendingRequest = useRef<{ fingerprint: string; id: string } | null>(null);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    const fields = new FormData(form);
    const groups = Array.from(form.querySelectorAll("fieldset"));
    const entry = meal
      ? {
          kind: "meal" as const,
          meal_slot: String(fields.get("slot")),
          items: groups.map(readItem),
        }
      : screen === "Weight"
        ? { kind: "weight" as const, weight_kg: Number(fields.get("kg")) }
        : {
            kind: "workout" as const,
            title: String(fields.get("title")).trim(),
            duration_min: Number(fields.get("minutes")),
            exercises: groups.map(readExercise),
          };
    const message = meal ? "Meal saved" : screen === "Weight" ? "Weigh-in saved" : "Workout saved";
    setError("");
    if (liveEmail) {
      const payload = { ...entry, day: date };
      const fingerprint = JSON.stringify(payload);
      if (pendingRequest.current?.fingerprint !== fingerprint) {
        pendingRequest.current = { fingerprint, id: crypto.randomUUID() };
      }
      setBusy(true);
      try {
        const result = await saveJournalEntry({
          ...payload,
          request_id: pendingRequest.current.id,
        });
        if (result.error) {
          setError(result.error);
          return;
        }
        if (form.isConnected) saved(message);
        router.refresh();
      } catch {
        setError("Couldn't save the entry. Try again.");
      } finally {
        setBusy(false);
      }
      return;
    }
    // The sample day starts at 5 PM, after the last seeded meal.
    const sequence = data.meals.length + data.workouts.length + data.weights.length;
    const logged_at = new Date(Date.parse(at(date, "17:00")) + sequence * 1000).toISOString();
    const next: Journal = { ...data };
    const latestFirst = (a: { logged_at: string }, b: { logged_at: string }) =>
      b.logged_at.localeCompare(a.logged_at);
    if (entry.kind === "meal") {
      next.meals = [
        { logged_at, meal_slot: entry.meal_slot, items: entry.items },
        ...data.meals,
      ].sort(latestFirst);
    } else if (entry.kind === "weight") {
      next.weights = [{ logged_at, weight_kg: entry.weight_kg }, ...data.weights].sort(latestFirst);
    } else {
      next.workouts = [
        {
          logged_at,
          title: entry.title,
          duration_min: entry.duration_min,
          exercises: entry.exercises,
        },
        ...data.workouts,
      ].sort(latestFirst);
    }
    setBusy(true);
    await new Promise((resolve) => setTimeout(resolve, 220));
    if (!form.isConnected) return;
    update((s) => ({ ...s, data: next }));
    saved(message);
  }
  return (
    <form className="log-form" onSubmit={submit}>
      <small>
        {formatDate(date, { weekday: "long", month: "long", day: "numeric" })}
        {!liveEmail && " · Demo entries reset on refresh"}
      </small>
      {meal ? (
        <label>
          Meal
          <select name="slot">
            {["Breakfast", "Lunch", "Dinner", "Snack", "Other"].map((slot) => (
              <option key={slot} value={slot.toLowerCase()}>
                {slot}
              </option>
            ))}
          </select>
        </label>
      ) : screen === "Weight" ? (
        <label>
          Weight (kg)
          <input
            name="kg"
            type="number"
            step="0.01"
            min="0.01"
            max="9999.99"
            required
            placeholder="72.4"
          />
        </label>
      ) : (
        <>
          <label>
            Workout title
            <input
              name="title"
              required
              maxLength={120}
              pattern=".*[^ ].*"
              placeholder="Upper body strength"
            />
          </label>
          <label>
            Duration (min)
            <input name="minutes" type="number" min={1} max={1440} required />
          </label>
        </>
      )}
      {rows.map((id) => {
        const remove = () => setRows(rows.filter((key) => key !== id));
        return meal ? (
          <MealItem
            key={id}
            live={Boolean(liveEmail)}
            remove={rows.length > 1 ? remove : undefined}
          />
        ) : (
          <ExerciseFields key={id} remove={remove} />
        );
      })}
      {screen !== "Weight" && (
        <Button
          type="button"
          variant="outline"
          disabled={rows.length >= (meal ? 20 : 30)}
          onClick={() => setRows([...rows, crypto.randomUUID()])}
        >
          <Plus size={16} />
          Add {meal ? "item" : "exercise"}
        </Button>
      )}
      {error && <p role="alert">{error}</p>}
      <Button type="submit" disabled={busy}>
        {busy ? "Saving…" : `Save ${kind}`}
      </Button>
    </form>
  );
}
