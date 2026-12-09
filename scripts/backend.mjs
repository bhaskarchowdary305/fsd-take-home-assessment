import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const BACKEND = join(resolve(dirname(fileURLToPath(import.meta.url)), ".."), "backend");
const python = process.platform === "win32"
  ? join(BACKEND, ".venv", "Scripts", "python.exe")
  : join(BACKEND, ".venv", "bin", "python");

if (!existsSync(python)) {
  console.error("[backend] Virtual environment missing. Run `npm run setup` first.");
  process.exit(1);
}

const result = spawnSync(python, process.argv.slice(2), { cwd: BACKEND, stdio: "inherit" });
process.exit(result.status ?? 1);
