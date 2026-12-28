# A360 × AWS ハイブリッド業務自動化基盤（Serverless RPA Offloading）

## 1. このリポジトリは何のために使うのか（目的と背景）

本リポジトリは、**Automation 360（A360）によるデスクトップ／ブラウザ操作と、AWS サーバーレス基盤によるデータ処理・監視を連携させるリファレンス実装**です。

### 解決したい現場の課題
実務で RPA（A360）を運用する際、以下の課題が頻発します。
* **RPAボットの肥大化・ブラックボックス化**: 大量のCSV/Excelデータの加工や複雑な条件分岐をRPAのGUIアクションだけで組むと、保守性が著しく低下する。
* **実行時間の長期化と端末リソースの圧迫**: クライアントPC上で重いデータ処理を行うため、ボットの占有時間が長くなる。
* **セキュリティリスク**: RPA実行端末（Windows等）に AWS のアクセスキー（IAM認証情報）を直接配置すると、漏洩リスクが高まる。

### 本アーキテクチャでの解決アプローチ（役割分担）
**「A360 は画面操作とファイル受け渡しの薄いクライアント（Thin Client）に徹し、重い処理・バリデーション・ログ監視は AWS へオフロードする」**設計を採用しています。

1. **クレデンシャルレスな安全連携**: A360 端末に AWS キーを持たせず、API Gateway 経由で発行した **S3 署名付き URL（Presigned URL）** を用いてセキュアにファイルをやり取りします。
2. **処理の高速化と保守性向上**: データクレンジングや異常値チェックは AWS Lambda（Python）に集約し、Git によるバージョン管理と単体テストを可能にします。
3. **運用監視・通知の自動化**: 処理結果やデータ不備は CloudWatch Logs に構造化ログとして出力し、異常検知時は Amazon SNS で即時通知します。

---

## 2. システム構成図（アーキテクチャ）

```mermaid
flowchart LR
    subgraph Client["オンプレミス / VDI環境 (Automation 360)"]
        A360["A360 Bot<br/>(画面操作 / ファイル取得)"]
    end

    subgraph AWS["AWS クラウド (Terraform管理)"]
        APIGW["Amazon API Gateway<br/>(API Key認証)"]
        LambdaURL["AWS Lambda<br/>(署名付きURL発行 / Python)"]
        S3Raw[("Amazon S3<br/>raw-bucket<br/>(未加工データ)")]
        LambdaProc["AWS Lambda<br/>(データ加工・検証 / Python)"]
        S3Proc[("Amazon S3<br/>processed-bucket<br/>(加工済データ)")]
        CW["Amazon CloudWatch<br/>(構造化ログ・監視)"]
        SNS["Amazon SNS<br/>(エラー・完了通知)"]
    end

    A360 -->|"1. URL発行リクエスト (REST)"| APIGW
    APIGW --> LambdaURL
    LambdaURL -.->|"2. 署名付きURL返却"| A360
    A360 -->|"3. CSV/Excelアップロード (PUT)"| S3Raw
    S3Raw -->|"4. S3イベント通知"| LambdaProc
    LambdaProc -->|"5. クレンジング後データ保存"| S3Proc
    LambdaProc -->|"6. 実行ログ出力"| CW
    LambdaProc -->|"7. 異常検知時アラート"| SNS
    A360 -->|"8. 加工済ファイル取得 (GET)"| S3Proc
```

---

## 3. 処理フロー概要

| ステップ | 担当 | 処理内容 | 設計のポイント |
| :--- | :--- | :--- | :--- |
| **1〜2** | A360 → API GW / Lambda | アップロード用・ダウンロード用の S3 署名付き URL を取得 | 有効期限（例：5分）を限定し、最小権限で発行 |
| **3** | A360 → S3 (`raw`) | 対象ファイルを S3 へ直接 PUT アップロード | A360 の `REST Web Services` アクションのみで完結 |
| **4〜5** | S3 → Lambda (`Proc`) | ファイル格納をトリガーにデータ加工・異常値チェックを実行 | Python による高速処理・ルールベース検証 |
| **6〜7** | Lambda → CW / SNS | 実行結果のログ記録と、異常検知時のメール/チャット通知 | 障害時の切り分けを容易にする構造化JSONログ |
| **8** | A360 ← S3 (`processed`) | 加工済みファイルをダウンロードし、基幹システム等へ入力 | A360 側は「取得して転記するだけ」のシンプル構成を維持 |

---

## 4. ディレクトリ構成

```text
a360-aws-hybrid-automation/
├── README.md                  # 構成図・設計意図・検証手順
├── terraform/                 # AWSインフラ定義 (S3, Lambda, API Gateway, IAM, SNS)
├── src/
│   ├── presigned_url_gen/     # S3署名付きURL発行用 Lambda (Python)
│   └── data_processor/        # データ加工・バリデーション用 Lambda (Python)
├── a360_bot_design/           # A360側の実装設計書・サンプルペイロード
│   └── sample_payloads/
└── .github/
    └── workflows/             # CI/CD (Terraform静的解析・Pythonテスト)
```
