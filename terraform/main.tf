// Financial Reporting Warehouse - AWS Infrastructure

terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 4.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

// Redshift Cluster
resource "aws_redshift_cluster" "financial_dw" {
  cluster_identifier = var.cluster_identifier
  database_name      = var.database_name
  master_username    = var.master_username
  master_password    = var.master_password
  node_type          = var.node_type
  cluster_type       = var.cluster_type
  number_of_nodes    = var.number_of_nodes
  
  vpc_security_group_ids = [aws_security_group.redshift_sg.id]
  cluster_subnet_group_name = aws_redshift_subnet_group.redshift_subnet.name
  
  encrypted = true
  enhanced_vpc_routing = true
  publicly_accessible = false
  
  skip_final_snapshot = true
  
  tags = {
    Name = "financial-reporting-dw"
    Environment = var.environment
  }
}

// Security Group
resource "aws_security_group" "redshift_sg" {
  name        = "redshift-financial-sg"
  description = "Security group for Redshift cluster"
  vpc_id      = var.vpc_id
  
  ingress {
    from_port   = 5439
    to_port     = 5439
    protocol    = "tcp"
    cidr_blocks = var.allowed_cidr_blocks
  }
  
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

// Subnet Group
resource "aws_redshift_subnet_group" "redshift_subnet" {
  name       = "redshift-financial-subnet"
  subnet_ids = var.subnet_ids
  
  tags = {
    Name = "financial-redshift-subnet"
  }
}

// S3 Bucket for staging
resource "aws_s3_bucket" "staging" {
  bucket = "${var.project_name}-staging-${var.environment}"
  
  tags = {
    Name = "financial-staging"
    Environment = var.environment
  }
}

// S3 Bucket encryption
resource "aws_s3_bucket_server_side_encryption_configuration" "staging" {
  bucket = aws_s3_bucket.staging.id
  
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

// IAM Role for Redshift
resource "aws_iam_role" "redshift_role" {
  name = "redshift-financial-role"
  
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "redshift.amazonaws.com"
        }
      }
    ]
  })
}

// IAM Policy for S3 access
resource "aws_iam_role_policy_attachment" "redshift_s3" {
  role       = aws_iam_role.redshift_role.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonS3ReadOnlyAccess"
}

// Glue Database
resource "aws_glue_catalog_database" "financial" {
  name = "financial_catalog"
}

// Outputs
output "redshift_endpoint" {
  value = aws_redshift_cluster.financial_dw.endpoint
}

output "redshift_cluster_id" {
  value = aws_redshift_cluster.financial_dw.id
}

output "s3_staging_bucket" {
  value = aws_s3_bucket.staging.id
}
