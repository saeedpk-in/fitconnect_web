import type { NextRequest } from "next/server";
import { z } from "zod";
import { reply, withSession } from "@/lib/mcp-server";

export async function GET(request: NextRequest) {
  return withSession(request, async (db) => {
    const { data, error } = await db.rpc("list_mcp_connections");
    if (error) return reply({ error: "Could not load connections. Try refreshing." }, 500);
    return reply({ connections: data });
  });
}
export async function DELETE(request: NextRequest) {
  return withSession(request, async (db) => {
    const parsed = z
      .strictObject({ id: z.uuid() })
      .safeParse(await request.json().catch(() => null));
    if (!parsed.success) return reply({ error: "Invalid connection." }, 400);
    const { error } = await db.rpc("revoke_mcp_connection", { p_connection_id: parsed.data.id });
    if (error?.code === "P0002") return reply({ error: "Connection not found." }, 404);
    if (error) return reply({ error: "Could not disconnect. Please try again." }, 500);
    return reply({ revoked: true });
  });
}
