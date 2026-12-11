"use client";

import { useState, useEffect, useCallback, useRef } from "react";
import { Bot, Check, Copy, KeyRound, RefreshCw, Server, Terminal } from "lucide-react";
import { agentPrompt } from "@/lib/agent-prompt";
import { useJournal } from "@/lib/journal";
import { Button } from "./ui";
import type { Database } from "../../../packages/contracts/database.types";

const endpoint =
  process.env.NEXT_PUBLIC_MCP_URL || "https://fitconnect-mcp-851568978403.asia-south1.run.app/mcp";
const approval = new URL("/login", endpoint).href;
const commands = `codex mcp add fitconnect --url ${endpoint} --oauth-client-id fitconnect-codex
codex mcp login fitconnect`;
type Row = Database["public"]["Functions"]["list_mcp_connections"]["Returns"][number];
type Connection = Omit<Row, "revoked_at"> & { revoked_at: string | null };

function CopyButton({ text, label = "Copy" }: { text: string; label?: string }) {
  const [state, setState] = useState("");
  useEffect(() => {
    if (state) {
      const id = setTimeout(() => setState(""), 2000);
      return () => clearTimeout(id);
    }
  }, [state]);
  return (
    <Button
      variant="outline"
      className="self-start bg-white"
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(text);
          setState("Copied");
        } catch {
          setState("Copy failed");
        }
      }}
    >
      <span aria-live="polite" className="flex items-center gap-2">
        {state === "Copied" ? <Check size={15} /> : <Copy size={15} />}
        {state || label}
      </span>
    </Button>
  );
}

async function call(path: string, init?: RequestInit) {
  const response = await fetch(`/api/mcp/${path}`, { cache: "no-store", ...init });
  const data = await response.json().catch(() => null);
  if (!response.ok || !data) throw new Error(data?.error || "Request failed. Please try again.");
  return data;
}
function message(error: unknown) {
  return error instanceof Error ? error.message : "Please try again.";
}

function Pairing({ live }: { live: boolean }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [code, setCode] = useState("");
  const [expiry, setExpiry] = useState(0);
  const [left, setLeft] = useState(0);
  useEffect(() => {
    if (!expiry) return;
    function tick() {
      const seconds = Math.max(0, Math.ceil((expiry - Date.now()) / 1000));
      setLeft(seconds);
      if (!seconds) {
        setCode("");
        setExpiry(0);
        setError("Code expired. Generate a new code to continue.");
      }
    }
    tick();
    const timer = setInterval(tick, 500);
    window.addEventListener("focus", tick);
    return () => {
      clearInterval(timer);
      window.removeEventListener("focus", tick);
    };
  }, [expiry]);
  async function generate() {
    setBusy(true);
    setError("");
    setExpiry(0);
    setCode("");
    try {
      const result = await call("pairing-code", { method: "POST" });
      setExpiry(Date.parse(result.expires_at));
      setCode(result.code);
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="card gap-4">
      <h2>
        <KeyRound size={18} />
        One-time pairing code
      </h2>
      <p className="muted">
        When your client opens <code>{approval}</code>, enter the six digits there. Use the code
        once within five minutes. Never paste it into chat.
      </p>
      {code && left > 0 && (
        <div className="flex flex-wrap items-center gap-3 rounded-lg bg-blue-50 p-3">
          <span className="font-mono text-3xl tracking-wider">
            {code.slice(0, 3)} {code.slice(3)}
          </span>
          <span role="timer" className="text-link">
            {String(Math.floor(left / 60)).padStart(2, "0")}:{String(left % 60).padStart(2, "0")}
          </span>
          <CopyButton text={code} />
        </div>
      )}
      {!live && <small>Pairing requires a Supabase account. Demo mode is read-only.</small>}
      {error && <p role="alert">{error}</p>}
      <Button className="mt-auto self-start" disabled={busy || !live} onClick={generate}>
        {busy ? "Generating…" : "Generate 6-Digit Code"}
      </Button>
    </section>
  );
}

function Clients({ live }: { live: boolean }) {
  const [rows, setRows] = useState<Connection[]>([]);
  const [busy, setBusy] = useState(live);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");
  const lock = useRef(false);
  const refresh = useCallback(
    async (id?: string) => {
      if (!live || lock.current) return;
      lock.current = true;
      setBusy(true);
      setError("");
      setStatus("");
      try {
        if (id) {
          await call("connections", {
            method: "DELETE",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ id }),
          });
          setRows((current) => current.filter((row) => row.id !== id));
          setStatus("Agent disconnected.");
        }
        const data = await call("connections");
        setRows(data.connections);
      } catch (e) {
        setError(message(e));
      } finally {
        lock.current = false;
        setBusy(false);
      }
    },
    [live],
  );
  useEffect(() => {
    const reload = () => void refresh();
    reload();
    window.addEventListener("focus", reload);
    return () => window.removeEventListener("focus", reload);
  }, [refresh]);
  const active = rows.filter((row) => !row.revoked_at);
  const past = rows.filter((row) => row.revoked_at);
  return (
    <section className="card gap-4">
      <div className="flex items-center justify-between gap-2">
        <h2>
          <Bot size={19} />
          Connected AI agents
        </h2>
        <Button
          variant="ghost"
          aria-label="Refresh connections"
          disabled={busy || !live}
          onClick={() => refresh()}
        >
          <RefreshCw size={16} className={busy ? "animate-spin" : ""} />
        </Button>
      </div>
      {error && <p role="alert">{error}</p>}
      <div role="status" className="muted">
        {busy
          ? "Updating connections…"
          : status || (!error && !active.length ? "No agents connected yet." : "")}
      </div>
      {active.map((row) => {
        const name = row.client_display_name || row.client_id;
        return (
          <div
            key={row.id}
            className="flex flex-wrap items-center justify-between gap-3 border-t pt-4"
          >
            <div className="min-w-0">
              <strong>{name}</strong>
              <small>Connected {new Date(row.created_at).toLocaleString()}</small>
              <div className="mt-2 flex flex-wrap gap-2">
                {row.scopes.map((scope) => (
                  <code className="rounded bg-blue-50 px-2 py-1 text-xs text-link" key={scope}>
                    {scope}
                  </code>
                ))}
              </div>
            </div>
            <Button
              variant="outline"
              disabled={busy}
              onClick={() => {
                if (
                  window.confirm(
                    `Disconnect ${name}? This revokes its access and refresh tokens immediately.`,
                  )
                )
                  void refresh(row.id);
              }}
            >
              Disconnect
            </Button>
          </div>
        );
      })}
      {!!past.length && (
        <details>
          <summary className="cursor-pointer font-medium">Past connections ({past.length})</summary>
          {past.map((row) => (
            <p className="mt-3" key={row.id}>
              {row.client_display_name || row.client_id}
              <small>Disconnected {new Date(row.revoked_at ?? "").toLocaleString()}</small>
            </p>
          ))}
        </details>
      )}
    </section>
  );
}

export function Connect() {
  const live = Boolean(useJournal().liveEmail);
  return (
    <>
      <header>
        <div>
          <h1>Connect via MCP</h1>
          <p className="muted mt-2">
            Give an AI client permission to read and log your fitness data.
          </p>
        </div>
      </header>
      <div className="grid min-w-0 gap-5 [overflow-wrap:anywhere] lg:grid-cols-2">
        <section className="card gap-4">
          <h2>
            <Server size={18} />
            MCP server endpoint
          </h2>
          <code className="rounded-lg border bg-zinc-50 p-3 text-[13px]">{endpoint}</code>
          <p className="muted">Streamable HTTP · OAuth 2.1 with PKCE S256</p>
          <div className="flex flex-wrap gap-2">
            {["fitness:read", "fitness:write"].map((s) => (
              <code key={s} className="rounded bg-blue-50 px-2 py-1 text-xs text-link">
                {s}
              </code>
            ))}
          </div>
          <CopyButton text={endpoint} label="Copy URL" />
        </section>
        <Pairing live={live} />
        <section className="card gap-5 lg:col-span-2">
          <h2>
            <Terminal size={18} />
            Client setup
          </h2>
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="space-y-3">
              <h3 className="font-semibold">Muse, ChatGPT dot and other agents</h3>
              <ol className="muted list-decimal space-y-2 pl-5">
                <li>
                  In Muse, mention <strong>FitConnect</strong> by name if it appears in your
                  agent&apos;s tools. For dot, select FitConnect if it appears under{" "}
                  <strong>Plugins</strong>.
                </li>
                <li>
                  For Claude and other clients with custom MCP support, add FitConnect in the
                  client&apos;s tools or connections using the endpoint above and OAuth. Complete
                  pairing when the FitConnect approval page opens.
                </li>
                <li>
                  Paste the prompt below into the agent&apos;s standing instructions, or send it
                  in chat if the agent accepts ongoing instructions there.
                </li>
              </ol>
            </div>
            <div className="space-y-3">
              <h3 className="font-semibold">ChatGPT on the web</h3>
              <ol className="muted list-decimal space-y-2 pl-5">
                <li>
                  Open <strong>Plugins</strong>, select <strong>+</strong>, then choose{" "}
                  <strong>Add custom MCP server</strong>.
                </li>
                <li>
                  Name it <strong>FitConnect</strong>, paste the endpoint above under{" "}
                  <strong>Connection</strong>, and choose <strong>OAuth</strong>.
                </li>
                <li>
                  Review the warning, select <strong>Create as a plugin</strong>, and complete
                  pairing when prompted. Review the tools and install the plugin.
                </li>
                <li>
                  Start a new chat, type <strong>@</strong>, select <strong>FitConnect</strong>,
                  and paste the prompt below.
                </li>
              </ol>
              <p className="muted">
                Creating custom MCP plugins requires an eligible Business or Enterprise/Edu
                workspace and the relevant permissions. See the{" "}
                <a
                  className="text-link underline"
                  href="https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt"
                >
                  ChatGPT setup guide
                </a>
                .
              </p>
            </div>
          </div>
          <details className="border-t pt-4">
            <summary className="cursor-pointer font-medium">Codex CLI and MCP Inspector</summary>
            <div className="mt-3 flex flex-col gap-3">
              <pre className="whitespace-pre-wrap rounded-lg border bg-zinc-50 p-3 text-[13px] leading-relaxed">
                {commands}
              </pre>
              <CopyButton text={commands} label="Copy commands" />
              <p className="muted">
                In MCP Inspector, use the endpoint above with OAuth. Dynamic client registration
                is available at <code>/register</code>. Inspector can also use{" "}
                <code>mcp-inspector</code> as the OAuth client ID.
              </p>
            </div>
          </details>
        </section>
        <section className="card gap-4">
          <h2>
            <Bot size={18} />
            Agent instructions
          </h2>
          <p className="muted">
            Use this prompt after pairing to tell your agent what to read, write and log in
            FitConnect.
          </p>
          <textarea
            aria-label="Agent instructions"
            readOnly
            rows={8}
            className="w-full rounded-lg border p-3 text-sm leading-relaxed"
            value={agentPrompt}
          />
          <CopyButton text={agentPrompt} label="Copy instructions" />
          <p className="muted">To test the connection, ask “What meals did I log today?”</p>
        </section>
        <Clients live={live} />
      </div>
    </>
  );
}
