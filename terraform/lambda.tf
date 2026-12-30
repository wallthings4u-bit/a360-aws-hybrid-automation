# ソースコードのZIP化（terraformディレクトリから見た相対パス）
data "archive_file" "presigned_url_gen" {
  type        = "zip"
  source_file = "${path.module}/../src/presigned_url_gen/lambda_function.py"
  output_path = "${path.module}/.build/presigned_url_gen.zip"
}

data "archive_file" "data_processor" {
  type        = "zip"
  source_dir  = "${path.module}/../src/data_processor"
  excludes    = ["__pycache__"]
  output_path = "${path.module}/.build/data_processor.zip"
}

# 1. S3署名付きURL発行用 Lambda
resource "aws_lambda_function" "presigned_url_gen" {
  function_name    = "${var.project_name}-${var.environment}-presigned-url-gen"
  role             = aws_iam_role.presigned_url_gen.arn
  handler          = "lambda_function.lambda_handler"
  runtime          = "python3.12"
  filename         = data.archive_file.presigned_url_gen.output_path
  source_code_hash = data.archive_file.presigned_url_gen.output_base64sha256
  timeout          = 10

  environment {
    variables = {
      RAW_BUCKET       = aws_s3_bucket.raw.bucket
      PROCESSED_BUCKET = aws_s3_bucket.processed.bucket
      URL_EXPIRES_SEC  = "300"
    }
  }
}

# 2. 勤怠データ加工・異常検知用 Lambda
resource "aws_lambda_function" "data_processor" {
  function_name    = "${var.project_name}-${var.environment}-data-processor"
  role             = aws_iam_role.data_processor.arn
  handler          = "lambda_function.lambda_handler"
  runtime          = "python3.12"
  filename         = data.archive_file.data_processor.output_path
  source_code_hash = data.archive_file.data_processor.output_base64sha256
  timeout          = 30

  environment {
    variables = {
      PROCESSED_BUCKET = aws_s3_bucket.processed.bucket
      SNS_TOPIC_ARN    = aws_sns_topic.attendance_alert.arn
    }
  }
}

# S3 (raw-bucket) へのアップロードをトリガーに data_processor を起動
resource "aws_lambda_permission" "allow_s3_invoke" {
  statement_id  = "AllowExecutionFromS3Bucket"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.data_processor.function_name
  principal     = "s3.amazonaws.com"
  source_arn    = aws_s3_bucket.raw.arn
}

resource "aws_s3_bucket_notification" "raw_upload_trigger" {
  bucket = aws_s3_bucket.raw.id

  lambda_function {
    lambda_function_arn = aws_lambda_function.data_processor.arn
    events              = ["s3:ObjectCreated:*"]
    filter_prefix       = "raw/"
    filter_suffix       = ".csv"
  }

  depends_on = [aws_lambda_permission.allow_s3_invoke]
}
