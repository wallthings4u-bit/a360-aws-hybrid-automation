variable "aws_region" {
  description = "AWSデプロイ先リージョン"
  type        = string
  default     = "ap-northeast-1"
}

variable "project_name" {
  description = "リソース命名用のプロジェクトプレフィックス"
  type        = string
  default     = "a360-attendance"
}

variable "environment" {
  description = "環境名 (dev / prod)"
  type        = string
  default     = "dev"
}

variable "alert_email" {
  description = "勤怠データの異常検知通知を受け取るメールアドレス（未指定時はサブスクリプション作成スキップ）"
  type        = string
  default     = ""
}
