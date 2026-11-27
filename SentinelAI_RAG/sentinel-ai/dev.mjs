import { spawn, execSync } from "node:child_process";
import fs from "node:fs";
import net from "node:net";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT_DIR = path.dirname(fileURLToPath(import.meta.url));
const BACKEND_DIR = path.join(ROOT_DIR, "backend");
const FRONTEND_DIR = path.join(ROOT_DIR, "frontend");
const IS_WIN = process.platform === "win32";
const IS_PROD = process.argv.includes("--prod");

const C = {
  reset: "\x1b[0m",
  violet: "\x1b[35m",
  cyan: "\x1b[36m",
  green: "\x1b[32m",
  yellow: "\x1b[33m",
  red: "\x1b[31m",
};

function prefixLines(stream, label, color) {
  let buffer = "";
  stream.on("data", (chunk) => {
    buffer += chunk.toString();
    const lines = buffer.split(/\r?\n/);
    buffer = lines.pop() ?? "";
    for (const line of lines) {
      if (line.trim()) {
        console.log(`${color}[${label}]${C.reset} ${line}`);
      }
    }
  });
}

function isPortOpen(port, host = "127.0.0.1") {
  return new Promise((resolve) => {
    const socket = net.createConnection({ port, host });
    socket.setTimeout(600);
    socket.on("connect", () => {
      socket.destroy();
      resolve(true);
    });
    socket.on("timeout", () => {
      socket.destroy();
      resolve(false);
    });
    socket.on("error", () => {
      socket.destroy();
      resolve(false);
    });
  });
}

function resolvePython() {
  const winVenv = path.join(BACKEND_DIR, "venv", "Scripts", "python.exe");
  const unixVenv = path.join(BACKEND_DIR, "venv", "bin", "python");
  if (fs.existsSync(winVenv)) return winVenv;
  if (fs.existsSync(unixVenv)) return unixVenv;
  return IS_WIN ? "python" : "python3";
}

function killProcessTree(proc) {
  if (!proc || !proc.pid || proc.killed) return;
  try {
    if (IS_WIN) {
      execSync(`taskkill /pid ${proc.pid} /T /F`, { stdio: "ignore" });
    } else {
      proc.kill("SIGTERM");
    }
  } catch {
    /* already exited */
  }
}

async function main() {
  console.log(`${C.violet}🛡️  Starting SentinelAI Full Stack (Backend + Frontend)...${C.reset}\n`);

  const children = [];
  let shuttingDown = false;

  const cleanup = () => {
    if (shuttingDown) return;
    shuttingDown = true;
    console.log(`\n${C.yellow}Shutting down SentinelAI servers...${C.reset}`);
    for (const child of children) {
      killProcessTree(child);
    }
    process.exit(0);
  };

  process.on("SIGINT", cleanup);
  process.on("SIGTERM", cleanup);

  // 1. Start FastAPI Backend if port 8000 is not already active
  const backendRunning = await isPortOpen(8000);
  if (backendRunning) {
    console.log(`${C.cyan}[BACKEND]${C.reset} Already listening on http://localhost:8000`);
  } else {
    const pythonExe = resolvePython();
    const backendArgs = IS_PROD
      ? ["-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
      : ["-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"];

    const backendProc = spawn(pythonExe, backendArgs, {
      cwd: BACKEND_DIR,
      stdio: ["ignore", "pipe", "pipe"],
      windowsHide: true,
    });
    children.push(backendProc);
    prefixLines(backendProc.stdout, "BACKEND", C.cyan);
    prefixLines(backendProc.stderr, "BACKEND", C.cyan);

    backendProc.on("exit", (code) => {
      if (!shuttingDown && code !== 0) {
        console.error(`${C.red}[BACKEND] Exited with code ${code}${C.reset}`);
      }
    });

    // Brief wait so backend binds before Next.js opens
    for (let i = 0; i < 20; i++) {
      if (await isPortOpen(8000)) break;
      await new Promise((r) => setTimeout(r, 300));
    }
  }

  // 2. Start Next.js Frontend
  const feScript = IS_PROD ? "start" : "dev:frontend";
  const frontendProc = IS_WIN
    ? spawn("cmd.exe", ["/d", "/s", "/c", `npm run ${feScript}`], {
        cwd: FRONTEND_DIR,
        stdio: ["inherit", "pipe", "pipe"],
      })
    : spawn("npm", ["run", feScript], {
        cwd: FRONTEND_DIR,
        stdio: ["inherit", "pipe", "pipe"],
      });
  children.push(frontendProc);
  prefixLines(frontendProc.stdout, "FRONTEND", C.green);
  prefixLines(frontendProc.stderr, "FRONTEND", C.green);

  frontendProc.on("exit", (code) => {
    if (!shuttingDown) {
      cleanup();
      process.exit(code ?? 0);
    }
  });
}

main().catch((err) => {
  console.error("Failed to launch SentinelAI:", err);
  process.exit(1);
});
