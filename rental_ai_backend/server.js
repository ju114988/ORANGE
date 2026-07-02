const http = require("http");
const fs = require("fs");
const path = require("path");
const { createMysqlStore } = require("./database/mysql-store");
const { loadEnv } = require("./config");

loadEnv();

const PORT = Number(process.env.PORT || 4000);
const FRONTEND_DIR = path.resolve(__dirname, "..", "rental_ai_frontend");
const MIME_TYPES = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".webmanifest": "application/manifest+json; charset=utf-8",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".svg": "image/svg+xml",
};
const APP_VERSION = (() => {
  try {
    return require(path.resolve(__dirname, "..", "package.json")).version;
  } catch {
    return "2.0.15";
  }
})();

let storePromise = null;

function getStore() {
  if (!storePromise) {
    storePromise = createMysqlStore();
  }
  return storePromise;
}

function sendJson(res, statusCode, payload) {
  const body = JSON.stringify(payload, null, 2);
  res.writeHead(statusCode, {
    "Content-Type": "application/json; charset=utf-8",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET,POST,PUT,DELETE,OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type,Authorization",
  });
  res.end(body);
}

function sendNoContent(res) {
  res.writeHead(204, {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET,POST,PUT,DELETE,OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type,Authorization",
  });
  res.end();
}

function sendStaticFile(res, filePath) {
  fs.readFile(filePath, (error, content) => {
    if (error) {
      sendJson(res, 404, { error: "Not found" });
      return;
    }
    res.writeHead(200, {
      "Content-Type": MIME_TYPES[path.extname(filePath).toLowerCase()] || "application/octet-stream",
      "Cache-Control": "no-store",
    });
    res.end(content);
  });
}

function serveFrontend(pathname, res) {
  const requestedPath = pathname === "/" ? "index.html" : decodeURIComponent(pathname.slice(1));
  const filePath = path.resolve(FRONTEND_DIR, requestedPath);
  if (!filePath.startsWith(FRONTEND_DIR)) {
    sendJson(res, 403, { error: "Forbidden" });
    return;
  }
  sendStaticFile(res, filePath);
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let body = "";
    req.on("data", (chunk) => {
      body += chunk;
      if (body.length > 1_000_000) {
        reject(new Error("Payload too large"));
        req.destroy();
      }
    });
    req.on("end", () => {
      if (!body) {
        resolve({});
        return;
      }
      try {
        resolve(JSON.parse(body));
      } catch {
        reject(new Error("Invalid JSON body"));
      }
    });
  });
}

function getBearerToken(req) {
  const authorization = String(req.headers.authorization || "");
  return authorization.startsWith("Bearer ") ? authorization.slice(7).trim() : "";
}

function notFound(res) {
  sendJson(res, 404, { error: "Not found" });
}

function badRequest(res, message) {
  sendJson(res, 400, { error: message });
}

function routeKey(method, pathname) {
  return `${method} ${pathname}`;
}

function calculateSuggestedPrice(input) {
  const area = Number(input.area || 0);
  const maxOccupants = Number(input.maxOccupants || 1);
  const floor = Number(input.floor || 1);
  let price = 1700000 + area * 52000 + maxOccupants * 110000;
  const factors = [
    { label: "Diện tích", value: `+${Math.max(6, Math.round(area / 2))}%` },
    { label: "Số người tối đa", value: `+${maxOccupants * 3}%` },
  ];

  if (floor >= 3) {
    price -= 80000;
    factors.push({ label: "Tầng phòng", value: "-2%" });
  } else {
    factors.push({ label: "Tầng phòng", value: "+1%" });
  }

  if (input.hasAirConditioner) {
    price += 180000;
    factors.push({ label: "Điều hòa", value: "+6%" });
  }
  if (input.hasBalcony) {
    price += 140000;
    factors.push({ label: "Ban công", value: "+4%" });
  }
  if (input.hasWaterHeater) {
    price += 90000;
    factors.push({ label: "Nóng lạnh", value: "+3%" });
  }
  if (input.furnitureLevel === "full") {
    price += 220000;
    factors.push({ label: "Nội thất", value: "+8%" });
  }
  if (input.furnitureLevel === "premium") {
    price += 420000;
    factors.push({ label: "Nội thất", value: "+14%" });
  }

  const rounded = Math.round(price / 10000) * 10000;
  return {
    suggestedPrice: rounded,
    low: rounded - 200000,
    high: rounded + 220000,
    confidence: 86,
    factors: factors.slice(0, 5),
  };
}

async function handleRequest(req, res) {
  if (req.method === "OPTIONS") {
    sendNoContent(res);
    return;
  }

  const url = new URL(req.url, `http://${req.headers.host}`);
  const pathname = url.pathname.replace(/\/+$/, "") || "/";
  const key = routeKey(req.method, pathname);

  try {
    if (req.method === "GET" && !pathname.startsWith("/api")) {
      serveFrontend(pathname, res);
      return;
    }

    const store = await getStore();

    if (key === "GET /api/health") {
      sendJson(res, 200, {
        ok: true,
        app: "orange backend",
        version: APP_VERSION,
        defaultUsername: await store.getDefaultUsername(),
        database: "mysql",
        time: new Date().toISOString(),
      });
      return;
    }

    if (key === "POST /api/auth/login") {
      const body = await readBody(req);
      const result = await store.login(body.username, body.password);
      if (!result) {
        sendJson(res, 401, { error: "Tên đăng nhập hoặc mật khẩu không đúng" });
        return;
      }
      sendJson(res, 200, result);
      return;
    }

    if (key === "PUT /api/auth/change-password") {
      const body = await readBody(req);
      if (!body.currentPassword || !body.newPassword) {
        return badRequest(res, "Cần nhập mật khẩu hiện tại và mật khẩu mới");
      }
      sendJson(
        res,
        200,
        await store.changeOwnPassword(getBearerToken(req), body.currentPassword, body.newPassword)
      );
      return;
    }

    if (key === "GET /api/rooms") {
      sendJson(res, 200, await store.listRooms());
      return;
    }

    if (key === "POST /api/rooms") {
      const body = await readBody(req);
      if (!body.code) return badRequest(res, "Mã phòng là bắt buộc");
      sendJson(res, 201, await store.createRoom(body));
      return;
    }

    const roomMatch = pathname.match(/^\/api\/rooms\/([^/]+)$/);
    if (roomMatch && req.method === "PUT") {
      const room = await store.updateRoom(decodeURIComponent(roomMatch[1]), await readBody(req));
      if (!room) return notFound(res);
      sendJson(res, 200, room);
      return;
    }

    if (roomMatch && req.method === "DELETE") {
      const deleted = await store.deleteRoom(decodeURIComponent(roomMatch[1]));
      if (!deleted) return notFound(res);
      sendJson(res, 200, deleted);
      return;
    }

    if (key === "GET /api/tenants") {
      sendJson(res, 200, await store.listTenants());
      return;
    }

    if (key === "POST /api/tenants") {
      const body = await readBody(req);
      if (!body.fullName) return badRequest(res, "Họ tên người thuê là bắt buộc");
      sendJson(res, 201, await store.createTenant(body));
      return;
    }

    if (key === "GET /api/contracts") {
      sendJson(res, 200, await store.listContracts(false));
      return;
    }

    if (key === "GET /api/contracts/history") {
      sendJson(res, 200, await store.listContracts(true));
      return;
    }

    if (key === "POST /api/contracts") {
      const body = await readBody(req);
      if (!body.roomCode || !body.tenantName) return badRequest(res, "Phòng và người thuê là bắt buộc");
      sendJson(res, 201, await store.createContract(body));
      return;
    }

    const renewMatch = pathname.match(/^\/api\/contracts\/([^/]+)\/renew$/);
    if (renewMatch && req.method === "PUT") {
      const contract = await store.renewContract(decodeURIComponent(renewMatch[1]), (await readBody(req)).endDate);
      if (!contract) return notFound(res);
      sendJson(res, 200, contract);
      return;
    }

    const terminateMatch = pathname.match(/^\/api\/contracts\/([^/]+)\/terminate$/);
    if (terminateMatch && req.method === "PUT") {
      const contract = await store.terminateContract(decodeURIComponent(terminateMatch[1]));
      if (!contract) return notFound(res);
      sendJson(res, 200, contract);
      return;
    }

    if (key === "GET /api/invoices") {
      sendJson(res, 200, await store.listInvoices());
      return;
    }

    if (key === "POST /api/invoices") {
      const body = await readBody(req);
      if (!body.roomCode || !body.period) return badRequest(res, "Phòng và kỳ hóa đơn là bắt buộc");
      sendJson(res, 201, await store.createInvoice(body));
      return;
    }

    const paymentMatch = pathname.match(/^\/api\/invoices\/([^/]+)\/confirm-payment$/);
    if (paymentMatch && req.method === "PUT") {
      const invoice = await store.confirmInvoicePayment(decodeURIComponent(paymentMatch[1]));
      if (!invoice) return notFound(res);
      sendJson(res, 200, invoice);
      return;
    }

    const cancelPaymentMatch = pathname.match(/^\/api\/invoices\/([^/]+)\/cancel-payment$/);
    if (cancelPaymentMatch && req.method === "PUT") {
      const invoice = await store.cancelInvoicePayment(decodeURIComponent(cancelPaymentMatch[1]));
      if (!invoice) return notFound(res);
      sendJson(res, 200, invoice);
      return;
    }

    if (key === "GET /api/accounts") {
      await store.requireSystemManager(getBearerToken(req));
      sendJson(res, 200, await store.listAccounts());
      return;
    }

    if (key === "POST /api/accounts") {
      await store.requireSystemManager(getBearerToken(req));
      const body = await readBody(req);
      if (!body.fullName) return badRequest(res, "Họ tên là bắt buộc");
      sendJson(res, 201, await store.createAccount(body));
      return;
    }

    const accountMatch = pathname.match(/^\/api\/accounts\/([^/]+)$/);
    if (accountMatch && req.method === "PUT") {
      const body = await readBody(req);
      const account = await store.updateAccount(
        getBearerToken(req),
        decodeURIComponent(accountMatch[1]),
        body
      );
      if (!account) return notFound(res);
      sendJson(res, 200, account);
      return;
    }

    if (accountMatch && req.method === "DELETE") {
      await store.requireSystemManager(getBearerToken(req));
      const account = await store.deleteAccount(decodeURIComponent(accountMatch[1]));
      if (!account) return notFound(res);
      sendJson(res, 200, account);
      return;
    }

    const permissionMatch = pathname.match(/^\/api\/accounts\/([^/]+)\/permissions$/);
    if (permissionMatch && req.method === "PUT") {
      await store.requireSystemManager(getBearerToken(req));
      const body = await readBody(req);
      const account = await store.updateAccountPermissions(
        decodeURIComponent(permissionMatch[1]),
        Array.isArray(body.permissions) ? body.permissions : []
      );
      if (!account) return notFound(res);
      sendJson(res, 200, account);
      return;
    }

    if (key === "POST /api/price-suggestions") {
      const body = await readBody(req);
      const result = await store.predictPrice(body, calculateSuggestedPrice);
      await store.savePriceSuggestion(body, result);
      sendJson(res, 200, result);
      return;
    }

    if (key === "POST /api/chatbot/ask") {
      const body = await readBody(req);
      sendJson(res, 200, await store.answerRagChat(body.question || body.message));
      return;
    }

    if (key === "GET /api/ai/price-model") {
      sendJson(res, 200, await store.getPriceModelSummary());
      return;
    }

    if (key === "POST /api/ai/price-model/train") {
      sendJson(res, 200, await store.trainPriceModel());
      return;
    }

    if (key === "GET /api/reports/revenue") {
      sendJson(res, 200, await store.revenueReport());
      return;
    }

    notFound(res);
  } catch (error) {
    sendJson(res, error.statusCode || 500, { error: error.message || "Internal server error" });
  }
}

const server = http.createServer(handleRequest);

server.listen(PORT, () => {
  console.log(`orange backend API is running at http://localhost:${PORT}`);
});
