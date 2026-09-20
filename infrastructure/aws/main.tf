terraform {
  required_version = ">= 1.10, < 2.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

# This module can only provision the local emulator. Create a separately reviewed
# real-cloud module when extending the lab; changing an environment variable is
# intentionally insufficient to create chargeable infrastructure.
variable "endpoint" {
  type    = string
  default = "http://127.0.0.1:4566"
  validation {
    condition     = can(regex("^http://(127\\.0\\.0\\.1|localhost|localemu):[0-9]+/?$", var.endpoint))
    error_message = "Only the loopback or Compose LocalEmu endpoint is permitted."
  }
}

variable "bucket_name" {
  type    = string
  default = "donfahd-iot-telemetry"
}

variable "table_name" {
  type    = string
  default = "donfahd-iot-records"
}

provider "aws" {
  region                      = "us-east-1"
  access_key                  = "local-lab"
  secret_key                  = "local-lab"
  skip_credentials_validation = true
  skip_metadata_api_check     = true
  skip_requesting_account_id  = true
  s3_use_path_style           = true
  endpoints {
    s3       = var.endpoint
    dynamodb = var.endpoint
    sts      = var.endpoint
    iam      = var.endpoint
  }
}

resource "aws_s3_bucket" "telemetry" {
  bucket        = var.bucket_name
  force_destroy = false
  tags = {
    Environment = "LOCAL-EMULATION"
    Project     = "DonFahd-IoT-Lab"
  }
}

resource "aws_dynamodb_table" "records" {
  name         = var.table_name
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "device_id"
  range_key    = "record_id"
  attribute {
    name = "device_id"
    type = "S"
  }
  attribute {
    name = "record_id"
    type = "S"
  }
  tags = { Environment = "LOCAL-EMULATION" }
}

output "local_resources" {
  value = {
    bucket   = aws_s3_bucket.telemetry.id
    table    = aws_dynamodb_table.records.id
    endpoint = var.endpoint
  }
}
