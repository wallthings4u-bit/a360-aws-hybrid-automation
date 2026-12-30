resource "aws_sns_topic" "attendance_alert" {
  name = "${var.project_name}-${var.environment}-alert-topic"
}

# alert_email が指定された場合のみメール通知サブスクリプションを作成
resource "aws_sns_topic_subscription" "email_alert" {
  count     = var.alert_email != "" ? 1 : 0
  topic_arn = aws_sns_topic.attendance_alert.arn
  protocol  = "email"
  endpoint  = var.alert_email
}
