import { spawn, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { copyFileSync, existsSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const BACKEND = join(ROOT, "backend");
const FRONTEND = join(ROOT, "frontend");
const VENV = join(BACKEND, ".venv");
const IS_WINDOWS = process.platform === "win32";
const MIN_PYTHON = [3, 11];
const PRODUCTION = process.argv.includes("--prod");
const SETUP_ONLY = process.argv.includes("--setup-only");
const DEV_DEPS = process.argv.includes("--dev-deps");

const venvPython = IS_WINDOWS
  ? join(VENV, "Scripts", "python.exe")
  : join(VENV, "bin", "python");

function log(message) {
  console.log(`[run] ${message}`);
}

function npmCommand(args) {
  const npmCli = process.env.npm_execpath;
  if (npmCli && npmCli.endsWith(".js")) {
    return [process.execPath, [npmCli, ...args]];
  }
  return [IS_WINDOWS ? "npm.cmd" : "npm", args];
}

function resolveCommand(command, args) {
  return command === "npm" ? npmCommand(args) : [command, args];
}

function run(command, args, options = {}) {
  const [executable, finalArgs] = resolveCommand(command, args);
  const result = spawnSync(executable, finalArgs, {
    stdio: "inherit",
    shell: executable.endsWith(".cmd"),
    ...options,
  });
  if (result.status !== 0) {
    throw new Error(`Command failed: ${command} ${args.join(" ")}`);
  }
}

function findPython() {
  const candidates = process.env.PYTHON
    ? [[process.env.PYTHON]]
    : IS_WINDOWS
      ? [["py", "-3"], ["python"]]
      : [["python3"], ["python"]];
  const check = `import sys; sys.exit(0 if sys.version_info >= (${MIN_PYTHON}) else 1)`;
  for (const [command, ...args] of candidates) {
    const result = spawnSync(command, [...args, "-c", check], { stdio: "ignore" });
    if (result.status === 0) {
      return [command, args];
    }
  }
  throw new Error(`Python ${MIN_PYTHON.join(".")}+ is required. Set PYTHON to its path.`);
}

function fileHash(path) {
  return createHash("sha256").update(readFileSync(path)).digest("hex");
}

function ensureEnvFile(directory, target) {
  const destination = join(directory, target);
  if (!existsSync(destination)) {
    copyFileSync(join(directory, ".env.example"), destination);
    log(`Created ${destination} from .env.example`);
  }
}

function setupBackend() {
  if (!existsSync(venvPython)) {
    const [command, args] = findPython();
    log("Creating Python virtual environment");
    run(command, [...args, "-m", "venv", VENV]);
  }
  const requirementsFile = DEV_DEPS ? "requirements-dev.txt" : "requirements.txt";
  const requirements = join(BACKEND, requirementsFile);
  const marker = join(VENV, `.${requirementsFile}.sha256`);
  const hash = fileHash(requirements) + fileHash(join(BACKEND, "requirements.txt"));
  if (!existsSync(marker) || readFileSync(marker, "utf8") !== hash) {
    log("Installing backend dependencies");
    run(venvPython, ["-m", "pip", "install", "--disable-pip-version-check",
      "-q", "-r", requirements]);
    writeFileSync(marker, hash);
  }
  ensureEnvFile(BACKEND, ".env");
}

function setupFrontend() {
  if (!existsSync(join(FRONTEND, "node_modules"))) {
    log("Installing frontend dependencies");
    run("npm", ["ci", "--no-audit", "--no-fund"], { cwd: FRONTEND });
  }
  ensureEnvFile(FRONTEND, ".env.local");
  if (PRODUCTION) {
    log("Building frontend");
    run("npm", ["run", "build"], { cwd: FRONTEND });
  }
}

function startProcess(name, command, args, cwd) {
  const [executable, finalArgs] = resolveCommand(command, args);
  const child = spawn(executable, finalArgs, {
    cwd,
    stdio: ["ignore", "pipe", "pipe"],
    shell: executable.endsWith(".cmd"),
  });
  const prefix = `[${name}] `;
  const forward = (stream, target) => {
    stream.on("data", (chunk) => {
      const lines = chunk.toString().split(/\r?\n/).filter(Boolean);
      for (const line of lines) {
        target.write(`${prefix}${line}\n`);
      }
    });
  };
  forward(child.stdout, process.stdout);
  forward(child.stderr, process.stderr);
  return child;
}

function stopAll(children) {
  for (const child of children) {
    if (child.exitCode === null) {
      if (IS_WINDOWS) {
        spawnSync("taskkill", ["/pid", String(child.pid), "/t", "/f"], { stdio: "ignore" });
      } else {
        child.kill("SIGTERM");
      }
    }
  }
}

function main() {
  setupBackend();
  setupFrontend();
  if (SETUP_ONLY) {
    log("Setup complete");
    return;
  }

  const children = [
    startProcess("backend", venvPython, ["-m", "app"], BACKEND),
    startProcess("frontend", "npm", ["run", PRODUCTION ? "start" : "dev"], FRONTEND),
  ];
  let shuttingDown = false;
  const shutdown = (code) => {
    if (shuttingDown) {
      return;
    }
    shuttingDown = true;
    stopAll(children);
    process.exit(code);
  };
  for (const child of children) {
    child.on("exit", (code) => shutdown(code ?? 1));
  }
  process.on("SIGINT", () => shutdown(0));
  process.on("SIGTERM", () => shutdown(0));
}

try {
  main();
} catch (error) {
  console.error(`[run] ${error.message}`);
  process.exit(1);
}
