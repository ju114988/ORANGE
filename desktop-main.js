const { app, BrowserWindow, Menu, dialog, ipcMain, shell } = require("electron");
const fs = require("fs");
const http = require("http");
const net = require("net");
const path = require("path");

const DEFAULT_PORT = Number(process.env.PORT || 4000);

let mainWindow = null;
let serverStarted = false;
let selectedPort = DEFAULT_PORT;

function appUrl() {
  return `http://localhost:${selectedPort}/`;
}

function resolveAppPath(...segments) {
  return app.isPackaged
    ? path.join(process.resourcesPath, "app", ...segments)
    : path.join(__dirname, ...segments);
}

function userDbConfigPath() {
  return path.join(app.getPath("userData"), "orange-db.env");
}

function parseEnv(content) {
  const values = {};
  content.split(/\r?\n/).forEach((line) => {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#")) return;
    const separatorIndex = trimmed.indexOf("=");
    if (separatorIndex === -1) return;
    values[trimmed.slice(0, separatorIndex).trim()] = trimmed.slice(separatorIndex + 1).trim();
  });
  return values;
}

function readEnvFile(filePath) {
  if (!fs.existsSync(filePath)) return null;
  return parseEnv(fs.readFileSync(filePath, "utf8"));
}

function applyDbConfig(config) {
  Object.entries(config || {}).forEach(([key, value]) => {
    if (key && value !== undefined) process.env[key] = String(value);
  });
}

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function getExistingDbConfig() {
  const userConfig = readEnvFile(userDbConfigPath());
  if (userConfig) return userConfig;

  const backendConfig = readEnvFile(resolveAppPath("rental_ai_backend", ".env"));
  if (backendConfig) return backendConfig;

  return null;
}

function writeDbConfig(config) {
  const normalized = {
    PORT: selectedPort || DEFAULT_PORT,
    DB_HOST: config.DB_HOST || "localhost",
    DB_PORT: config.DB_PORT || "3306",
    DB_USER: config.DB_USER || "root",
    DB_PASSWORD: config.DB_PASSWORD || "",
    DB_NAME: config.DB_NAME || "orange_rental",
    DB_CONNECTION_LIMIT: "10"
  };
  fs.mkdirSync(app.getPath("userData"), { recursive: true });
  fs.writeFileSync(
    userDbConfigPath(),
    Object.entries(normalized).map(([key, value]) => `${key}=${value}`).join("\n") + "\n",
    "utf8"
  );
  return normalized;
}

async function initializeDatabase(config) {
  const mysql = require("mysql2/promise");
  const backendDir = resolveAppPath("rental_ai_backend");
  const schemaPath = path.join(backendDir, "database", "schema.mysql.sql");
  const seedPath = path.join(backendDir, "database", "seed.mysql.sql");
  const { seedExpandedAiTraining } = require(path.join(backendDir, "database", "seed-expanded-ai-training"));
  const connection = await mysql.createConnection({
    host: config.DB_HOST || "localhost",
    port: Number(config.DB_PORT || 3306),
    user: config.DB_USER || "root",
    password: config.DB_PASSWORD || "",
    multipleStatements: true,
    dateStrings: true
  });
  try {
    await connection.query(fs.readFileSync(schemaPath, "utf8"));
    await connection.query(fs.readFileSync(seedPath, "utf8"));
    await connection.execute(
      "UPDATE orange_rental.users SET username = ? WHERE user_code = 'U001'",
      [`orange_${app.getVersion()}`]
    );
    await seedExpandedAiTraining(connection);
  } finally {
    await connection.end();
  }
}

function setupHtml(currentConfig = {}, message = "") {
  const config = {
    DB_HOST: currentConfig.DB_HOST || "localhost",
    DB_PORT: currentConfig.DB_PORT || "3306",
    DB_USER: currentConfig.DB_USER || "root",
    DB_PASSWORD: currentConfig.DB_PASSWORD || "",
    DB_NAME: currentConfig.DB_NAME || "orange_rental"
  };
  return `<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Cấu hình ORANGE</title>
  <style>
    body{background:#eef2f6;color:#172033;font-family:Arial,sans-serif;margin:0;padding:28px}
    main{background:#fff;border:1px solid #d7dee8;border-radius:10px;box-shadow:0 18px 50px rgba(21,34,50,.12);margin:auto;max-width:560px;padding:22px}
    h1{font-size:22px;margin:0 0 8px} p{color:#667085;line-height:1.5;margin:0 0 18px}
    label{display:grid;font-weight:700;gap:6px;margin-bottom:12px}
    input{border:1px solid #cfd8e6;border-radius:7px;font:inherit;min-height:38px;padding:8px 10px}
    .grid{display:grid;gap:12px;grid-template-columns:1fr 1fr}.full{grid-column:1/-1}
    .check{align-items:center;background:#f7f9fc;border:1px solid #d7dee8;border-radius:8px;display:flex;gap:8px;padding:10px}
    .check input{min-height:auto;width:auto}
    button{background:#2563eb;border:0;border-radius:7px;color:white;cursor:pointer;font:inherit;font-weight:800;min-height:40px;padding:9px 14px;width:100%}
    .notice{background:#fff7ed;border:1px solid #fed7aa;border-radius:8px;color:#9a3412;font-weight:700;line-height:1.45;margin-bottom:14px;padding:10px}
    .status{color:#c2413a;font-weight:700;margin-top:12px;min-height:20px}
  </style>
</head>
<body>
  <main>
    <h1>Cấu hình MySQL cho ORANGE</h1>
    <p>Nhập thông tin MySQL trên máy Windows này. App sẽ lưu cấu hình và khởi động phần mềm quản lý phòng trọ.</p>
    ${message ? `<div class="notice">${escapeHtml(message)}</div>` : ""}
    <form id="form">
      <div class="grid">
        <label>Host<input name="DB_HOST" value="${escapeHtml(config.DB_HOST)}"></label>
        <label>Port<input name="DB_PORT" value="${escapeHtml(config.DB_PORT)}"></label>
        <label>User<input name="DB_USER" value="${escapeHtml(config.DB_USER)}"></label>
        <label>Mật khẩu<input name="DB_PASSWORD" type="password" value="${escapeHtml(config.DB_PASSWORD)}" autocomplete="current-password"></label>
        <label class="full">Database<input name="DB_NAME" value="${escapeHtml(config.DB_NAME)}"></label>
      </div>
      <label class="check"><input name="INIT_DB" type="checkbox" checked> Tạo/nạp lại database mẫu orange_rental</label>
      <button type="submit">Lưu cấu hình và mở ORANGE</button>
      <div class="status" id="status"></div>
    </form>
  </main>
  <script>
    document.getElementById("form").addEventListener("submit", async (event) => {
      event.preventDefault();
      const data = Object.fromEntries(new FormData(event.target).entries());
      const status = document.getElementById("status");
      status.textContent = "Đang lưu cấu hình và kiểm tra database...";
      try {
        await window.orangeDesktop.saveDbConfig(data);
        status.textContent = "Đã lưu. Đang khởi động ORANGE...";
      } catch (error) {
        status.textContent = error.message || "Không lưu được cấu hình.";
      }
    });
  </script>
</body>
</html>`;
}

function showSetupWindow(message = "") {
  return new Promise((resolve) => {
    const existingConfig = getExistingDbConfig() || {};
    const setupWindow = new BrowserWindow({
      width: 620,
      height: 560,
      resizable: false,
      title: "Cấu hình ORANGE",
      backgroundColor: "#eef2f6",
      webPreferences: {
        preload: path.join(__dirname, "desktop-preload.js"),
        contextIsolation: true,
        nodeIntegration: false
      }
    });

    ipcMain.removeHandler("save-db-config");
    ipcMain.handle("save-db-config", async (_event, config) => {
      const saved = writeDbConfig(config);
      if (config.INIT_DB === "on") {
        await initializeDatabase(saved);
      }
      applyDbConfig(saved);
      setupWindow.close();
      resolve(saved);
      return { ok: true };
    });

    setupWindow.on("closed", () => {
      resolve(getExistingDbConfig());
    });

    setupWindow.loadURL(`data:text/html;charset=utf-8,${encodeURIComponent(setupHtml(existingConfig, message))}`);
  });
}

async function ensureDbConfig() {
  const existingConfig = getExistingDbConfig();
  if (existingConfig) {
    applyDbConfig(existingConfig);
    return;
  }
  const savedConfig = await showSetupWindow();
  if (!savedConfig) throw new Error("Chưa cấu hình MySQL cho ORANGE.");
  applyDbConfig(savedConfig);
}

function checkOrangeBackend(port) {
  return new Promise((resolve) => {
    const request = http.get(`http://localhost:${port}/api/health`, (response) => {
      let body = "";
      response.on("data", (chunk) => {
        body += chunk;
      });
      response.on("end", () => {
        try {
          const parsed = JSON.parse(body);
          resolve(response.statusCode === 200 && parsed?.app === "orange backend");
        } catch {
          resolve(false);
        }
      });
    });
    request.on("error", () => resolve(false));
    request.setTimeout(700, () => {
      request.destroy();
      resolve(false);
    });
  });
}

function isPortFree(port) {
  return new Promise((resolve) => {
    const server = net.createServer();
    server.once("error", () => resolve(false));
    server.once("listening", () => {
      server.close(() => resolve(true));
    });
    server.listen(port, "127.0.0.1");
  });
}

async function resolveBackendPort() {
  if (await checkOrangeBackend(DEFAULT_PORT)) {
    selectedPort = DEFAULT_PORT;
    return { port: selectedPort, reuse: true };
  }

  for (const port of [DEFAULT_PORT, 4100, 4101, 4102, 4103, 4104, 4105]) {
    if (await isPortFree(port)) {
      selectedPort = port;
      return { port, reuse: false };
    }
  }

  throw new Error("Không tìm được cổng trống để chạy ORANGE.");
}

async function startBackend() {
  if (serverStarted) return;
  const resolved = await resolveBackendPort();
  if (resolved.reuse) {
    serverStarted = true;
    return;
  }
  process.env.PORT = String(resolved.port);
  const backendDir = resolveAppPath("rental_ai_backend");
  process.chdir(backendDir);
  require(path.join(backendDir, "server.js"));
  serverStarted = true;
}

function waitForBackend(retries = 60) {
  return new Promise((resolve, reject) => {
    const check = (remaining) => {
      const request = http.get(`http://localhost:${selectedPort}/api/health`, (response) => {
        response.resume();
        if (response.statusCode === 200) {
          resolve();
          return;
        }
        retry(remaining);
      });

      request.on("error", () => retry(remaining));
      request.setTimeout(1000, () => {
        request.destroy();
        retry(remaining);
      });
    };

    const retry = (remaining) => {
      if (remaining <= 0) {
        reject(new Error("Không khởi động được backend ORANGE. Kiểm tra MySQL và file .env."));
        return;
      }
      setTimeout(() => check(remaining - 1), 500);
    };

    check(retries);
  });
}

function createMenu() {
  const menu = Menu.buildFromTemplate([
    {
      label: "ORANGE",
      submenu: [
        {
          label: "Tải lại",
          accelerator: "F5",
          click: () => mainWindow?.reload()
        },
        {
          label: "Mở bằng trình duyệt",
          click: () => shell.openExternal(appUrl())
        },
        { type: "separator" },
        {
          label: "Thoát",
          accelerator: "Alt+F4",
          click: () => app.quit()
        }
      ]
    }
  ]);
  Menu.setApplicationMenu(menu);
}

async function createWindow() {
  createMenu();
  mainWindow = new BrowserWindow({
    width: 1280,
    height: 780,
    minWidth: 1100,
    minHeight: 680,
    title: "ORANGE - Quản lý phòng trọ",
    backgroundColor: "#eef2f6",
    autoHideMenuBar: true,
    webPreferences: {
      preload: path.join(__dirname, "desktop-preload.js"),
      contextIsolation: true,
      nodeIntegration: false
    }
  });

  await mainWindow.loadURL(appUrl());
}

app.whenReady().then(async () => {
  try {
    await ensureDbConfig();
    await startBackend();
    try {
      await waitForBackend();
    } catch (backendError) {
      if (!serverStarted) throw backendError;
      await showSetupWindow("Backend chưa kết nối được MySQL. Hãy kiểm tra mật khẩu MySQL và database orange_rental, sau đó lưu lại cấu hình.");
      app.relaunch();
      app.exit(0);
      return;
    }
    await createWindow();
  } catch (error) {
    dialog.showErrorBox("ORANGE không khởi động được", error.message);
    app.quit();
  }
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});

app.on("activate", async () => {
  if (BrowserWindow.getAllWindows().length === 0) {
    await createWindow();
  }
});
