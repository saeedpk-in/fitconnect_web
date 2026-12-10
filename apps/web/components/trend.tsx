import { useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Scale, Moon, ChevronDown, TrendingDown, TrendingUp } from "lucide-react";
import { dayOf, shift, dailySummary, formatDate, duration, number } from "@/lib/data";
import { useJournal } from "@/lib/journal";
import { CardTitle, Empty } from "./metrics";

export function Trend({ kind, large = false }: { kind: "Weight" | "Sleep"; large?: boolean }) {
  const [range, setRange] = useState(7);
  const { data, date } = useJournal();
  const weight = kind === "Weight";
  const points = Array.from({ length: range }, (_, i) => {
    const day = shift(date, i - range + 1);
    const summary = dailySummary(data, day);
    return { day, value: weight ? summary.weightKg : summary.sleepMinutes };
  });
  const recorded = points.flatMap((p) => (p.value === null ? [] : [p.value]));
  const latest = data.weights.find((w) => dayOf(w.logged_at, data.timezone) <= date);
  const latestDay = latest ? dayOf(latest.logged_at, data.timezone) : null;
  const average = recorded.length
    ? Math.round(recorded.reduce((a, b) => a + b, 0) / recorded.length)
    : null;
  const delta =
    recorded.length > 1 ? Number((recorded[recorded.length - 1] - recorded[0]).toFixed(2)) : 0;
  const DeltaIcon = delta > 0 ? TrendingUp : TrendingDown;
  const axis = {
    axisLine: false,
    tickLine: false,
    tick: { fontSize: 11, fill: "var(--muted-foreground)" },
  };
  const common = (
    <>
      <CartesianGrid vertical={false} stroke="var(--border)" strokeDasharray="3 4" />
      <XAxis
        {...axis}
        dataKey="day"
        tickMargin={10}
        height={28}
        interval="preserveStartEnd"
        minTickGap={14}
        tickFormatter={(day) =>
          formatDate(day, range === 7 ? { weekday: "short" } : { day: "numeric", month: "short" })
        }
      />
      <YAxis
        {...axis}
        width={36}
        tickCount={4}
        domain={weight ? ["dataMin - 0.2", "dataMax + 0.2"] : [0, "auto"]}
        tickFormatter={(v) => (weight ? number(Number(v.toFixed(1))) : `${number(v / 60)}h`)}
        ticks={weight ? undefined : [0, 180, 360, 540]}
      />
      <Tooltip
        labelFormatter={(day) => formatDate(String(day))}
        cursor={{ stroke: "#d4d4d8", fill: "#f4f4f5" }}
        formatter={(v) => [weight ? `${number(Number(v))} kg` : duration(Number(v)), kind]}
        contentStyle={{ borderRadius: 8, fontSize: 12, borderColor: "var(--border)" }}
      />
    </>
  );
  return (
    <section className="card trend">
      <CardTitle icon={weight ? Scale : Moon} title={kind}>
        <label className="range">
          <select
            aria-label={`${kind} range`}
            value={range}
            onChange={(e) => setRange(Number(e.target.value))}
          >
            {[7, 14, 30].map((days) => (
              <option key={days} value={days}>
                Last {days} days
              </option>
            ))}
          </select>
          <ChevronDown size={14} />
        </label>
      </CardTitle>
      <div className="reading">
        {weight ? (
          <>
            <strong>
              {latest ? number(latest.weight_kg) : "—"} <span>kg</span>
            </strong>
            {latestDay && latestDay !== date && <small>{formatDate(latestDay)}</small>}
            {delta !== 0 && (
              <small>
                <DeltaIcon size={15} />
                {number(Math.abs(delta))} kg {delta > 0 ? "up" : "down"}
              </small>
            )}
          </>
        ) : (
          <>
            <strong>{average === null ? "—" : duration(average)}</strong>
            <small>Average sleep</small>
          </>
        )}
      </div>
      {recorded.length ? (
        <figure
          className={large ? "graph large" : "graph"}
          aria-label={`${kind} trend in ${weight ? "kilograms" : "hours"}, last ${range} days`}
        >
          <ResponsiveContainer width="100%" height="100%" minWidth={0}>
            {weight ? (
              <AreaChart data={points} margin={{ left: 0, right: 14, top: 8, bottom: 0 }}>
                <defs>
                  <linearGradient id="weightFill" x1="0" x2="0" y1="0" y2="1">
                    <stop offset="0%" stopColor="var(--primary)" stopOpacity={0.14} />
                    <stop offset="100%" stopColor="var(--primary)" stopOpacity={0} />
                  </linearGradient>
                </defs>
                {common}
                <Area
                  dataKey="value"
                  connectNulls={false}
                  type="monotone"
                  stroke="var(--primary)"
                  fill="url(#weightFill)"
                  strokeWidth={2.5}
                  dot={{ r: 3, strokeWidth: 2, fill: "white" }}
                  isAnimationActive={false}
                />
              </AreaChart>
            ) : (
              <BarChart data={points} margin={{ left: 0, right: 0, top: 8, bottom: 0 }}>
                {common}
                <Bar
                  dataKey="value"
                  maxBarSize={34}
                  fill="var(--primary)"
                  radius={[5, 5, 0, 0]}
                  isAnimationActive={false}
                />
              </BarChart>
            )}
          </ResponsiveContainer>
        </figure>
      ) : (
        <Empty>No {kind.toLowerCase()} entries in this period.</Empty>
      )}
    </section>
  );
}
