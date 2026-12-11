import assert from "node:assert/strict";

const origin = new URL(process.argv[2]).origin;
const signedOut = await fetch(new URL("/connect", origin), { redirect: "manual" });
assert.equal(signedOut.status, 307);
assert.equal(new URL(signedOut.headers.get("location"), origin).href, origin + "/sign-in");

for (const [path, method, requestOrigin, expected] of [
  ["connections", "GET", origin, 401],
  ["connections", "DELETE", origin, 401],
  ["pairing-code", "POST", origin, 401],
  ["pairing-code", "POST", "https://other.example", 403],
]) {
  const response = await fetch(new URL("/api/mcp/" + path, origin), {
    method,
    headers: { Origin: requestOrigin },
    redirect: "manual",
  });
  assert.equal(response.status, expected, method + " " + path);
  assert.match(response.headers.get("cache-control") ?? "", /no-store/);
  assert.deepEqual(Object.keys(await response.json()), ["error"]);
}
console.log("MCP signed-out and cross-origin checks passed.");
