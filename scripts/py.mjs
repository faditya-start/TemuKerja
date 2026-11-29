// Menjalankan Python dari .venv lintas OS: `node scripts/py.mjs -m pytest`.
// Dipakai oleh skrip npm (dev:api, test:py) agar tidak perlu aktivasi venv manual.
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { join } from "node:path";

const python =
  process.platform === "win32"
    ? join(".venv", "Scripts", "python.exe")
    : join(".venv", "bin", "python");

if (!existsSync(python)) {
  console.error(
    `[py] ${python} tidak ditemukan. Buat venv Python 3.12 dulu:\n` +
      "  uv venv --python 3.12 .venv && uv pip install -r requirements-dev.txt\n" +
      "  (atau: py -3.12 -m venv .venv lalu pip install -r requirements-dev.txt)",
  );
  process.exit(1);
}

const child = spawn(python, process.argv.slice(2), { stdio: "inherit" });
child.on("exit", (code) => process.exit(code ?? 0));
