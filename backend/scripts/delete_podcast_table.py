#!/usr/bin/env python3
"""
Delete the podcast DynamoDB table in a given region.

Usage:
  cd backend
  python scripts/delete_podcast_table.py [--region REGION]

  Examples:
  python scripts/delete_podcast_table.py --region us-east-1
  python scripts/delete_podcast_table.py   # uses AWS_REGION from .env
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))
except ImportError:
    pass

import boto3
from botocore.exceptions import ClientError

TABLE_NAME = os.getenv("PODCAST_TABLE_NAME", "PodcastData")


def main():
    parser = argparse.ArgumentParser(description="Delete PodcastData table in a given region")
    parser.add_argument("--region", default=os.getenv("AWS_REGION", "ap-south-1"), help="AWS region (default: from .env or ap-south-1)")
    args = parser.parse_args()
    region = args.region

    client = boto3.client("dynamodb", region_name=region)
    try:
        client.delete_table(TableName=TABLE_NAME)
        print(f"Deleted table '{TABLE_NAME}' in region {region}. It may take a moment to disappear from the console.")
    except ClientError as e:
        if e.response["Error"]["Code"] == "ResourceNotFoundException":
            print(f"Table '{TABLE_NAME}' does not exist in region {region}. Nothing to delete.")
        else:
            raise


if __name__ == "__main__":
    main()
