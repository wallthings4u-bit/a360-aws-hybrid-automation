data "aws_iam_policy_document" "lambda_assume_role" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

# --- 1. 署名付きURL発行用 Lambda のIAMロール（最小権限） ---
resource "aws_iam_role" "presigned_url_gen" {
  name               = "${var.project_name}-${var.environment}-presigned-role"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json
}

resource "aws_iam_role_policy_attachment" "presigned_basic_logs" {
  role       = aws_iam_role.presigned_url_gen.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

data "aws_iam_policy_document" "presigned_s3_policy" {
  statement {
    effect    = "Allow"
    actions   = ["s3:PutObject"]
    resources = ["${aws_s3_bucket.raw.arn}/raw/*"]
  }
  statement {
    effect    = "Allow"
    actions   = ["s3:GetObject"]
    resources = ["${aws_s3_bucket.processed.arn}/processed/*"]
  }
}

resource "aws_iam_role_policy" "presigned_s3" {
  name   = "s3-presigned-url-access"
  role   = aws_iam_role.presigned_url_gen.id
  policy = data.aws_iam_policy_document.presigned_s3_policy.json
}

# --- 2. 勤怠データ加工・異常検知用 Lambda のIAMロール ---
resource "aws_iam_role" "data_processor" {
  name               = "${var.project_name}-${var.environment}-processor-role"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json
}

resource "aws_iam_role_policy_attachment" "processor_basic_logs" {
  role       = aws_iam_role.data_processor.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

data "aws_iam_policy_document" "processor_access_policy" {
  statement {
    effect    = "Allow"
    actions   = ["s3:GetObject"]
    resources = ["${aws_s3_bucket.raw.arn}/*"]
  }
  statement {
    effect    = "Allow"
    actions   = ["s3:PutObject"]
    resources = ["${aws_s3_bucket.processed.arn}/*"]
  }
  statement {
    effect    = "Allow"
    actions   = ["sns:Publish"]
    resources = [aws_sns_topic.attendance_alert.arn]
  }
}

resource "aws_iam_role_policy" "processor_access" {
  name   = "s3-sns-processor-access"
  role   = aws_iam_role.data_processor.id
  policy = data.aws_iam_policy_document.processor_access_policy.json
}
