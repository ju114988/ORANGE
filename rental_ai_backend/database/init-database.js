const fs = require("fs");
const path = require("path");
const mysql = require("mysql2/promise");
const { getDbConfig } = require("../config");
const { seedExpandedAiTraining } = require("./seed-expanded-ai-training");

function getAppVersion() {
  try {
    return require(path.resolve(__dirname, "..", "..", "package.json")).version;
  } catch {
    return "2.0.15";
  }
}

async function runSqlFile(connection, fileName) {
  const filePath = path.join(__dirname, fileName);
  const sql = fs.readFileSync(filePath, "utf8");
  await connection.query(sql);
}

async function main() {
  const config = getDbConfig();
  const connection = await mysql.createConnection({
    host: config.host,
    port: config.port,
    user: config.user,
    password: config.password,
    multipleStatements: true,
    dateStrings: true,
  });

  try {
    await runSqlFile(connection, "schema.mysql.sql");
    await runSqlFile(connection, "seed.mysql.sql");
    await connection.execute(
      "UPDATE orange_rental.users SET username = ? WHERE user_code = 'U001'",
      [`orange_${getAppVersion()}`]
    );
    await seedExpandedAiTraining(connection);
    console.log(`Database ${config.database} has been initialized.`);
  } finally {
    await connection.end();
  }
}

main().catch((error) => {
  console.error(error.message);
  process.exit(1);
});
