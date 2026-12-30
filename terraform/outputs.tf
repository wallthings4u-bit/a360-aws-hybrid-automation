output "api_gateway_invoke_url" {
  description = "A360からPOSTリクエストを送る署名付きURL発行エンドポイント"
  value       = "${aws_api_gateway_stage.this.invoke_url}/presigned-url"
}

output "api_gateway_api_key" {
  description = "A360のx-api-keyヘッダーに設定するAPIキー（terraform output -raw api_gateway_api_key で表示）"
  value       = aws_api_gateway_api_key.a360_client_key.value
  sensitive   = true
}

output "raw_bucket_name" {
  description = "生データ＆社員マスタ格納用S3バケット名"
  value       = aws_s3_bucket.raw.bucket
}

output "processed_bucket_name" {
  description = "加工済みCSV出力用S3バケット名"
  value       = aws_s3_bucket.processed.bucket
}

output "presigned_lambda_name" {
  description = "署名付きURL発行用Lambda関数名"
  value       = aws_lambda_function.presigned_url_gen.function_name
}

output "processor_lambda_name" {
  description = "勤怠データ加工用Lambda関数名"
  value       = aws_lambda_function.data_processor.function_name
}
