const mysql = require("mysql2/promise");
const { getDbConfig } = require("../config");

const markets = {
  hanoi_student: { base: 850000, area: 72000, central: 0.98 },
  hanoi_central: { base: 1750000, area: 118000, central: 1.12 },
  hanoi_suburban: { base: 650000, area: 56000, central: 0.86 },
  hcm_central: { base: 1650000, area: 112000, central: 1.1 },
  hcm_outer: { base: 800000, area: 68000, central: 0.92 },
};

const furnitureProfiles = {
  basic: { add: 0, amenities: 2 },
  full: { add: 420000, amenities: 4 },
  premium: { add: 850000, amenities: 6 },
};

const areaBuckets = [10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 34, 38, 42, 46, 50];
const floors = [1, 2, 3, 4, 5, 6];
const demandProfiles = [
  { label: "standard", multiplier: 1, add: 0 },
  { label: "good_access", multiplier: 1.06, add: 120000 },
  { label: "quiet_alley", multiplier: 0.95, add: -90000 },
  { label: "near_school", multiplier: 1.08, add: 160000 },
  { label: "older_building", multiplier: 0.9, add: -140000 },
];
const deterministicNoise = [-240000, -180000, -120000, -60000, 0, 70000, 140000, 210000, 280000];

function roundMoney(value) {
  return Math.round(value / 10000) * 10000;
}

function buildSamples() {
  const samples = [];
  let index = 1;

  for (const [marketArea, market] of Object.entries(markets)) {
    for (const [furnitureLevel, furniture] of Object.entries(furnitureProfiles)) {
      for (const area of areaBuckets) {
        for (const floor of floors) {
          for (const demand of demandProfiles) {
            const maxOccupants = area < 16 ? 1 : area < 24 ? 2 : area < 34 ? 3 : area < 44 ? 4 : 5;
            const hasAirConditioner = furnitureLevel !== "basic" || area >= 18 || demand.label === "near_school";
            const hasBalcony = furnitureLevel === "premium" || (area >= 22 && index % 2 === 0);
            const hasWaterHeater = furnitureLevel !== "basic" || area >= 16;
            const amenityCount = furniture.amenities
              + (hasAirConditioner ? 1 : 0)
              + (hasBalcony ? 1 : 0)
              + (hasWaterHeater ? 1 : 0)
              + (demand.label === "good_access" ? 1 : 0);

            const floorAdjustment = floor >= 5 ? -130000 : floor === 4 ? -70000 : floor === 1 ? 90000 : 0;
            const occupantAdjustment = maxOccupants * 95000;
            const amenityAdjustment = amenityCount * 58000;
            const noise = deterministicNoise[index % deterministicNoise.length];
            const observedPrice = roundMoney(
              (market.base + area * market.area + furniture.add + occupantAdjustment + amenityAdjustment + floorAdjustment + demand.add + noise)
              * market.central
              * demand.multiplier
            );

            samples.push([
              `TRX-${String(index).padStart(4, "0")}`,
              area,
              floor,
              maxOccupants,
              marketArea,
              furnitureLevel,
              hasAirConditioner ? 1 : 0,
              hasBalcony ? 1 : 0,
              hasWaterHeater ? 1 : 0,
              amenityCount,
              Math.max(800000, observedPrice),
              "large_training_demo_2026",
            ]);
            index += 1;
          }
        }
      }
    }
  }

  return samples;
}

async function seedExpandedAiTraining(connection) {
  const samples = buildSamples();
  await connection.query(
    `INSERT IGNORE INTO ai_price_training_samples
      (sample_code, area_m2, floor_number, max_occupants, market_area, furniture_level,
       has_air_conditioner, has_balcony, has_water_heater, amenity_count, observed_price, source)
     VALUES ?`,
    [samples]
  );
  return samples.length;
}

async function main() {
  const connection = await mysql.createConnection(getDbConfig());
  try {
    const total = await seedExpandedAiTraining(connection);
    const [[row]] = await connection.query("SELECT COUNT(*) AS count FROM ai_price_training_samples");
    console.log(`Expanded AI training seed prepared ${total} rows. Current training rows: ${row.count}.`);
  } finally {
    await connection.end();
  }
}

if (require.main === module) {
  main().catch((error) => {
    console.error(error.message);
    process.exit(1);
  });
}

module.exports = { seedExpandedAiTraining, buildSamples };
