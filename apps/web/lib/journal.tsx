"use client";

import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
  type Dispatch,
  type SetStateAction,
} from "react";
import { dayOf, demoTimezone, fixture, type Journal } from "./data";

type Session = {
  date: string;
  today: string;
  data: Journal;
  signedIn: boolean;
};
type State = Session & {
  liveEmail?: string;
  update: Dispatch<SetStateAction<Session>>;
  setSignedIn: (signedIn: boolean) => void;
};
const Context = createContext<State | null>(null);
const sessionKey = "fitconnect-demo-signed-in";

type LiveJournal = { data: Journal; today: string; email: string };

function start(live?: LiveJournal): Session {
  if (live) return { date: live.today, today: live.today, data: live.data, signedIn: true };
  const today = dayOf(new Date(), demoTimezone);
  return { date: today, today, data: fixture(today), signedIn: false };
}

export function setDemoSession(signedIn: boolean) {
  if (signedIn) sessionStorage.setItem(sessionKey, "1");
  else sessionStorage.removeItem(sessionKey);
}

export function JournalProvider({ children, live }: { children: ReactNode; live?: LiveJournal }) {
  const [session, update] = useState(() => start(live));
  const [status, setStatus] = useState("loading");
  useEffect(() => {
    if (live) {
      setStatus("ready");
      return;
    }
    const signedIn = sessionStorage.getItem(sessionKey) === "1";
    update((s) => ({ ...s, signedIn }));
    const preview = new URLSearchParams(location.search).get("preview");
    if (preview === "error" || preview === "loading") {
      setStatus(preview);
      return;
    }
    if (preview === "empty") {
      update((s) => ({
        ...s,
        data: {
          timezone: s.data.timezone,
          goals: null,
          meals: [],
          weights: [],
          sleep: [],
          workouts: [],
        },
      }));
    }
    setStatus("ready");
  }, [live]);
  function setSignedIn(signedIn: boolean) {
    setDemoSession(signedIn);
    update((s) => ({ ...s, signedIn }));
  }
  if (status === "error")
    return (
      <main className="centered">
        <div role="alert" className="grid gap-4">
          <h1>Couldn’t load your journal</h1>
          <button
            type="button"
            className="primary"
            onClick={() => {
              history.replaceState(null, "", location.pathname);
              setStatus("ready");
            }}
          >
            Retry
          </button>
        </div>
      </main>
    );
  if (status === "loading")
    return (
      <main aria-busy="true" className="skeleton">
        <span className="sr-only">Loading journal</span>
        <div />
        <div />
        <div />
        <div />
      </main>
    );
  const current = live
    ? { ...session, today: live.today, data: live.data, signedIn: true }
    : session;
  return (
    <Context.Provider value={{ ...current, liveEmail: live?.email, update, setSignedIn }}>
      {children}
    </Context.Provider>
  );
}

export function useJournal() {
  const state = useContext(Context);
  if (!state) throw new Error("Missing journal provider");
  return state;
}
