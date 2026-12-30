resource "aws_api_gateway_rest_api" "a360_api" {
  name        = "${var.project_name}-${var.environment}-api"
  description = "A360 RPAクライアント向け S3署名付きURL発行API"
}

resource "aws_api_gateway_resource" "presigned_url" {
  rest_api_id = aws_api_gateway_rest_api.a360_api.id
  parent_id   = aws_api_gateway_rest_api.a360_api.root_resource_id
  path_part   = "presigned-url"
}

resource "aws_api_gateway_method" "post_presigned_url" {
  rest_api_id      = aws_api_gateway_rest_api.a360_api.id
  resource_id      = aws_api_gateway_resource.presigned_url.id
  http_method      = "POST"
  authorization    = "NONE"
  api_key_required = true # APIキー必須で不正アクセスを防止
}

resource "aws_api_gateway_integration" "lambda_integration" {
  rest_api_id             = aws_api_gateway_rest_api.a360_api.id
  resource_id             = aws_api_gateway_resource.presigned_url.id
  http_method             = aws_api_gateway_method.post_presigned_url.http_method
  integration_http_method = "POST"
  type                    = "AWS_PROXY"
  uri                     = aws_lambda_function.presigned_url_gen.invoke_arn
}

resource "aws_lambda_permission" "allow_apigw_invoke" {
  statement_id  = "AllowExecutionFromAPIGateway"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.presigned_url_gen.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_api_gateway_rest_api.a360_api.execution_arn}/*/*"
}

resource "aws_api_gateway_deployment" "this" {
  rest_api_id = aws_api_gateway_rest_api.a360_api.id

  triggers = {
    redeployment = sha1(jsonencode([
      aws_api_gateway_resource.presigned_url.id,
      aws_api_gateway_method.post_presigned_url.id,
      aws_api_gateway_integration.lambda_integration.id,
    ]))
  }

  lifecycle {
    create_before_destroy = true
  }
}

resource "aws_api_gateway_stage" "this" {
  deployment_id = aws_api_gateway_deployment.this.id
  rest_api_id   = aws_api_gateway_rest_api.a360_api.id
  stage_name    = var.environment
}

# A360用のAPIキーと使用量プラン
resource "aws_api_gateway_api_key" "a360_client_key" {
  name = "${var.project_name}-${var.environment}-a360-key"
}

resource "aws_api_gateway_usage_plan" "this" {
  name = "${var.project_name}-${var.environment}-usage-plan"

  api_stages {
    api_id = aws_api_gateway_rest_api.a360_api.id
    stage  = aws_api_gateway_stage.this.stage_name
  }
}

resource "aws_api_gateway_usage_plan_key" "this" {
  key_id        = aws_api_gateway_api_key.a360_client_key.id
  key_type      = "API_KEY"
  usage_plan_id = aws_api_gateway_usage_plan.this.id
}
