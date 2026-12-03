terraform {
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
}
provider "aws" {
  region = "us-east-1"
}
variable "bucket" { type = string }
resource "aws_s3_bucket" "dados" {
  bucket = var.bucket
}
resource "aws_s3_bucket_public_access_block" "dados" {
  bucket = aws_s3_bucket.dados.id
  block_public_acls = true
  block_public_policy = true
  ignore_public_acls = true
  restrict_public_buckets = true
}
resource "aws_s3_bucket_server_side_encryption_configuration" "dados" {
  bucket = aws_s3_bucket.dados.id
  rule {
    apply_server_side_encryption_by_default { sse_algorithm = "AES256" }
  }
}
output "bucket" { value = aws_s3_bucket.dados.id }
