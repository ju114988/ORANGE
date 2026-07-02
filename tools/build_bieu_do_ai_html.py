from collections import Counter, defaultdict
from datetime import date
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
from build_bao_cao_ai_goi_y_gia import (  # noqa: E402
    FEATURE_NAMES,
    format_money,
    parse_training_samples,
    predict,
    sample_to_feature_vector,
    standardize,
    train_ridge,
)


OUT = Path(r"D:\ORANGE\BIEU_DO_AI_GOI_GIA_ORANGE.html")


MARKET_LABELS = {
    "hanoi_student": "Hà Nội SV",
    "hanoi_central": "HN trung tâm",
    "hanoi_suburban": "HN ngoại thành",
    "hcm_central": "HCM trung tâm",
    "hcm_outer": "HCM ngoại vi",
}

MARKET_LONG = {
    "hanoi_student": "Hà Nội - khu sinh viên",
    "hanoi_central": "Hà Nội - trung tâm",
    "hanoi_suburban": "Hà Nội - ngoại thành",
    "hcm_central": "TP.HCM - trung tâm",
    "hcm_outer": "TP.HCM - ngoại vi",
}

FURNITURE_LABELS = {
    "basic": "Cơ bản",
    "full": "Đầy đủ",
    "premium": "Cao cấp",
}


def average(values):
    return sum(values) / len(values) if values else 0


def build_data():
    samples = parse_training_samples()
    trained = train_ridge(samples)
    example_input = {
        "area_m2": 22,
        "floor_number": 2,
        "max_occupants": 2,
        "market_area": "hanoi_student",
        "furniture_level": "full",
        "has_air_conditioner": True,
        "has_balcony": False,
        "has_water_heater": True,
        "amenity_count": 4,
    }
    example = predict(trained, example_input)

    by_market = defaultdict(list)
    by_furniture = defaultdict(list)
    by_area_band = defaultdict(list)
    for sample in samples:
        by_market[sample["market_area"]].append(sample)
        by_furniture[sample["furniture_level"]].append(sample)
        area = sample["area_m2"]
        if area <= 15:
            band = "10-15m2"
        elif area <= 20:
            band = "16-20m2"
        elif area <= 25:
            band = "21-25m2"
        elif area <= 30:
            band = "26-30m2"
        else:
            band = "Trên 30m2"
        by_area_band[band].append(sample)

    market_order = ["hanoi_student", "hanoi_suburban", "hanoi_central", "hcm_outer", "hcm_central"]
    market_data = []
    for code in market_order:
        rows = by_market[code]
        prices = [row["observed_price"] for row in rows]
        market_data.append(
            {
                "code": code,
                "label": MARKET_LABELS[code],
                "longLabel": MARKET_LONG[code],
                "count": len(rows),
                "min": min(prices),
                "avg": round(average(prices)),
                "max": max(prices),
            }
        )

    furniture_order = ["basic", "full", "premium"]
    furniture_data = []
    for code in furniture_order:
        rows = by_furniture[code]
        furniture_data.append(
            {
                "label": FURNITURE_LABELS[code],
                "count": len(rows),
                "avg": round(average([row["observed_price"] for row in rows])),
            }
        )

    source_counter = Counter("Nguồn web tham khảo" if sample["source"].startswith("web") else "Dữ liệu nội bộ/demo" for sample in samples)
    source_data = [{"label": label, "value": count} for label, count in source_counter.items()]

    area_order = ["10-15m2", "16-20m2", "21-25m2", "26-30m2", "Trên 30m2"]
    area_data = []
    for band in area_order:
        rows = by_area_band[band]
        area_data.append(
            {
                "label": band,
                "count": len(rows),
                "avg": round(average([row["observed_price"] for row in rows])),
            }
        )

    group_indexes = {
        "Diện tích": [1],
        "Tầng phòng": [2],
        "Số người tối đa": [3],
        "Khu vực": [4, 5, 6, 7],
        "Nội thất": [8, 9],
        "Tiện nghi": [10, 11, 12, 13],
    }
    raw_contributions = Counter()
    for sample in samples:
        vector = standardize(sample_to_feature_vector(sample), trained["means"], trained["scales"])
        contributions = [vector[index] * trained["weights"][index] for index in range(len(FEATURE_NAMES))]
        for label, indexes in group_indexes.items():
            raw_contributions[label] += abs(sum(contributions[index] for index in indexes))
    total_impact = sum(raw_contributions.values()) or 1
    feature_impact = [
        {"label": label, "value": round(raw_contributions[label] / total_impact * 100, 1)}
        for label in ["Khu vực", "Diện tích", "Nội thất", "Tiện nghi", "Số người tối đa", "Tầng phòng"]
    ]

    return {
        "generatedAt": date.today().strftime("%d/%m/%Y"),
        "summary": {
            "samples": len(samples),
            "mae": round(trained["mae"]),
            "rmse": round(trained["rmse"]),
            "r2": round(trained["r2"], 4),
            "minPrice": min(sample["observed_price"] for sample in samples),
            "maxPrice": max(sample["observed_price"] for sample in samples),
        },
        "marketData": market_data,
        "sourceData": source_data,
        "furnitureData": furniture_data,
        "areaData": area_data,
        "featureImpact": feature_impact,
        "modelMetrics": [
            {"label": "R2", "value": round(trained["r2"] * 100, 1), "suffix": "%"},
            {"label": "Độ tin cậy ví dụ", "value": example["confidence"], "suffix": "%"},
        ],
        "errorMetrics": [
            {"label": "MAE", "value": round(trained["mae"])},
            {"label": "RMSE", "value": round(trained["rmse"])},
        ],
        "example": {
            "input": "22m2, tầng 2, 2 người, Hà Nội khu sinh viên, nội thất đầy đủ",
            "suggested": example["suggested"],
            "low": example["low"],
            "high": example["high"],
            "confidence": example["confidence"],
        },
        "moneyText": {
            "mae": format_money(trained["mae"]),
            "rmse": format_money(trained["rmse"]),
            "exampleSuggested": format_money(example["suggested"]),
            "exampleRange": f"{format_money(example['low'])} - {format_money(example['high'])}",
        },
    }


HTML_TEMPLATE = r"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Biểu đồ báo cáo AI gợi ý giá thuê - ORANGE</title>
  <style>
    :root {
      --bg: #eef3f8;
      --panel: #ffffff;
      --ink: #172033;
      --muted: #5b677a;
      --line: #d5deea;
      --blue: #2563eb;
      --cyan: #0891b2;
      --green: #059669;
      --amber: #d97706;
      --red: #dc2626;
      --violet: #7c3aed;
      --slate: #475569;
    }

    * { box-sizing: border-box; }

    body {
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: Arial, Helvetica, sans-serif;
      font-size: 15px;
      line-height: 1.45;
    }

    .page {
      max-width: 1180px;
      margin: 0 auto;
      padding: 24px;
    }

    header {
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 18px;
      align-items: end;
      padding: 20px 0 18px;
      border-bottom: 1px solid var(--line);
      margin-bottom: 18px;
    }

    h1, h2, h3, p { margin: 0; }

    h1 {
      font-size: 28px;
      line-height: 1.15;
      color: var(--ink);
      letter-spacing: 0;
    }

    h2 {
      font-size: 18px;
      margin-bottom: 4px;
      letter-spacing: 0;
    }

    h3 {
      font-size: 15px;
      color: var(--muted);
      font-weight: 700;
      margin-bottom: 8px;
      letter-spacing: 0;
    }

    .subtitle {
      color: var(--muted);
      margin-top: 8px;
      max-width: 780px;
    }

    .badge {
      border: 1px solid var(--line);
      background: #fff;
      border-radius: 8px;
      padding: 10px 12px;
      color: var(--muted);
      font-weight: 700;
      white-space: nowrap;
    }

    .stats {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 12px;
      margin-bottom: 16px;
    }

    .metric, .panel {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: 0 12px 28px rgba(15, 23, 42, 0.06);
    }

    .metric {
      padding: 16px;
      min-height: 96px;
    }

    .metric span {
      display: block;
      color: var(--muted);
      font-weight: 700;
      margin-bottom: 6px;
    }

    .metric strong {
      display: block;
      font-size: 24px;
      line-height: 1.1;
      color: var(--ink);
    }

    .metric small {
      display: block;
      margin-top: 8px;
      color: var(--muted);
    }

    .grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 14px;
      align-items: start;
    }

    .panel {
      padding: 16px;
      overflow: hidden;
    }

    .panel.wide {
      grid-column: 1 / -1;
    }

    .note {
      color: var(--muted);
      margin-bottom: 12px;
    }

    .chart {
      width: 100%;
      min-height: 280px;
      border: 1px solid #e5ebf3;
      border-radius: 8px;
      background: #fbfdff;
    }

    svg {
      display: block;
      width: 100%;
      height: auto;
    }

    .legend {
      display: flex;
      flex-wrap: wrap;
      gap: 10px 16px;
      margin-top: 12px;
      color: var(--muted);
      font-weight: 700;
    }

    .legend span {
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }

    .dot {
      width: 10px;
      height: 10px;
      border-radius: 50%;
      display: inline-block;
    }

    .two-col {
      display: grid;
      grid-template-columns: 260px 1fr;
      gap: 18px;
      align-items: center;
      min-height: 280px;
    }

    .donut {
      --web: 70%;
      width: 220px;
      height: 220px;
      border-radius: 50%;
      background: conic-gradient(var(--blue) 0 var(--web), var(--green) var(--web) 100%);
      position: relative;
      margin: auto;
    }

    .donut::after {
      content: "";
      position: absolute;
      inset: 48px;
      border-radius: 50%;
      background: #fbfdff;
      border: 1px solid #e5ebf3;
    }

    .donut-label {
      position: absolute;
      inset: 0;
      display: grid;
      place-items: center;
      text-align: center;
      z-index: 1;
      font-weight: 800;
      color: var(--ink);
    }

    .donut-label small {
      display: block;
      color: var(--muted);
      font-size: 12px;
      font-weight: 700;
      margin-top: 4px;
    }

    .table-like {
      display: grid;
      gap: 8px;
    }

    .row {
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 8px;
      align-items: center;
      padding: 8px 0;
      border-bottom: 1px solid #e5ebf3;
    }

    .row:last-child { border-bottom: 0; }

    .row b { color: var(--ink); }
    .row span { color: var(--muted); }

    .flow {
      display: grid;
      grid-template-columns: repeat(7, minmax(110px, 1fr));
      gap: 10px;
      align-items: stretch;
      overflow-x: auto;
      padding-bottom: 4px;
    }

    .step {
      border: 1px solid var(--line);
      background: #fbfdff;
      border-radius: 8px;
      padding: 12px;
      min-height: 104px;
      position: relative;
    }

    .step::after {
      content: ">";
      position: absolute;
      right: -9px;
      top: 40%;
      color: var(--muted);
      font-weight: 800;
    }

    .step:last-child::after { display: none; }

    .step b {
      display: block;
      color: var(--blue);
      margin-bottom: 6px;
    }

    .step span {
      display: block;
      color: var(--muted);
      font-size: 13px;
    }

    .callout {
      border-left: 4px solid var(--blue);
      background: #f8fbff;
      padding: 12px 14px;
      border-radius: 8px;
      color: var(--muted);
      margin-top: 12px;
    }

    .footer {
      color: var(--muted);
      margin-top: 18px;
      padding: 14px 0 4px;
      border-top: 1px solid var(--line);
      font-size: 13px;
    }

    @media (max-width: 900px) {
      .page { padding: 14px; }
      header, .grid, .two-col { grid-template-columns: 1fr; }
      .stats { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .badge { white-space: normal; }
      .flow { grid-template-columns: repeat(7, 160px); }
    }

    @media print {
      body { background: #fff; }
      .page { max-width: none; padding: 0; }
      .panel, .metric { break-inside: avoid; box-shadow: none; }
    }
  </style>
</head>
<body>
  <div class="page">
    <header>
      <div>
        <h1>Biểu đồ báo cáo AI gợi ý giá thuê - ORANGE</h1>
        <p class="subtitle">Các biểu đồ nên chèn vào phần AI của báo cáo: dữ liệu huấn luyện, nguồn dữ liệu, đặc trưng đầu vào, kết quả mô hình, ví dụ dự đoán và quy trình xử lý.</p>
      </div>
      <div class="badge" id="generatedAt"></div>
    </header>

    <section class="stats">
      <article class="metric"><span>Số mẫu huấn luyện</span><strong id="sampleCount"></strong><small>TR-0001 đến TR-0080</small></article>
      <article class="metric"><span>MAE</span><strong id="maeText"></strong><small>Sai số tuyệt đối trung bình</small></article>
      <article class="metric"><span>RMSE</span><strong id="rmseText"></strong><small>Dùng để tạo khoảng giá</small></article>
      <article class="metric"><span>R2</span><strong id="r2Text"></strong><small>Mức giải thích biến thiên giá</small></article>
    </section>

    <main class="grid">
      <section class="panel">
        <h2>1. Phân bố mẫu huấn luyện theo khu vực</h2>
        <p class="note">Dùng cho mục AI.2 - Dữ liệu huấn luyện.</p>
        <div class="chart" id="marketCountChart"></div>
      </section>

      <section class="panel">
        <h2>2. Giá thuê trung bình theo khu vực</h2>
        <p class="note">Cho thấy mặt bằng giá giữa các vùng trong tập dữ liệu.</p>
        <div class="chart" id="marketAvgChart"></div>
      </section>

      <section class="panel">
        <h2>3. Khoảng giá thấp - cao theo khu vực</h2>
        <p class="note">Dùng để minh họa độ dao động giá trong từng thị trường.</p>
        <div class="chart" id="marketRangeChart"></div>
      </section>

      <section class="panel">
        <h2>4. Cơ cấu nguồn dữ liệu huấn luyện</h2>
        <p class="note">Phân biệt dữ liệu nội bộ/demo và nguồn web tham khảo.</p>
        <div class="two-col">
          <div class="donut" id="sourceDonut"><div class="donut-label" id="sourceDonutLabel"></div></div>
          <div>
            <div class="table-like" id="sourceRows"></div>
            <div class="legend">
              <span><i class="dot" style="background:var(--blue)"></i>Nguồn web tham khảo</span>
              <span><i class="dot" style="background:var(--green)"></i>Dữ liệu nội bộ/demo</span>
            </div>
          </div>
        </div>
      </section>

      <section class="panel">
        <h2>5. Mức nội thất và giá thuê trung bình</h2>
        <p class="note">Dùng cho mục AI.3 - Thiết kế đặc trưng đầu vào.</p>
        <div class="chart" id="furnitureChart"></div>
      </section>

      <section class="panel">
        <h2>6. Mẫu dữ liệu theo diện tích phòng</h2>
        <p class="note">Giúp giải thích vì sao diện tích là đặc trưng quan trọng.</p>
        <div class="chart" id="areaChart"></div>
      </section>

      <section class="panel wide">
        <h2>7. Mức ảnh hưởng tương đối của nhóm đặc trưng</h2>
        <p class="note">Tính từ đóng góp tuyệt đối trung bình của các nhóm đặc trưng trong mô hình Ridge.</p>
        <div class="chart" id="featureImpactChart"></div>
      </section>

      <section class="panel">
        <h2>8. Chỉ số mô hình AI</h2>
        <p class="note">Dùng cho mục AI.7 - Kết quả thử nghiệm.</p>
        <div class="chart" id="modelMetricChart"></div>
      </section>

      <section class="panel">
        <h2>9. Ví dụ gợi ý giá thuê</h2>
        <p class="note" id="exampleInput"></p>
        <div class="chart" id="exampleRangeChart"></div>
        <div class="callout" id="exampleText"></div>
      </section>

      <section class="panel wide">
        <h2>10. Quy trình hoạt động của AI gợi ý giá</h2>
        <p class="note">Dùng cho mục AI.5 - Quy trình dự đoán giá thuê.</p>
        <div class="flow">
          <div class="step"><b>1. Nhập dữ liệu</b><span>Diện tích, tầng, số người, khu vực, nội thất, tiện nghi.</span></div>
          <div class="step"><b>2. Tạo vector</b><span>Chuyển dữ liệu phòng thành 14 đặc trưng.</span></div>
          <div class="step"><b>3. Chuẩn hóa</b><span>Dùng mean/scale đã lưu trong model.</span></div>
          <div class="step"><b>4. Dự đoán</b><span>Nhân vector với trọng số Ridge Regression.</span></div>
          <div class="step"><b>5. Tạo khoảng giá</b><span>Dùng RMSE để tạo giá thấp và cao.</span></div>
          <div class="step"><b>6. Giải thích</b><span>Tính yếu tố ảnh hưởng: khu vực, diện tích, tiện nghi.</span></div>
          <div class="step"><b>7. Lưu lịch sử</b><span>Lưu price_suggestions và price_suggestion_factors.</span></div>
        </div>
      </section>
    </main>

    <div class="footer">
      Nguồn số liệu: D:\ORANGE\rental_ai_backend\database\seed.mysql.sql và logic huấn luyện trong D:\ORANGE\rental_ai_backend\database\mysql-store.js.
    </div>
  </div>

  <script>
    const DATA = __DATA__;
    const COLORS = ["#2563eb", "#0891b2", "#059669", "#d97706", "#7c3aed", "#475569"];

    function moneyShort(value) {
      return `${(value / 1000000).toFixed(2).replace(".", ",")} triệu`;
    }

    function moneyFull(value) {
      return `${Math.round(value).toLocaleString("vi-VN")}đ`;
    }

    function makeSvg(width, height) {
      const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
      svg.setAttribute("role", "img");
      return svg;
    }

    function svgNode(tag, attrs = {}, text = "") {
      const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
      Object.entries(attrs).forEach(([key, value]) => node.setAttribute(key, value));
      if (text) node.textContent = text;
      return node;
    }

    function renderVerticalBar(id, rows, valueKey, options = {}) {
      const el = document.getElementById(id);
      const width = 760;
      const height = 320;
      const margin = { top: 26, right: 24, bottom: 66, left: 58 };
      const plotW = width - margin.left - margin.right;
      const plotH = height - margin.top - margin.bottom;
      const maxValue = options.max || Math.max(...rows.map(row => row[valueKey])) * 1.15;
      const svg = makeSvg(width, height);
      svg.appendChild(svgNode("line", { x1: margin.left, y1: margin.top + plotH, x2: width - margin.right, y2: margin.top + plotH, stroke: "#cbd5e1" }));
      svg.appendChild(svgNode("line", { x1: margin.left, y1: margin.top, x2: margin.left, y2: margin.top + plotH, stroke: "#cbd5e1" }));

      rows.forEach((row, index) => {
        const gap = 18;
        const barW = (plotW - gap * (rows.length - 1)) / rows.length;
        const x = margin.left + index * (barW + gap);
        const barH = Math.max(2, row[valueKey] / maxValue * plotH);
        const y = margin.top + plotH - barH;
        const color = COLORS[index % COLORS.length];
        svg.appendChild(svgNode("rect", { x, y, width: barW, height: barH, rx: 5, fill: color }));
        svg.appendChild(svgNode("text", { x: x + barW / 2, y: y - 8, "text-anchor": "middle", fill: "#172033", "font-size": 13, "font-weight": 700 }, options.format ? options.format(row[valueKey]) : row[valueKey]));
        svg.appendChild(svgNode("text", { x: x + barW / 2, y: height - 34, "text-anchor": "middle", fill: "#475569", "font-size": 12, "font-weight": 700 }, row.label));
      });

      for (let i = 0; i <= 4; i += 1) {
        const value = maxValue / 4 * i;
        const y = margin.top + plotH - value / maxValue * plotH;
        svg.appendChild(svgNode("line", { x1: margin.left - 4, y1: y, x2: width - margin.right, y2: y, stroke: i === 0 ? "#cbd5e1" : "#edf2f7" }));
        svg.appendChild(svgNode("text", { x: margin.left - 10, y: y + 4, "text-anchor": "end", fill: "#64748b", "font-size": 11 }, options.axisFormat ? options.axisFormat(value) : Math.round(value)));
      }

      el.innerHTML = "";
      el.appendChild(svg);
    }

    function renderRangeChart(id, rows) {
      const el = document.getElementById(id);
      const width = 760;
      const height = 320;
      const margin = { top: 24, right: 44, bottom: 42, left: 130 };
      const plotW = width - margin.left - margin.right;
      const globalMin = Math.min(...rows.map(row => row.min));
      const globalMax = Math.max(...rows.map(row => row.max));
      const scale = value => margin.left + (value - globalMin) / (globalMax - globalMin) * plotW;
      const svg = makeSvg(width, height);

      rows.forEach((row, index) => {
        const y = margin.top + index * 48 + 18;
        svg.appendChild(svgNode("text", { x: 18, y: y + 5, fill: "#475569", "font-size": 13, "font-weight": 700 }, row.label));
        svg.appendChild(svgNode("line", { x1: margin.left, y1: y, x2: width - margin.right, y2: y, stroke: "#e2e8f0", "stroke-width": 8, "stroke-linecap": "round" }));
        svg.appendChild(svgNode("line", { x1: scale(row.min), y1: y, x2: scale(row.max), y2: y, stroke: COLORS[index % COLORS.length], "stroke-width": 10, "stroke-linecap": "round" }));
        svg.appendChild(svgNode("circle", { cx: scale(row.avg), cy: y, r: 7, fill: "#ffffff", stroke: "#172033", "stroke-width": 2 }));
        svg.appendChild(svgNode("text", { x: scale(row.avg), y: y - 15, "text-anchor": "middle", fill: "#172033", "font-size": 12, "font-weight": 700 }, moneyShort(row.avg)));
      });

      svg.appendChild(svgNode("text", { x: margin.left, y: height - 18, fill: "#64748b", "font-size": 12 }, moneyShort(globalMin)));
      svg.appendChild(svgNode("text", { x: width - margin.right, y: height - 18, "text-anchor": "end", fill: "#64748b", "font-size": 12 }, moneyShort(globalMax)));
      el.innerHTML = "";
      el.appendChild(svg);
    }

    function renderHorizontalBar(id, rows, options = {}) {
      const el = document.getElementById(id);
      const width = 980;
      const height = Math.max(270, rows.length * 42 + 68);
      const margin = { top: 26, right: 42, bottom: 28, left: 160 };
      const plotW = width - margin.left - margin.right;
      const maxValue = options.max || Math.max(...rows.map(row => row.value)) * 1.1;
      const svg = makeSvg(width, height);

      rows.forEach((row, index) => {
        const y = margin.top + index * 42;
        const barW = row.value / maxValue * plotW;
        svg.appendChild(svgNode("text", { x: 18, y: y + 20, fill: "#475569", "font-size": 13, "font-weight": 700 }, row.label));
        svg.appendChild(svgNode("rect", { x: margin.left, y: y + 5, width: plotW, height: 18, rx: 5, fill: "#eaf0f7" }));
        svg.appendChild(svgNode("rect", { x: margin.left, y: y + 5, width: barW, height: 18, rx: 5, fill: COLORS[index % COLORS.length] }));
        svg.appendChild(svgNode("text", { x: margin.left + barW + 8, y: y + 20, fill: "#172033", "font-size": 13, "font-weight": 700 }, options.format ? options.format(row.value) : row.value));
      });

      el.innerHTML = "";
      el.appendChild(svg);
    }

    function renderSourceDonut() {
      const total = DATA.sourceData.reduce((sum, row) => sum + row.value, 0);
      const web = DATA.sourceData.find(row => row.label.includes("web"))?.value || 0;
      const webPercent = total ? Math.round(web / total * 100) : 0;
      document.getElementById("sourceDonut").style.setProperty("--web", `${webPercent}%`);
      document.getElementById("sourceDonutLabel").innerHTML = `<div>${webPercent}%<small>nguồn web</small></div>`;
      document.getElementById("sourceRows").innerHTML = DATA.sourceData.map(row => {
        const percent = total ? Math.round(row.value / total * 100) : 0;
        return `<div class="row"><span>${row.label}</span><b>${row.value} mẫu · ${percent}%</b></div>`;
      }).join("");
    }

    function renderExampleRange() {
      const el = document.getElementById("exampleRangeChart");
      const ex = DATA.example;
      const width = 760;
      const height = 220;
      const margin = { top: 72, right: 70, bottom: 60, left: 70 };
      const min = Math.max(0, ex.low - 300000);
      const max = ex.high + 300000;
      const scale = value => margin.left + (value - min) / (max - min) * (width - margin.left - margin.right);
      const y = 110;
      const svg = makeSvg(width, height);
      svg.appendChild(svgNode("line", { x1: margin.left, y1: y, x2: width - margin.right, y2: y, stroke: "#e2e8f0", "stroke-width": 12, "stroke-linecap": "round" }));
      svg.appendChild(svgNode("line", { x1: scale(ex.low), y1: y, x2: scale(ex.high), y2: y, stroke: "#2563eb", "stroke-width": 14, "stroke-linecap": "round" }));
      svg.appendChild(svgNode("circle", { cx: scale(ex.suggested), cy: y, r: 11, fill: "#fff", stroke: "#172033", "stroke-width": 3 }));
      svg.appendChild(svgNode("text", { x: scale(ex.low), y: y + 34, "text-anchor": "middle", fill: "#64748b", "font-size": 12, "font-weight": 700 }, moneyShort(ex.low)));
      svg.appendChild(svgNode("text", { x: scale(ex.high), y: y + 34, "text-anchor": "middle", fill: "#64748b", "font-size": 12, "font-weight": 700 }, moneyShort(ex.high)));
      svg.appendChild(svgNode("text", { x: scale(ex.suggested), y: y - 28, "text-anchor": "middle", fill: "#172033", "font-size": 15, "font-weight": 800 }, moneyFull(ex.suggested)));
      svg.appendChild(svgNode("text", { x: scale(ex.suggested), y: y - 10, "text-anchor": "middle", fill: "#2563eb", "font-size": 12, "font-weight": 700 }, `Độ tin cậy ${ex.confidence}%`));
      el.innerHTML = "";
      el.appendChild(svg);
      document.getElementById("exampleInput").textContent = ex.input;
      document.getElementById("exampleText").textContent = `Giá đề xuất ${moneyFull(ex.suggested)}, khoảng tham khảo ${moneyFull(ex.low)} - ${moneyFull(ex.high)}.`;
    }

    function init() {
      document.getElementById("generatedAt").textContent = `Tạo ngày ${DATA.generatedAt}`;
      document.getElementById("sampleCount").textContent = DATA.summary.samples;
      document.getElementById("maeText").textContent = DATA.moneyText.mae;
      document.getElementById("rmseText").textContent = DATA.moneyText.rmse;
      document.getElementById("r2Text").textContent = DATA.summary.r2.toFixed(4);

      renderVerticalBar("marketCountChart", DATA.marketData, "count", { axisFormat: value => Math.round(value), format: value => `${value}` });
      renderVerticalBar("marketAvgChart", DATA.marketData, "avg", { axisFormat: moneyShort, format: moneyShort });
      renderRangeChart("marketRangeChart", DATA.marketData);
      renderSourceDonut();
      renderVerticalBar("furnitureChart", DATA.furnitureData, "avg", { axisFormat: moneyShort, format: moneyShort });
      renderVerticalBar("areaChart", DATA.areaData, "count", { axisFormat: value => Math.round(value), format: value => `${value}` });
      renderHorizontalBar("featureImpactChart", DATA.featureImpact, { max: 40, format: value => `${value}%` });
      renderHorizontalBar("modelMetricChart", DATA.modelMetrics, { max: 100, format: value => `${value}%` });
      renderExampleRange();
    }

    init();
  </script>
</body>
</html>
"""


def build():
    data = build_data()
    html = HTML_TEMPLATE.replace("__DATA__", json.dumps(data, ensure_ascii=False))
    OUT.write_text(html, encoding="utf-8")
    return OUT


if __name__ == "__main__":
    print(build())
