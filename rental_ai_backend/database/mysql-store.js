const mysql = require("mysql2/promise");
const crypto = require("crypto");
const { getDbConfig } = require("../config");

const roomStatusApi = {
  empty: "Trống",
  occupied: "Đang thuê",
  maintenance: "Bảo trì",
};

const roomStatusDb = {
  "Trống": "empty",
  "Đang thuê": "occupied",
  "Bảo trì": "maintenance",
};

const contractStatusApi = {
  active: "Hiệu lực",
  renewed: "Đã gia hạn",
  completed: "Hoàn thành",
  cancelled: "Đã hủy",
};

const invoiceStatusApi = {
  pending: "Chờ thanh toán",
  partial: "Thanh toán một phần",
  paid: "Đã thanh toán",
  overdue: "Quá hạn",
  cancelled: "Đã hủy",
};

const aiFeatureNames = [
  "bias",
  "area_m2",
  "floor_number",
  "max_occupants",
  "market_hanoi_central",
  "market_hanoi_suburban",
  "market_hcm_central",
  "market_hcm_outer",
  "furniture_full",
  "furniture_premium",
  "has_air_conditioner",
  "has_balcony",
  "has_water_heater",
  "amenity_count",
];

function toNumber(value) {
  return Number(value || 0);
}

function dateToIso(value) {
  if (!value) return "";
  return String(value).slice(0, 10);
}

function paymentDateToApi(value) {
  if (!value) return "";
  const [year, month, day] = dateToIso(value).split("-");
  return year && month && day ? `${day}/${month}/${year}` : String(value);
}

function extractNumber(value) {
  return Number(String(value || "").replace(/\D/g, "")) || 0;
}

function nextCodeFromRows(rows, field, prefix) {
  const max = rows.reduce((highest, row) => Math.max(highest, extractNumber(row[field])), 0);
  return `${prefix}${String(max + 1).padStart(3, "0")}`;
}

function roleNameToCode(roleName) {
  const code = String(roleName || "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "")
    .slice(0, 40);
  return code ? `custom_${code}` : "custom_nguoi_dung";
}

function hashPassword(password) {
  const salt = crypto.randomBytes(16).toString("hex");
  const derivedKey = crypto.scryptSync(String(password), salt, 64).toString("hex");
  return `$scrypt$${salt}$${derivedKey}`;
}

function verifyPassword(password, storedHash) {
  if (!storedHash) return false;
  if (storedHash === String(password) || storedHash === `$demo$${password}`) return true;
  const parts = String(storedHash).split("$");
  if (parts.length !== 4 || parts[1] !== "scrypt") return false;
  const actual = Buffer.from(parts[3], "hex");
  const expected = crypto.scryptSync(String(password), parts[2], actual.length);
  return actual.length === expected.length && crypto.timingSafeEqual(actual, expected);
}

function nextInvoiceCode(period, count) {
  return `HD-${String(period || "").replace("-", "")}-${count}`;
}

function roundMoney(value) {
  return Math.round(Number(value || 0) / 10000) * 10000;
}

function resolveRoomStatus(body) {
  if (body.status) {
    return roomStatusDb[body.status] || (Object.prototype.hasOwnProperty.call(roomStatusApi, body.status) ? body.status : null) || (body.tenant ? "occupied" : "empty");
  }
  return body.tenant ? "occupied" : "empty";
}

function sampleToFeatureVector(sample) {
  const furnitureLevel = sample.furnitureLevel || sample.furniture_level || "basic";
  const marketArea = sample.marketArea || sample.market_area || "hanoi_student";
  const hasAir = Boolean(sample.hasAirConditioner ?? sample.has_air_conditioner);
  const hasBalcony = Boolean(sample.hasBalcony ?? sample.has_balcony);
  const hasWaterHeater = Boolean(sample.hasWaterHeater ?? sample.has_water_heater);
  const amenityCount = sample.amenityCount ?? sample.amenity_count ?? [hasAir, hasBalcony, hasWaterHeater].filter(Boolean).length;
  return [
    1,
    toNumber(sample.area || sample.area_m2),
    toNumber(sample.floor || sample.floor_number || 1),
    toNumber(sample.maxOccupants || sample.max_occupants || 1),
    marketArea === "hanoi_central" ? 1 : 0,
    marketArea === "hanoi_suburban" ? 1 : 0,
    marketArea === "hcm_central" ? 1 : 0,
    marketArea === "hcm_outer" ? 1 : 0,
    furnitureLevel === "full" ? 1 : 0,
    furnitureLevel === "premium" ? 1 : 0,
    hasAir ? 1 : 0,
    hasBalcony ? 1 : 0,
    hasWaterHeater ? 1 : 0,
    toNumber(amenityCount),
  ];
}

function getFeatureStats(vectors) {
  const means = Array(aiFeatureNames.length).fill(0);
  const scales = Array(aiFeatureNames.length).fill(1);
  for (let column = 1; column < aiFeatureNames.length; column += 1) {
    means[column] = vectors.reduce((sum, vector) => sum + vector[column], 0) / vectors.length;
    const variance = vectors.reduce((sum, vector) => sum + (vector[column] - means[column]) ** 2, 0) / vectors.length;
    scales[column] = Math.sqrt(variance) || 1;
  }
  return { means, scales };
}

function standardizeVector(vector, means, scales) {
  return vector.map((value, index) => (index === 0 ? 1 : (value - means[index]) / scales[index]));
}

function solveLinearSystem(matrix, vector) {
  const size = vector.length;
  const augmented = matrix.map((row, index) => [...row, vector[index]]);
  for (let pivotIndex = 0; pivotIndex < size; pivotIndex += 1) {
    let maxRow = pivotIndex;
    for (let row = pivotIndex + 1; row < size; row += 1) {
      if (Math.abs(augmented[row][pivotIndex]) > Math.abs(augmented[maxRow][pivotIndex])) {
        maxRow = row;
      }
    }
    [augmented[pivotIndex], augmented[maxRow]] = [augmented[maxRow], augmented[pivotIndex]];
    const pivot = augmented[pivotIndex][pivotIndex] || 1e-12;
    for (let column = pivotIndex; column <= size; column += 1) {
      augmented[pivotIndex][column] /= pivot;
    }
    for (let row = 0; row < size; row += 1) {
      if (row === pivotIndex) continue;
      const factor = augmented[row][pivotIndex];
      for (let column = pivotIndex; column <= size; column += 1) {
        augmented[row][column] -= factor * augmented[pivotIndex][column];
      }
    }
  }
  return augmented.map((row) => row[size]);
}

function trainRidgeRegression(samples, lambda = 0.35) {
  const rawVectors = samples.map(sampleToFeatureVector);
  const targets = samples.map((sample) => toNumber(sample.observed_price));
  const { means, scales } = getFeatureStats(rawVectors);
  const vectors = rawVectors.map((vector) => standardizeVector(vector, means, scales));
  const size = aiFeatureNames.length;
  const xtx = Array.from({ length: size }, () => Array(size).fill(0));
  const xty = Array(size).fill(0);

  vectors.forEach((vector, rowIndex) => {
    for (let i = 0; i < size; i += 1) {
      xty[i] += vector[i] * targets[rowIndex];
      for (let j = 0; j < size; j += 1) {
        xtx[i][j] += vector[i] * vector[j];
      }
    }
  });

  for (let i = 1; i < size; i += 1) {
    xtx[i][i] += lambda;
  }

  const weights = solveLinearSystem(xtx, xty);
  const predictions = vectors.map((vector) => vector.reduce((sum, value, index) => sum + value * weights[index], 0));
  const errors = predictions.map((prediction, index) => prediction - targets[index]);
  const mae = errors.reduce((sum, error) => sum + Math.abs(error), 0) / errors.length;
  const rmse = Math.sqrt(errors.reduce((sum, error) => sum + error ** 2, 0) / errors.length);
  const targetMean = targets.reduce((sum, value) => sum + value, 0) / targets.length;
  const ssRes = errors.reduce((sum, error) => sum + error ** 2, 0);
  const ssTot = targets.reduce((sum, value) => sum + (value - targetMean) ** 2, 0) || 1;
  const r2 = 1 - ssRes / ssTot;

  return { weights, means, scales, mae, rmse, r2, trainingRows: samples.length };
}

function predictWithModel(model, input) {
  const weights = JSON.parse(model.weights_json);
  const means = JSON.parse(model.feature_means_json);
  const scales = JSON.parse(model.feature_scales_json);
  const rawVector = sampleToFeatureVector(input);
  const vector = standardizeVector(rawVector, means, scales);
  return {
    rawVector,
    vector,
    prediction: vector.reduce((sum, value, index) => sum + value * weights[index], 0),
    weights,
  };
}

function contributionFactor(label, contribution, predictedPrice) {
  const percentage = predictedPrice ? Math.round((contribution / predictedPrice) * 100) : 0;
  const sign = percentage >= 0 ? "+" : "";
  return { label, value: `${sign}${percentage}%` };
}

const ragStopWords = new Set([
  "a", "ai", "anh", "bao", "bi", "bo", "cac", "cai", "can", "cho", "co", "cua", "da", "dang", "de", "den", "di",
  "duoc", "em", "gi", "giup", "hay", "hoi", "khach", "khong", "la", "lam", "lay", "mot", "muon", "nao", "nay",
  "neu", "nguoi", "nhung", "noi", "o", "phai", "ra", "rang", "sao", "se", "tai", "tao", "thi", "thong", "tin",
  "toi", "tu", "van", "ve", "voi", "xin"
]);

const ragSynonyms = new Map([
  ["con", "trong"],
  ["rảnh", "trong"],
  ["ranh", "trong"],
  ["available", "trong"],
  ["empty", "trong"],
  ["thue", "thuê"],
  ["gia", "giá"],
  ["tien", "tiền"],
  ["dien", "điện"],
  ["nuoc", "nước"],
  ["hd", "hóađơn"],
  ["hoa", "hóađơn"],
  ["hoadon", "hóađơn"],
  ["ct", "hợpđồng"],
  ["hopdong", "hợpđồng"],
  ["phong", "phòng"],
  ["tiennghi", "tiệnnghi"],
  ["dichvu", "dịchvụ"],
]);

function normalizeRagText(value) {
  return String(value || "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "d")
    .toLowerCase();
}

function tokenizeRagText(value) {
  const normalized = normalizeRagText(value)
    .replace(/([a-z]+)(\d+)/g, "$1 $2")
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
  if (!normalized) return [];

  const rawTokens = normalized.split(/\s+/)
    .map((token) => ragSynonyms.get(token) || token)
    .filter((token) => token.length > 1 && !ragStopWords.has(token));
  const bigrams = [];
  for (let index = 0; index < rawTokens.length - 1; index += 1) {
    bigrams.push(`${rawTokens[index]}_${rawTokens[index + 1]}`);
  }
  return [...rawTokens, ...bigrams];
}

function seededHash(value) {
  let hash = 2166136261;
  for (let index = 0; index < value.length; index += 1) {
    hash ^= value.charCodeAt(index);
    hash = Math.imul(hash, 16777619);
  }
  return hash >>> 0;
}

function normalizeVector(vector) {
  const length = Math.sqrt(vector.reduce((sum, value) => sum + value ** 2, 0)) || 1;
  return vector.map((value) => value / length);
}

function tokenBaseVector(token, dimensions) {
  const vector = [];
  let seed = seededHash(token);
  for (let index = 0; index < dimensions; index += 1) {
    seed = (Math.imul(seed ^ (index + 31), 1103515245) + 12345) >>> 0;
    vector.push((seed / 0xffffffff) * 2 - 1);
  }
  return normalizeVector(vector);
}

function addVector(target, source, weight = 1) {
  for (let index = 0; index < target.length; index += 1) {
    target[index] += source[index] * weight;
  }
}

function buildWord2VecIndex(documents, queryTokens, dimensions = 48) {
  const tokenizedDocuments = documents.map((document) => ({
    ...document,
    tokens: tokenizeRagText(`${document.title} ${document.content}`),
  }));
  const vocabulary = new Set(queryTokens);
  tokenizedDocuments.forEach((document) => document.tokens.forEach((token) => vocabulary.add(token)));

  const baseVectors = new Map();
  vocabulary.forEach((token) => baseVectors.set(token, tokenBaseVector(token, dimensions)));

  const trainedVectors = new Map();
  vocabulary.forEach((token) => trainedVectors.set(token, [...baseVectors.get(token)]));

  tokenizedDocuments.forEach((document) => {
    document.tokens.forEach((token, index) => {
      const target = trainedVectors.get(token);
      const from = Math.max(0, index - 3);
      const to = Math.min(document.tokens.length - 1, index + 3);
      for (let cursor = from; cursor <= to; cursor += 1) {
        if (cursor === index) continue;
        const contextVector = baseVectors.get(document.tokens[cursor]);
        if (contextVector) addVector(target, contextVector, 0.18);
      }
    });
  });

  vocabulary.forEach((token) => trainedVectors.set(token, normalizeVector(trainedVectors.get(token))));
  return { documents: tokenizedDocuments, vectors: trainedVectors };
}

function averageTokenVector(tokens, vectors, dimensions = 48) {
  const vector = Array(dimensions).fill(0);
  let count = 0;
  tokens.forEach((token) => {
    const tokenVector = vectors.get(token);
    if (!tokenVector) return;
    addVector(vector, tokenVector);
    count += 1;
  });
  return count ? normalizeVector(vector) : vector;
}

function cosineSimilarity(a, b) {
  return a.reduce((sum, value, index) => sum + value * b[index], 0);
}

function tokenOverlapScore(queryTokens, documentTokens) {
  if (!queryTokens.length || !documentTokens.length) return 0;
  const documentSet = new Set(documentTokens);
  const matched = new Set(queryTokens.filter((token) => documentSet.has(token)));
  return matched.size / Math.max(1, new Set(queryTokens).size);
}

function rankRagDocuments(question, documents) {
  const queryTokens = tokenizeRagText(question);
  const index = buildWord2VecIndex(documents, queryTokens);
  const queryVector = averageTokenVector(queryTokens, index.vectors);
  return index.documents
    .map((document) => {
      const documentVector = averageTokenVector(document.tokens, index.vectors);
      const vectorScore = cosineSimilarity(queryVector, documentVector);
      const overlap = tokenOverlapScore(queryTokens, document.tokens);
      return {
        ...document,
        score: Number((vectorScore * 0.72 + overlap * 0.28).toFixed(4)),
        matchedTokens: queryTokens.filter((token) => document.tokens.includes(token)).slice(0, 8),
      };
    })
    .sort((a, b) => b.score - a.score);
}

function formatVnd(value) {
  return `${Math.round(Number(value || 0)).toLocaleString("vi-VN")}đ`;
}

function formatAmenityList(amenities = []) {
  if (!amenities.length) return "chưa khai báo tiện nghi";
  return amenities.map((amenity) => `${amenity.name} (${formatVnd(amenity.price)})`).join(", ");
}

function normalizeAmenityName(value) {
  return normalizeRagText(value).replace(/\s+/g, "");
}

function getRoomCodeFromQuestion(question) {
  const match = String(question || "").match(/\bP\d{2,4}\b/i);
  return match ? match[0].toUpperCase() : "";
}

function getRoomCodesFromQuestion(question) {
  return [...new Set((String(question || "").match(/\bP\d{2,4}\b/gi) || []).map((code) => code.toUpperCase()))];
}

function parsePriceLimit(question) {
  const normalized = normalizeRagText(question).replace(/,/g, ".");
  const millionMatch = normalized.match(/(?:duoi|toi da|nho hon|<=|khong qua|tam|khoang)\s*(\d+(?:\.\d+)?)\s*(?:trieu|tr)\b/);
  if (millionMatch) return Math.round(Number(millionMatch[1]) * 1000000);

  const plainMatch = normalized.match(/(?:duoi|toi da|nho hon|<=|khong qua)\s*(\d{6,9})\b/);
  if (plainMatch) return Number(plainMatch[1]);
  return null;
}

function parseAreaMinimum(question) {
  const normalized = normalizeRagText(question).replace(/,/g, ".");
  const areaMatch = normalized.match(/(?:tu|tren|lon hon|>=|rong)\s*(\d+(?:\.\d+)?)\s*(?:m2|met|m)\b/);
  return areaMatch ? Number(areaMatch[1]) : null;
}

function parseOccupantMinimum(question) {
  const normalized = normalizeRagText(question);
  const match = normalized.match(/(?:toi thieu|cho|o duoc)\s*(\d+)\s*(?:nguoi|ng)\b/);
  return match ? Number(match[1]) : null;
}

function detectStatusPreference(question) {
  const normalized = normalizeRagText(question);
  if (normalized.includes("bao tri") || normalized.includes("sua chua")) return "Bảo trì";
  if (normalized.includes("dang thue") || normalized.includes("co nguoi thue")) return "Đang thuê";
  if (normalized.includes("phong trong") || normalized.includes("dang trong") || normalized.includes("con phong") || normalized.includes("con trong")) return "Trống";
  return null;
}

function detectAmenityPreferences(question, amenities = []) {
  const normalized = normalizeRagText(question);
  const knownAmenities = new Map();
  amenities.forEach((amenity) => {
    knownAmenities.set(normalizeAmenityName(amenity.name), amenity.name);
  });

  const aliases = [
    { keys: ["dieu hoa", "may lanh", "air conditioner"], canonical: "Điều hòa" },
    { keys: ["nong lanh", "nuoc nong", "binh nong lanh"], canonical: "Nóng lạnh" },
    { keys: ["noi that", "noi that co ban", "giuong tu", "ban ghe"], canonical: "Nội thất cơ bản" },
  ];

  const requested = new Map();
  aliases.forEach((alias) => {
    if (alias.keys.some((key) => normalized.includes(key))) {
      const canonicalKey = normalizeAmenityName(alias.canonical);
      requested.set(knownAmenities.get(canonicalKey) || alias.canonical, true);
    }
  });

  amenities.forEach((amenity) => {
    if (normalized.includes(normalizeRagText(amenity.name))) requested.set(amenity.name, true);
  });

  const unsupported = [];
  [
    { key: "gac", label: "gác lửng" },
    { key: "cho de xe", label: "chỗ để xe" },
    { key: "wifi", label: "wifi" },
    { key: "ban cong", label: "ban công" },
    { key: "gan truong", label: "vị trí gần trường" },
    { key: "nuoi meo", label: "chính sách nuôi mèo/thú cưng" },
    { key: "thu cung", label: "chính sách nuôi mèo/thú cưng" },
  ].forEach((item) => {
    if (normalized.includes(item.key) && ![...knownAmenities.values()].some((name) => normalizeRagText(name).includes(item.key))) {
      unsupported.push(item.label);
    }
  });

  return { requested: [...requested.keys()], unsupported: [...new Set(unsupported)] };
}

function roomHasAmenity(room, amenityName) {
  const requested = normalizeAmenityName(amenityName);
  return (room.amenities || []).some((amenity) => normalizeAmenityName(amenity.name) === requested);
}

function roomMatchedReasons(room, request) {
  const reasons = [];
  if (request.status && room.status === request.status) reasons.push(`trạng thái ${room.status}`);
  if (request.maxPrice && room.rentPrice <= request.maxPrice) reasons.push(`giá ${formatVnd(room.rentPrice)} không vượt ${formatVnd(request.maxPrice)}`);
  if (request.minArea && room.area >= request.minArea) reasons.push(`diện tích ${room.area} m2 đạt yêu cầu`);
  const matchedAmenities = request.amenities.filter((amenity) => roomHasAmenity(room, amenity));
  if (matchedAmenities.length) reasons.push(`có ${matchedAmenities.join(", ")}`);
  if (!reasons.length) reasons.push("có dữ liệu gần với nhu cầu trong kho RAG");
  return reasons;
}

function scoreRoomForConsulting(room, request, matches = []) {
  let score = 0;
  const roomMatch = matches.find((match) => match.id === `room:${room.code}`);
  if (roomMatch) score += roomMatch.score;
  if (request.status && room.status === request.status) score += 0.8;
  if (request.status && room.status !== request.status) score -= 1.2;
  if (request.maxPrice) score += room.rentPrice <= request.maxPrice ? 0.9 : -1.4;
  if (request.minArea) score += room.area >= request.minArea ? 0.45 : -0.6;
  request.amenities.forEach((amenity) => {
    score += roomHasAmenity(room, amenity) ? 0.5 : -0.45;
  });
  if (request.preferCheap) score += Math.max(0, (5000000 - room.rentPrice) / 5000000) * 0.4;
  if (request.preferLarge) score += Math.min(room.area / 35, 1) * 0.35;
  return score;
}

function roomMatchesHardFilters(room, request) {
  if (request.status && room.status !== request.status) return false;
  if (request.maxPrice && room.rentPrice > request.maxPrice) return false;
  if (request.minArea && room.area < request.minArea) return false;
  if (request.amenities.some((amenity) => !roomHasAmenity(room, amenity))) return false;
  return true;
}

function isRoomConsultingQuestion(question) {
  const normalized = normalizeRagText(question);
  return (
    normalized.includes("tim phong") ||
    normalized.includes("tu van") ||
    normalized.includes("goi y phong") ||
    normalized.includes("phong nao phu hop") ||
    normalized.includes("phong nao tot") ||
    normalized.includes("phong nao re") ||
    normalized.includes("phong re") ||
    normalized.includes("duoi") ||
    normalized.includes("toi da") ||
    normalized.includes("dieu hoa") ||
    normalized.includes("may lanh") ||
    normalized.includes("noi that") ||
    normalized.includes("nong lanh")
  );
}

function buildRoomConsultingRequest(question, amenities) {
  const amenityInfo = detectAmenityPreferences(question, amenities);
  const normalized = normalizeRagText(question);
  return {
    maxPrice: parsePriceLimit(question),
    minArea: parseAreaMinimum(question),
    minOccupants: parseOccupantMinimum(question),
    status: detectStatusPreference(question) || (normalized.includes("tim phong") || normalized.includes("goi y phong") || normalized.includes("tu van phong") || normalized.includes("phong nao phu hop") ? "Trống" : null),
    amenities: amenityInfo.requested,
    unsupported: amenityInfo.unsupported,
    preferCheap: normalized.includes("re") || normalized.includes("tiet kiem") || normalized.includes("gia thap"),
    preferLarge: normalized.includes("rong") || normalized.includes("dien tich lon"),
  };
}

function compareRoomsAnswer(roomA, roomB) {
  const cheaper = roomA.rentPrice <= roomB.rentPrice ? roomA : roomB;
  const larger = roomA.area >= roomB.area ? roomA : roomB;
  const amenityA = (roomA.amenities || []).map((item) => item.name);
  const amenityB = (roomB.amenities || []).map((item) => item.name);
  const onlyA = amenityA.filter((name) => !amenityB.includes(name));
  const onlyB = amenityB.filter((name) => !amenityA.includes(name));
  return [
    `So sánh ${roomA.code} và ${roomB.code}:`,
    `- Giá thuê: ${roomA.code} ${formatVnd(roomA.rentPrice)}, ${roomB.code} ${formatVnd(roomB.rentPrice)}. Rẻ hơn: ${cheaper.code}.`,
    `- Diện tích: ${roomA.code} ${roomA.area} m2, ${roomB.code} ${roomB.area} m2. Rộng hơn: ${larger.code}.`,
    `- Trạng thái: ${roomA.code} ${roomA.status}, ${roomB.code} ${roomB.status}.`,
    `- Tiện nghi ${roomA.code}: ${formatAmenityList(roomA.amenities)}.`,
    `- Tiện nghi ${roomB.code}: ${formatAmenityList(roomB.amenities)}.`,
    onlyA.length ? `- ${roomA.code} có thêm: ${onlyA.join(", ")}.` : "",
    onlyB.length ? `- ${roomB.code} có thêm: ${onlyB.join(", ")}.` : "",
    `Kết luận: nếu ưu tiên chi phí chọn ${cheaper.code}; nếu ưu tiên diện tích chọn ${larger.code}. Nếu cần ở ngay, hãy ưu tiên phòng có trạng thái Trống.`,
  ].filter(Boolean).join("\n");
}

function buildRoomConsultingAnswer(question, rooms, amenities, matches = []) {
  const request = buildRoomConsultingRequest(question, amenities);
  const ranked = rooms
    .map((room) => ({ room, score: scoreRoomForConsulting(room, request, matches) }))
    .sort((a, b) => b.score - a.score);
  const exactMatches = ranked.filter(({ room }) => roomMatchesHardFilters(room, request));
  const strong = ranked.filter(({ score }) => score > -0.2).slice(0, 4);
  const candidates = exactMatches.length ? exactMatches.slice(0, 4) : (strong.length ? strong : ranked.slice(0, 3));

  const summary = [];
  if (request.status) summary.push(`trạng thái ${request.status}`);
  if (request.maxPrice) summary.push(`giá tối đa ${formatVnd(request.maxPrice)}`);
  if (request.minArea) summary.push(`diện tích từ ${request.minArea} m2`);
  if (request.amenities.length) summary.push(`tiện nghi ${request.amenities.join(", ")}`);

  const lines = [
    summary.length
      ? `Mình đã lọc và xếp hạng phòng theo: ${summary.join("; ")}.`
      : "Mình đã xếp hạng các phòng dựa trên dữ liệu giá, diện tích, trạng thái và tiện nghi.",
  ];

  if (request.unsupported.length) {
    lines.push(`Lưu ý: dữ liệu ORANGE hiện chưa có trường riêng cho ${request.unsupported.join(", ")}, nên chatbot không tự bịa các thông tin này.`);
  }

  if (!exactMatches.length && (request.status || request.maxPrice || request.minArea || request.amenities.length)) {
    lines.push("Hiện chưa có phòng nào khớp toàn bộ các điều kiện cứng; dưới đây là các phương án gần nhất để bạn cân nhắc.");
  }

  if (!candidates.length) {
    return `${lines.join("\n")}\nChưa tìm thấy phòng phù hợp. Bạn có thể nới ngân sách, bỏ bớt tiện nghi hoặc kiểm tra lại trạng thái phòng.`;
  }

  candidates.forEach(({ room, score }, index) => {
    lines.push(
      `${index + 1}. ${room.code}: ${formatVnd(room.rentPrice)}/tháng, ${room.area} m2, ${room.status}, tiện nghi: ${formatAmenityList(room.amenities)}. Lý do: ${roomMatchedReasons(room, request).join("; ")}.`
    );
  });

  const best = candidates[0].room;
  lines.push(`Gợi ý ưu tiên: ${best.code}, vì phù hợp nhất với các điều kiện chatbot đọc được từ câu hỏi và dữ liệu RAG hiện có.`);
  return lines.join("\n");
}

function pickTopSources(matches, question = "") {
  const normalizedQuestion = normalizeRagText(question);
  const roomCode = getRoomCodeFromQuestion(question);
  const scoredMatches = matches.map((match) => {
    let intentBoost = 0;
    const normalizedContent = normalizeRagText(`${match.title} ${match.content}`);
    if (roomCode && normalizedContent.includes(normalizeRagText(roomCode))) intentBoost += 0.4;
    if (normalizedQuestion.includes("phong") && match.type === "Phòng") intentBoost += 0.18;
    if (normalizedQuestion.includes("trong") && normalizedContent.includes("trang thai trong")) intentBoost += 0.25;
    if ((normalizedQuestion.includes("hoa don") || normalizedQuestion.includes("thanh toan")) && match.type === "Hóa đơn") intentBoost += 0.22;
    if ((normalizedQuestion.includes("hop dong") || normalizedQuestion.includes("gia han")) && match.type === "Hợp đồng") intentBoost += 0.22;
    if ((normalizedQuestion.includes("tien nghi") || normalizedQuestion.includes("dich vu")) && match.type === "Tiện nghi") intentBoost += 0.22;
    if ((normalizedQuestion.includes("tai khoan") || normalizedQuestion.includes("phan quyen") || normalizedQuestion.includes("quyen")) && ["Tài khoản", "Phân quyền"].includes(match.type)) intentBoost += 0.24;
    if ((normalizedQuestion.includes("thanh toan") || normalizedQuestion.includes("da tra")) && match.type === "Thanh toán") intentBoost += 0.24;
    if ((normalizedQuestion.includes("doanh thu") || normalizedQuestion.includes("bao cao")) && match.type === "Báo cáo") intentBoost += 0.24;
    if ((normalizedQuestion.includes("nguon") || normalizedQuestion.includes("du lieu")) && match.type === "Nguồn dữ liệu") intentBoost += 0.25;
    if ((normalizedQuestion.includes("mau huan luyen") || normalizedQuestion.includes("training") || normalizedQuestion.includes("model")) && ["Mẫu huấn luyện", "AI"].includes(match.type)) intentBoost += 0.22;
    if ((normalizedQuestion.includes("quy trinh") || normalizedQuestion.includes("chinh sach")) && ["Quy trình", "Chính sách"].includes(match.type)) intentBoost += 0.2;
    if ((normalizedQuestion.includes("google") || normalizedQuestion.includes("internet") || normalizedQuestion.includes("thi truong")) && ["Nguồn Google", "Thị trường"].includes(match.type)) intentBoost += 0.32;
    if ((normalizedQuestion.includes("ha noi") || normalizedQuestion.includes("hcm") || normalizedQuestion.includes("tp hcm")) && ["Nguồn Google", "Thị trường"].includes(match.type)) intentBoost += 0.22;
    if ((normalizedQuestion.includes("pccc") || normalizedQuestion.includes("phong chay") || normalizedQuestion.includes("an toan")) && ["An toàn", "Nguồn Google"].includes(match.type)) intentBoost += 0.3;
    if ((normalizedQuestion.includes("dat coc") || normalizedQuestion.includes("hop dong") || normalizedQuestion.includes("phap ly")) && ["Pháp lý", "Kinh nghiệm"].includes(match.type)) intentBoost += 0.24;
    if ((normalizedQuestion.includes("dien") || normalizedQuestion.includes("nuoc")) && ["Điện nước", "Nguồn Google"].includes(match.type)) intentBoost += 0.26;
    return { ...match, sourceScore: match.score + intentBoost };
  });

  return scoredMatches.sort((a, b) => b.sourceScore - a.sourceScore).slice(0, 8).map((match) => ({
    title: match.title,
    type: match.type,
    score: Number(Math.min(1, match.sourceScore).toFixed(4)),
    excerpt: match.content.length > 180 ? `${match.content.slice(0, 177)}...` : match.content,
  }));
}

const externalRagDocuments = [
  {
    id: "google:market:hanoi-rent-range",
    type: "Thị trường",
    title: "Google - mặt bằng giá phòng trọ Hà Nội",
    content: "Nguồn Batdongsan và Phongtro123 ghi nhận phòng trọ Hà Nội thường có dải giá rộng theo vị trí và tiện nghi. Phòng giá rẻ khoảng 1-3 triệu đồng/tháng; phòng tiện nghi đầy đủ khoảng 3-5 triệu đồng/tháng; phân khúc cao cấp có thể 5-10 triệu đồng/tháng. Khu Thanh Xuân, Hà Đông, Bắc Từ Liêm, Nam Từ Liêm thường được nhắc là lựa chọn hợp lý; Cầu Giấy, Hoàn Kiếm hoặc khu gần trường, bệnh viện, trung tâm thương mại thuận tiện hơn nhưng giá dễ cao hơn. Nguồn: https://batdongsan.com.vn/cho-thue-nha-tro-phong-tro-ha-noi và https://phongtro123.com/tinh-thanh/ha-noi.",
  },
  {
    id: "google:market:hanoi-student-season",
    type: "Thị trường",
    title: "Google - mùa nhập học làm tăng nhu cầu thuê trọ Hà Nội",
    content: "Nguồn báo Lao Động phản ánh mùa nhập học làm nhu cầu phòng trọ Hà Nội tăng, đặc biệt quanh khu đại học. Một số phòng khép kín khu Cầu Giấy được người thuê khảo sát ở mức khoảng 3,5 triệu đồng/phòng trở lên, chưa tính điện nước và dịch vụ. Khi chatbot tư vấn, nên nhắc người dùng kiểm tra tổng chi phí hàng tháng chứ không chỉ tiền thuê cơ bản. Nguồn: https://laodong.vn/bat-dong-san/gia-nha-tro-ha-noi-tang-manh-mua-nhap-hoc-sinh-vien-lao-dao-tim-cho-o-1573084.ldo.",
  },
  {
    id: "google:market:hcm-rent-range",
    type: "Thị trường",
    title: "Google - mặt bằng giá phòng trọ TP.HCM",
    content: "Nguồn Batdongsan và Phongtro123 cho thấy phòng trọ TP.HCM rất đa dạng theo quận, loại phòng và tiện nghi. Một số khu có phòng phổ biến quanh 3,8-4 triệu đồng/tháng; phòng dorm hoặc ở ghép có thể thấp hơn; phòng tiện nghi, vị trí trung tâm hoặc gần trường đại học thường cao hơn. Khi tư vấn phòng ở TP.HCM, chatbot nên phân biệt phòng riêng, dorm, phòng có máy lạnh, nội thất, phí giữ xe, phí dịch vụ và nước. Nguồn: https://batdongsan.com.vn/cho-thue-nha-tro-phong-tro-tp-hcm và https://phongtro123.com/tinh-thanh/ho-chi-minh.",
  },
  {
    id: "google:market:hcm-student-fees",
    type: "Thị trường",
    title: "Google - chi phí phụ khi thuê phòng sinh viên TP.HCM",
    content: "Nguồn Dân trí phản ánh một số phòng sinh viên TP.HCM có giá thuê cao và chưa bao gồm phí phụ. Ví dụ có nơi tính thêm phí giữ xe, phí dịch vụ, nước và điện theo kWh. Chatbot nên hỏi thêm điện, nước, gửi xe, internet, vệ sinh, thang máy, máy giặt và phí quản lý để ước lượng tổng chi phí ở thực tế. Nguồn: https://dantri.com.vn/giao-duc/gia-phong-tro-sinh-vien-leo-thang-tien-thue-bang-ca-thang-luong-cua-me-20250825104318243.htm.",
  },
  {
    id: "google:utility:electric-price-2025",
    type: "Điện nước",
    title: "Google - biểu giá điện sinh hoạt EVN",
    content: "Nguồn EVN và Thư viện Pháp luật dẫn Quyết định 1279/QĐ-BCT ngày 09/05/2025 về giá bán điện. Giá điện sinh hoạt bậc thang gồm các mức theo kWh; bậc 1 cho 0-50 kWh, bậc 2 cho 51-100 kWh, bậc 3 cho 101-200 kWh và các bậc cao hơn. Với nhà cho thuê dưới 12 tháng và chủ nhà không kê khai đủ số người sử dụng điện, có trường hợp áp dụng bậc 3 cho toàn bộ sản lượng công tơ. Nguồn: https://www.evn.com.vn/d/vi-VN/news/Bieu-gia-ban-le-dien-theo-Quyet-dinh-so-1279QD-BCT-ngay-0952025-cua-Bo-Cong-Thuong-60-28-502668 và https://thuvienphapluat.vn/van-ban/Thuong-mai/Quyet-dinh-1279-QD-BCT-2025-gia-ban-dien-656047.aspx.",
  },
  {
    id: "google:utility:hanoi-water-price",
    type: "Điện nước",
    title: "Google - tham khảo giá nước sinh hoạt Hà Nội",
    content: "Nguồn Cổng thông tin Chính phủ và LuatVietnam tổng hợp giá nước Hà Nội theo bậc sử dụng. Từ năm 2024, nhóm hộ dân cư thường tham khảo 10m3 đầu khoảng 8.500 đồng/m3, trên 10-20m3 khoảng 9.900 đồng/m3, trên 20-30m3 khoảng 16.000 đồng/m3 và bậc cao hơn có thể 27.000 đồng/m3, chưa tính các khoản theo quy định từng đơn vị cấp nước. Chatbot nên nói đây là dữ liệu tham khảo và cần đối chiếu hóa đơn/đơn vị cấp nước tại khu trọ. Nguồn: https://xaydungchinhsach.chinhphu.vn/ha-noi-chinh-thuc-tang-gia-nuoc-sach-119230710150335997.htm và https://luatvietnam.vn/linh-vuc-khac/gia-nuoc-sinh-hoat-883-96775-article.html.",
  },
  {
    id: "google:utility:hcm-water-price",
    type: "Điện nước",
    title: "Google - tham khảo giá nước sinh hoạt TP.HCM",
    content: "Nguồn Home Credit tổng hợp bảng giá nước sinh hoạt TP.HCM giai đoạn 2025-2026 theo định mức người/tháng. Hộ dân cư có bậc đến 4m3/người/tháng, bậc 4-6m3/người/tháng và bậc trên 6m3/người/tháng; giá sau thuế, phí cao hơn giá cơ bản. Khi chatbot tư vấn phòng TP.HCM, nên hỏi nước tính theo đầu người, theo phòng hay theo đồng hồ riêng. Nguồn: https://www.homecredit.vn/blog/cap-nhat-gia-nuoc-sinh-hoat-moi-nhat-101.",
  },
  {
    id: "google:legal:housing-law-rent",
    type: "Pháp lý",
    title: "Google - thỏa thuận thời hạn, giá thuê và hình thức trả tiền",
    content: "Nguồn Thư viện Pháp luật về Luật Nhà ở 2023 nêu bên cho thuê và bên thuê được thỏa thuận thời hạn thuê, giá thuê và hình thức trả tiền thuê nhà theo định kỳ hoặc trả một lần, trừ trường hợp Nhà nước có quy định riêng về giá thuê. Chatbot nên khuyến nghị ghi rõ giá thuê, chu kỳ đóng tiền, ngày đến hạn, tiền cọc, điều kiện hoàn cọc và chi phí phát sinh trong hợp đồng. Nguồn: https://thuvienphapluat.vn/chinh-sach-phap-luat-moi/vn/ho-tro-phap-luat/chinh-sach-moi/65584/04-quy-dinh-can-biet-ve-cho-thue-nha-o-theo-luat-nha-o-2023.",
  },
  {
    id: "google:legal:rental-contract-fields",
    type: "Pháp lý",
    title: "Google - thông tin nên có trong hợp đồng thuê nhà",
    content: "Nguồn EFY eContract và LuatVietnam gợi ý hợp đồng thuê nhà nên có thông tin bên thuê, bên cho thuê, căn cước hoặc giấy tờ định danh, địa chỉ, số điện thoại, thông tin tài sản thuê, thời hạn, giá thuê, phương thức thanh toán, tiền cọc, quyền nghĩa vụ, điều kiện chấm dứt, bàn giao và chữ ký. Chatbot có thể dùng nguồn này để nhắc người dùng kiểm tra hợp đồng trước khi nhận phòng. Nguồn: https://econtract.efy.com.vn/hddt/mau-hop-dong-cho-thue-nha-o.html và https://luatvietnam.vn/bieu-mau/mau-hop-dong-thue-nha-571-19399-article.html.",
  },
  {
    id: "google:experience:deposit-checklist",
    type: "Kinh nghiệm",
    title: "Google - lưu ý khi đặt cọc phòng trọ",
    content: "Nguồn Tromoi khuyến nghị trước khi đặt cọc cần tìm hiểu kỹ phòng, xác thực chính chủ hoặc người được ủy quyền, xem kỹ hợp đồng/biên nhận cọc, ghi lại hình ảnh hiện trạng phòng, điều kiện hoàn cọc và thời hạn giữ phòng. Chatbot nên nhắc người thuê không chuyển cọc khi chưa xem phòng hoặc chưa có thông tin chủ nhà rõ ràng. Nguồn: https://tromoi.com/blog/review/tien-coc-thue-phong-tro-la-gi-nhung-luu-y-khi-dat-coc-phong-tro-ban-nen-biet.",
  },
  {
    id: "google:experience:student-room-checklist",
    type: "Kinh nghiệm",
    title: "Google - kinh nghiệm tìm phòng trọ sinh viên",
    content: "Nguồn Trung tâm hỗ trợ sinh viên HaUI khuyến nghị người thuê xác định ngân sách sinh hoạt, loại phòng cần thuê, phòng khép kín hay không, có gác xép hay không, số người ở, vị trí đi học/đi làm và khảo sát giá theo từng loại phòng. Chatbot nên hỏi ngân sách tổng, số người ở, yêu cầu tiện nghi, thời gian di chuyển và mức ưu tiên an ninh trước khi gợi ý phòng. Nguồn: https://ssc.haui.edu.vn/vn/tin-tuc/nhung-luu-y-khi-tim-phong-tro/69556.",
  },
  {
    id: "google:safety:pccc-rental-house",
    type: "An toàn",
    title: "Google - PCCC đối với nhà trọ, nhà cho thuê",
    content: "Nguồn Kế toán Anpha tổng hợp các ngưỡng và yêu cầu PCCC cho nhà trọ, cơ sở lưu trú theo chiều cao, tầng và khối tích. Nhiều loại nhà trọ, nhà ngăn phòng cho thuê phải đáp ứng giải pháp PCCC, thoát nạn, thiết bị chữa cháy và điều kiện an toàn. Chatbot nên nhắc người thuê kiểm tra lối thoát hiểm, bình chữa cháy, nội quy PCCC, hệ thống điện, khóa cổng và đường thoát nạn trước khi thuê. Nguồn: https://ketoananpha.vn/quy-dinh-ve-phong-chay-chua-chay-doi-voi-nha-tro.html.",
  },
  {
    id: "google:safety:pccc-deadline-2025",
    type: "An toàn",
    title: "Google - cảnh báo cơ sở nhà trọ không đảm bảo PCCC",
    content: "Một số nguồn PCCC phản ánh sau mốc 30/03/2025, cơ sở nhà trọ, nhà ngăn phòng cho thuê không hoàn thành giải pháp an toàn PCCC có thể bị yêu cầu dừng hoạt động hoặc đình chỉ theo quy định áp dụng. Chatbot nên ưu tiên cảnh báo an toàn khi người dùng hỏi phòng giá rẻ nhưng thiếu lối thoát hiểm, điện quá tải hoặc không có thiết bị chữa cháy. Nguồn: https://vatlieutoancau.com/sau-3032025-nha-tro-dien-nao-phai-dung-hoat-dong và https://luaviettech.vn/tin-tuc/quy-dinh-ve-phong-chay-chua-chay-doi-voi-nha-tro-nha-ngan-phong-cho-thue.",
  },
  {
    id: "google:pricing:rent-decision-factors",
    type: "Nguồn Google",
    title: "Google - các yếu tố ảnh hưởng giá thuê phòng",
    content: "Từ dữ liệu tin đăng và kinh nghiệm thuê trọ, các yếu tố thường ảnh hưởng giá gồm vị trí, khoảng cách tới trường hoặc nơi làm, diện tích, phòng khép kín, gác lửng, điều hòa, nóng lạnh, ban công, nội thất, máy giặt, chỗ để xe, an ninh, giờ giấc, thang máy, internet và phí dịch vụ. Chatbot nên kết hợp dữ liệu nội bộ ORANGE với nguồn Google để giải thích vì sao một phòng có giá cao hoặc thấp hơn mặt bằng.",
  },
  {
    id: "google:pricing:total-monthly-cost",
    type: "Nguồn Google",
    title: "Google - tổng chi phí ở trọ hàng tháng",
    content: "Khi tư vấn thuê phòng, không nên chỉ nhìn tiền thuê. Tổng chi phí hàng tháng thường gồm tiền phòng, điện, nước, internet, gửi xe, vệ sinh, phí quản lý, tiền rác, dịch vụ chung, phí máy giặt hoặc chi phí đi lại. Chatbot nên hỏi cách tính điện nước theo đồng hồ riêng hay chia đầu người, đồng thời so sánh tổng chi phí với ngân sách người thuê.",
  },
  {
    id: "google:pricing:student-budget",
    type: "Nguồn Google",
    title: "Google - tư vấn ngân sách thuê trọ sinh viên",
    content: "Với sinh viên, nên đặt ngân sách thuê phòng dựa trên tổng tiền sinh hoạt hàng tháng và chi phí đi lại. Phòng rẻ nhưng xa trường có thể tăng chi phí xăng xe, thời gian và rủi ro an toàn. Chatbot nên gợi ý phòng vừa ngân sách, ưu tiên an ninh, thời gian di chuyển hợp lý và chi phí phụ minh bạch.",
  },
  {
    id: "google:operations:owner-rent-optimization",
    type: "Nguồn Google",
    title: "Google - tối ưu giá cho chủ trọ",
    content: "Khi tư vấn cho chủ trọ, chatbot nên so sánh giá phòng nội bộ với mặt bằng thị trường, tỷ lệ lấp đầy, thời gian trống phòng, tiện nghi và tình trạng phòng. Nếu phòng trống lâu, có thể giảm giá, miễn phí dịch vụ ngắn hạn hoặc nâng tiện nghi; nếu nhu cầu cao và phòng có vị trí tốt, có thể tăng giá nhưng cần minh bạch chi phí điện nước và hợp đồng.",
  },
  {
    id: "google:operations:tenant-screening",
    type: "Nguồn Google",
    title: "Google - thông tin nên thu thập khi nhận người thuê",
    content: "Khi nhận người thuê, chủ trọ nên lưu họ tên, số điện thoại, căn cước hoặc giấy tờ tùy thân theo quy định, người liên hệ khẩn cấp, số người ở, phương tiện gửi xe, ngày nhận phòng, tiền cọc và điều khoản nội quy. Chatbot có thể dùng dữ liệu này để nhắc nhân viên ORANGE nhập đủ thông tin người thuê trước khi tạo hợp đồng.",
  },
  {
    id: "google:operations:room-handover",
    type: "Nguồn Google",
    title: "Google - bàn giao phòng và ghi nhận hiện trạng",
    content: "Khi bàn giao phòng, nên lập biên bản hoặc ghi chú hiện trạng tường, sàn, cửa, khóa, thiết bị điện, điều hòa, nóng lạnh, công tơ điện nước, đồ nội thất và ảnh chụp kèm ngày bàn giao. Chatbot nên khuyến nghị ghi nhận hiện trạng để tránh tranh chấp khi hoàn cọc hoặc kết thúc hợp đồng.",
  },
  {
    id: "google:operations:maintenance-priority",
    type: "Nguồn Google",
    title: "Google - ưu tiên xử lý bảo trì phòng trọ",
    content: "Các sự cố ảnh hưởng an toàn như chập điện, rò nước gần ổ điện, khóa cửa hỏng, cháy nổ, trần tường nguy hiểm cần ưu tiên xử lý trước. Sự cố tiện nghi như điều hòa yếu, nóng lạnh, vòi nước, đèn, internet có thể xếp theo mức ảnh hưởng sinh hoạt. Chatbot nên phân loại bảo trì theo mức khẩn cấp, phòng bị ảnh hưởng và người phụ trách.",
  },
];

class MysqlStore {
  constructor(pool) {
    this.pool = pool;
    this.sessions = new Map();
  }

  async query(sql, params = []) {
    const [rows] = await this.pool.execute(sql, params);
    return rows;
  }

  async transaction(work) {
    const connection = await this.pool.getConnection();
    try {
      await connection.beginTransaction();
      const result = await work(connection);
      await connection.commit();
      return result;
    } catch (error) {
      await connection.rollback();
      throw error;
    } finally {
      connection.release();
    }
  }

  async nextCode(table, column, prefix) {
    const rows = await this.query(`SELECT ${column} AS code FROM ${table}`);
    return nextCodeFromRows(rows, "code", prefix);
  }

  async findRoleId(roleNameOrCode) {
    const rows = await this.query(
      "SELECT id FROM roles WHERE name = ? OR code = ? LIMIT 1",
      [roleNameOrCode, roleNameOrCode]
    );
    if (!rows.length) throw new Error("Vai trò không tồn tại");
    return rows[0].id;
  }

  async findOrCreateRoleId(roleNameOrCode) {
    const roleName = String(roleNameOrCode || "Người thuê").trim() || "Người thuê";
    const rows = await this.query(
      "SELECT id FROM roles WHERE name = ? OR code = ? LIMIT 1",
      [roleName, roleName]
    );
    if (rows.length) return rows[0].id;

    const roleCode = roleNameToCode(roleName);
    const sameCode = await this.query("SELECT id FROM roles WHERE code = ? LIMIT 1", [roleCode]);
    if (sameCode.length) return sameCode[0].id;

    await this.query(
      "INSERT INTO roles (code, name, description) VALUES (?, ?, ?)",
      [roleCode, roleName, "Vai trò được tạo từ màn hình cài đặt hệ thống"]
    );
    return this.findRoleId(roleName);
  }

  async resolveUserId(label, fallbackRoleCode = null) {
    if (!label) return null;
    const exact = await this.query("SELECT id FROM users WHERE full_name = ? LIMIT 1", [label]);
    if (exact.length) return exact[0].id;
    if (!fallbackRoleCode) return null;
    const rows = await this.query(
      `SELECT u.id
       FROM users u
       JOIN roles r ON r.id = u.role_id
       WHERE r.code = ?
       ORDER BY u.id
       LIMIT 1`,
      [fallbackRoleCode]
    );
    return rows[0]?.id || null;
  }

  async getPermissionsForUser(user) {
    if (user.permission_source === "custom") {
      const rows = await this.query(
        `SELECT p.code
         FROM user_permissions up
         JOIN permissions p ON p.id = up.permission_id
         WHERE up.user_id = ? AND up.granted = TRUE
         ORDER BY p.id`,
        [user.dbId]
      );
      return rows.map((row) => row.code);
    }

    if (user.roleCode === "admin") return ["*"];

    const rows = await this.query(
      `SELECT p.code
       FROM role_permissions rp
       JOIN permissions p ON p.id = rp.permission_id
       WHERE rp.role_id = ?
       ORDER BY p.id`,
      [user.roleId]
    );
    return rows.map((row) => row.code);
  }

  async toPublicUser(row) {
    const user = {
      dbId: row.id,
      id: row.user_code,
      fullName: row.full_name,
      citizenId: row.citizen_id || "",
      phone: row.phone || "",
      username: row.username,
      role: row.role_name,
      roleCode: row.role_code,
      roleId: row.role_id,
      permission_source: row.permission_source || "role",
    };
    user.permissions = await this.getPermissionsForUser(user);
    delete user.dbId;
    delete user.roleId;
    delete user.roleCode;
    delete user.permission_source;
    return user;
  }

  async getUserByUsername(username) {
    const rows = await this.query(
      `SELECT u.*, r.name AS role_name, r.code AS role_code
       FROM users u
       JOIN roles r ON r.id = u.role_id
       WHERE u.username = ? AND u.status = 'active'
       LIMIT 1`,
      [username]
    );
    return rows[0] || null;
  }

  async login(username, password) {
    const user = await this.getUserByUsername(username);
    if (!user) return null;
    if (!verifyPassword(password, user.password_hash)) return null;
    const publicUser = await this.toPublicUser(user);
    const token = cryptoRandomToken();
    this.sessions.set(token, publicUser.id);
    return { token, user: publicUser };
  }

  async getDefaultUsername() {
    const rows = await this.query(
      "SELECT username FROM users WHERE user_code = 'U001' AND status = 'active' LIMIT 1"
    );
    return rows[0]?.username || "";
  }

  async requireSystemManager(token) {
    const userCode = this.sessions.get(token);
    if (!userCode) {
      const error = new Error("Phiên đăng nhập đã hết hạn");
      error.statusCode = 401;
      throw error;
    }
    const rows = await this.query(
      `SELECT u.*, r.name AS role_name, r.code AS role_code
       FROM users u
       JOIN roles r ON r.id = u.role_id
       WHERE u.user_code = ? AND u.status = 'active'
       LIMIT 1`,
      [userCode]
    );
    if (!rows.length) {
      const error = new Error("Tài khoản không còn hoạt động");
      error.statusCode = 401;
      throw error;
    }
    const publicUser = await this.toPublicUser(rows[0]);
    if (!publicUser.permissions.includes("*") && !publicUser.permissions.includes("system:manage")) {
      const error = new Error("Bạn không có quyền quản trị hệ thống");
      error.statusCode = 403;
      throw error;
    }
    return publicUser;
  }

  async changeOwnPassword(token, currentPassword, newPassword) {
    const userCode = this.sessions.get(token);
    if (!userCode) {
      const error = new Error("Phiên đăng nhập đã hết hạn");
      error.statusCode = 401;
      throw error;
    }
    const rows = await this.query(
      "SELECT id, password_hash FROM users WHERE user_code = ? AND status = 'active' LIMIT 1",
      [userCode]
    );
    if (!rows.length || !verifyPassword(currentPassword, rows[0].password_hash)) {
      const error = new Error("Mật khẩu hiện tại không đúng");
      error.statusCode = 400;
      throw error;
    }
    if (!String(newPassword || "")) {
      const error = new Error("Mật khẩu mới không được để trống");
      error.statusCode = 400;
      throw error;
    }
    await this.query("UPDATE users SET password_hash = ? WHERE id = ?", [
      hashPassword(newPassword),
      rows[0].id,
    ]);
    return { ok: true };
  }

  async listRooms() {
    const rows = await this.query(
      `SELECT r.*,
              owner.full_name AS owner_name,
              manager.full_name AS manager_name
       FROM rooms r
       LEFT JOIN users owner ON owner.id = r.owner_user_id
       LEFT JOIN users manager ON manager.id = r.manager_user_id
       ORDER BY r.room_code`
    );
    const amenities = await this.query(
      `SELECT r.room_code, a.name, ra.price
       FROM room_amenities ra
       JOIN rooms r ON r.id = ra.room_id
       JOIN amenities a ON a.id = ra.amenity_id
       ORDER BY r.room_code, a.name`
    );
    const byRoom = new Map();
    amenities.forEach((row) => {
      if (!byRoom.has(row.room_code)) byRoom.set(row.room_code, []);
      byRoom.get(row.room_code).push({ name: row.name, price: toNumber(row.price) });
    });

    return rows.map((row) => ({
      code: row.room_code,
      area: toNumber(row.area_m2),
      amenities: byRoom.get(row.room_code) || [],
      status: roomStatusApi[row.status] || row.status,
      rentPrice: toNumber(row.rent_price),
      electricPrice: toNumber(row.electric_price),
      waterPrice: toNumber(row.water_price),
      owner: row.owner_name || "Chủ nhà trọ",
      manager: row.manager_name || "Nhân viên hệ thống",
      tenant: row.tenant_name || "",
      contractTermMonths: toNumber(row.contract_term_months),
    }));
  }

  async syncRoomAmenities(connection, roomId, amenities) {
    await connection.execute("DELETE FROM room_amenities WHERE room_id = ?", [roomId]);
    for (const amenity of amenities || []) {
      const name = String(amenity.name || "").trim();
      if (!name) continue;
      const price = toNumber(amenity.price);
      await connection.execute(
        `INSERT INTO amenities (name, default_price)
         VALUES (?, ?)
         ON DUPLICATE KEY UPDATE default_price = VALUES(default_price)`,
        [name, price]
      );
      const [amenityRows] = await connection.execute("SELECT id FROM amenities WHERE name = ?", [name]);
      await connection.execute(
        `INSERT INTO room_amenities (room_id, amenity_id, price)
         VALUES (?, ?, ?)
         ON DUPLICATE KEY UPDATE price = VALUES(price)`,
        [roomId, amenityRows[0].id, price]
      );
    }
  }

  async createRoom(body) {
    const roomCode = await this.transaction(async (connection) => {
      const ownerId = await this.resolveUserId(body.owner, "owner");
      const managerId = await this.resolveUserId(body.manager, "admin");
      const status = resolveRoomStatus(body);
      await connection.execute(
        `INSERT INTO rooms
          (room_code, area_m2, rent_price, electric_price, water_price, contract_term_months, owner_user_id, manager_user_id, tenant_name, status)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
        [
          body.code,
          toNumber(body.area),
          toNumber(body.rentPrice),
          toNumber(body.electricPrice),
          toNumber(body.waterPrice),
          toNumber(body.contractTermMonths || 12),
          ownerId,
          managerId,
          body.tenant || null,
          status,
        ]
      );
      const [rooms] = await connection.execute("SELECT id FROM rooms WHERE room_code = ?", [body.code]);
      await this.syncRoomAmenities(connection, rooms[0].id, body.amenities || []);
      return body.code;
    });
    return (await this.listRooms()).find((room) => room.code === roomCode);
  }

  async updateRoom(code, body) {
    const updatedCode = await this.transaction(async (connection) => {
      const [existing] = await connection.execute("SELECT id FROM rooms WHERE room_code = ?", [code]);
      if (!existing.length) return null;
      const ownerId = await this.resolveUserId(body.owner, "owner");
      const managerId = await this.resolveUserId(body.manager, "admin");
      const status = resolveRoomStatus(body);
      await connection.execute(
        `UPDATE rooms
         SET room_code = ?, area_m2 = ?, rent_price = ?, electric_price = ?, water_price = ?,
             contract_term_months = ?, owner_user_id = ?, manager_user_id = ?, tenant_name = ?, status = ?
         WHERE id = ?`,
        [
          body.code || code,
          toNumber(body.area),
          toNumber(body.rentPrice),
          toNumber(body.electricPrice),
          toNumber(body.waterPrice),
          toNumber(body.contractTermMonths || 12),
          ownerId,
          managerId,
          body.tenant || null,
          status,
          existing[0].id,
        ]
      );
      await this.syncRoomAmenities(connection, existing[0].id, body.amenities || []);
      return body.code || code;
    });
    if (!updatedCode) return null;
    return (await this.listRooms()).find((room) => room.code === updatedCode);
  }

  async deleteRoom(code) {
    return this.transaction(async (connection) => {
      const [rows] = await connection.execute("SELECT id FROM rooms WHERE room_code = ?", [code]);
      if (!rows.length) return null;
      const roomId = rows[0].id;
      const [invoiceRows] = await connection.execute("SELECT id FROM invoices WHERE room_id = ?", [roomId]);
      const invoiceIds = invoiceRows.map((row) => row.id);
      if (invoiceIds.length) {
        await connection.query("DELETE FROM payments WHERE invoice_id IN (?)", [invoiceIds]);
        await connection.query("DELETE FROM invoice_items WHERE invoice_id IN (?)", [invoiceIds]);
        await connection.query("DELETE FROM invoices WHERE id IN (?)", [invoiceIds]);
      }
      await connection.execute("DELETE FROM contracts WHERE room_id = ?", [roomId]);
      await connection.execute("UPDATE tenants SET current_room_id = NULL WHERE current_room_id = ?", [roomId]);
      await connection.execute("DELETE FROM room_amenities WHERE room_id = ?", [roomId]);
      await connection.execute("DELETE FROM rooms WHERE id = ?", [roomId]);
      return { code };
    });
  }

  async listTenants() {
    const rows = await this.query(
      `SELECT t.*, r.room_code
       FROM tenants t
       LEFT JOIN rooms r ON r.id = t.current_room_id
       ORDER BY t.tenant_code`
    );
    return rows.map((row) => ({
      id: row.tenant_code,
      fullName: row.full_name,
      phone: row.phone || "",
      roomCode: row.room_code || "",
      emergencyContact: row.emergency_contact || "",
    }));
  }

  async createTenant(body) {
    const tenantCode = await this.nextCode("tenants", "tenant_code", "T");
    const rooms = body.roomCode ? await this.query("SELECT id FROM rooms WHERE room_code = ?", [body.roomCode]) : [];
    await this.query(
      `INSERT INTO tenants (tenant_code, full_name, phone, emergency_contact, current_room_id)
       VALUES (?, ?, ?, ?, ?)`,
      [tenantCode, body.fullName, body.phone || "", body.emergencyContact || "", rooms[0]?.id || null]
    );
    return (await this.listTenants()).find((tenant) => tenant.id === tenantCode);
  }

  async assertRoomContractAvailable(connection, roomId, startDate, endDate, ignoreContractCode = null) {
    if (!startDate || !endDate) {
      const error = new Error("Ngày bắt đầu và ngày kết thúc hợp đồng là bắt buộc");
      error.statusCode = 400;
      throw error;
    }
    if (String(endDate) <= String(startDate)) {
      const error = new Error("Ngày kết thúc hợp đồng phải sau ngày bắt đầu");
      error.statusCode = 400;
      throw error;
    }

    const [overlaps] = await connection.execute(
      `SELECT c.contract_code, r.room_code, t.full_name, c.start_date, c.end_date, c.status
       FROM contracts c
       JOIN rooms r ON r.id = c.room_id
       JOIN tenants t ON t.id = c.tenant_id
       WHERE c.room_id = ?
         AND c.status <> 'cancelled'
         AND (? IS NULL OR c.contract_code <> ?)
         AND c.start_date <= ?
         AND c.end_date >= ?
       ORDER BY c.start_date DESC
       LIMIT 1`,
      [roomId, ignoreContractCode, ignoreContractCode, endDate, startDate]
    );

    if (overlaps.length) {
      const overlap = overlaps[0];
      const error = new Error(
        `Phòng ${overlap.room_code} đã có hợp đồng ${overlap.contract_code} của ${overlap.full_name} trong khoảng ${dateToIso(overlap.start_date)} - ${dateToIso(overlap.end_date)}`
      );
      error.statusCode = 400;
      throw error;
    }
  }

  async listContracts(history = false) {
    const rows = await this.query(
      `SELECT c.*, r.room_code, t.full_name
       FROM contracts c
       JOIN rooms r ON r.id = c.room_id
       JOIN tenants t ON t.id = c.tenant_id
       WHERE c.status ${history ? "= 'completed'" : "IN ('active', 'renewed')"}
       ORDER BY c.start_date DESC, c.id DESC`
    );
    return rows.map((row) => ({
      code: row.contract_code,
      roomCode: row.room_code,
      tenantName: row.full_name,
      startDate: dateToIso(row.start_date),
      endDate: dateToIso(row.end_date),
      deposit: toNumber(row.deposit_amount),
      rentPrice: toNumber(row.rent_price),
      status: contractStatusApi[row.status] || row.status,
    }));
  }

  async createContract(body) {
    const contractCode = await this.transaction(async (connection) => {
      const [rooms] = await connection.execute("SELECT id, rent_price FROM rooms WHERE room_code = ?", [body.roomCode]);
      if (!rooms.length) throw new Error("Phòng không tồn tại");
      await this.assertRoomContractAvailable(connection, rooms[0].id, body.startDate, body.endDate);
      let [tenants] = await connection.execute("SELECT id FROM tenants WHERE full_name = ? LIMIT 1", [body.tenantName]);
      if (!tenants.length) {
        const tenantCode = await this.nextCode("tenants", "tenant_code", "T");
        await connection.execute(
          "INSERT INTO tenants (tenant_code, full_name, current_room_id) VALUES (?, ?, ?)",
          [tenantCode, body.tenantName, rooms[0].id]
        );
        [tenants] = await connection.execute("SELECT id FROM tenants WHERE tenant_code = ?", [tenantCode]);
      }
      const contractCode = await this.nextCode("contracts", "contract_code", "CT-");
      await connection.execute(
        `INSERT INTO contracts
          (contract_code, room_id, tenant_id, start_date, end_date, deposit_amount, rent_price, status)
         VALUES (?, ?, ?, ?, ?, ?, ?, 'active')`,
        [
          contractCode,
          rooms[0].id,
          tenants[0].id,
          body.startDate,
          body.endDate,
          toNumber(body.deposit),
          toNumber(body.rentPrice || rooms[0].rent_price),
        ]
      );
      await connection.execute(
        "UPDATE rooms SET status = 'occupied', tenant_name = ? WHERE id = ?",
        [body.tenantName, rooms[0].id]
      );
      await connection.execute(
        "UPDATE tenants SET current_room_id = ? WHERE id = ?",
        [rooms[0].id, tenants[0].id]
      );
      return contractCode;
    });
    return (await this.listContracts(false)).find((contract) => contract.code === contractCode);
  }

  async renewContract(code, endDate) {
    await this.transaction(async (connection) => {
      const [contracts] = await connection.execute(
        "SELECT id, room_id, start_date, end_date FROM contracts WHERE contract_code = ?",
        [code]
      );
      if (!contracts.length) return null;
      const contract = contracts[0];
      const nextEndDate = endDate || dateToIso(contract.end_date);
      await this.assertRoomContractAvailable(connection, contract.room_id, dateToIso(contract.start_date), nextEndDate, code);
      await connection.execute(
        "UPDATE contracts SET end_date = COALESCE(?, end_date), status = 'renewed' WHERE contract_code = ?",
        [endDate || null, code]
      );
      return code;
    });
    return (await this.listContracts(false)).find((contract) => contract.code === code);
  }

  async terminateContract(code) {
    const completedCode = await this.transaction(async (connection) => {
      const [rows] = await connection.execute(
        `SELECT c.id, c.room_id
         FROM contracts c
         WHERE c.contract_code = ?`,
        [code]
      );
      if (!rows.length) return null;
      await connection.execute("UPDATE contracts SET status = 'completed' WHERE id = ?", [rows[0].id]);
      await connection.execute("UPDATE rooms SET status = 'empty', tenant_name = NULL WHERE id = ?", [rows[0].room_id]);
      return code;
    });
    if (!completedCode) return null;
    return (await this.listContracts(true)).find((contract) => contract.code === completedCode);
  }

  async listInvoices() {
    const rows = await this.query(
      `SELECT i.*, r.room_code, c.contract_code, t.full_name AS tenant_name
       FROM invoices i
       JOIN rooms r ON r.id = i.room_id
       JOIN contracts c ON c.id = i.contract_id
       JOIN tenants t ON t.id = i.tenant_id
       ORDER BY i.created_at DESC, i.id DESC`
    );
    return rows.map((row) => ({
      code: row.invoice_code,
      contractCode: row.contract_code,
      roomCode: row.room_code,
      tenantName: row.tenant_name,
      period: row.billing_period,
      rent: toNumber(row.rent_amount),
      utilities: toNumber(row.utility_amount),
      total: toNumber(row.total_amount),
      status: invoiceStatusApi[row.status] || row.status,
      paymentDate: paymentDateToApi(row.payment_date),
      paid: row.status === "paid",
    }));
  }

  async createInvoice(body) {
    const invoiceCode = await this.transaction(async (connection) => {
      const [contracts] = await connection.execute(
        `SELECT c.id, c.room_id, c.tenant_id, c.rent_price
         FROM contracts c
         JOIN rooms r ON r.id = c.room_id
         WHERE r.room_code = ? AND c.status IN ('active', 'renewed')
         ORDER BY c.id DESC
         LIMIT 1`,
        [body.roomCode]
      );
      if (!contracts.length) throw new Error("Không tìm thấy hợp đồng hiệu lực cho phòng");
      const contract = contracts[0];
      const [existing] = await connection.execute(
        "SELECT invoice_code FROM invoices WHERE contract_id = ? AND billing_period = ? LIMIT 1",
        [contract.id, body.period]
      );
      if (existing.length) {
        return existing[0].invoice_code;
      }
      const [countRows] = await connection.execute(
        "SELECT COUNT(*) AS count FROM invoices WHERE invoice_code LIKE ?",
        [`HD-${String(body.period || "").replace("-", "")}-%`]
      );
      const invoiceCode = nextInvoiceCode(body.period, Number(countRows[0].count) + 1);
      const rent = toNumber(body.rent || contract.rent_price);
      const utilities = toNumber(body.utilities);
      await connection.execute(
        `INSERT INTO invoices
          (invoice_code, contract_id, room_id, tenant_id, billing_period, rent_amount, utility_amount, total_amount, status)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending')`,
        [invoiceCode, contract.id, contract.room_id, contract.tenant_id, body.period, rent, utilities, rent + utilities]
      );
      const [invoiceRows] = await connection.execute("SELECT id FROM invoices WHERE invoice_code = ?", [invoiceCode]);
      await connection.execute(
        "INSERT INTO invoice_items (invoice_id, item_name, quantity, unit_price, amount) VALUES (?, 'Tiền thuê', 1, ?, ?)",
        [invoiceRows[0].id, rent, rent]
      );
      await connection.execute(
        "INSERT INTO invoice_items (invoice_id, item_name, quantity, unit_price, amount) VALUES (?, 'Điện nước và dịch vụ', 1, ?, ?)",
        [invoiceRows[0].id, utilities, utilities]
      );
      return invoiceCode;
    });
    return (await this.listInvoices()).find((invoice) => invoice.code === invoiceCode);
  }

  async confirmInvoicePayment(code) {
    const paidCode = await this.transaction(async (connection) => {
      const [rows] = await connection.execute("SELECT id, total_amount FROM invoices WHERE invoice_code = ?", [code]);
      if (!rows.length) return null;
      const paymentCode = await this.nextCode("payments", "payment_code", "PM-");
      await connection.execute(
        "UPDATE invoices SET status = 'paid', payment_date = CURRENT_DATE WHERE id = ?",
        [rows[0].id]
      );
      await connection.execute(
        `INSERT INTO payments (payment_code, invoice_id, amount, payment_date, method, note)
         VALUES (?, ?, ?, CURRENT_DATE, 'cash', 'Xác nhận thanh toán từ hệ thống')`,
        [paymentCode, rows[0].id, rows[0].total_amount]
      );
      return code;
    });
    if (!paidCode) return null;
    return (await this.listInvoices()).find((invoice) => invoice.code === paidCode);
  }

  async cancelInvoicePayment(code) {
    const updatedCode = await this.transaction(async (connection) => {
      const [rows] = await connection.execute("SELECT id FROM invoices WHERE invoice_code = ?", [code]);
      if (!rows.length) return null;
      await connection.execute("DELETE FROM payments WHERE invoice_id = ?", [rows[0].id]);
      await connection.execute(
        "UPDATE invoices SET status = 'pending', payment_date = NULL WHERE id = ?",
        [rows[0].id]
      );
      return code;
    });
    if (!updatedCode) return null;
    return (await this.listInvoices()).find((invoice) => invoice.code === updatedCode);
  }

  async listAccounts() {
    const rows = await this.query(
      `SELECT u.*, r.name AS role_name, r.code AS role_code
       FROM users u
       JOIN roles r ON r.id = u.role_id
       ORDER BY u.id`
    );
    return Promise.all(rows.map((row) => this.toPublicUser(row)));
  }

  async createAccount(body) {
    const roleName = String(body.role || "Người thuê").trim() || "Người thuê";
    if (!["Nhân viên quản trị", "Chủ trọ", "Người thuê"].includes(roleName)) {
      throw new Error("Chức vụ chỉ gồm: Nhân viên quản trị, Chủ trọ, Người thuê");
    }
    const roleId = await this.findRoleId(roleName);
    const userCode = await this.nextCode("users", "user_code", "U");
    try {
      await this.query(
        `INSERT INTO users
          (user_code, full_name, citizen_id, phone, username, password_hash, role_id, permission_source)
         VALUES (?, ?, ?, ?, ?, ?, ?, 'role')`,
        [
          userCode,
          body.fullName,
          String(body.citizenId || "").trim() || null,
          String(body.phone || "").trim(),
          String(body.username || "").trim() || `user${extractNumber(userCode)}`,
          hashPassword(body.password || "1"),
          roleId,
        ]
      );
    } catch (error) {
      if (error.code === "ER_DUP_ENTRY") {
        error.message = String(error.message).includes("uq_users_citizen_id")
          ? "Số căn cước công dân đã được sử dụng"
          : "Tên đăng nhập đã được sử dụng";
        error.statusCode = 409;
      }
      throw error;
    }
    return (await this.listAccounts()).find((account) => account.id === userCode);
  }

  async updateAccount(token, userCode, body) {
    await this.requireSystemManager(token);
    const fullName = String(body.fullName || "").trim();
    const username = String(body.username || "").trim();
    const citizenId = String(body.citizenId || "").trim();
    const phone = String(body.phone || "").trim();
    const roleName = String(body.role || "Người thuê").trim() || "Người thuê";
    if (!["Nhân viên quản trị", "Chủ trọ", "Người thuê"].includes(roleName)) {
      const error = new Error("Chức vụ chỉ gồm: Nhân viên quản trị, Chủ trọ, Người thuê");
      error.statusCode = 400;
      throw error;
    }
    if (!fullName) {
      const error = new Error("Họ và tên không được để trống");
      error.statusCode = 400;
      throw error;
    }
    if (!username) {
      const error = new Error("Tên đăng nhập không được để trống");
      error.statusCode = 400;
      throw error;
    }
    if (username.length > 80) {
      const error = new Error("Tên đăng nhập không được dài quá 80 ký tự");
      error.statusCode = 400;
      throw error;
    }
    const roleId = await this.findRoleId(roleName);
    try {
      const result = await this.query(
        `UPDATE users
         SET full_name = ?, citizen_id = ?, username = ?, phone = ?, role_id = ?
         WHERE user_code = ?`,
        [fullName, citizenId || null, username, phone, roleId, userCode]
      );
      if (!result.affectedRows) return null;
    } catch (error) {
      if (error.code === "ER_DUP_ENTRY") {
        error.message = String(error.message).includes("uq_users_citizen_id")
          ? "Số căn cước công dân đã được sử dụng"
          : "Tên đăng nhập đã được sử dụng";
        error.statusCode = 409;
      }
      throw error;
    }
    return (await this.listAccounts()).find((account) => account.id === userCode);
  }

  async deleteAccount(userCode) {
    const rows = await this.query("SELECT id FROM users WHERE user_code = ?", [userCode]);
    if (!rows.length) return null;
    await this.query("DELETE FROM users WHERE id = ?", [rows[0].id]);
    return { id: userCode };
  }

  async updateAccountPermissions(userCode, permissions) {
    const updatedCode = await this.transaction(async (connection) => {
      const [users] = await connection.execute("SELECT id FROM users WHERE user_code = ?", [userCode]);
      if (!users.length) return null;
      const userId = users[0].id;
      await connection.execute("UPDATE users SET permission_source = 'custom' WHERE id = ?", [userId]);
      await connection.execute("DELETE FROM user_permissions WHERE user_id = ?", [userId]);
      for (const code of permissions || []) {
        await connection.execute(
          `INSERT IGNORE INTO permissions (code, name, module_name)
           VALUES (?, ?, ?)`,
          [code, code, code.split(":")[0] || "custom"]
        );
        const [permissionRows] = await connection.execute("SELECT id FROM permissions WHERE code = ?", [code]);
        await connection.execute(
          "INSERT INTO user_permissions (user_id, permission_id, granted) VALUES (?, ?, TRUE)",
          [userId, permissionRows[0].id]
        );
      }
      return userCode;
    });
    if (!updatedCode) return null;
    return (await this.listAccounts()).find((account) => account.id === updatedCode);
  }

  async savePriceSuggestion(input, result) {
    const suggestionCode = await this.nextCode("price_suggestions", "suggestion_code", "AI-");
    await this.transaction(async (connection) => {
      await connection.execute(
        `INSERT INTO price_suggestions
          (suggestion_code, area_m2, floor_number, max_occupants, furniture_level, suggested_price, low_price, high_price, confidence_percent)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)`,
        [
          suggestionCode,
          toNumber(input.area),
          toNumber(input.floor),
          toNumber(input.maxOccupants || 1),
          input.furnitureLevel || "basic",
          result.suggestedPrice,
          result.low,
          result.high,
          result.confidence,
        ]
      );
      const [suggestionRows] = await connection.execute(
        "SELECT id FROM price_suggestions WHERE suggestion_code = ?",
        [suggestionCode]
      );
      for (const factor of result.factors || []) {
        await connection.execute(
          "INSERT INTO price_suggestion_factors (suggestion_id, factor_name, factor_value) VALUES (?, ?, ?)",
          [suggestionRows[0].id, factor.label, factor.value]
        );
      }
    });
  }

  async getActivePriceModel() {
    const rows = await this.query(
      `SELECT *
       FROM ai_price_models
       WHERE is_active = TRUE
       ORDER BY created_at DESC, id DESC
       LIMIT 1`
    );
    if (!rows.length) return null;
    const model = rows[0];
    return {
      code: model.model_code,
      algorithm: model.algorithm,
      trainingRows: Number(model.training_rows || 0),
      mae: toNumber(model.mae),
      rmse: toNumber(model.rmse),
      r2: Number(model.r2 || 0),
      createdAt: model.created_at,
      weights_json: model.weights_json,
      feature_means_json: model.feature_means_json,
      feature_scales_json: model.feature_scales_json,
    };
  }

  async getPriceModelSummary() {
    const model = await this.getActivePriceModel();
    const trainingRows = await this.query("SELECT COUNT(*) AS count FROM ai_price_training_samples");
    return {
      trained: Boolean(model),
      trainingSamples: Number(trainingRows[0].count || 0),
      model: model
        ? {
            code: model.code,
            algorithm: model.algorithm,
            trainingRows: model.trainingRows,
            mae: model.mae,
            rmse: model.rmse,
            r2: model.r2,
            createdAt: model.createdAt,
          }
        : null,
    };
  }

  async trainPriceModel() {
    const samples = await this.query(
      `SELECT *
       FROM ai_price_training_samples
       ORDER BY id`
    );
    if (samples.length < 8) {
      throw new Error("Cần ít nhất 8 mẫu dữ liệu để huấn luyện AI giá thuê");
    }

    const trained = trainRidgeRegression(samples);
    const modelCode = await this.nextCode("ai_price_models", "model_code", "PM-");
    await this.transaction(async (connection) => {
      await connection.execute("UPDATE ai_price_models SET is_active = FALSE WHERE is_active = TRUE");
      await connection.execute(
        `INSERT INTO ai_price_models
          (model_code, algorithm, feature_names_json, weights_json, feature_means_json, feature_scales_json, training_rows, mae, rmse, r2, is_active)
         VALUES (?, 'ridge_linear_regression', ?, ?, ?, ?, ?, ?, ?, ?, TRUE)`,
        [
          modelCode,
          JSON.stringify(aiFeatureNames),
          JSON.stringify(trained.weights),
          JSON.stringify(trained.means),
          JSON.stringify(trained.scales),
          trained.trainingRows,
          trained.mae,
          trained.rmse,
          trained.r2,
        ]
      );
    });

    return {
      code: modelCode,
      algorithm: "ridge_linear_regression",
      trainingRows: trained.trainingRows,
      mae: Math.round(trained.mae),
      rmse: Math.round(trained.rmse),
      r2: Number(trained.r2.toFixed(4)),
    };
  }

  async predictPrice(input, fallbackCalculator) {
    let model = await this.getActivePriceModel();
    if (!model) {
      try {
        await this.trainPriceModel();
        model = await this.getActivePriceModel();
      } catch {
        model = null;
      }
    }

    if (!model) {
      return { ...fallbackCalculator(input), source: "formula_fallback", model: null };
    }

    const prediction = predictWithModel(model, input);
    const suggestedPrice = Math.max(1000000, roundMoney(prediction.prediction));
    const spread = Math.max(150000, roundMoney(model.rmse || 180000));
    const confidence = Math.max(60, Math.min(94, Math.round(72 + model.r2 * 18 - (model.rmse / suggestedPrice) * 100)));
    const contributionByName = new Map();
    aiFeatureNames.forEach((name, index) => {
      contributionByName.set(name, prediction.vector[index] * prediction.weights[index]);
    });
    const amenitiesContribution =
      (contributionByName.get("has_air_conditioner") || 0) +
      (contributionByName.get("has_balcony") || 0) +
      (contributionByName.get("has_water_heater") || 0) +
      (contributionByName.get("amenity_count") || 0);
    const furnitureContribution =
      (contributionByName.get("furniture_full") || 0) +
      (contributionByName.get("furniture_premium") || 0);
    const marketContribution =
      (contributionByName.get("market_hanoi_central") || 0) +
      (contributionByName.get("market_hanoi_suburban") || 0) +
      (contributionByName.get("market_hcm_central") || 0) +
      (contributionByName.get("market_hcm_outer") || 0);
    const factors = [
      contributionFactor("Diện tích", contributionByName.get("area_m2") || 0, suggestedPrice),
      contributionFactor("Khu vực", marketContribution, suggestedPrice),
      contributionFactor("Tầng phòng", contributionByName.get("floor_number") || 0, suggestedPrice),
      contributionFactor("Số người tối đa", contributionByName.get("max_occupants") || 0, suggestedPrice),
      contributionFactor("Nội thất", furnitureContribution, suggestedPrice),
      contributionFactor("Tiện nghi", amenitiesContribution, suggestedPrice),
    ];

    return {
      suggestedPrice,
      low: Math.max(0, suggestedPrice - spread),
      high: suggestedPrice + spread,
      confidence,
      factors,
      source: "trained_model",
      model: {
        code: model.code,
        algorithm: model.algorithm,
        trainingRows: model.trainingRows,
        mae: Math.round(model.mae),
        rmse: Math.round(model.rmse),
        r2: Number(model.r2.toFixed(4)),
      },
    };
  }

  async buildRagKnowledgeBase() {
    const [rooms, tenants, activeContracts, completedContracts, invoices] = await Promise.all([
      this.listRooms(),
      this.listTenants(),
      this.listContracts(false),
      this.listContracts(true),
      this.listInvoices(),
    ]);

    let priceModel = null;
    try {
      priceModel = await this.getPriceModelSummary();
    } catch {
      priceModel = null;
    }

    const [
      amenities,
      payments,
      accounts,
      roles,
      permissions,
      rolePermissionRows,
      priceSuggestions,
      trainingSamples,
      systemSettings,
      revenue,
    ] = await Promise.all([
      this.query(
        `SELECT a.name,
                a.default_price,
                a.is_active,
                COUNT(ra.room_id) AS room_count,
                GROUP_CONCAT(r.room_code ORDER BY r.room_code SEPARATOR ', ') AS room_codes
         FROM amenities a
         LEFT JOIN room_amenities ra ON ra.amenity_id = a.id
         LEFT JOIN rooms r ON r.id = ra.room_id
         GROUP BY a.id
         ORDER BY a.name`
      ),
      this.query(
        `SELECT p.payment_code,
                p.amount,
                p.payment_date,
                p.method,
                p.note,
                i.invoice_code,
                i.billing_period,
                r.room_code,
                t.full_name AS tenant_name
         FROM payments p
         JOIN invoices i ON i.id = p.invoice_id
         JOIN rooms r ON r.id = i.room_id
         JOIN tenants t ON t.id = i.tenant_id
         ORDER BY p.payment_date DESC, p.id DESC
         LIMIT 40`
      ),
      this.listAccounts(),
      this.query("SELECT code, name, description FROM roles ORDER BY id"),
      this.query("SELECT code, name, module_name FROM permissions ORDER BY module_name, code"),
      this.query(
        `SELECT r.code AS role_code,
                r.name AS role_name,
                GROUP_CONCAT(p.code ORDER BY p.code SEPARATOR ', ') AS permission_codes
         FROM roles r
         LEFT JOIN role_permissions rp ON rp.role_id = r.id
         LEFT JOIN permissions p ON p.id = rp.permission_id
         GROUP BY r.id
         ORDER BY r.id`
      ),
      this.query(
        `SELECT ps.suggestion_code,
                r.room_code,
                ps.area_m2,
                ps.floor_number,
                ps.max_occupants,
                ps.furniture_level,
                ps.suggested_price,
                ps.low_price,
                ps.high_price,
                ps.confidence_percent,
                ps.accepted_price,
                ps.status,
                ps.created_at,
                GROUP_CONCAT(CONCAT(pf.factor_name, ': ', pf.factor_value) ORDER BY pf.id SEPARATOR '; ') AS factors
         FROM price_suggestions ps
         LEFT JOIN rooms r ON r.id = ps.room_id
         LEFT JOIN price_suggestion_factors pf ON pf.suggestion_id = ps.id
         GROUP BY ps.id
         ORDER BY ps.created_at DESC, ps.id DESC
         LIMIT 40`
      ),
      this.query(
        `SELECT sample_code,
                area_m2,
                floor_number,
                max_occupants,
                market_area,
                furniture_level,
                has_air_conditioner,
                has_balcony,
                has_water_heater,
                amenity_count,
                observed_price,
                source
         FROM ai_price_training_samples
         ORDER BY id DESC
         LIMIT 80`
      ),
      this.query("SELECT setting_key, setting_value, description FROM system_settings ORDER BY setting_key"),
      this.revenueReport(),
    ]);

    const documents = [];
    externalRagDocuments.forEach((document) => {
      documents.push(document);
    });

    rooms.forEach((room) => {
      documents.push({
        id: `room:${room.code}`,
        type: "Phòng",
        title: `Phòng ${room.code}`,
        content: [
          `Phòng ${room.code} có trạng thái ${room.status}.`,
          `Diện tích ${room.area} m2, giá thuê ${formatVnd(room.rentPrice)}.`,
          `Đơn giá điện ${formatVnd(room.electricPrice)}/kWh, đơn giá nước ${formatVnd(room.waterPrice)}/m3.`,
          `Thời hạn hợp đồng mặc định ${room.contractTermMonths} tháng.`,
          `Người thuê hiện tại: ${room.tenant || "chưa có người thuê"}.`,
          `Tiện nghi: ${formatAmenityList(room.amenities)}.`,
        ].join(" "),
      });
    });

    tenants.forEach((tenant) => {
      documents.push({
        id: `tenant:${tenant.id}`,
        type: "Người thuê",
        title: `Người thuê ${tenant.fullName}`,
        content: [
          `Người thuê ${tenant.fullName}, mã ${tenant.id}.`,
          `Số điện thoại ${tenant.phone || "chưa có"}.`,
          `Phòng đang thuê: ${tenant.roomCode || "chưa gán phòng"}.`,
          `Liên hệ khẩn cấp: ${tenant.emergencyContact || "chưa khai báo"}.`,
        ].join(" "),
      });
    });

    [...activeContracts, ...completedContracts].forEach((contract) => {
      documents.push({
        id: `contract:${contract.code}`,
        type: "Hợp đồng",
        title: `Hợp đồng ${contract.code}`,
        content: [
          `Hợp đồng ${contract.code} của phòng ${contract.roomCode}.`,
          `Người thuê ${contract.tenantName}.`,
          `Thời hạn từ ${contract.startDate} đến ${contract.endDate}.`,
          `Tiền cọc ${formatVnd(contract.deposit)}, giá thuê ${formatVnd(contract.rentPrice)}.`,
          `Trạng thái hợp đồng: ${contract.status}.`,
        ].join(" "),
      });
    });

    invoices.forEach((invoice) => {
      documents.push({
        id: `invoice:${invoice.code}`,
        type: "Hóa đơn",
        title: `Hóa đơn ${invoice.code}`,
        content: [
          `Hóa đơn ${invoice.code} kỳ ${invoice.period} của phòng ${invoice.roomCode}.`,
          `Người thuê ${invoice.tenantName}, hợp đồng ${invoice.contractCode}.`,
          `Tiền thuê ${formatVnd(invoice.rent)}, điện nước và dịch vụ ${formatVnd(invoice.utilities)}.`,
          `Tổng phải thu ${formatVnd(invoice.total)}.`,
          `Trạng thái hóa đơn: ${invoice.status}.`,
          `Ngày thanh toán: ${invoice.paymentDate || "chưa thanh toán"}.`,
        ].join(" "),
      });
    });

    amenities.forEach((amenity) => {
      documents.push({
        id: `amenity:${amenity.name}`,
        type: "Tiện nghi",
        title: `Tiện nghi ${amenity.name}`,
        content: [
          `Tiện nghi ${amenity.name} có giá mặc định ${formatVnd(amenity.default_price)}.`,
          `Trạng thái sử dụng: ${amenity.is_active ? "đang bật" : "đã tắt"}.`,
          `Đang được gán cho ${Number(amenity.room_count || 0)} phòng.`,
          `Các phòng có tiện nghi này: ${amenity.room_codes || "chưa có phòng nào"}.`,
        ].join(" "),
      });
    });

    payments.forEach((payment) => {
      documents.push({
        id: `payment:${payment.payment_code}`,
        type: "Thanh toán",
        title: `Thanh toán ${payment.payment_code}`,
        content: [
          `Phiếu thanh toán ${payment.payment_code} cho hóa đơn ${payment.invoice_code}, phòng ${payment.room_code}.`,
          `Người thuê ${payment.tenant_name}, kỳ hóa đơn ${payment.billing_period}.`,
          `Số tiền đã thanh toán ${formatVnd(payment.amount)} ngày ${dateToIso(payment.payment_date)}.`,
          `Phương thức ${payment.method}.`,
          `Ghi chú: ${payment.note || "không có ghi chú"}.`,
        ].join(" "),
      });
    });

    accounts.forEach((account) => {
      documents.push({
        id: `account:${account.id}`,
        type: "Tài khoản",
        title: `Tài khoản ${account.id}`,
        content: [
          `Tài khoản ${account.id} thuộc người dùng ${account.fullName}.`,
          `Tên đăng nhập ${account.username}, vai trò ${account.role}.`,
          `Số điện thoại ${account.phone || "chưa khai báo"}.`,
          `Nhóm quyền: ${account.permissions?.includes("*") ? "toàn quyền hệ thống" : (account.permissions || []).join(", ") || "chưa gán quyền"}.`,
        ].join(" "),
      });
    });

    roles.forEach((role) => {
      const permissionSummary = rolePermissionRows.find((row) => row.role_code === role.code);
      documents.push({
        id: `role:${role.code}`,
        type: "Phân quyền",
        title: `Vai trò ${role.name}`,
        content: [
          `Vai trò ${role.name}, mã ${role.code}.`,
          `Mô tả: ${role.description || "chưa có mô tả"}.`,
          `Các quyền theo vai trò: ${permissionSummary?.permission_codes || "chưa có quyền"}.`,
        ].join(" "),
      });
    });

    permissions.forEach((permission) => {
      documents.push({
        id: `permission:${permission.code}`,
        type: "Phân quyền",
        title: `Quyền ${permission.code}`,
        content: `Quyền ${permission.code} thuộc module ${permission.module_name}, tên quyền là ${permission.name}. Quyền này dùng để kiểm soát chức năng trong ORANGE.`,
      });
    });

    priceSuggestions.forEach((suggestion) => {
      documents.push({
        id: `price-suggestion:${suggestion.suggestion_code}`,
        type: "Gợi ý giá",
        title: `Gợi ý giá ${suggestion.suggestion_code}`,
        content: [
          `Gợi ý giá ${suggestion.suggestion_code} cho ${suggestion.room_code ? `phòng ${suggestion.room_code}` : "phòng chưa gán"}.`,
          `Diện tích ${toNumber(suggestion.area_m2)} m2, tầng ${suggestion.floor_number || "chưa khai báo"}, số người tối đa ${suggestion.max_occupants}.`,
          `Mức nội thất ${suggestion.furniture_level}.`,
          `Giá đề xuất ${formatVnd(suggestion.suggested_price)}, khoảng ${formatVnd(suggestion.low_price)} đến ${formatVnd(suggestion.high_price)}, độ tin cậy ${suggestion.confidence_percent}%.`,
          `Giá được duyệt: ${suggestion.accepted_price ? formatVnd(suggestion.accepted_price) : "chưa duyệt"}. Trạng thái ${suggestion.status}.`,
          `Yếu tố ảnh hưởng: ${suggestion.factors || "chưa lưu yếu tố"}.`,
        ].join(" "),
      });
    });

    trainingSamples.forEach((sample) => {
      documents.push({
        id: `training-sample:${sample.sample_code}`,
        type: "Mẫu huấn luyện",
        title: `Mẫu huấn luyện ${sample.sample_code}`,
        content: [
          `Mẫu huấn luyện AI giá thuê ${sample.sample_code}.`,
          `Diện tích ${toNumber(sample.area_m2)} m2, tầng ${sample.floor_number}, tối đa ${sample.max_occupants} người.`,
          `Khu vực ${sample.market_area}, nội thất ${sample.furniture_level}.`,
          `Điều hòa: ${sample.has_air_conditioner ? "có" : "không"}, ban công: ${sample.has_balcony ? "có" : "không"}, nóng lạnh: ${sample.has_water_heater ? "có" : "không"}, số tiện nghi ${sample.amenity_count}.`,
          `Giá quan sát ${formatVnd(sample.observed_price)}, nguồn mẫu ${sample.source}.`,
        ].join(" "),
      });
    });

    systemSettings.forEach((setting) => {
      documents.push({
        id: `setting:${setting.setting_key}`,
        type: "Cài đặt",
        title: `Cài đặt ${setting.setting_key}`,
        content: `Cài đặt hệ thống ${setting.setting_key} có giá trị ${setting.setting_value}. ${setting.description || "Không có mô tả bổ sung."}`,
      });
    });

    documents.push({
      id: "report:revenue-summary",
      type: "Báo cáo",
      title: "Báo cáo doanh thu tổng quan",
      content: [
        `Tổng doanh thu đã thanh toán ${formatVnd(revenue.totalRevenue)}.`,
        `Tổng công nợ hoặc khoản phải thu ${formatVnd(revenue.debt)}.`,
        `Tổng số phòng ${revenue.roomCount}, đang thuê ${revenue.occupied}.`,
        `Tỷ lệ lấp đầy ${revenue.occupancyRate}%.`,
      ].join(" "),
    });

    const sourceGroups = [
      `Phòng: ${rooms.length} tài liệu`,
      `Người thuê: ${tenants.length} tài liệu`,
      `Hợp đồng hiệu lực: ${activeContracts.length} tài liệu`,
      `Hợp đồng lịch sử: ${completedContracts.length} tài liệu`,
      `Hóa đơn: ${invoices.length} tài liệu`,
      `Tiện nghi: ${amenities.length} tài liệu`,
      `Thanh toán: ${payments.length} tài liệu`,
      `Tài khoản: ${accounts.length} tài liệu`,
      `Vai trò: ${roles.length} tài liệu`,
      `Quyền chức năng: ${permissions.length} tài liệu`,
      `Gợi ý giá AI: ${priceSuggestions.length} tài liệu`,
      `Mẫu huấn luyện AI: ${trainingSamples.length} tài liệu`,
      `Cài đặt hệ thống: ${systemSettings.length} tài liệu`,
      `Nguồn Google/Internet: ${externalRagDocuments.length} tài liệu`,
      "Báo cáo doanh thu: 1 tài liệu",
      "Quy trình và chính sách nghiệp vụ: 7 tài liệu",
    ];
    documents.push({
      id: "data-source:rag-catalog",
      type: "Nguồn dữ liệu",
      title: "Danh mục nguồn dữ liệu RAG",
      content: `Chatbot ORANGE đang dùng nhiều nguồn dữ liệu nội bộ để tư vấn: ${sourceGroups.join("; ")}. Các nguồn này được tách từ MySQL, chuyển thành tài liệu ngắn, vector hóa bằng Word2Vec nội bộ và xếp hạng bằng cosine similarity.`,
    });

    documents.push(
      {
        id: "process:rent-room",
        type: "Quy trình",
        title: "Quy trình cho thuê phòng",
        content: "Kiểm tra danh sách phòng trống, tiếp nhận thông tin khách thuê, xác minh giấy tờ, tạo hợp đồng với tiền cọc và ngày nhận phòng, cập nhật phòng sang đang thuê, tạo hóa đơn đầu tiên, theo dõi thanh toán định kỳ và xử lý gia hạn hoặc kết thúc hợp đồng.",
      },
      {
        id: "process:invoice-payment",
        type: "Quy trình",
        title: "Quy trình lập hóa đơn và thanh toán",
        content: "Chọn tháng cần lập hóa đơn, lấy hợp đồng đang hiệu lực, nhập chỉ số điện nước và phí phát sinh, hệ thống tính tổng tiền, lưu hóa đơn, theo dõi trạng thái chờ thanh toán hoặc đã thanh toán, khi xác nhận thanh toán thì lưu ngày thanh toán và cho phép in hóa đơn.",
      },
      {
        id: "process:room-management",
        type: "Quy trình",
        title: "Quy trình quản lý phòng",
        content: "Mỗi phòng trong ORANGE được quản lý theo mã phòng, diện tích, giá thuê, đơn giá điện nước, thời hạn hợp đồng, chủ trọ, nhân viên phụ trách, người thuê hiện tại, trạng thái và danh sách tiện nghi. Khi cập nhật phòng cần kiểm tra trùng mã, đồng bộ tiện nghi và cập nhật trạng thái trống, đang thuê hoặc bảo trì.",
      },
      {
        id: "process:tenant-management",
        type: "Quy trình",
        title: "Quy trình quản lý người thuê",
        content: "Người thuê được lưu theo mã, họ tên, số điện thoại, phòng đang thuê và liên hệ khẩn cấp. Khi tạo hợp đồng mới, hệ thống có thể gán người thuê vào phòng, cập nhật phòng hiện tại và dùng dữ liệu này để trả lời câu hỏi về khách thuê.",
      },
      {
        id: "policy:contract-overlap",
        type: "Chính sách",
        title: "Chính sách chống trùng hợp đồng",
        content: "Khi tạo hoặc gia hạn hợp đồng, ORANGE kiểm tra khoảng ngày bắt đầu và kết thúc để tránh một phòng có hai hợp đồng chồng lấn. Ngày kết thúc phải sau ngày bắt đầu; hợp đồng đã hủy không chặn hợp đồng mới.",
      },
      {
        id: "policy:invoice-payment",
        type: "Chính sách",
        title: "Chính sách hóa đơn và thanh toán",
        content: "Mỗi hợp đồng chỉ có một hóa đơn cho một kỳ tháng. Hóa đơn gồm tiền thuê, điện nước và dịch vụ. Khi xác nhận thanh toán, hệ thống tạo phiếu thanh toán, đổi trạng thái hóa đơn thành đã thanh toán và lưu ngày thanh toán.",
      },
      {
        id: "policy:account-permission",
        type: "Chính sách",
        title: "Chính sách tài khoản và phân quyền",
        content: "ORANGE phân quyền theo vai trò và quyền tùy chỉnh. Quản trị có toàn quyền; chủ trọ được quản lý vận hành, báo cáo và AI; người thuê được xem hợp đồng, hóa đơn, lịch sử thanh toán và dùng chatbot tư vấn dữ liệu.",
      },
      {
        id: "ai:price-model",
        type: "AI",
        title: "AI gợi ý giá thuê",
        content: priceModel?.trained
          ? `AI giá thuê đang dùng model ${priceModel.model.code}, thuật toán ${priceModel.model.algorithm}, huấn luyện từ ${priceModel.model.trainingRows} mẫu, sai số MAE khoảng ${formatVnd(priceModel.model.mae)}. Các đặc trưng gồm diện tích, tầng, số người tối đa, khu vực, mức nội thất và tiện nghi.`
          : "AI giá thuê có thể huấn luyện từ dữ liệu mẫu gồm diện tích, tầng, số người tối đa, khu vực, mức nội thất, tiện nghi và giá quan sát để đưa ra khoảng giá đề xuất.",
      },
      {
        id: "ai:rag-chatbot",
        type: "AI",
        title: "Chatbot tư vấn dữ liệu RAG Word2Vec",
        content: "Chatbot tư vấn dữ liệu dùng RAG: tạo kho tri thức từ phòng, người thuê, hợp đồng, hóa đơn và quy trình nghiệp vụ; câu hỏi được tách từ, biểu diễn bằng vector Word2Vec nội bộ, truy xuất tài liệu gần nhất bằng cosine similarity rồi sinh câu trả lời kèm nguồn dữ liệu.",
      }
    );

    return {
      documents,
      rooms,
      tenants,
      activeContracts,
      completedContracts,
      invoices,
      amenities,
      payments,
      accounts,
      roles,
      permissions,
      priceSuggestions,
      trainingSamples,
      systemSettings,
      externalRagDocuments,
      revenue,
      priceModel,
    };
  }

  buildRagAnswer(question, context, matches) {
    const normalizedQuestion = normalizeRagText(question);
    const questionWords = new Set(normalizedQuestion.split(/\s+/).filter(Boolean));
    const roomCode = getRoomCodeFromQuestion(question);
    const {
      rooms,
      tenants,
      activeContracts,
      completedContracts,
      invoices,
      amenities = [],
      payments = [],
      accounts = [],
      roles = [],
      permissions = [],
      priceSuggestions = [],
      trainingSamples = [],
      systemSettings = [],
      externalRagDocuments = [],
      revenue,
      priceModel,
    } = context;

    if (
      normalizedQuestion.includes("nguon du lieu") ||
      normalizedQuestion.includes("du lieu nao") ||
      normalizedQuestion.includes("chatbot dung nguon") ||
      normalizedQuestion.includes("chatbot lay du lieu")
    ) {
      return [
        "Chatbot ORANGE hiện truy hồi từ nhiều nguồn dữ liệu nội bộ:",
        `- Phòng: ${rooms.length} bản ghi; tiện nghi: ${amenities.length} bản ghi; người thuê: ${tenants.length} bản ghi.`,
        `- Hợp đồng hiệu lực: ${activeContracts.length}; hợp đồng lịch sử: ${completedContracts.length}; hóa đơn: ${invoices.length}; thanh toán: ${payments.length}.`,
        `- Tài khoản: ${accounts.length}; vai trò: ${roles.length}; quyền chức năng: ${permissions.length}; cài đặt hệ thống: ${systemSettings.length}.`,
        `- AI giá thuê: ${priceSuggestions.length} gợi ý giá, ${trainingSamples.length} mẫu huấn luyện và trạng thái model hiện tại.`,
        `- Nguồn Google/Internet: ${externalRagDocuments.length} tài liệu về giá thị trường, điện nước, hợp đồng, đặt cọc, PCCC và kinh nghiệm thuê trọ.`,
        "Các nguồn được chuyển thành tài liệu RAG, tách từ, biểu diễn bằng Word2Vec nội bộ và xếp hạng bằng cosine similarity.",
      ].join("\n");
    }

    if (
      normalizedQuestion.includes("google") ||
      normalizedQuestion.includes("internet") ||
      normalizedQuestion.includes("thi truong") ||
      normalizedQuestion.includes("mat bang") ||
      normalizedQuestion.includes("ha noi") ||
      normalizedQuestion.includes("hcm") ||
      normalizedQuestion.includes("tp hcm") ||
      normalizedQuestion.includes("pccc") ||
      normalizedQuestion.includes("phong chay")
    ) {
      const externalMatches = matches
        .filter((match) => ["Nguồn Google", "Thị trường", "Điện nước", "Pháp lý", "Kinh nghiệm", "An toàn"].includes(match.type))
        .slice(0, 5);
      if (externalMatches.length) {
        return [
          `Kho RAG đã nạp thêm ${externalRagDocuments.length} tài liệu Google/Internet để bổ sung dữ liệu nội bộ ORANGE.`,
          "Các nguồn phù hợp nhất với câu hỏi:",
          ...externalMatches.map((match) => `- ${match.title}: ${match.content}`),
          "Khi dùng dữ liệu thị trường, nên xem đây là tham khảo và đối chiếu lại tin đăng/hóa đơn/thỏa thuận thực tế trước khi chốt giá hoặc hợp đồng.",
        ].join("\n");
      }
    }

    const roomCodes = getRoomCodesFromQuestion(question);
    const compareIntent = normalizedQuestion.includes("so sanh") || normalizedQuestion.includes("khac nhau") || normalizedQuestion.includes("chon phong nao");
    if (compareIntent && roomCodes.length >= 2) {
      const selectedRooms = roomCodes
        .map((code) => rooms.find((item) => item.code.toUpperCase() === code))
        .filter(Boolean);
      if (selectedRooms.length >= 2) return compareRoomsAnswer(selectedRooms[0], selectedRooms[1]);
    }

    if (roomCode) {
      const room = rooms.find((item) => item.code.toUpperCase() === roomCode);
      if (room) {
        return [
          `Phòng ${room.code} đang ở trạng thái ${room.status}.`,
          `Diện tích ${room.area} m2, giá thuê ${formatVnd(room.rentPrice)}, điện ${formatVnd(room.electricPrice)}/kWh, nước ${formatVnd(room.waterPrice)}/m3.`,
          `Người thuê: ${room.tenant || "chưa có"}. Thời hạn hợp đồng: ${room.contractTermMonths} tháng.`,
          `Tiện nghi: ${formatAmenityList(room.amenities)}.`,
        ].join("\n");
      }
    }

    if (isRoomConsultingQuestion(question)) {
      return buildRoomConsultingAnswer(question, rooms, amenities, matches);
    }

    if (normalizedQuestion.includes("phong") && (normalizedQuestion.includes("trong") || normalizedQuestion.includes("con"))) {
      const emptyRooms = rooms.filter((room) => room.status === "Trống");
      if (!emptyRooms.length) return "Hiện chưa có phòng trống trong dữ liệu hệ thống.";
      return `Hiện có ${emptyRooms.length} phòng trống: ${emptyRooms.map((room) => `${room.code} (${room.area} m2, ${formatVnd(room.rentPrice)}, tiện nghi: ${formatAmenityList(room.amenities)})`).join("; ")}.`;
    }

    if (normalizedQuestion.includes("tien nghi") || normalizedQuestion.includes("dich vu")) {
      if (!amenities.length) return "Chưa có danh mục tiện nghi nào trong hệ thống.";
      return [
        `Hệ thống đang có ${amenities.length} tiện nghi/dịch vụ.`,
        ...amenities.slice(0, 8).map((amenity) => `- ${amenity.name}: giá mặc định ${formatVnd(amenity.default_price)}, đang gán cho ${Number(amenity.room_count || 0)} phòng (${amenity.room_codes || "chưa có phòng"}).`),
      ].join("\n");
    }

    if (normalizedQuestion.includes("hoa don") || normalizedQuestion.includes("hoadon") || normalizedQuestion.includes("thanh toan") || normalizedQuestion.includes("cong no")) {
      if (!invoices.length) return "Chưa có hóa đơn nào trong hệ thống.";
      const pending = invoices.filter((invoice) => !invoice.paid);
      if (normalizedQuestion.includes("da thanh toan") || normalizedQuestion.includes("phieu thanh toan") || normalizedQuestion.includes("lich su thanh toan")) {
        if (!payments.length) return "Chưa có phiếu thanh toán nào trong hệ thống.";
        return [
          `Hệ thống đang có ${payments.length} phiếu thanh toán gần nhất trong kho RAG.`,
          ...payments.slice(0, 6).map((payment) => `- ${payment.payment_code}: hóa đơn ${payment.invoice_code}, phòng ${payment.room_code}, người thuê ${payment.tenant_name}, số tiền ${formatVnd(payment.amount)}, ngày ${dateToIso(payment.payment_date)}, phương thức ${payment.method}.`),
        ].join("\n");
      }
      const lines = invoices.slice(0, 5).map((invoice) => `${invoice.code} phòng ${invoice.roomCode}: ${formatVnd(invoice.total)}, ${invoice.status}, ngày thanh toán ${invoice.paymentDate || "chưa có"}`);
      return [
        `Hệ thống đang có ${invoices.length} hóa đơn, trong đó ${pending.length} hóa đơn chưa hoàn tất thanh toán.`,
        ...lines.map((line) => `- ${line}`),
      ].join("\n");
    }

    if (normalizedQuestion.includes("hop dong") || normalizedQuestion.includes("gia han") || normalizedQuestion.includes("ket thuc")) {
      const lines = activeContracts.slice(0, 5).map((contract) => `${contract.code} phòng ${contract.roomCode}, người thuê ${contract.tenantName}, từ ${contract.startDate} đến ${contract.endDate}, trạng thái ${contract.status}`);
      const historyText = completedContracts.length ? ` Lịch sử đã có ${completedContracts.length} hợp đồng hoàn thành.` : "";
      return lines.length
        ? [`Đang có ${activeContracts.length} hợp đồng hiệu lực hoặc đã gia hạn.${historyText}`, ...lines.map((line) => `- ${line}`)].join("\n")
        : `Chưa có hợp đồng hiệu lực.${historyText}`;
    }

    if (normalizedQuestion.includes("nguoi thue") || normalizedQuestion.includes("khach thue")) {
      if (!tenants.length) return "Chưa có người thuê nào trong hệ thống.";
      return [
        `Danh sách đang có ${tenants.length} người thuê.`,
        ...tenants.slice(0, 6).map((tenant) => `- ${tenant.fullName}: phòng ${tenant.roomCode || "chưa gán"}, SĐT ${tenant.phone || "chưa có"}`),
      ].join("\n");
    }

    if (normalizedQuestion.includes("tai khoan") || normalizedQuestion.includes("phan quyen") || normalizedQuestion.includes("quyen")) {
      return [
        `Hệ thống đang có ${accounts.length} tài khoản, ${roles.length} vai trò và ${permissions.length} quyền chức năng.`,
        ...roles.map((role) => `- Vai trò ${role.name} (${role.code}): ${role.description || "chưa có mô tả"}.`),
        "Bạn có thể hỏi chi tiết theo vai trò, quyền hoặc tài khoản cụ thể để xem nguồn RAG liên quan.",
      ].join("\n");
    }

    if (normalizedQuestion.includes("doanh thu") || normalizedQuestion.includes("bao cao")) {
      return [
        `Doanh thu đã thanh toán hiện là ${formatVnd(revenue?.totalRevenue || 0)}.`,
        `Công nợ hoặc khoản phải thu hiện là ${formatVnd(revenue?.debt || 0)}.`,
        `Tỷ lệ lấp đầy ${revenue?.occupancyRate || 0}% với ${revenue?.occupied || 0}/${revenue?.roomCount || 0} phòng đang thuê.`,
      ].join("\n");
    }

    if (
      questionWords.has("gia") ||
      questionWords.has("ai") ||
      normalizedQuestion.includes("goi y") ||
      normalizedQuestion.includes("model") ||
      normalizedQuestion.includes("mau huan luyen")
    ) {
      const prices = rooms.map((room) => room.rentPrice).filter(Boolean);
      const min = Math.min(...prices);
      const max = Math.max(...prices);
      const avg = prices.reduce((sum, price) => sum + price, 0) / Math.max(1, prices.length);
      const modelText = priceModel?.trained
        ? `Model AI hiện tại là ${priceModel.model.code}, huấn luyện từ ${priceModel.model.trainingRows} mẫu, MAE ${formatVnd(priceModel.model.mae)}.`
        : "Model AI chưa được huấn luyện hoặc chưa đọc được trạng thái.";
      const suggestionText = priceSuggestions.length
        ? ` Kho RAG cũng có ${priceSuggestions.length} lịch sử gợi ý giá gần nhất và ${trainingSamples.length} mẫu huấn luyện AI.`
        : ` Kho RAG có ${trainingSamples.length} mẫu huấn luyện AI giá thuê.`;
      return `Giá thuê trong dữ liệu hiện dao động từ ${formatVnd(min)} đến ${formatVnd(max)}, trung bình khoảng ${formatVnd(avg)}. ${modelText}${suggestionText} Khi tư vấn giá nên so sánh diện tích, tầng, tiện nghi, tình trạng phòng và mặt bằng khu vực.`;
    }

    const usefulMatches = matches.filter((match) => match.score > 0.12).slice(0, 3);
    if (!usefulMatches.length) {
      return "Tôi chưa tìm thấy dữ liệu đủ gần với câu hỏi. Bạn có thể hỏi theo mã phòng như P101, trạng thái phòng trống, hóa đơn, hợp đồng, người thuê hoặc giá thuê AI.";
    }
    return [
      "Tôi tìm thấy các dữ liệu liên quan nhất:",
      ...usefulMatches.map((match) => `- ${match.title}: ${match.content}`),
    ].join("\n");
  }

  async answerRagChat(question) {
    const cleanQuestion = String(question || "").trim();
    if (!cleanQuestion) throw new Error("Câu hỏi chatbot là bắt buộc");

    const context = await this.buildRagKnowledgeBase();
    const matches = rankRagDocuments(cleanQuestion, context.documents);
    const answer = this.buildRagAnswer(cleanQuestion, context, matches);

    return {
      answer,
      sources: pickTopSources(matches, cleanQuestion),
      retrieval: {
        algorithm: "local_rag_word2vec",
        documentCount: context.documents.length,
        topScore: matches[0]?.score || 0,
      },
    };
  }

  async revenueReport() {
    const rows = await this.query(
      `SELECT
         COALESCE(SUM(CASE WHEN status = 'paid' THEN total_amount ELSE 0 END), 0) AS totalRevenue,
         COALESCE(SUM(CASE WHEN status <> 'paid' THEN total_amount ELSE 0 END), 0) AS debt
       FROM invoices`
    );
    const roomRows = await this.query(
      `SELECT
         COUNT(*) AS roomCount,
         SUM(CASE WHEN status = 'occupied' THEN 1 ELSE 0 END) AS occupied
       FROM rooms`
    );
    const roomCount = Number(roomRows[0].roomCount || 0);
    const occupied = Number(roomRows[0].occupied || 0);
    return {
      totalRevenue: toNumber(rows[0].totalRevenue),
      debt: toNumber(rows[0].debt),
      roomCount,
      occupied,
      occupancyRate: roomCount ? Math.round((occupied / roomCount) * 100) : 0,
    };
  }
}

function cryptoRandomToken() {
  return require("crypto").randomUUID();
}

async function createMysqlStore() {
  const pool = mysql.createPool(getDbConfig());
  await pool.query("SELECT 1");
  try {
    await pool.query(
      `UPDATE contracts duplicated
       JOIN (
         SELECT later.id
         FROM contracts earlier
         JOIN contracts later
           ON later.room_id = earlier.room_id
          AND later.id > earlier.id
          AND earlier.status <> 'cancelled'
          AND later.status <> 'cancelled'
          AND earlier.start_date <= later.end_date
          AND earlier.end_date >= later.start_date
       ) overlaps ON overlaps.id = duplicated.id
       SET duplicated.status = 'cancelled',
           duplicated.updated_at = CURRENT_TIMESTAMP`
    );
  } catch {
    // Database may not be initialized yet; setup scripts create the tables before normal use.
  }
  return new MysqlStore(pool);
}

module.exports = { createMysqlStore };
