import type { ReactNode } from "react";
import Link from "next/link";
import {
  ArrowUpRight,
  ArrowRight,
  Flame,
  Dumbbell,
  Footprints,
  Bike,
  Moon,
  Scale,
  Utensils,
  type LucideIcon,
} from "lucide-react";
import {
  labels,
  nutrients,
  dayOf,
  dailySummary,
  total,
  number,
  formatDate,
  time,
  duration,
  sleepMinutes,
  sources,
  shift,
} from "@/lib/data";
import { useJournal } from "@/lib/journal";

export function CardTitle({
  icon: Icon,
  title,
  children,
}: {
  icon: LucideIcon;
  title: string;
  children?: ReactNode;
}) {
  return (
    <div className="card-heading">
      <h2>
        <Icon size={19} strokeWidth={1.9} />
        {title}
      </h2>
      {children}
    </div>
  );
}
export function Empty({ children }: { children: ReactNode }) {
  return <p className="empty">{children}</p>;
}
export function Nutrition({ overview = false }: { overview?: boolean }) {
  const { data, date } = useJournal();
  const { meals, nutrition } = dailySummary(data, date);
  const { value, partial } = nutrition.energy_kcal;
  const goals = data.goals;
  const energyTarget = goals?.daily_target_kcal;
  const progress = energyTarget && value !== null ? Math.min(100, (value / energyTarget) * 100) : 0;
  return (
    <section className="card nutrition">
      <CardTitle icon={Utensils} title="Nutrition">
        {overview && (
          <Link href="/diet" className="detail-link">
            View diet <ArrowUpRight size={15} />
          </Link>
        )}
      </CardTitle>
      <div className="nutrition-body">
        <div className="calorie-ring">
          <svg viewBox="0 0 160 160" aria-hidden="true">
            <circle cx="80" cy="80" r="72" fill="none" stroke="var(--secondary)" strokeWidth="11" />
            {progress > 0 && (
              <circle
                cx="80"
                cy="80"
                r="72"
                fill="none"
                stroke="var(--primary)"
                pathLength="100"
                strokeDasharray={`${progress} 100`}
                strokeWidth="11"
                strokeLinecap="round"
                transform="rotate(-90 80 80)"
              />
            )}
          </svg>
          <Flame size={21} className="text-primary" />
          <strong>{value === null ? "—" : number(value)}</strong>
          <small>
            {energyTarget == null ? "kcal · No target" : `of ${number(energyTarget)} kcal`}
          </small>
          {partial && <small>Partial total</small>}
        </div>
        <div className="macros">
          {nutrients.slice(1).map((key) => {
            if (key === "energy_kcal") return null;
            const result = nutrition[key];
            const target = goals?.[key];
            return (
              <div key={key}>
                <div className="macro-label">
                  <strong>{labels[key]}</strong>
                  <span>
                    {result.value === null ? "—" : number(result.value)}
                    <span className="muted">{target != null ? ` / ${target}` : ""} g</span>
                  </span>
                </div>
                {target != null && target > 0 && (
                  <div className="track">
                    <div
                      style={{ width: `${Math.min(100, ((result.value ?? 0) / target) * 100)}%` }}
                    />
                  </div>
                )}
                {result.partial && <small>Partial total</small>}
              </div>
            );
          })}
        </div>
      </div>
      {!meals.length && <small>No meals logged for this date.</small>}
    </section>
  );
}

type Kind = "Workouts" | "Weight" | "Sleep" | "Diet";
const icons = { Workouts: Dumbbell, Weight: Scale, Sleep: Moon, Diet: Utensils };
const titles = {
  Workouts: "Workout history",
  Weight: "Weigh-ins",
  Sleep: "Sleep history",
  Diet: "Meals",
};
export function History({ kind, compact = false }: { kind: Kind; compact?: boolean }) {
  const { data, date, today } = useJournal();
  const { timezone } = data;
  const summary = kind === "Diet" || kind === "Workouts" ? dailySummary(data, date) : null;
  function when(day: string) {
    if (day === today) return "Today";
    if (day === shift(today, -1)) return "Yesterday";
    return formatDate(day, {
      month: "short",
      day: "numeric",
      year: day.slice(0, 4) !== today.slice(0, 4) ? "numeric" : undefined,
    });
  }
  function rows() {
    if (kind === "Diet")
      return (summary?.meals ?? []).map((meal) => {
        const sum = total(meal.items, "energy_kcal");
        return (
          <article key={meal.id ?? meal.logged_at} className="meal">
            <div className="flex justify-between gap-2">
              <strong className="capitalize">
                {meal.meal_slot} · {time(meal.logged_at, timezone)}
              </strong>
              <strong>
                {sum.partial ? "Partial total · " : ""}
                {sum.value === null ? "—" : number(sum.value)} kcal
              </strong>
            </div>
            {meal.items.map((item) => (
              <div key={meal.items.indexOf(item)} className="meal-item">
                <div>
                  {item.food_name}
                  <small>
                    {item.portion_description} · {sources[item.source]}
                    {item.quantity_g == null ? "" : ` · ${number(item.quantity_g)} g`}
                  </small>
                </div>
                <small>
                  {nutrients
                    .map(
                      (key) =>
                        `${labels[key]} ${item[key] === null ? "—" : number(item[key])}${key === "energy_kcal" ? " kcal" : " g"}`,
                    )
                    .join(" · ")}
                </small>
              </div>
            ))}
          </article>
        );
      });
    if (kind === "Workouts")
      return data.workouts
        .filter((w) => dayOf(w.logged_at, timezone) <= date)
        .slice(0, compact ? 3 : undefined)
        .map((w) => {
          const Icon = /run/i.test(w.title) ? Footprints : /cycl/i.test(w.title) ? Bike : Dumbbell;
          return (
            <div key={w.id ?? w.logged_at} className="entry">
              <span className="entry-icon">
                <Icon size={20} />
              </span>
              <div className="min-w-0">
                <strong>{w.title}</strong>
                <small>
                  {when(dayOf(w.logged_at, timezone))} · {time(w.logged_at, timezone)}
                </small>
                {!compact &&
                  w.exercises.map((ex) => (
                    <small key={w.exercises.indexOf(ex)}>
                      {ex.name} ·{" "}
                      {ex.sets
                        .map(
                          (s) =>
                            `${s.reps} reps${s.weight_kg == null ? "" : ` × ${s.weight_kg} kg`}`,
                        )
                        .join(", ")}
                    </small>
                  ))}
              </div>
              <span className="entry-value">{w.duration_min} min</span>
            </div>
          );
        });
    if (kind === "Sleep")
      return data.sleep
        .filter((s) => dayOf(s.ended_at, timezone) <= date)
        .map((s) => (
          <div key={s.id ?? s.ended_at} className="entry">
            <div>
              <strong>{when(dayOf(s.ended_at, timezone))}</strong>
              <small>
                {time(s.started_at, timezone)} - {time(s.ended_at, timezone)}
              </small>
            </div>
            <strong className="entry-value">{duration(sleepMinutes(s))}</strong>
          </div>
        ));
    return data.weights
      .filter((w) => dayOf(w.logged_at, timezone) <= date)
      .map((w) => (
        <div key={w.id ?? w.logged_at} className="entry">
          <div>
            <strong>{when(dayOf(w.logged_at, timezone))}</strong>
            <small>{time(w.logged_at, timezone)}</small>
          </div>
          <strong className="entry-value">{number(w.weight_kg)} kg</strong>
        </div>
      ));
  }
  const list = rows();
  return (
    <section className="card history">
      <CardTitle icon={icons[kind]} title={compact ? "Recent workouts" : titles[kind]}>
        {compact && (
          <Link className="detail-link" href="/workouts">
            View all <ArrowRight size={15} />
          </Link>
        )}
      </CardTitle>
      {kind === "Workouts" && Boolean(summary?.workoutCount) && (
        <small className="muted block px-4 pb-2">
          {summary?.workoutCount} {summary?.workoutCount === 1 ? "workout" : "workouts"} ·{" "}
          {summary?.workoutMinutes} min on {when(date).toLowerCase()}
        </small>
      )}
      {list.length ? (
        <div className="entries">{list}</div>
      ) : (
        <Empty>No {titles[kind].toLowerCase()} for this date.</Empty>
      )}
    </section>
  );
}
