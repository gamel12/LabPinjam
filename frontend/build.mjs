import { build } from "esbuild";
import { config } from "dotenv";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL(".", import.meta.url));
config({ path: root + ".env", quiet: true });
const apiBase = (process.env.PUBLIC_API_BASE || "/api").replace(/\/+$/, "");
if (!apiBase) throw new Error("PUBLIC_API_BASE tidak boleh kosong");

await build({
  absWorkingDir: root,
  entryPoints: ["app.js"],
  outfile: "dist/app.js",
  bundle: true,
  platform: "browser",
  format: "iife",
  define: { __API_BASE__: JSON.stringify(apiBase) },
  logLevel: "info",
});
