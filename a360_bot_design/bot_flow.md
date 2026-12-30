# Automation 360 (A360) Task Bot 実装・例外処理設計書

## 1. ボットの役割と設計方針
本ボットは **Thin Client（薄いクライアント）** として、以下の4工程のみを担当します。
1. **データ取得**: 勤怠管理システム画面（`http://localhost:3000/export`）から対象年月の生CSVをダウンロード。
2. **安全転送**: API Gateway から S3 署名付き URL（PUT）を取得し、生CSVを S3（`raw/YYYY/MM/`）へアップロード。
3. **結果回収**: S3 署名付き URL（GET）を取得し、AWS Lambda が加工した月次サマリーCSVをダウンロード。
4. **基幹登録**: **上長承認済（`approval_status == 承認済`）のレコードのみ**を給与システム画面（`http://localhost:3000/register`）へ登録。

---

## 2. クライアント端末（Windows）のフォルダ構成
* `C:\RPA\attendance\in\` : ダウンロード直後の生CSV作業フォルダ
* `C:\RPA\attendance\processed\` : S3から回収した加工済みCSV保管フォルダ
* `C:\RPA\attendance\done\` : 正常完了後のアーカイブフォルダ
* `C:\RPA\attendance\err\` : 例外・登録スキップ時の退避フォルダ

---

## 3. A360 アクションフロー一覧

### Step 1：勤怠システム画面からの生CSV取得
1. `Browser: Open` で `http://localhost:3000/export` を開く。
2. `Recorder: Select item by text` で `#select-year` に `$vTargetYear$`、`#select-month` に `$vTargetMonth$` を選択。
3. `Recorder: Click` で `#btn-export-csv` をクリック。
4. `Wait: Wait for condition`（ファイルが存在する）で `Downloads\attendance_raw_$vTargetYear$$vTargetMonth$.csv` の生成を最大30秒待機。
5. `File: Copy` ＋ `File: Delete` で `C:\RPA\attendance\in\` へ移動。

### Step 2：署名付きURL（PUT）の取得と S3 アップロード
1. `REST Web Services: Post method`
   * **URI**: `terraform output -raw api_gateway_invoke_url` の値
   * **Headers**: `Content-Type: application/json`, `x-api-key: $vApiKey$`（Control Room Credential Vault から取得）
   * **Body**: `{"action":"upload","year":"$vTargetYear$","month":"$vTargetMonth$","file_name":"attendance_raw_$vTargetYear$$vTargetMonth$.csv"}`
2. `JSON: Start session` / `Get node value` でレスポンスから `presigned_url` を `$vUploadUrl$` に抽出。
3. `REST Web Services: Put method` で `$vUploadUrl$` 宛に `in\attendance_raw_$vTargetYear$$vTargetMonth$.csv` を送信（`Content-Type: text/csv`）。

### Step 3：加工済みサマリーCSVのダウンロード（GET）
1. `Delay`（5秒待機）後、`REST Web Services: Post method` で `"action":"download"`, `"file_name":"attendance_summary_$vTargetYear$$vTargetMonth$.csv"` を送信し、`$vDownloadUrl$` を取得（ファイル未生成時は最大3回リトライ）。
2. `REST Web Services: Get method` で `$vDownloadUrl$` から `C:\RPA\attendance\processed\attendance_summary_$vTargetYear$$vTargetMonth$.csv` へ保存。

### Step 4：給与システム画面への自動登録（承認済フィルタ付き）
1. `Browser: Open` で `http://localhost:3000/register` を開く。
2. `CSV/TXT: Open` / `Read` で `attendance_summary_$vTargetYear$$vTargetMonth$.csv` を読み込み、`Loop: For each row` で1名ずつ処理。
3. **承認ステータス分岐（`If` アクション）**:
   * `approval_status == "承認済"` の場合のみ、`Recorder: Set text` で `#reg-ym`〜`#reg-paid-rem` へ入力し `#btn-register` をクリック。
   * `未承認` の場合はスキップしてログへ記録。
4. 全件完了後、元CSVを `done\` フォルダへ移動。

---

## 4. 例外処理（Error handler: Try - Catch - Finally）
* **Try**: Step 1〜4 のメイン処理を実行。
* **Catch**: ネットワーク断・API 4xx/5xx エラー・画面要素タイムアウト発生時、エラーメッセージと行番号を取得し、対象ファイルを `err\` フォルダへ退避して管理者へ通知メール送信。
* **Finally**: 開いているブラウザセッションと CSV セッションを確実にクローズ。
