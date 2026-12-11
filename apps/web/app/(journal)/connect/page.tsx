import { AppShell } from "@/components/app-shell";
import { Connect } from "@/components/connect";

export const metadata = { title: "Connect via MCP" };

export default function Page() {
  return (
    <AppShell screen="Connect via MCP">
      <Connect />
    </AppShell>
  );
}
