const API_BASE = window.location.origin.startsWith("http")
  ? window.location.origin
  : "http://localhost:4000";
let authToken = "";
let currentUser = null;
let selectedAccountId = null;
let deferredInstallPrompt = null;

let rooms = [
  { code: "P101", area: "18 m2", amenities: "Nóng lạnh, điều hòa, nội thất cơ bản", status: "busy", statusText: "Đang thuê", price: "2.500.000đ", electricPrice: "3.800đ/kWh", waterPrice: "18.000đ/m3", owner: "Chủ nhà trọ", manager: "Trần Minh Anh", tenant: "Nguyễn Văn An", contractTerm: "12 tháng" },
  { code: "P102", area: "22 m2", amenities: "Điều hòa, ban công, bếp riêng", status: "free", statusText: "Trống", price: "3.100.000đ", electricPrice: "3.800đ/kWh", waterPrice: "18.000đ/m3", owner: "Chủ nhà trọ", manager: "Trần Minh Anh", tenant: "Chưa gán", contractTerm: "6 tháng" },
  { code: "P201", area: "16 m2", amenities: "Nội thất cơ bản", status: "busy", statusText: "Đang thuê", price: "2.000.000đ", electricPrice: "3.800đ/kWh", waterPrice: "18.000đ/m3", owner: "Chủ nhà trọ", manager: "Nhân viên vận hành", tenant: "Lê Minh Huy", contractTerm: "12 tháng" },
  { code: "P202", area: "25 m2", amenities: "Điều hòa, nóng lạnh, full nội thất", status: "repair", statusText: "Bảo trì", price: "3.600.000đ", electricPrice: "3.800đ/kWh", waterPrice: "18.000đ/m3", owner: "Chủ nhà trọ", manager: "Nhân viên vận hành", tenant: "Phạm Thu Hà", contractTerm: "9 tháng" },
  { code: "P301", area: "20 m2", amenities: "Ban công, bếp riêng, máy giặt chung", status: "free", statusText: "Trống", price: "2.800.000đ", electricPrice: "3.800đ/kWh", waterPrice: "18.000đ/m3", owner: "Chủ nhà trọ", manager: "Trần Minh Anh", tenant: "Chưa gán", contractTerm: "3 tháng" },
];

let tenants = [
  { name: "Nguyễn Văn An", room: "P101", phone: "0987 123 456", note: "Liên hệ khẩn cấp: Trần Thị Bích" },
  { name: "Lê Minh Huy", room: "P201", phone: "0912 345 678", note: "Hợp đồng hết hạn sau 12 ngày" },
  { name: "Phạm Thu Hà", room: "P202", phone: "0903 888 111", note: "Đang chờ hoàn tất trả phòng" },
];

let contracts = [
  { code: "CT-2601", room: "P101", tenant: "Nguyễn Văn An", term: "01/01/2026 - 31/12/2026", deposit: "2.500.000đ", rent: "2.500.000đ", status: "busy", statusText: "Hiệu lực" },
  { code: "CT-2508", room: "P201", tenant: "Lê Minh Huy", term: "15/06/2025 - 15/06/2026", deposit: "2.000.000đ", rent: "2.000.000đ", status: "warning", statusText: "Sắp hết hạn" },
];

let completedContracts = [
  { code: "CT-2403", room: "P301", tenant: "Hoàng Thùy Linh", term: "01/03/2024 - 01/03/2025", deposit: "2.800.000đ", rent: "2.800.000đ", status: "free", statusText: "Hoàn thành" },
];

let invoices = [
  { code: "HD-0626-01", room: "P101", rent: "2.500.000đ", utility: "360.000đ", total: "2.860.000đ", status: "pending", statusText: "Chờ thanh toán" },
  { code: "HD-0626-02", room: "P201", rent: "2.000.000đ", utility: "250.000đ", total: "2.250.000đ", status: "danger", statusText: "Quá hạn" },
];

let createdInvoices = [];
let editingRoomCode = null;
let selectedRoomCode = null;

window.addEventListener("beforeinstallprompt", (event) => {
  event.preventDefault();
  deferredInstallPrompt = event;
  updateInstallButton();
});

window.addEventListener("appinstalled", () => {
  deferredInstallPrompt = null;
  updateInstallButton();
  showActionMessage("ORANGE đã được cài trên laptop.");
});

const defaultPrintTemplates = {
  contract: `<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <title>Hợp đồng {{CONTRACT_CODE}}</title>
  <style>
    body { color: #111827; font-family: Arial, sans-serif; line-height: 1.55; margin: 36px; }
    h1, h2 { text-align: center; text-transform: uppercase; }
    h1 { font-size: 22px; margin-bottom: 4px; }
    h2 { font-size: 16px; margin-top: 0; }
    .meta, .signatures { display: grid; gap: 16px; grid-template-columns: 1fr 1fr; margin-top: 24px; }
    .box { border: 1px solid #d1d5db; border-radius: 6px; padding: 12px; }
    table { border-collapse: collapse; margin: 16px 0; width: 100%; }
    th, td { border: 1px solid #d1d5db; padding: 9px; text-align: left; }
    th { background: #f3f4f6; width: 32%; }
    .sign { height: 90px; text-align: center; vertical-align: top; }
    @media print { body { margin: 18mm; } button { display: none; } }
  </style>
</head>
<body>
  <h1>Cộng hòa xã hội chủ nghĩa Việt Nam</h1>
  <h2>Độc lập - Tự do - Hạnh phúc</h2>
  <h1>Hợp đồng thuê phòng trọ</h1>
  <p style="text-align:center">Số: <strong>{{CONTRACT_CODE}}</strong> · Ngày in: {{PRINT_DATE}}</p>
  <div class="meta">
    <div class="box"><strong>Bên cho thuê</strong><br>Đại diện: {{OWNER_NAME}}<br>Nhân viên phụ trách: {{MANAGER_NAME}}</div>
    <div class="box"><strong>Bên thuê</strong><br>Người thuê: {{TENANT_NAME}}<br>Số điện thoại: {{TENANT_PHONE}}</div>
  </div>
  <table>
    <tr><th>Phòng thuê</th><td>{{ROOM_CODE}}</td></tr>
    <tr><th>Diện tích</th><td>{{ROOM_AREA}}</td></tr>
    <tr><th>Tiện nghi</th><td>{{ROOM_AMENITIES}}</td></tr>
    <tr><th>Thời hạn</th><td>{{TERM}}</td></tr>
    <tr><th>Ngày bắt đầu</th><td>{{START_DATE}}</td></tr>
    <tr><th>Ngày kết thúc</th><td>{{END_DATE}}</td></tr>
    <tr><th>Giá thuê</th><td>{{RENT_PRICE}}</td></tr>
    <tr><th>Tiền cọc</th><td>{{DEPOSIT}}</td></tr>
    <tr><th>Đơn giá điện</th><td>{{ELECTRIC_PRICE}}</td></tr>
    <tr><th>Đơn giá nước</th><td>{{WATER_PRICE}}</td></tr>
    <tr><th>Trạng thái</th><td>{{STATUS}}</td></tr>
  </table>
  <p>Hai bên cam kết thực hiện đúng các điều khoản đã thống nhất, thanh toán đúng hạn và giữ gìn tài sản, an ninh, vệ sinh chung của khu trọ.</p>
  <div class="signatures">
    <div class="sign"><strong>Bên cho thuê</strong><br><em>Ký và ghi rõ họ tên</em></div>
    <div class="sign"><strong>Bên thuê</strong><br><em>Ký và ghi rõ họ tên</em></div>
  </div>
</body>
</html>`,
  invoice: `<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <title>Hóa đơn {{INVOICE_CODE}}</title>
  <style>
    body { color: #111827; font-family: Arial, sans-serif; line-height: 1.5; margin: 36px; }
    h1 { font-size: 24px; margin-bottom: 4px; text-align: center; text-transform: uppercase; }
    .sub { color: #4b5563; text-align: center; }
    .meta { display: grid; gap: 12px; grid-template-columns: 1fr 1fr; margin: 22px 0; }
    .box { border: 1px solid #d1d5db; border-radius: 6px; padding: 12px; }
    table { border-collapse: collapse; width: 100%; }
    th, td { border: 1px solid #d1d5db; padding: 10px; text-align: left; }
    th { background: #f3f4f6; }
    .total td { font-size: 18px; font-weight: 700; }
    .right { text-align: right; }
    @media print { body { margin: 18mm; } button { display: none; } }
  </style>
</head>
<body>
  <h1>Hóa đơn tiền thuê phòng</h1>
  <p class="sub">Mã hóa đơn: <strong>{{INVOICE_CODE}}</strong> · Ngày in: {{PRINT_DATE}}</p>
  <div class="meta">
    <div class="box"><strong>Thông tin thuê</strong><br>Hợp đồng: {{CONTRACT_CODE}}<br>Phòng: {{ROOM_CODE}}<br>Người thuê: {{TENANT_NAME}}</div>
    <div class="box"><strong>Thanh toán</strong><br>Kỳ hóa đơn: {{PERIOD}}<br>Trạng thái: {{STATUS}}<br>Ngày thanh toán: {{PAYMENT_DATE}}</div>
  </div>
  <table>
    <thead><tr><th>Nội dung</th><th class="right">Số tiền</th></tr></thead>
    <tbody>
      <tr><td>Tiền thuê phòng</td><td class="right">{{RENT_AMOUNT}}</td></tr>
      <tr><td>Điện, nước, dịch vụ và phát sinh</td><td class="right">{{UTILITY_AMOUNT}}</td></tr>
      <tr class="total"><td>Tổng phải thu</td><td class="right">{{TOTAL_AMOUNT}}</td></tr>
    </tbody>
  </table>
  <p>Người lập phiếu: {{MANAGER_NAME}}</p>
</body>
</html>`,
};

const printTemplateStorageKeys = {
  contract: "orange_contract_print_template",
  invoice: "orange_invoice_print_template",
};

const printTemplates = {
  contract: readStoredPrintTemplate("contract") || defaultPrintTemplates.contract,
  invoice: readStoredPrintTemplate("invoice") || defaultPrintTemplates.invoice,
};

let accounts = [
  { id: "U001", fullName: "Quản trị ORANGE", phone: "", username: "orange_2.0.15", role: "Nhân viên quản trị", permissions: ["*"] },
];

const hiddenAmenityNames = new Set(["ban cong", "bep rieng", "may giat chung"]);

const viewTitles = {
  rooms: "Quản lý phòng",
  tenants: "Quản lý người thuê",
  contractCreate: "Tạo hợp đồng",
  contractClose: "Gia hạn/kết thúc hợp đồng",
  invoiceCreate: "Lập hóa đơn",
  payments: "Ghi nhận thanh toán",
  revenueReport: "Xem báo cáo doanh thu",
  pricing: "AI tư vấn & gợi ý giá",
  systemSettings: "Cài đặt hệ thống",
  myAccount: "Tài khoản của tôi",
};

const viewPermissionRequirements = {
  rooms: ["rooms:read", "rooms:write"],
  tenants: ["tenants:read", "tenants:write"],
  contractCreate: ["contracts:write"],
  contractClose: ["contracts:write", "self:contracts"],
  invoiceCreate: ["invoices:write"],
  payments: ["payments:confirm", "self:invoices", "self:payment-history"],
  revenueReport: ["reports:read"],
  pricing: ["pricing:approve", "rag:chat"],
  systemSettings: ["system:manage"],
  myAccount: [],
};

async function apiRequest(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
      ...(options.headers || {}),
    },
  });

  const text = await response.text();
  const data = text ? JSON.parse(text) : null;
  if (!response.ok) {
    throw new Error(data?.error || "Không thể kết nối backend");
  }
  return data;
}

const apiGet = (path) => apiRequest(path);
const apiPost = (path, data) => apiRequest(path, { method: "POST", body: JSON.stringify(data) });
const apiPut = (path, data) => apiRequest(path, { method: "PUT", body: JSON.stringify(data) });
const apiDelete = (path) => apiRequest(path, { method: "DELETE" });

function isStandaloneApp() {
  return window.matchMedia("(display-mode: standalone)").matches || window.navigator.standalone;
}

function updateInstallButton() {
  const installButton = document.querySelector("[data-install-app]");
  if (!installButton) return;
  installButton.hidden = !deferredInstallPrompt || isStandaloneApp();
}

async function applyVersionLoginDefault() {
  try {
    const response = await fetch(`${API_BASE}/api/health`, { cache: "no-store" });
    if (!response.ok) return;
    const info = await response.json();
    const usernameInput = document.querySelector("[data-login-form] input[name='username']");
    if (usernameInput && info.defaultUsername) usernameInput.value = info.defaultUsername;
  } catch {
    // The static default remains available while the backend is starting.
  }
}

async function installOrangeOnLaptop() {
  if (!deferredInstallPrompt) {
    alert("Trình duyệt chưa sẵn sàng cài app. Hãy dùng Chrome hoặc Edge, mở http://localhost:4000/ rồi chọn biểu tượng cài đặt trên thanh địa chỉ nếu nút chưa hiện.");
    return;
  }
  deferredInstallPrompt.prompt();
  await deferredInstallPrompt.userChoice;
  deferredInstallPrompt = null;
  updateInstallButton();
}

function registerLaptopAppWorker() {
  if (!("serviceWorker" in navigator) || !window.location.origin.startsWith("http")) return;
  if (navigator.userAgent.includes("Electron")) {
    navigator.serviceWorker.getRegistrations()
      .then((registrations) => Promise.all(registrations.map((registration) => registration.unregister())))
      .catch(() => {});
    if ("caches" in window) {
      caches.keys().then((keys) => Promise.all(keys.map((key) => caches.delete(key)))).catch(() => {});
    }
    return;
  }
  navigator.serviceWorker.register("/service-worker.js").catch(() => {
    // Service worker is optional for normal web usage; backend APIs still work without it.
  });
}

function ensureLoginControlsInteractive() {
  const form = document.querySelector("[data-login-form]");
  if (!form) return;
  form.style.pointerEvents = "auto";
  form.querySelectorAll("input, button").forEach((control) => {
    control.disabled = false;
    control.style.pointerEvents = "auto";
    control.style.webkitAppRegion = "no-drag";
    if (control instanceof HTMLInputElement) {
      control.readOnly = false;
      control.tabIndex = 0;
    }
  });
  const username = form.elements.username;
  username?.addEventListener("focus", () => username.select());
}

function formatMoney(value) {
  return `${Math.round(value).toLocaleString("vi-VN")}đ`;
}

function formatElectricPrice(value) {
  return `${Number(value).toLocaleString("vi-VN")}đ/kWh`;
}

function formatWaterPrice(value) {
  return `${Number(value).toLocaleString("vi-VN")}đ/m3`;
}

function formatDate(value) {
  if (!value) return "";
  const [year, month, day] = String(value).split("-");
  return year && month && day ? `${day}/${month}/${year}` : value;
}

function addMonthsToIsoDate(value, months) {
  const date = value ? new Date(value) : new Date();
  date.setMonth(date.getMonth() + months);
  return date.toISOString().slice(0, 10);
}

function toStatusClass(statusText = "") {
  const text = String(statusText).toLowerCase();
  if (text.includes("đã thanh toán")) return "paid";
  if (text.includes("chờ thanh toán")) return "pending";
  if (text.includes("quá hạn")) return "danger";
  if (text.includes("sắp")) return "warning";
  if (text.includes("bảo trì")) return "repair";
  if (text.includes("trống") || text.includes("hoàn thành")) return "free";
  return "busy";
}

function normalizeAmenityName(name = "") {
  return String(name)
    .trim()
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "");
}

function isHiddenAmenity(name = "") {
  const text = String(name).trim().toLowerCase();
  const normalized = normalizeAmenityName(text);
  return hiddenAmenityNames.has(normalized)
    || text.includes("b?p")
    || text.includes("b�p")
    || text.includes("ban c�")
    || text.includes("m�y gi?t");
}

function normalizeRoom(room) {
  const amenities = (Array.isArray(room.amenities) ? room.amenities : [])
    .filter((amenity) => !isHiddenAmenity(amenity.name));
  return {
    code: room.code,
    area: `${room.area} m2`,
    amenities: amenities.map((amenity) => amenity.name).join(", ") || "Chưa có tiện nghi",
    rawAmenities: amenities,
    status: toStatusClass(room.status),
    statusText: room.status,
    price: formatMoney(Number(room.rentPrice || 0)),
    electricPrice: formatElectricPrice(room.electricPrice || 0),
    waterPrice: formatWaterPrice(room.waterPrice || 0),
    owner: room.owner || "Chủ nhà trọ",
    manager: room.manager || "Trần Minh Anh",
    tenant: room.tenant || "Chưa gán",
    contractTerm: `${room.contractTermMonths || 12} tháng`,
  };
}

function normalizeTenant(tenant) {
  return {
    name: tenant.fullName,
    room: tenant.roomCode || "Chưa gán",
    phone: tenant.phone || "",
    note: tenant.emergencyContact ? `Liên hệ khẩn cấp: ${tenant.emergencyContact}` : "Chưa có ghi chú",
  };
}

function normalizeContract(contract) {
  return {
    code: contract.code,
    room: contract.roomCode,
    tenant: contract.tenantName,
    term: `${formatDate(contract.startDate)} - ${formatDate(contract.endDate)}`,
    rawStartDate: contract.startDate,
    rawEndDate: contract.endDate,
    deposit: formatMoney(Number(contract.deposit || 0)),
    rent: formatMoney(Number(contract.rentPrice || 0)),
    status: toStatusClass(contract.status),
    statusText: contract.status,
  };
}

function normalizeInvoice(invoice) {
  return {
    code: invoice.code,
    contractCode: invoice.contractCode || "",
    room: invoice.roomCode,
    tenant: invoice.tenantName || "",
    period: invoice.period,
    rent: formatMoney(Number(invoice.rent || 0)),
    utility: formatMoney(Number(invoice.utilities || 0)),
    total: formatMoney(Number(invoice.total || 0)),
    status: toStatusClass(invoice.status),
    statusText: invoice.status,
    paid: Boolean(invoice.paid),
    paymentDate: invoice.paymentDate || "",
  };
}

function normalizeAccount(account) {
  return {
    id: account.id,
    fullName: account.fullName,
    citizenId: account.citizenId || "",
    phone: account.phone || "",
    username: account.username,
    role: account.role,
    permissions: account.permissions || [],
  };
}

function hasAnyPermission(user, requiredPermissions = []) {
  if (!user) return true;
  const permissions = user.permissions || [];
  if (permissions.includes("*")) return true;
  return requiredPermissions.some((permission) => permissions.includes(permission));
}

function canAccessView(viewName, user = currentUser) {
  if (viewName === "myAccount") return Boolean(user);
  return hasAnyPermission(user, viewPermissionRequirements[viewName] || []);
}

function getFirstAccessibleView(user = currentUser) {
  return Object.keys(viewTitles).find((viewName) => canAccessView(viewName, user)) || null;
}

function getRequestedViewFromUrl() {
  const requested = new URLSearchParams(window.location.search).get("view");
  if (requested === "chatbot") return "pricing";
  return requested || "";
}

function getInitialView(user = currentUser) {
  const requestedView = getRequestedViewFromUrl();
  return requestedView && canAccessView(requestedView, user)
    ? requestedView
    : getFirstAccessibleView(user);
}

function applyModulePermissions(user = currentUser) {
  document.querySelectorAll("[data-view]").forEach((button) => {
    const blocked = !canAccessView(button.dataset.view, user);
    button.hidden = blocked;
    button.classList.toggle("permission-hidden", blocked);
  });
  document.querySelectorAll("[data-view-panel]").forEach((panel) => {
    const blocked = !canAccessView(panel.dataset.viewPanel, user);
    panel.hidden = blocked;
    panel.classList.toggle("permission-hidden", blocked);
  });
}

function getPermissionInputs() {
  return Array.from(document.querySelectorAll("input[name='functionPermissions']"));
}

function syncPermissionInputs(account) {
  const permissions = account.permissions || [];
  const hasAllPermissions = permissions.includes("*");
  getPermissionInputs().forEach((input) => {
    input.checked = hasAllPermissions || permissions.includes(input.value);
  });
}

function collectSelectedPermissions() {
  return getPermissionInputs()
    .filter((input) => input.checked)
    .map((input) => input.value);
}

function setPermissionSaveStatus(message = "", type = "") {
  const status = document.querySelector("[data-permission-save-status]");
  if (!status) return;
  status.textContent = message;
  status.classList.toggle("success", type === "success");
  status.classList.toggle("error", type === "error");
}

function statusBadge(item) {
  return `<span class="status ${item.status}">${item.statusText}</span>`;
}

function renderRooms(filter = "all", keyword = "") {
  const tbody = document.querySelector("#roomsTable");
  const normalizedKeyword = keyword.trim().toLowerCase();
  const filtered = rooms.filter((room) => {
    const matchesStatus = filter === "all" || room.status === filter;
    const matchesKeyword = [room.code, room.amenities, room.statusText].join(" ").toLowerCase().includes(normalizedKeyword);
    return matchesStatus && matchesKeyword;
  });

  tbody.innerHTML = filtered.map((room) => `
    <tr data-room-row="${room.code}">
      <td><strong>${room.code}</strong></td>
      <td>${room.area}</td>
      <td>${room.amenities}</td>
      <td>${statusBadge(room)}</td>
      <td>
        <div class="table-actions">
          <button type="button" data-edit-room="${room.code}">Tùy chỉnh</button>
          <button type="button" data-view="pricing">Gợi ý giá</button>
          <button type="button" data-delete-room="${room.code}">Xóa phòng</button>
        </div>
      </td>
    </tr>
  `).join("");
  applyModulePermissions(currentUser);
}

function getAmenityInputs(form = document) {
  return Array.from(form.querySelectorAll("input[name='amenities']"));
}

function getSelectedAmenities(form = document) {
  return getAmenityInputs(form)
    .filter((input) => input.checked)
    .filter((input) => !isHiddenAmenity(input.value))
    .map((input) => {
      const row = input.closest("label");
      const priceInput = row.querySelector("[data-amenity-price]");
      return {
        name: input.value,
        price: priceInput.value,
      };
    });
}

function renderSelectedAmenities(form = document) {
  const target = form.querySelector("[data-selected-amenities]");
  if (!target) return;

  const selected = getSelectedAmenities(form);
  target.innerHTML = selected.length
    ? selected.map((amenity) => `<span>${amenity.name} <b>${amenity.price}</b></span>`).join("")
    : "<em>Chưa chọn tiện nghi.</em>";
}

function appendAmenityRow(form, name, price = "0đ", checked = true, removable = true) {
  if (isHiddenAmenity(name)) return;
  const row = document.createElement("label");
  row.innerHTML = `<input type="checkbox" name="amenities" value="${name}" ${checked ? "checked" : ""}> ${name} <input class="amenity-price-input" data-amenity-price type="text" value="${price}">${removable ? '<button class="amenity-remove" type="button" data-remove-amenity>Xóa</button>' : ""}`;
  form.querySelector(".amenity-add-row").before(row);
}

function setSelectValue(select, value) {
  Array.from(select.options).forEach((option) => {
    option.selected = option.value === value || option.textContent === value;
  });
}

function openRoomEditor(room = null) {
  const panel = document.querySelector("[data-room-editor-panel]");
  const form = document.querySelector("#roomEditorForm");
  const title = document.querySelector("[data-room-editor-title]");
  editingRoomCode = room ? room.code : null;
  selectedRoomCode = room ? room.code : null;
  title.textContent = room ? `Tùy chỉnh phòng ${room.code}` : "Thêm thông tin phòng";

  form.elements.code.value = room?.code || "P401";
  form.elements.code.readOnly = Boolean(room);
  form.elements.area.value = room ? parseMoney(room.area) : "21";
  form.elements.price.value = room ? parseMoney(room.price) : "3000000";
  form.elements.electricPrice.value = room ? parseMoney(room.electricPrice) : "3800";
  form.elements.waterPrice.value = room ? parseMoney(room.waterPrice) : "18000";
  setSelectValue(form.elements.owner, room?.owner || "Chủ nhà trọ");
  setSelectValue(form.elements.manager, room?.manager || "Trần Minh Anh");
  form.elements.tenant.value = room?.tenant || "Chưa gán";
  setSelectValue(form.elements.status, room?.statusText || "Trống");
  setSelectValue(form.elements.contractTerm, room?.contractTerm || "12 tháng");

  const selectedAmenities = room?.rawAmenities?.length
    ? room.rawAmenities
    : (room?.amenities || "Điều hòa, Nóng lạnh").split(",").map((item) => ({ name: item.trim() }));
  getAmenityInputs(form).forEach((input) => {
    input.checked = false;
  });
  selectedAmenities.forEach((amenity) => {
    if (!amenity.name) return;
    let input = getAmenityInputs(form).find((item) => item.value === amenity.name);
    if (!input) {
      appendAmenityRow(form, amenity.name, formatMoney(Number(amenity.price || 0)), true, true);
      input = getAmenityInputs(form).find((item) => item.value === amenity.name);
    }
    input.checked = true;
    const priceInput = input.closest("label").querySelector("[data-amenity-price]");
    if (amenity.price !== undefined) {
      priceInput.value = formatMoney(Number(amenity.price || 0));
    }
  });
  renderSelectedAmenities(form);

  panel.hidden = false;
  form.querySelector("[data-amenity-options]").hidden = true;
  form.querySelector("input[name='code']").focus();
}

function renderTenants(keyword = "") {
  const container = document.querySelector("#tenantCards");
  const normalizedKeyword = keyword.trim().toLowerCase();
  const filtered = tenants.filter((tenant) => [tenant.name, tenant.room, tenant.phone].join(" ").toLowerCase().includes(normalizedKeyword));

  container.innerHTML = filtered.map((tenant) => `
    <article class="person-card">
      <strong>${tenant.name}</strong>
      <span>${tenant.room} · ${tenant.phone}</span>
      <small>${tenant.note}</small>
      <button type="button" data-view="contractClose">Xem hợp đồng</button>
    </article>
  `).join("");
  applyModulePermissions(currentUser);
}

function renderContracts() {
  document.querySelector("#contractsTable").innerHTML = contracts.map((contract) => `
    <tr data-contract-row="${contract.code}">
      <td>${contract.code}</td>
      <td>${contract.room}</td>
      <td>${contract.tenant}</td>
      <td>${contract.term}</td>
      <td>${statusBadge(contract)}</td>
      <td>
        <div class="table-actions">
          <button type="button" data-renew-contract="${contract.code}">Gia hạn hợp đồng</button>
          <button type="button" data-end-contract="${contract.code}">Kết thúc hợp đồng</button>
          <button type="button" data-print-contract-code="${contract.code}">In hợp đồng</button>
        </div>
      </td>
    </tr>
  `).join("");
}

function renderContractHistory() {
  document.querySelector("#contractHistoryTable").innerHTML = completedContracts.length
    ? completedContracts.map((contract) => `
      <tr data-contract-history-row="${contract.code}">
        <td>${contract.code}</td>
        <td>${contract.room}</td>
        <td>${contract.tenant}</td>
        <td>${contract.term}</td>
        <td>${statusBadge(contract)}</td>
      </tr>
    `).join("")
    : `<tr><td colspan="5">Chưa có hợp đồng hoàn thành.</td></tr>`;
}

function showContractDetail(contract) {
  const panel = document.querySelector("[data-contract-detail-panel]");
  const detail = document.querySelector("[data-contract-detail]");
  detail.innerHTML = `
    <div><dt>Mã hợp đồng</dt><dd>${contract.code}</dd></div>
    <div><dt>Phòng</dt><dd>${contract.room}</dd></div>
    <div><dt>Người thuê</dt><dd>${contract.tenant}</dd></div>
    <div><dt>Thời hạn</dt><dd>${contract.term}</dd></div>
    <div><dt>Tiền cọc</dt><dd>${contract.deposit}</dd></div>
    <div><dt>Giá thuê</dt><dd>${contract.rent}</dd></div>
    <div><dt>Trạng thái</dt><dd>${contract.statusText}</dd></div>
  `;
  panel.hidden = false;
}

function renderInvoices() {
  const tbody = document.querySelector("#invoicesTable");
  if (!tbody) return;
  tbody.innerHTML = createdInvoices.length
    ? createdInvoices.map((invoice) => `
      <tr>
        <td>${invoice.code}</td>
        <td>${invoice.room}</td>
        <td>${invoice.period}</td>
        <td>${invoice.total}</td>
        <td>${statusBadge(invoice)}</td>
        <td>${invoice.paymentDate || "Chưa thanh toán"}</td>
        <td>
          ${
            invoice.paid
              ? `<button type="button" data-cancel-payment="${invoice.code}">Hủy ghi nhận</button>`
              : `<button type="button" disabled>Chưa ghi nhận</button>`
          }
        </td>
      </tr>
    `).join("")
    : `<tr><td colspan="7">Chưa có hóa đơn trong lịch sử.</td></tr>`;
}

function renderCreatedInvoices() {
  const tbody = document.querySelector("#createdInvoicesTable");
  if (!tbody) return;

  tbody.innerHTML = createdInvoices.length
    ? createdInvoices.map((invoice) => `
      <tr>
        <td>${invoice.code}</td>
        <td>${invoice.room}</td>
        <td>${invoice.period}</td>
        <td>${invoice.total}</td>
        <td>${invoice.paymentDate || "Chưa thanh toán"}</td>
        <td>${statusBadge(invoice)}</td>
        <td>
          ${
            invoice.paid
              ? `<button type="button" data-print-invoice="${invoice.code}">In hóa đơn</button>`
              : `<button type="button" data-confirm-payment="${invoice.code}">Xác nhận thanh toán</button>`
          }
        </td>
      </tr>
    `).join("")
    : `<tr><td colspan="7">Chưa có hóa đơn mới.</td></tr>`;
}

function renderAccounts() {
  const table = document.querySelector("#accountsTable");
  if (!table) return;
  table.innerHTML = accounts.map((account) => `
    <tr class="account-row" data-account-row="${escapeHtml(account.id)}" title="Bấm 2 lần để sửa thông tin tài khoản">
      <td><strong>${escapeHtml(account.id)}</strong></td>
      <td>${escapeHtml(account.fullName)}</td>
      <td>${escapeHtml(account.phone || "Chưa có")}</td>
      <td>${escapeHtml(account.username)}</td>
      <td>
        <div class="account-actions">
          ${currentUser?.id === account.id ? "<strong>Tài khoản của tôi</strong>" : `<button type="button" data-delete-account="${escapeHtml(account.id)}">Xóa</button>`}
        </div>
      </td>
    </tr>
  `).join("");
}

function showAccountPermissions(account) {
  const panel = document.querySelector("[data-account-permission-panel]");
  const summary = document.querySelector("[data-account-permission-summary]");
  if (!panel || !summary) return;
  selectedAccountId = account.id;
  summary.textContent = `${account.id} · ${account.fullName} · ${account.role}`;
  syncPermissionInputs(account);
  setPermissionSaveStatus("");
  const editForm = document.querySelector("#accountEditForm");
  if (editForm) {
    editForm.elements.fullName.value = account.fullName;
    editForm.elements.citizenId.value = account.citizenId || "";
    editForm.elements.username.value = account.username;
    editForm.elements.phone.value = account.phone || "";
    editForm.elements.role.value = account.role || "Người thuê";
  }
  setAccountEditStatus("");
  panel.hidden = false;
  panel.scrollIntoView({ behavior: "smooth", block: "start" });
}

function setAccountEditStatus(message, type = "") {
  const status = document.querySelector("[data-account-edit-status]");
  if (!status) return;
  status.textContent = message;
  status.classList.remove("success", "error");
  if (type) status.classList.add(type);
}

function setAccountCreateStatus(message, type = "") {
  const status = document.querySelector("[data-account-create-status]");
  if (!status) return;
  status.textContent = message;
  status.classList.remove("success", "error");
  if (type) status.classList.add(type);
}

function renderMyAccount() {
  const summary = document.querySelector("[data-current-account-summary]");
  if (!summary || !currentUser) return;
  summary.textContent = currentUser.role || "";
}

function setPasswordStatus(message, type = "") {
  const status = document.querySelector("[data-password-status]");
  if (!status) return;
  status.textContent = message;
  status.classList.remove("success", "error");
  if (type) status.classList.add(type);
}

function nextUserId() {
  const maxId = accounts.reduce((max, account) => {
    const number = Number(account.id.replace(/\D/g, ""));
    return Math.max(max, number);
  }, 0);
  return `U${String(maxId + 1).padStart(3, "0")}`;
}

function renderInvoiceContractOptions() {
  const select = document.querySelector("#invoiceCreateForm select[name='contract']");
  if (!select) return;
  select.innerHTML = contracts.length
    ? contracts.map((contract) => `<option value="${contract.code}|${contract.room}|${parseMoney(contract.rent)}">${contract.code} · ${contract.room}</option>`).join("")
    : `<option value="">Chưa có hợp đồng hiệu lực</option>`;
}

function renderContractCreateOptions() {
  const form = document.querySelector("#contractCreateForm");
  if (!form) return;

  const roomSelect = form.elements.roomCode;
  const tenantSelect = form.elements.tenantName;
  const freeRooms = rooms.filter((room) => room.status === "free" || room.statusText === "Trống");

  roomSelect.innerHTML = freeRooms.length
    ? freeRooms.map((room) => `<option value="${room.code}">${room.code} · ${room.price}</option>`).join("")
    : `<option value="">Chưa có phòng trống</option>`;

  tenantSelect.innerHTML = tenants.length
    ? tenants.map((tenant) => `<option value="${tenant.name}">${tenant.name}</option>`).join("")
    : `<option value="">Chưa có người thuê</option>`;
}

function showActionMessage(message) {
  alert(message);
}

async function confirmInvoicePayment(invoiceCode) {
  await apiPut(`/api/invoices/${encodeURIComponent(invoiceCode)}/confirm-payment`, {});
  await refreshInvoices();
}

function downloadTextFile(filename, content) {
  const blob = new Blob([content], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

function readStoredPrintTemplate(type) {
  try {
    return localStorage.getItem(printTemplateStorageKeys[type]) || "";
  } catch {
    return "";
  }
}

function saveStoredPrintTemplate(type, template) {
  try {
    localStorage.setItem(printTemplateStorageKeys[type], template);
  } catch {
    // Local import still works even if browser storage is unavailable.
  }
}

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function fillPrintTemplate(template, data) {
  return template.replace(/\{\{\s*([A-Z0-9_]+)\s*\}\}/g, (_, key) => escapeHtml(data[key] ?? ""));
}

function setTemplateStatus(type, message, state = "") {
  const status = document.querySelector(`#${type}TemplateStatus`);
  if (!status) return;
  status.classList.remove("success", "error");
  if (state) status.classList.add(state);
  status.textContent = message;
}

function importPrintTemplate(input, type) {
  const file = input.files?.[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = () => {
    printTemplates[type] = String(reader.result || "");
    saveStoredPrintTemplate(type, printTemplates[type]);
    setTemplateStatus(type, `Đã import: ${file.name}`, "success");
    input.value = "";
  };
  reader.onerror = () => {
    setTemplateStatus(type, "Không đọc được file mẫu.", "error");
  };
  reader.readAsText(file, "utf-8");
}

function openPrintDocument(title, html) {
  const printWindow = window.open("", "_blank", "width=920,height=900");
  if (!printWindow) {
    showActionMessage("Trình duyệt đang chặn cửa sổ in. Hãy cho phép popup rồi thử lại.");
    return;
  }
  printWindow.document.open();
  printWindow.document.write(html);
  printWindow.document.close();
  printWindow.focus();
  setTimeout(() => {
    printWindow.document.title = title;
    printWindow.print();
  }, 250);
}

function todayLabel() {
  return new Date().toLocaleDateString("vi-VN");
}

function periodLabel(period) {
  const [year, month] = String(period || "").split("-");
  return year && month ? `${month}/${year}` : period || "";
}

function getRoomForPrint(roomCode) {
  return rooms.find((room) => room.code === roomCode) || {};
}

function getTenantForPrint(name) {
  return tenants.find((tenant) => tenant.name === name) || {};
}

function buildContractPrintData(contract) {
  const room = getRoomForPrint(contract.room);
  const tenant = getTenantForPrint(contract.tenant);
  return {
    PRINT_DATE: todayLabel(),
    CONTRACT_CODE: contract.code || "Dự thảo",
    ROOM_CODE: contract.room || "",
    ROOM_AREA: room.area || "",
    ROOM_AMENITIES: room.amenities || "",
    TENANT_NAME: contract.tenant || room.tenant || "",
    TENANT_PHONE: tenant.phone || "",
    OWNER_NAME: room.owner || "Chủ nhà trọ",
    MANAGER_NAME: room.manager || "Nhân viên hệ thống",
    TERM: contract.term || "",
    START_DATE: contract.rawStartDate ? formatDate(contract.rawStartDate) : "",
    END_DATE: contract.rawEndDate ? formatDate(contract.rawEndDate) : "",
    RENT_PRICE: contract.rent || room.price || "",
    DEPOSIT: contract.deposit || "",
    ELECTRIC_PRICE: room.electricPrice || "3.800đ/kWh",
    WATER_PRICE: room.waterPrice || "18.000đ/m3",
    STATUS: contract.statusText || "Dự thảo",
  };
}

function buildDraftContractDataFromRoomForm(form) {
  const data = new FormData(form);
  const roomCode = data.get("code")?.trim() || "Dự thảo";
  const termMonths = parseMoney(data.get("contractTerm")) || 12;
  const startDate = new Date().toISOString().slice(0, 10);
  return {
    PRINT_DATE: todayLabel(),
    CONTRACT_CODE: "Dự thảo",
    ROOM_CODE: roomCode,
    ROOM_AREA: `${data.get("area") || ""} m2`,
    ROOM_AMENITIES: getSelectedAmenities(form).map((amenity) => `${amenity.name} (${amenity.price})`).join(", ") || "Chưa chọn tiện nghi",
    TENANT_NAME: data.get("tenant") || "",
    TENANT_PHONE: "",
    OWNER_NAME: data.get("owner") || "Chủ nhà trọ",
    MANAGER_NAME: data.get("manager") || "Nhân viên hệ thống",
    TERM: `${termMonths} tháng`,
    START_DATE: formatDate(startDate),
    END_DATE: formatDate(addMonthsToIsoDate(startDate, termMonths)),
    RENT_PRICE: formatMoney(Number(data.get("price") || 0)),
    DEPOSIT: formatMoney(Number(data.get("price") || 0)),
    ELECTRIC_PRICE: formatElectricPrice(data.get("electricPrice") || 0),
    WATER_PRICE: formatWaterPrice(data.get("waterPrice") || 0),
    STATUS: "Dự thảo",
  };
}

function printContractDocument(contract) {
  const data = contract ? buildContractPrintData(contract) : buildDraftContractDataFromRoomForm(document.querySelector("#roomEditorForm"));
  openPrintDocument(`Hợp đồng ${data.CONTRACT_CODE}`, fillPrintTemplate(printTemplates.contract, data));
}

function buildInvoicePrintData(invoice) {
  const contract = contracts.find((item) => item.code === invoice.contractCode) || contracts.find((item) => item.room === invoice.room) || {};
  const room = getRoomForPrint(invoice.room);
  return {
    PRINT_DATE: todayLabel(),
    INVOICE_CODE: invoice.code || "",
    CONTRACT_CODE: invoice.contractCode || contract.code || "",
    ROOM_CODE: invoice.room || "",
    TENANT_NAME: invoice.tenant || contract.tenant || room.tenant || "",
    PERIOD: periodLabel(invoice.period),
    RENT_AMOUNT: invoice.rent || "",
    UTILITY_AMOUNT: invoice.utility || "",
    TOTAL_AMOUNT: invoice.total || "",
    PAYMENT_DATE: invoice.paymentDate || "Chưa thanh toán",
    STATUS: invoice.statusText || "",
    MANAGER_NAME: room.manager || "Nhân viên hệ thống",
  };
}

function printInvoiceDocument(invoice) {
  const data = buildInvoicePrintData(invoice);
  openPrintDocument(`Hóa đơn ${data.INVOICE_CODE}`, fillPrintTemplate(printTemplates.invoice, data));
}

async function refreshRooms() {
  rooms = (await apiGet("/api/rooms")).map(normalizeRoom);
  renderContractCreateOptions();
  renderRooms(document.querySelector("#roomStatusFilter")?.value || "all", document.querySelector("#globalSearch")?.value || "");
}

async function refreshTenants() {
  tenants = (await apiGet("/api/tenants")).map(normalizeTenant);
  renderContractCreateOptions();
  renderTenants(document.querySelector("#globalSearch")?.value || "");
}

async function refreshContracts() {
  contracts = (await apiGet("/api/contracts")).map(normalizeContract);
  completedContracts = (await apiGet("/api/contracts/history")).map(normalizeContract);
  renderContracts();
  renderContractHistory();
  renderInvoiceContractOptions();
  renderContractCreateOptions();
}

async function refreshInvoices() {
  createdInvoices = (await apiGet("/api/invoices")).map(normalizeInvoice);
  invoices = [];
  renderCreatedInvoices();
  renderInvoices();
}

async function refreshAccounts() {
  accounts = (await apiGet("/api/accounts")).map(normalizeAccount);
  renderAccounts();
}

async function loadInitialData() {
  const requests = [
    refreshRooms(),
    refreshTenants(),
    refreshContracts(),
    refreshInvoices(),
  ];
  if (canAccessView("systemSettings")) requests.push(refreshAccounts());
  await Promise.all(requests);
}

function renderFactors(factors) {
  document.querySelector("#factorList").innerHTML = factors.map((factor) => `
    <div><b>${factor.label}</b><span>${factor.value}</span></div>
  `).join("");
}

function renderAiModelStatus(summary) {
  const status = document.querySelector("#aiModelStatus");
  if (!status || !summary) return;

  status.classList.remove("success", "error");
  if (summary.trained && summary.model) {
    const r2 = Number(summary.model.r2 || 0);
    status.classList.add("success");
    status.textContent = `Model ${summary.model.code} đã sẵn sàng · ${summary.model.trainingRows} mẫu · Sai số trung bình ${formatMoney(summary.model.mae)} · R2 ${r2.toFixed(2)}`;
    return;
  }

  status.textContent = `${summary.trainingSamples || 0} mẫu huấn luyện · chưa có model, bấm Huấn luyện AI để tạo model.`;
}

async function refreshAiModelStatus() {
  try {
    renderAiModelStatus(await apiGet("/api/ai/price-model"));
  } catch {
    const status = document.querySelector("#aiModelStatus");
    if (status) {
      status.classList.add("error");
      status.textContent = "Chưa đọc được trạng thái model AI.";
    }
  }
}

function renderPredictionSource(result) {
  const source = document.querySelector("#aiPredictionSource");
  if (!source) return;

  if (result.model) {
    source.textContent = `Nguồn dự đoán: ${result.model.algorithm} · ${result.model.trainingRows} mẫu · Sai số ${formatMoney(result.model.mae)}`;
    return;
  }

  source.textContent = result.source === "formula_fallback"
    ? "Nguồn dự đoán: công thức dự phòng khi chưa có model."
    : "Nguồn dự đoán: mô-đun AI.";
}

function addChatMessage(author, text, target = "#chatWindow") {
  const chatWindow = typeof target === "string" ? document.querySelector(target) : target;
  if (!chatWindow) return null;
  const message = document.createElement("div");
  message.className = `chat-message ${author}`;
  if (author === "bot") {
    const avatar = document.createElement("span");
    avatar.className = "chat-avatar";
    avatar.setAttribute("aria-hidden", "true");

    const image = document.createElement("img");
    image.src = "icons/chatbot-avatar.png";
    image.alt = "";
    avatar.appendChild(image);
    message.appendChild(avatar);
  }

  const bubble = document.createElement("div");
  bubble.className = "chat-bubble";
  bubble.textContent = text;
  message.appendChild(bubble);
  chatWindow.appendChild(message);
  chatWindow.scrollTop = chatWindow.scrollHeight;
  return message;
}

function setChatMessageText(message, text) {
  const bubble = message?.querySelector(".chat-bubble");
  if (bubble) {
    bubble.textContent = text;
  } else if (message) {
    message.textContent = text;
  }
}

function buildChatbotReply(question) {
  const suggestedPrice = document.querySelector("#suggestedPrice").textContent;
  const normalized = question.toLowerCase();
  if (normalized.includes("vì sao") || normalized.includes("lý do")) {
    return `Giá ${suggestedPrice} được gợi ý dựa trên diện tích, số người tối đa, tiện nghi đã chọn và mặt bằng giá tham chiếu.`;
  }
  if (normalized.includes("giảm") || normalized.includes("tăng")) {
    return "Bạn có thể điều chỉnh giá theo tình trạng phòng, thời gian trống, mức cạnh tranh khu vực và phản hồi của người thuê.";
  }
  if (normalized.includes("tiện nghi")) {
    return "Tiện nghi như điều hòa, nóng lạnh, ban công và nội thất làm tăng giá đề xuất vì cải thiện giá trị sử dụng của phòng.";
  }
  if (normalized.includes("khu vực") || normalized.includes("thị trường")) {
    return "Khu vực thị trường được dùng như một đặc trưng AI vì giá phòng ở trung tâm, khu sinh viên và ngoại vi có mức chênh lệch lớn.";
  }
  return `Mức tham khảo hiện tại là ${suggestedPrice}. Nếu muốn chắc hơn, hãy so sánh thêm với phòng cùng diện tích và tiện nghi trong khu vực.`;
}

function renderRagSources(result) {
  const sourceList = document.querySelector("#ragSourceList");
  const status = document.querySelector("#ragRetrievalStatus");
  if (!sourceList || !status) return;

  const retrieval = result?.retrieval;
  status.textContent = retrieval
    ? `${retrieval.algorithm} · ${retrieval.documentCount} tài liệu · điểm gần nhất ${Math.round((retrieval.topScore || 0) * 100)}%`
    : "Chưa có truy vấn.";

  const sources = result?.sources || [];
  sourceList.innerHTML = sources.length
    ? sources.map((source) => `
      <article class="rag-source-item">
        <div><strong>${escapeHtml(source.title)}</strong><span>${escapeHtml(source.type)} · ${Math.round((source.score || 0) * 100)}%</span></div>
        <p>${escapeHtml(source.excerpt)}</p>
      </article>
    `).join("")
    : `<div class="rag-source-empty">Chưa tìm thấy nguồn dữ liệu phù hợp.</div>`;
}

async function sendRagQuestion(question, target = "#ragChatWindow") {
  addChatMessage("user", question, target);
  const pending = addChatMessage("bot", "Đang truy xuất dữ liệu RAG...", target);
  try {
    const result = await apiPost("/api/chatbot/ask", { question });
    setChatMessageText(pending, result.answer);
    renderRagSources(result);
    return result;
  } catch (error) {
    setChatMessageText(pending, error.message || "Không thể gọi chatbot RAG.");
    throw error;
  }
}

async function updatePriceSuggestion(form) {
  const data = new FormData(form);
  const area = Number(data.get("area") || 0);
  const floor = Number(data.get("floor") || 1);
  const occupants = Number(data.get("maxOccupants") || 1);
  const furnitureLevel = data.get("furnitureLevel");
  const payload = {
    area,
    floor,
    maxOccupants: occupants,
    marketArea: data.get("marketArea") || "hanoi_student",
    furnitureLevel,
    hasAirConditioner: Boolean(data.get("air")),
    hasBalcony: Boolean(data.get("balcony")),
    hasWaterHeater: Boolean(data.get("heater")),
  };

  try {
    const result = await apiPost("/api/price-suggestions", payload);
    document.querySelector("#suggestedPrice").textContent = formatMoney(result.suggestedPrice);
    document.querySelector("#priceRange").textContent = `Khoảng giá ${formatMoney(result.low)} - ${formatMoney(result.high)} · Độ tin cậy ${result.confidence}%`;
    renderFactors(result.factors);
    renderPredictionSource(result);
    await refreshAiModelStatus();
  } catch {
    let price = 1700000 + area * 52000 + occupants * 110000;
    const factors = [
      { label: "Diện tích", value: `+${Math.max(6, Math.round(area / 2))}%` },
      { label: "Số người tối đa", value: `+${occupants * 3}%` },
    ];

    if (floor >= 3) {
      price -= 80000;
      factors.push({ label: "Tầng phòng", value: "-2%" });
    } else {
      factors.push({ label: "Tầng phòng", value: "+1%" });
    }
    if (payload.hasAirConditioner) {
      price += 180000;
      factors.push({ label: "Điều hòa", value: "+6%" });
    }
    if (payload.hasBalcony) {
      price += 140000;
      factors.push({ label: "Ban công", value: "+4%" });
    }
    if (payload.hasWaterHeater) {
      price += 90000;
      factors.push({ label: "Nóng lạnh", value: "+3%" });
    }
    if (furnitureLevel === "full") {
      price += 220000;
      factors.push({ label: "Nội thất", value: "+8%" });
    }
    if (furnitureLevel === "premium") {
      price += 420000;
      factors.push({ label: "Nội thất", value: "+14%" });
    }

    const rounded = Math.round(price / 10000) * 10000;
    document.querySelector("#suggestedPrice").textContent = formatMoney(rounded);
    document.querySelector("#priceRange").textContent = `Khoảng giá ${formatMoney(rounded - 200000)} - ${formatMoney(rounded + 220000)} · Độ tin cậy 86%`;
    renderFactors(factors.slice(0, 5));
    renderPredictionSource({ source: "formula_fallback" });
  }
}

function switchView(viewName) {
  const requestedView = viewName === "chatbot" ? "pricing" : viewName;
  const targetView = currentUser && !canAccessView(requestedView) ? getFirstAccessibleView() : requestedView;
  document.querySelectorAll("[data-view-panel]").forEach((panel) => {
    panel.classList.toggle("active", panel.dataset.viewPanel === targetView);
  });
  document.querySelectorAll(".nav-item").forEach((item) => {
    item.classList.toggle("active", item.dataset.view === targetView);
  });
  document.querySelector("[data-view-title]").textContent = targetView
    ? viewTitles[targetView] || viewTitles.rooms
    : "Chưa được phân chức năng";
}

function init() {
  registerLaptopAppWorker();
  updateInstallButton();
  applyVersionLoginDefault();
  ensureLoginControlsInteractive();

  const loginScreen = document.querySelector("[data-login-screen]");
  const loginForm = document.querySelector("[data-login-form]");
  const appShell = document.querySelector(".app-shell");
  const roomStatusFilter = document.querySelector("#roomStatusFilter");
  const globalSearch = document.querySelector("#globalSearch");
  const pricingForm = document.querySelector("#pricingForm");
  const chatForm = document.querySelector("#chatForm");
  const ragChatForm = document.querySelector("#ragChatForm");
  const contractCreateForm = document.querySelector("#contractCreateForm");
  const invoiceCreateForm = document.querySelector("#invoiceCreateForm");
  const roomEditorForm = document.querySelector("#roomEditorForm");
  const tenantForm = document.querySelector("#tenantForm");
  const accountForm = document.querySelector("#accountForm");
  const accountEditForm = document.querySelector("#accountEditForm");
  const passwordForm = document.querySelector("#passwordForm");
  const contractTemplateInput = document.querySelector("#contractTemplateInput");
  const invoiceTemplateInput = document.querySelector("#invoiceTemplateInput");

  renderRooms();
  renderTenants();
  renderContracts();
  renderContractHistory();
  renderInvoiceContractOptions();
  renderContractCreateOptions();
  renderInvoices();
  renderCreatedInvoices();
  renderAccounts();
  updatePriceSuggestion(pricingForm);
  refreshAiModelStatus();
  if (readStoredPrintTemplate("contract")) setTemplateStatus("contract", "Đang dùng mẫu hợp đồng đã import", "success");
  if (readStoredPrintTemplate("invoice")) setTemplateStatus("invoice", "Đang dùng mẫu hóa đơn đã import", "success");
  appShell.classList.add("locked");

  document.body.addEventListener("click", async (event) => {
    if (event.target.closest("[data-install-app]")) {
      await installOrangeOnLaptop();
      return;
    }

    if (event.target.closest("[data-logout]")) {
      authToken = "";
      currentUser = null;
      selectedAccountId = null;
      loginScreen.classList.add("active");
      appShell.classList.add("locked");
      applyModulePermissions(null);
      switchView("rooms");
      applyVersionLoginDefault();
      return;
    }

    const viewButton = event.target.closest("[data-view]");
    if (viewButton) {
      switchView(viewButton.dataset.view);
    }

    const quickRagQuestion = event.target.closest("[data-rag-question]");
    if (quickRagQuestion) {
      const question = quickRagQuestion.dataset.ragQuestion;
      if (ragChatForm?.elements.question) ragChatForm.elements.question.value = question;
      try {
        await sendRagQuestion(question, "#ragChatWindow");
        if (ragChatForm?.elements.question) ragChatForm.elements.question.value = "";
      } catch {
        // The chat window already shows the API error.
      }
      return;
    }

    if (event.target.closest("[data-refresh-rooms]")) {
      try {
        await loadInitialData();
        showActionMessage("Đã cập nhật dữ liệu phòng và các danh sách liên quan.");
      } catch (error) {
        alert(error.message);
      }
      return;
    }

    if (event.target.closest("[data-delete-selected-room]")) {
      const code = selectedRoomCode || editingRoomCode;
      if (!code) {
        showActionMessage("Vui lòng chọn một phòng trong bảng trước khi xóa mềm.");
        return;
      }
      if (!window.confirm(`Xóa phòng ${code}?`)) return;
      try {
        await apiDelete(`/api/rooms/${encodeURIComponent(code)}`);
        selectedRoomCode = null;
        editingRoomCode = null;
        await refreshRooms();
        document.querySelector("[data-room-editor-panel]").hidden = true;
      } catch (error) {
        alert(error.message);
      }
      return;
    }

    if (event.target.closest("[data-add-tenant]")) {
      const panel = document.querySelector("[data-tenant-form-panel]");
      panel.hidden = !panel.hidden;
      if (!panel.hidden) tenantForm.elements.fullName.focus();
      return;
    }

    if (event.target.closest("[data-cancel-tenant-form]")) {
      document.querySelector("[data-tenant-form-panel]").hidden = true;
      tenantForm.reset();
      return;
    }

    const deleteRoomButton = event.target.closest("[data-delete-room]");
    if (deleteRoomButton) {
      try {
        await apiDelete(`/api/rooms/${encodeURIComponent(deleteRoomButton.dataset.deleteRoom)}`);
        selectedRoomCode = null;
        editingRoomCode = null;
        await refreshRooms();
      } catch (error) {
        alert(error.message);
      }
      return;
    }

    const editRoomButton = event.target.closest("[data-edit-room]");
    if (editRoomButton) {
      const room = rooms.find((item) => item.code === editRoomButton.dataset.editRoom);
      openRoomEditor(room);
      return;
    }

    const roomRow = event.target.closest("[data-room-row]");
    if (roomRow) {
      const room = rooms.find((item) => item.code === roomRow.dataset.roomRow);
      openRoomEditor(room);
    }

    const printInvoiceButton = event.target.closest("[data-print-invoice]");
    if (printInvoiceButton) {
      const invoice = createdInvoices.find((item) => item.code === printInvoiceButton.dataset.printInvoice)
        || invoices.find((item) => item.code === printInvoiceButton.dataset.printInvoice);
      if (invoice) {
        printInvoiceDocument(invoice);
      }
      return;
    }

    const confirmPaymentButton = event.target.closest("[data-confirm-payment]");
    if (confirmPaymentButton) {
      try {
        await apiPut(`/api/invoices/${encodeURIComponent(confirmPaymentButton.dataset.confirmPayment)}/confirm-payment`, {});
        await refreshInvoices();
      } catch (error) {
        alert(error.message);
      }
      return;
    }

    const cancelPaymentButton = event.target.closest("[data-cancel-payment]");
    if (cancelPaymentButton) {
      try {
        await apiPut(`/api/invoices/${encodeURIComponent(cancelPaymentButton.dataset.cancelPayment)}/cancel-payment`, {});
        await refreshInvoices();
      } catch (error) {
        alert(error.message);
      }
      return;
    }

    if (event.target.closest("[data-show-add-room]")) {
      openRoomEditor();
    }

    const amenityToggle = event.target.closest("[data-amenity-toggle]");
    if (amenityToggle) {
      const form = amenityToggle.closest("form");
      const options = form.querySelector("[data-amenity-options]");
      options.hidden = !options.hidden;
    }

    const addAmenityButton = event.target.closest("[data-add-amenity]");
    if (addAmenityButton) {
      const form = addAmenityButton.closest("form");
      const nameInput = form.querySelector("[data-new-amenity-name]");
      const priceInput = form.querySelector("[data-new-amenity-price]");
      const name = nameInput.value.trim();
      const price = priceInput.value.trim() || "0đ";
      if (name) {
        appendAmenityRow(form, name, price, true, true);
        nameInput.value = "";
        priceInput.value = "";
        renderSelectedAmenities(form);
      }
    }

    const removeAmenityButton = event.target.closest("[data-remove-amenity]");
    if (removeAmenityButton) {
      const form = removeAmenityButton.closest("form");
      removeAmenityButton.closest("label").remove();
      renderSelectedAmenities(form);
    }

    const printContractButton = event.target.closest("[data-print-contract-code]");
    if (printContractButton) {
      const contract = contracts.find((item) => item.code === printContractButton.dataset.printContractCode)
        || completedContracts.find((item) => item.code === printContractButton.dataset.printContractCode);
      if (contract) {
        printContractDocument(contract);
      }
      return;
    }

    if (event.target.closest("[data-print-contract]")) {
      printContractDocument(null);
      return;
    }

    if (event.target.closest("[data-renew-active-contract]")) {
      const contract = contracts[0];
      if (!contract) {
        showActionMessage("Chưa có hợp đồng hiệu lực để gia hạn.");
        return;
      }
      try {
        const renewed = await apiPut(`/api/contracts/${encodeURIComponent(contract.code)}/renew`, {
          endDate: addMonthsToIsoDate(contract.rawEndDate, 12),
        });
        await refreshContracts();
        showContractDetail(normalizeContract(renewed));
      } catch (error) {
        alert(error.message);
      }
      return;
    }

    const renewContractButton = event.target.closest("[data-renew-contract]");
    if (renewContractButton) {
      const contract = contracts.find((item) => item.code === renewContractButton.dataset.renewContract);
      if (contract) {
        try {
          const renewed = await apiPut(`/api/contracts/${encodeURIComponent(contract.code)}/renew`, {
            endDate: addMonthsToIsoDate(contract.rawEndDate, 12),
          });
          await refreshContracts();
          showContractDetail(normalizeContract(renewed));
        } catch (error) {
          alert(error.message);
        }
      }
      return;
    }

    const endContractButton = event.target.closest("[data-end-contract]");
    if (endContractButton) {
      try {
        await apiPut(`/api/contracts/${encodeURIComponent(endContractButton.dataset.endContract)}/terminate`, {});
        await refreshContracts();
        await refreshRooms();
        document.querySelector("[data-show-contract-history]").hidden = false;
      } catch (error) {
        alert(error.message);
      }
      return;
    }

    if (event.target.closest("[data-show-contract-history]")) {
      document.querySelector("[data-contract-history-panel]").hidden = false;
      return;
    }

    if (event.target.closest("[data-export-report]")) {
      const rows = [
        ["Ma hoa don", "Phong", "Ky", "Tien thue", "Dien nuoc", "Tong", "Trang thai", "Ngay thanh toan"],
        ...createdInvoices.map((invoice) => [invoice.code, invoice.room, invoice.period, invoice.rent, invoice.utility, invoice.total, invoice.statusText, invoice.paymentDate || ""]),
      ];
      downloadTextFile("bao-cao-doanh-thu-orange.csv", rows.map((row) => row.join(",")).join("\n"));
      return;
    }

    if (event.target.closest("[data-accept-price]")) {
      showActionMessage(`Đã chấp nhận giá đề xuất ${document.querySelector("#suggestedPrice").textContent}.`);
      return;
    }

    if (event.target.closest("[data-adjust-price]")) {
      pricingForm.elements.area.focus();
      switchView("pricing");
      return;
    }

    const trainModelButton = event.target.closest("[data-train-price-model]");
    if (trainModelButton) {
      trainModelButton.disabled = true;
      const originalLabel = trainModelButton.textContent;
      trainModelButton.textContent = "Đang huấn luyện...";
      try {
        const model = await apiPost("/api/ai/price-model/train", {});
        renderAiModelStatus({ trained: true, model });
        await updatePriceSuggestion(pricingForm);
        showActionMessage(`Đã huấn luyện model ${model.code} từ ${model.trainingRows} mẫu dữ liệu.`);
      } catch (error) {
        alert(error.message);
      } finally {
        trainModelButton.disabled = false;
        trainModelButton.textContent = originalLabel;
      }
      return;
    }

    if (event.target.closest("[data-show-account-form]")) {
      const shouldShow = accountForm.hidden;
      accountForm.hidden = !accountForm.hidden;
      setAccountCreateStatus("");
      if (shouldShow) {
        accountForm.reset();
        accountForm.elements.password.value = "1";
        accountForm.elements.fullName.focus();
      }
      return;
    }

    const savePermissionsButton = event.target.closest("[data-save-permissions]");
    if (savePermissionsButton) {
      if (!selectedAccountId) {
        setPermissionSaveStatus("Vui lòng chọn tài khoản cần phân chức năng.", "error");
        return;
      }
      const selectedPermissions = collectSelectedPermissions();
      savePermissionsButton.disabled = true;
      savePermissionsButton.textContent = "Đang lưu...";
      setPermissionSaveStatus("Đang lưu phân chức năng...");
      try {
        const updatedAccount = await apiPut(`/api/accounts/${encodeURIComponent(selectedAccountId)}/permissions`, {
          permissions: selectedPermissions,
        });
        const normalizedAccount = normalizeAccount(updatedAccount);
        const accountIndex = accounts.findIndex((account) => account.id === normalizedAccount.id);
        if (accountIndex >= 0) {
          accounts[accountIndex] = normalizedAccount;
        }
        renderAccounts();
        showAccountPermissions(normalizedAccount);
        setPermissionSaveStatus(
          selectedPermissions.length
            ? `Đã lưu ${selectedPermissions.length} chức năng cho ${normalizedAccount.fullName}.`
            : `Đã lưu: ${normalizedAccount.fullName} chưa được phân module nào.`,
          "success"
        );
        if (currentUser?.id === normalizedAccount.id) {
          currentUser = normalizedAccount;
          applyModulePermissions(currentUser);
          switchView(getInitialView(currentUser));
        }
      } catch (error) {
        setPermissionSaveStatus(error.message, "error");
      } finally {
        savePermissionsButton.disabled = false;
        savePermissionsButton.textContent = "Lưu phân chức năng";
      }
      return;
    }

    const deleteAccountButton = event.target.closest("[data-delete-account]");
    if (deleteAccountButton) {
      try {
        await apiDelete(`/api/accounts/${encodeURIComponent(deleteAccountButton.dataset.deleteAccount)}`);
        await refreshAccounts();
      } catch (error) {
        alert(error.message);
      }
      return;
    }

    const accountRow = event.target.closest("[data-account-row]");
    if (accountRow) {
      const account = accounts.find((item) => item.id === accountRow.dataset.accountRow);
      if (account?.id === currentUser?.id && event.target.closest("td:last-child")) {
        renderMyAccount();
        switchView("myAccount");
      }
    }
  });

  document.body.addEventListener("dblclick", (event) => {
    const accountRow = event.target.closest("[data-account-row]");
    if (accountRow && !event.target.closest("button")) {
      const account = accounts.find((item) => item.id === accountRow.dataset.accountRow);
      if (account) {
        showAccountPermissions(account);
        const fullNameInput = document.querySelector("#accountEditForm input[name='fullName']");
        fullNameInput?.focus();
      }
      return;
    }

    const contractRow = event.target.closest("[data-contract-row]");
    if (contractRow) {
      const contract = contracts.find((item) => item.code === contractRow.dataset.contractRow);
      if (contract) showContractDetail(contract);
    }

    const historyRow = event.target.closest("[data-contract-history-row]");
    if (historyRow) {
      const contract = completedContracts.find((item) => item.code === historyRow.dataset.contractHistoryRow);
      if (contract) showContractDetail(contract);
    }
  });

  roomEditorForm.addEventListener("change", (event) => {
    if (event.target.matches("input[name='amenities'], [data-amenity-price]")) {
      renderSelectedAmenities(roomEditorForm);
    }
  });

  roomEditorForm.addEventListener("input", (event) => {
    if (event.target.matches("[data-amenity-price]")) {
      renderSelectedAmenities(roomEditorForm);
    }
  });

  roomStatusFilter.addEventListener("change", () => {
    renderRooms(roomStatusFilter.value, globalSearch.value);
  });

  globalSearch.addEventListener("input", () => {
    renderRooms(roomStatusFilter.value, globalSearch.value);
    renderTenants(globalSearch.value);
  });

  pricingForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    await updatePriceSuggestion(pricingForm);
  });

  contractTemplateInput.addEventListener("change", () => importPrintTemplate(contractTemplateInput, "contract"));
  invoiceTemplateInput.addEventListener("change", () => importPrintTemplate(invoiceTemplateInput, "invoice"));

  if (chatForm) {
    chatForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const input = chatForm.elements.message;
      const question = input.value.trim();
      if (!question) return;
      addChatMessage("user", question, "#chatWindow");
      const pending = addChatMessage("bot", "Đang hỏi dữ liệu RAG...", "#chatWindow");
      try {
        const result = await apiPost("/api/chatbot/ask", { question });
        pending.textContent = result.answer;
      } catch {
        pending.textContent = buildChatbotReply(question);
      }
      input.value = "";
    });
  }

  ragChatForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const input = ragChatForm.elements.question;
    const question = input.value.trim();
    if (!question) return;
    try {
      await sendRagQuestion(question, "#ragChatWindow");
      input.value = "";
    } catch {
      // The chat window already shows the API error.
    }
  });

  contractCreateForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = new FormData(contractCreateForm);
    const roomCode = data.get("roomCode");
    const tenantName = data.get("tenantName");
    if (!roomCode || !tenantName) {
      showActionMessage("Cần có phòng trống và người thuê để tạo hợp đồng.");
      return;
    }
    const room = rooms.find((item) => item.code === roomCode);
    try {
      await apiPost("/api/contracts", {
        roomCode,
        tenantName,
        startDate: data.get("startDate"),
        endDate: data.get("endDate"),
        deposit: parseMoney(data.get("deposit")),
        rentPrice: parseMoney(room?.price || 0),
      });
      await refreshContracts();
      await refreshRooms();
      switchView("contractClose");
    } catch (error) {
      alert(error.message);
    }
  });

  invoiceCreateForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    await createInvoiceFromForm(invoiceCreateForm);
  });

  tenantForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = new FormData(tenantForm);
    const fullName = data.get("fullName").trim();
    if (!fullName) {
      showActionMessage("Vui lòng nhập họ tên người thuê.");
      return;
    }

    try {
      await apiPost("/api/tenants", {
        fullName,
        phone: data.get("phone").trim(),
        roomCode: data.get("roomCode").trim().toUpperCase(),
        emergencyContact: data.get("emergencyContact").trim(),
      });
      await refreshTenants();
      renderContractCreateOptions();
      tenantForm.reset();
      document.querySelector("[data-tenant-form-panel]").hidden = true;
      showActionMessage(`Đã thêm người thuê ${fullName}.`);
    } catch (error) {
      alert(error.message);
    }
  });

  roomEditorForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = new FormData(roomEditorForm);
    const amenities = getSelectedAmenities(roomEditorForm);
    const tenantName = data.get("tenant").trim();
    const roomPayload = {
      code: data.get("code").trim(),
      area: Number(data.get("area") || 0),
      amenities: amenities.map((amenity) => ({
        name: amenity.name,
        price: parseMoney(amenity.price),
      })),
      rentPrice: Number(data.get("price") || 0),
      electricPrice: Number(data.get("electricPrice") || 0),
      waterPrice: Number(data.get("waterPrice") || 0),
      owner: data.get("owner"),
      manager: data.get("manager"),
      tenant: tenantName === "Chưa gán" ? "" : tenantName,
      status: data.get("status"),
      contractTermMonths: parseMoney(data.get("contractTerm")) || 12,
    };

    try {
      if (editingRoomCode) {
        await apiPut(`/api/rooms/${encodeURIComponent(editingRoomCode)}`, roomPayload);
      } else {
        await apiPost("/api/rooms", roomPayload);
      }
      await refreshRooms();
      document.querySelector("[data-room-editor-panel]").hidden = true;
    } catch (error) {
      alert(error.message);
    }
  });

  accountForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = new FormData(accountForm);
    const id = nextUserId();
    const saveButton = accountForm.querySelector("button[type='submit']");
    setAccountCreateStatus("");
    try {
      saveButton.disabled = true;
      saveButton.textContent = "Đang lưu...";
      const account = await apiPost("/api/accounts", {
        fullName: data.get("fullName").trim(),
        phone: data.get("phone").trim(),
        citizenId: data.get("citizenId").trim(),
        username: data.get("username").trim() || `user${id.replace(/\D/g, "")}`,
        role: data.get("role").trim() || "Người thuê",
        password: data.get("password") || "1",
      });
      await refreshAccounts();
      showAccountPermissions(normalizeAccount(account));
      accountForm.reset();
      accountForm.elements.password.value = "1";
      accountForm.hidden = true;
      setAccountCreateStatus(`Đã tạo tài khoản ${account.username}.`, "success");
    } catch (error) {
      setAccountCreateStatus(error.message, "error");
    } finally {
      saveButton.disabled = false;
      saveButton.textContent = "Lưu tài khoản";
    }
  });

  accountEditForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!selectedAccountId) {
      setAccountEditStatus("Vui lòng chọn tài khoản cần sửa.", "error");
      return;
    }
    const data = new FormData(accountEditForm);
    try {
      const updated = normalizeAccount(await apiPut(`/api/accounts/${encodeURIComponent(selectedAccountId)}`, {
        fullName: data.get("fullName").trim(),
        citizenId: data.get("citizenId").trim(),
        username: data.get("username").trim(),
        phone: data.get("phone").trim(),
        role: data.get("role").trim(),
      }));
      const index = accounts.findIndex((account) => account.id === updated.id);
      if (index >= 0) accounts[index] = updated;
      if (currentUser?.id === updated.id) {
        currentUser = updated;
        renderMyAccount();
      }
      renderAccounts();
      showAccountPermissions(updated);
      setAccountEditStatus("Đã lưu thông tin tài khoản.", "success");
    } catch (error) {
      setAccountEditStatus(error.message, "error");
    }
  });

  passwordForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = new FormData(passwordForm);
    const newPassword = data.get("newPassword");
    if (newPassword !== data.get("confirmPassword")) {
      setPasswordStatus("Mật khẩu nhập lại chưa khớp.", "error");
      return;
    }
    try {
      await apiPut("/api/auth/change-password", {
        currentPassword: data.get("currentPassword"),
        newPassword,
      });
      passwordForm.reset();
      setPasswordStatus("Đã đổi mật khẩu thành công.", "success");
    } catch (error) {
      setPasswordStatus(error.message, "error");
    }
  });

  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = new FormData(loginForm);
    try {
      const result = await apiPost("/api/auth/login", {
        username: data.get("username").trim(),
        password: data.get("password"),
      });
      authToken = result.token;
      currentUser = normalizeAccount(result.user);
      renderMyAccount();
      await loadInitialData();
      applyModulePermissions(currentUser);
      loginScreen.classList.remove("active");
      appShell.classList.remove("locked");
      switchView(getInitialView(currentUser));
    } catch (error) {
      alert(error.message);
    }
  });
}

function parseMoney(value) {
  return Number(String(value).replace(/[^\d]/g, "")) || 0;
}

async function createInvoiceFromForm(form) {
  const data = new FormData(form);
  if (!data.get("contract")) return;
  const [contractCode, room, rent] = data.get("contract").split("|");
  const period = data.get("period");
  const electric = Number(data.get("electric") || 0) * 3800;
  const water = Number(data.get("water") || 0) * 18000;
  const service = parseMoney(data.get("service"));
  const utilityTotal = electric + water + service;

  try {
    const invoice = await apiPost("/api/invoices", {
      contractCode,
      roomCode: room,
      period,
      rent: Number(rent),
      utilities: utilityTotal,
    });
    await refreshInvoices();
    const invoiceCode = invoice?.code || "mới";
    showActionMessage(`Đã xử lý hóa đơn ${invoiceCode}. Nếu kỳ này đã có hóa đơn, hệ thống sẽ hiển thị lại hóa đơn hiện có trong lịch sử.`);
    document.querySelector(".invoice-created-panel")?.scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (error) {
    alert(error.message);
  }
}

document.addEventListener("DOMContentLoaded", init);
