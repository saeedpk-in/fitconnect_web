"use client";
import { useEffect, useState } from "react";
import { CalendarDays, ChevronDown, Plus } from "lucide-react";
import { AppShell, type routes } from "./app-shell";
import { Button, Modal } from "./ui";
import { formatDate } from "@/lib/data";
import { useJournal } from "@/lib/journal";
import { LogForm } from "./forms";
import { Nutrition, History } from "./metrics";
import { Trend } from "./trend";

export type Screen = (typeof routes)[number][0];
const action = {
  Overview: "Log meal",
  Diet: "Log meal",
  Workouts: "Log workout",
  Weight: "Add weigh-in",
};

export function Dashboard({ screen }: { screen: Screen }) {
  const { date, today, update } = useJournal();
  const [logging, setLogging] = useState(false);
  const [notice, setNotice] = useState("");
  useEffect(() => {
    if (!notice) return;
    const timeout = setTimeout(() => setNotice(""), 2500);
    return () => clearTimeout(timeout);
  }, [notice]);
  const canLog = screen !== "Sleep";
  return (
    <AppShell screen={screen}>
      <header>
        <div>
          <h1>{screen}</h1>
          <label className="date">
            <CalendarDays size={15} />
            {formatDate(date, {
              weekday: "long",
              month: "long",
              day: "numeric",
              year: "numeric",
            })}
            <ChevronDown size={14} />
            <input
              aria-label="Journal date"
              type="date"
              value={date}
              max={today}
              min="2000-01-01"
              onClick={(e) => e.currentTarget.showPicker?.()}
              onChange={(e) => {
                const value = e.target.value;
                if (value && e.target.validity.valid) update((s) => ({ ...s, date: value }));
              }}
            />
          </label>
        </div>
        {canLog && (
          <Button id="open-log" onClick={() => setLogging(true)}>
            <Plus size={18} />
            {action[screen]}
          </Button>
        )}
      </header>
      {screen === "Overview" ? (
        <div className="overview">
          <Nutrition overview />
          <Trend kind="Weight" />
          <History kind="Workouts" compact />
          <Trend kind="Sleep" />
        </div>
      ) : (
        <div className="tracker">
          {screen === "Diet" && <Nutrition />}
          {(screen === "Weight" || screen === "Sleep") && <Trend kind={screen} large />}
          <History kind={screen} />
        </div>
      )}
      {logging && canLog && (
        <Modal title={action[screen]} close={() => setLogging(false)}>
          <LogForm
            screen={screen}
            saved={(message) => {
              setLogging(false);
              setNotice(message);
            }}
          />
        </Modal>
      )}
      {notice && (
        <div role="status" className="toast">
          {notice}
        </div>
      )}
    </AppShell>
  );
}
