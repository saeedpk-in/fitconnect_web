"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, useEffect } from "react";
import {
  LayoutDashboard,
  Utensils,
  Dumbbell,
  Scale,
  Moon,
  LogOut,
  Menu,
  CalendarDays,
  ChevronDown,
  Plus,
} from "lucide-react";
import { formatDate } from "@/lib/data";
import { useJournal } from "@/lib/journal";
import { signOut } from "@/app/actions/auth";

import { Brand, Button, Modal } from "./ui";
import { LogForm } from "./forms";
import { Nutrition, History } from "./metrics";
import { Trend } from "./trend";

const routes = [
  ["Overview", "/", LayoutDashboard],
  ["Diet", "/diet", Utensils],
  ["Workouts", "/workouts", Dumbbell],
  ["Weight", "/weight", Scale],
  ["Sleep", "/sleep", Moon],
] as const;
export type Screen = (typeof routes)[number][0];
const action = {
  Overview: "Log meal",
  Diet: "Log meal",
  Workouts: "Log workout",
  Weight: "Add weigh-in",
};

export function Dashboard({ screen }: { screen: Screen }) {
  const { date, today, signedIn, liveEmail, update, setSignedIn } = useJournal();
  const router = useRouter();
  const [menu, setMenu] = useState(false);
  const [logging, setLogging] = useState(false);
  const [notice, setNotice] = useState("");
  const [signingOut, setSigningOut] = useState(false);
  const [signOutError, setSignOutError] = useState("");
  useEffect(() => {
    if (!signedIn) router.replace("/sign-in");
  }, [signedIn, router]);
  useEffect(() => {
    if (!notice) return;
    const timeout = setTimeout(() => setNotice(""), 2500);
    return () => clearTimeout(timeout);
  }, [notice]);
  if (!signedIn) return null;
  const canLog = screen !== "Sleep";
  async function leave() {
    if (!liveEmail) {
      setSignedIn(false);
      return;
    }
    setSigningOut(true);
    setSignOutError("");
    try {
      const result = await signOut();
      if (result.error) setSignOutError(result.error);
      else router.replace("/sign-in");
    } catch {
      setSignOutError("Couldn't sign out. Try again.");
    } finally {
      setSigningOut(false);
    }
  }
  const navigation = (
    <>
      <Brand />
      <nav aria-label="Main">
        {routes.map(([label, href, Icon]) => (
          <Link
            key={label}
            href={href}
            onClick={() => setMenu(false)}
            aria-current={label === screen ? "page" : undefined}
          >
            <Icon size={19} />
            {label}
          </Link>
        ))}
      </nav>
      <div className="account">
        <span className="avatar">{liveEmail ? liveEmail[0].toUpperCase() : "AM"}</span>
        <div className="min-w-0">
          <strong className="truncate" title={liveEmail}>
            {liveEmail ?? "Alex Morgan"}
          </strong>
          <small>{liveEmail ? "FitConnect account" : "Demo account"}</small>
        </div>
        <Button
          variant="ghost"
          aria-label="Sign out"
          title="Sign out"
          className="ghost ml-auto"
          disabled={signingOut}
          onClick={leave}
        >
          <LogOut size={17} />
        </Button>
      </div>
      {signOutError && <small role="alert">{signOutError}</small>}
    </>
  );
  return (
    <div className="workspace">
      <aside>{navigation}</aside>
      <div className="mobile-head">
        <Brand />
        <Button
          id="open-menu"
          variant="ghost"
          aria-label="Open navigation"
          onClick={() => setMenu(true)}
        >
          <Menu />
        </Button>
      </div>
      {menu && (
        <Modal sheet title="Navigation" close={() => setMenu(false)}>
          {navigation}
        </Modal>
      )}
      <main className="page">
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
      </main>
    </div>
  );
}
