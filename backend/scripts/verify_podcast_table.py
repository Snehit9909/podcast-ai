#!/usr/bin/env python3
"""
Verify the podcast DynamoDB table exists and the RunOfShow item is present.

Usage:
  cd backend
  python scripts/verify_podcast_table.py

Prints the AWS region in use so you can switch the console to that region if needed.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Load .env if dotenv is available (optional)
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))
except ImportError:
    pass

import boto3
from botocore.exceptions import ClientError

AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")
TABLE_NAME = os.getenv("PODCAST_TABLE_NAME", "PodcastData")


def main():
    print(f"Region: {AWS_REGION}")
    print(f"Table name: {TABLE_NAME}")
    print()

    client = boto3.client("dynamodb", region_name=AWS_REGION)

    # 1. List all tables in this region
    try:
        resp = client.list_tables()
        tables = resp.get("TableNames", [])
        print(f"Tables in {AWS_REGION}: {tables}")
        if not tables:
            print("No tables found. Make sure you are in the correct region in the AWS console.")
            print(f"Switch console to region: {AWS_REGION}")
            return
    except ClientError as e:
        print(f"Failed to list tables: {e}")
        return

    # 2. Check if our table exists
    if TABLE_NAME not in tables:
        print(f"Table '{TABLE_NAME}' NOT FOUND in region {AWS_REGION}.")
        print("Either run setup_podcast_table.py from this region or set AWS_REGION / PODCAST_TABLE_NAME to match where you created it.")
        return

    print(f"Table '{TABLE_NAME}' exists.")

    # 3. Describe the table
    try:
        desc = client.describe_table(TableName=TABLE_NAME)
        status = desc["Table"]["TableStatus"]
        print(f"Table status: {status}")
    except ClientError as e:
        print(f"Describe table failed: {e}")
        return

    # 4. Get the RunOfShow item
    try:
        resp = client.get_item(
            TableName=TABLE_NAME,
            Key={
                "pk": {"S": "SCRIPT#aws-serverless-best-practices"},
                "sk": {"S": "VERSION#1"},
            },
        )
        item = resp.get("Item")
        if not item:
            print("RunOfShow item NOT FOUND (pk=SCRIPT#aws-serverless-best-practices, sk=VERSION#1). Run setup_podcast_table.py to insert it.")
            return
        print("RunOfShow item found.")
        if "title" in item:
            from boto3.dynamodb.types import TypeDeserializer
            d = TypeDeserializer()
            title = d.deserialize(item["title"]) if "title" in item else "?"
            print(f"  title: {title}")
        if "sections" in item:
            from boto3.dynamodb.types import TypeDeserializer
            d = TypeDeserializer()
            sections = d.deserialize(item["sections"])
            print(f"  sections: {len(sections)}")
    except ClientError as e:
        print(f"Get item failed: {e}")
        return

    print()
    print("Verification passed. In the AWS console, open DynamoDB and switch region to:", AWS_REGION)


if __name__ == "__main__":
    main()
