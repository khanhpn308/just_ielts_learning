// Synthetic reference probe using the pinned Gemini CLI core's own HTTP transport.
// No model turns, no account login. The SDK is used for explicit read calls.
import { createTransport } from "@google/gemini-cli-core";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { readFileSync } from "node:fs";

const input = JSON.parse(readFileSync(0, "utf8"));
const url = new URL(input.url);
if (url.protocol !== "http:" || url.hostname !== "127.0.0.1" || url.pathname !== "/mcp/retrieval-v1")
  throw new Error("LOCAL_LAB_REQUIRED");
const ctx = {
  sanitizationConfig: { enableEnvironmentVariableRedaction: true,
    allowedEnvironmentVariables: [], blockedEnvironmentVariables: [] },
  emitMcpDiagnostic() {},
  isTrustedFolder: () => true,
};
const config = { httpUrl: url.href,
  headers: { Authorization: "Bearer " + process.env.P066_SYNTHETIC_BEARER },
  timeout: 15000 };
const client = new Client({ name: "ielts-gemini-core-probe", version: "1" });
const transport = await createTransport("p061", config, false, ctx);
try {
  await client.connect(transport, { timeout: 15000 });
  const discovered = await client.listTools();
  const names = discovered.tools.map(t => t.name).sort();
  if (discovered.nextCursor || JSON.stringify(names) !== JSON.stringify(input.tools.sort()))
    throw new Error("EXACT_REGISTRY_REQUIRED");
  const values = {};
  for (const [label, name, args] of input.requests) {
    if (!names.includes(name)) throw new Error("READ_TOOL_REQUIRED");
    const reply = await client.callTool({ name, arguments: args });
    if (reply.isError) throw new Error("READ_FAILED");
    values[label] = reply.structuredContent ?? JSON.parse(reply.content[0].text);
  }
  process.stdout.write("P066_RESULT " + JSON.stringify(values) + "\n");
} finally {
  await client.close();
}
