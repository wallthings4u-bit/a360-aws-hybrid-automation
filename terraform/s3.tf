# 1. A360からアップロードされる生データ＆社員マスタ用バケット
resource "aws_s3_bucket" "raw" {
  bucket        = "${var.project_name}-${var.environment}-raw-${random_id.bucket_suffix.hex}"
  force_destroy = true # ポートフォリオ検証後のクリーンアップ時にオブジェクトが残っていても削除可能にする
}

resource "aws_s3_bucket_public_access_block" "raw" {
  bucket                  = aws_s3_bucket.raw.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "raw" {
  bucket = aws_s3_bucket.raw.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# 2. Lambdaで加工・集計した後のCSV格納用バケット
resource "aws_s3_bucket" "processed" {
  bucket        = "${var.project_name}-${var.environment}-processed-${random_id.bucket_suffix.hex}"
  force_destroy = true
}

resource "aws_s3_bucket_public_access_block" "processed" {
  bucket                  = aws_s3_bucket.processed.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "processed" {
  bucket = aws_s3_bucket.processed.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}
