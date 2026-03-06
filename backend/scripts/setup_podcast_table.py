#!/usr/bin/env python3
"""
Create the single DynamoDB table for podcast RunOfShow and insert the demo script.

Usage:
  cd backend
  python scripts/setup_podcast_table.py

Requires: AWS credentials and boto3. Set AWS_REGION and PODCAST_TABLE_NAME in .env if needed.
"""

import os
import sys

# Add parent so we can import config
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))

import boto3
from botocore.exceptions import ClientError

AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")
TABLE_NAME = os.getenv("PODCAST_TABLE_NAME", "PodcastData")


def get_demo_run_of_show():
    """Return the demo RunOfShow dict for 4 speakers: ShellKode Developer, AWS Expert, Customer A, Customer B."""
    return {
        "pk": "SCRIPT#aws-serverless-best-practices",
        "sk": "VERSION#1",
        "type": "SCRIPT",
        "title": "AWS Serverless Architecture Best Practices",
        "topic": "AWS Serverless Architecture Best Practices",
        "version": 1,
        "sections": [
            {
                "id": "intro",
                "title": "Introductions and Topic Setup",
                "goals": [
                    "State the topic and structure of the episode",
                    "Let each speaker introduce themselves and their role",
                ],
                "beats": [
                    {
                        "id": "intro.host-welcome",
                        "objective": "Host welcomes audience and frames the topic",
                        "target_role_or_speaker": "All",
                        "mustAsk": [
                            "Welcome everyone to our podcast on AWS Serverless Architecture Best Practices. Can you all briefly introduce yourselves and your role in this project?"
                        ],
                        "optionalAsk": ["What excites you most about serverless for this customer?"],
                        "allowedTangents": ["customer background", "project context", "team roles"],
                        "exitCriteria": "All speakers have introduced themselves and the audience understands the setup.",
                    }
                ],
            },
            {
                "id": "customer-context",
                "title": "Customer Problem and Constraints",
                "goals": [
                    "Understand the customer's business problem",
                    "Capture key constraints (scale, latency, compliance, budget)",
                ],
                "beats": [
                    {
                        "id": "customer-context.client-problem",
                        "objective": "Understand the client's current pain points and goals",
                        "target_role_or_speaker": "Customer",
                        "mustAsk": [
                            "Can you walk us through the main business problem you are trying to solve with this new platform?",
                            "What are the most important outcomes you care about from this project?",
                        ],
                        "optionalAsk": ["What does success look like for you 6 to 12 months from now?"],
                        "allowedTangents": ["current stack", "existing pain points", "user experience issues"],
                        "exitCriteria": "We have a clear picture of the client's goals and how they will measure success.",
                    },
                    {
                        "id": "customer-context.constraints",
                        "objective": "Clarify key technical and non-functional constraints",
                        "target_role_or_speaker": "AWS Expert",
                        "mustAsk": [
                            "From your perspective, what are the key constraints we need to keep in mind, such as scale, latency, compliance, security, or budget?",
                            "Are there any AWS service restrictions or regional constraints that are important for this customer?",
                        ],
                        "optionalAsk": ["Are there any hard deadlines or go-live windows the architecture must support?"],
                        "allowedTangents": ["SLAs", "compliance frameworks", "cost ceilings"],
                        "exitCriteria": "We know the main non-functional constraints that will drive architectural choices.",
                    },
                ],
            },
            {
                "id": "architecture-deep-dive",
                "title": "Proposed Serverless Architecture",
                "goals": [
                    "Walk through the high-level architecture",
                    "Discuss trade-offs and best practices",
                ],
                "beats": [
                    {
                        "id": "architecture.host-overview",
                        "objective": "Host gets the AWS Expert to describe the proposed architecture",
                        "target_role_or_speaker": "AWS Expert",
                        "mustAsk": [
                            "Could you give us a high-level overview of the proposed serverless architecture for this customer?",
                            "Which core AWS services are at the heart of this design and why?",
                        ],
                        "optionalAsk": ["Where do you see the biggest architectural trade-offs in this design?"],
                        "allowedTangents": ["Lambda", "API Gateway", "EventBridge", "DynamoDB", "SQS"],
                        "exitCriteria": "Audience has a clear mental picture of the main components and how they interact.",
                    },
                    {
                        "id": "architecture.dev-perspective",
                        "objective": "Capture the developer's perspective on implementation and DX",
                        "target_role_or_speaker": "ShellKode Developer",
                        "mustAsk": [
                            "As the developer building this, what are the key implementation challenges you anticipate?",
                            "How are you planning to structure the codebase and deployments to keep this serverless system maintainable?",
                        ],
                        "optionalAsk": ["What are your strategies around local development and testing for this architecture?"],
                        "allowedTangents": ["CI/CD", "IaC", "observability", "testing strategy"],
                        "exitCriteria": "We understand how the team will implement and maintain the architecture day to day.",
                    },
                ],
            },
            {
                "id": "wrapup",
                "title": "Key Takeaways and Closing",
                "goals": ["Summarize main lessons", "Give each speaker a final takeaway"],
                "beats": [
                    {
                        "id": "wrapup.round-robin",
                        "objective": "Each speaker shares one key takeaway",
                        "target_role_or_speaker": "All",
                        "mustAsk": [
                            "Before we close, I would like each of you to share one key takeaway or piece of advice about building on AWS serverless for this kind of customer."
                        ],
                        "optionalAsk": [],
                        "allowedTangents": ["personal experiences", "lessons learned"],
                        "exitCriteria": "Each speaker has shared one concise takeaway and the host can close the show.",
                    }
                ],
            },
        ],
    }


def python_to_dynamodb(value):
    """Convert a Python value to DynamoDB AttributeValue format."""
    from boto3.dynamodb.types import TypeSerializer
    serializer = TypeSerializer()
    return serializer.serialize(value)


def create_table(client):
    """Create the PodcastData table if it does not exist."""
    try:
        client.create_table(
            TableName=TABLE_NAME,
            KeySchema=[
                {"AttributeName": "pk", "KeyType": "HASH"},
                {"AttributeName": "sk", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "pk", "AttributeType": "S"},
                {"AttributeName": "sk", "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        print(f"Created table: {TABLE_NAME}. Waiting for it to be active...")
        waiter = client.get_waiter("table_exists")
        waiter.wait(TableName=TABLE_NAME)
        print(f"Table {TABLE_NAME} is active.")
    except ClientError as e:
        if e.response["Error"]["Code"] == "ResourceInUseException":
            print(f"Table {TABLE_NAME} already exists.")
        else:
            raise


def insert_run_of_show(client, item: dict):
    """Insert the RunOfShow item. Converts Python dict to DynamoDB format."""
    dynamo_item = {}
    for k, v in item.items():
        dynamo_item[k] = python_to_dynamodb(v)
    client.put_item(TableName=TABLE_NAME, Item=dynamo_item)
    print(f"Inserted RunOfShow: pk={item['pk']}, sk={item['sk']}, sections={len(item.get('sections', []))}")


def main():
    client = boto3.client("dynamodb", region_name=AWS_REGION)
    create_table(client)
    ros = get_demo_run_of_show()
    insert_run_of_show(client, ros)
    print("Done. You can now start the podcast with script_id=aws-serverless-best-practices, version=1.")


if __name__ == "__main__":
    main()
