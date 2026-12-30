const express = require("express");
const path = require("path");
const fs = require("fs");

const app = express();
const PORT = process.env.PORT || 3000;

const SAMPLE_DIR = path.resolve(__dirname, "../sample_payloads");
const PUBLIC_DIR = path.join(__dirname, "public");

app.use(express.json());
app.use(express.static(PUBLIC_DIR));

// 登録された給与データのインメモリ保持（デモ確認用）
const registeredRecords = [];

// 入口画面（勤怠システム CSV出力）
app.get("/export", (req, res) => {
  res.sendFile(path.join(PUBLIC_DIR, "export.html"));
});

// 出口画面（給与システム 月次登録）
app.get("/register", (req, res) => {
  res.sendFile(path.join(PUBLIC_DIR, "register.html"));
});

// 指定年月の生CSVファイルをダウンロード配信するエンドポイント
app.get("/api/export-csv", (req, res) => {
  const { year, month } = req.query;
  if (!year || !month) {
    return res.status(400).json({ error: "year と month を指定してください" });
  }

  const paddedMonth = String(month).padStart(2, "0");
  const fileName = `attendance_raw_${year}${paddedMonth}.csv`;
  const filePath = path.join(SAMPLE_DIR, fileName);

  if (!fs.existsSync(filePath)) {
    return res.status(404).json({ error: `対象データが見つかりません: ${fileName}` });
  }

  res.download(filePath, fileName);
});

// 給与システム登録API（register.html のフォーム送信先）
app.post("/api/register-payroll", (req, res) => {
  const record = req.body;
  const receiptId = `REG-${record.year_month.replace("-", "")}-${String(registeredRecords.length + 1).padStart(3, "0")}`;
  const saved = { receipt_id: receiptId, ...record, registered_at: new Date().toISOString() };
  registeredRecords.push(saved);
  res.status(201).json(saved);
});

// 登録済み一覧取得API
app.get("/api/registered-list", (req, res) => {
  res.json(registeredRecords);
});

app.listen(PORT, () => {
  console.log(`モックサーバー起動完了: http://localhost:${PORT}`);
  console.log(`  - 勤怠CSV出力画面: http://localhost:${PORT}/export`);
  console.log(`  - 給与確定登録画面: http://localhost:${PORT}/register`);
});
