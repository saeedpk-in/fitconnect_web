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
  Unplug,
} from "lucide-react";
import { useJournal } from "@/lib/journal";
import { signOut } from "@/app/actions/auth";

import { Brand, Button, Modal } from "./ui";
export const routes = [
  ["Overview", "/", LayoutDashboard],
  ["Diet", "/diet", Utensils],
  ["Workouts", "/workouts", Dumbbell],
  ["Weight", "/weight", Scale],
  ["Sleep", "/sleep", Moon],
] as const;
type Screen = (typeof routes)[number][0];
export function AppShell({
  screen,
  children,
}: {
  screen: Screen | "Connect via MCP";
  children: React.ReactNode;
}) {
  const { signedIn, liveEmail, setSignedIn } = useJournal();
  const router = useRouter();
  const [menu, setMenu] = useState(false);
  const [signingOut, setSigningOut] = useState(false);
  const [signOutError, setSignOutError] = useState("");
  useEffect(() => {
    if (!signedIn) router.replace("/sign-in");
  }, [signedIn, router]);
  if (!signedIn) return null;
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
        <Link
          href="/connect"
          onClick={() => setMenu(false)}
          aria-current={screen === "Connect via MCP" ? "page" : undefined}
        >
          <Unplug size={19} />
          Connect via MCP
        </Link>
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
      <main className="page">{children}</main>
    </div>
  );
}
