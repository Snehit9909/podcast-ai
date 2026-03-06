#!/usr/bin/env python3
"""
Update DynamoDB with the KODEAI/Medkart Run of Show for ~45 minute podcast.

Based on Draft3: 10 questions mapped to individual sections so the orchestrator
can restart from any question if the live shoot breaks mid-session.

Personas: Shellkode (implementer), AWS (platform),
          Medkart CEO (Ankur), Medkart CTO (Varun).

Usage:
  cd aws_transcribe/backend
  python scripts/update_kodeai_run_of_show.py

Requires: AWS credentials, boto3. Set AWS_REGION and PODCAST_TABLE_NAME in .env.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))

import boto3
from botocore.exceptions import ClientError

AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")
TABLE_NAME = os.getenv("PODCAST_TABLE_NAME", "PodcastData")


def get_kodeai_run_of_show():
    """
    KODEAI/Medkart Run of Show -- ~45 min conversation (Draft3).
    4 personas: Shellkode, AWS, Medkart CEO, Medkart CTO.
    10 sections, one per question, so the shoot can restart from any section.
    """
    return {
        "pk": "SCRIPT#aws-serverless-best-practices",
        "sk": "VERSION#1",
        "type": "SCRIPT",
        "title": "KODEAI and Medkart: AI-Powered Health Assistant",
        "topic": "KODEAI and Medkart: AI-Powered Health Assistant with AWS Bedrock",
        "version": 1,
        "sections": [
            # ---- Q1: Context Framing (~2-3 min) ----
            {
                "id": "q1-context-framing",
                "title": "Context Framing",
                "goals": [
                    "Frame the core business problem",
                    "Establish why AI was necessary, not just interesting",
                ],
                "beats": [
                    {
                        "id": "q1-context-framing.main",
                        "objective": "Medkart CEO explains the business problem that made AI necessary",
                        "target_role_or_speaker": "Medkart CEO",
                        "mustAsk": [
                            (
                                "Medkart serves over 900,000 customers across 100 plus stores, "
                                "making generic medicines accessible and affordable. Before we get "
                                "into the solution, what was the core business problem that made AI "
                                "not just interesting, but necessary for Medkart's next phase of growth?"
                            ),
                        ],
                        "optionalAsk": [
                            (
                                "Varun, from a technical standpoint, what was the data reality "
                                "before AI? Fragmented prescriptions, lab reports, inventory across "
                                "different systems?"
                            ),
                        ],
                        "allowedTangents": [
                            "mission gap", "scale challenge", "trust imperative",
                            "customer experience", "healthcare AI adoption",
                        ],
                        "exitCriteria": "Clear picture of the business problem and why AI was necessary.",
                    },
                ],
            },
            # ---- Q2: Establishing the Use Case (~4-5 min) ----
            {
                "id": "q2-use-cases",
                "title": "Establishing the Use Cases",
                "goals": [
                    "Walk through the POC use case end to end",
                    "Explain the architecture decisions",
                ],
                "beats": [
                    {
                        "id": "q2-use-cases.main",
                        "objective": "Medkart CTO and Shellkode walk through the POC use case and architecture",
                        "target_role_or_speaker": "Medkart CTO",
                        "mustAsk": [
                            (
                                "Walk us through the use case that was built as a POC. "
                                "What does the system actually do end to end, "
                                "and what did the proof of concept set out to validate?"
                            ),
                        ],
                        "optionalAsk": [
                            (
                                "What were the key architecture decisions? FastAPI backend, "
                                "Bedrock Agents for orchestration, Textract for OCR. How deep "
                                "was the integration with Medkart's existing systems?"
                            ),
                            (
                                "How critical was prompt engineering in a healthcare context "
                                "where hallucination is not an option?"
                            ),
                        ],
                        "allowedTangents": [
                            "POC", "proof of concept", "health chatbot", "prescription analysis",
                            "lab report summarization", "OTP authentication", "inventory matching",
                            "FastAPI", "Bedrock Agents", "Textract", "Lambda", "S3", "RDS",
                            "prompt engineering", "inventory API",
                        ],
                        "exitCriteria": "Audience understands the POC use case, what it validated, and the architecture.",
                    },
                ],
            },
            # ---- Q3: KODEAI Pillar K - Know (~4 min) ----
            {
                "id": "q3-know",
                "title": "KODEAI Pillar: Know",
                "goals": [
                    "Explain the Know pillar: data reality, readiness assessment",
                    "Show what would have gone wrong without it",
                ],
                "beats": [
                    {
                        "id": "q3-know.main",
                        "objective": "Shellkode anchors the Know pillar discussion",
                        "target_role_or_speaker": "Shellkode",
                        "mustAsk": [
                            (
                                "KODEAI starts with Know, understanding your data reality, "
                                "request patterns, and cost exposure before building anything. "
                                "What did Medkart's readiness assessment look like before the "
                                "first line of code was written, and what would have gone wrong "
                                "without it?"
                            ),
                        ],
                        "optionalAsk": [
                            (
                                "You mentioned 900,000 existing records that needed ingestion. "
                                "How did you plan for that data pipeline, and what did the "
                                "readiness matrix actually look like?"
                            ),
                            (
                                "Varun, what kinds of sample documents did you need to provide, "
                                "and how did that force you to think differently about what "
                                "customers actually ask?"
                            ),
                            (
                                "From a cloud readiness perspective, how did you model the cost "
                                "upfront so there were no surprises?"
                            ),
                        ],
                        "allowedTangents": [
                            "readiness matrix", "data integrity", "prescription formats",
                            "load assumptions", "historical data ingestion", "PoC trap",
                            "cloud readiness audit", "cost modeling",
                        ],
                        "exitCriteria": "Audience understands the Know pillar and why readiness assessment matters.",
                    },
                ],
            },
            # ---- Q4: KODEAI Pillar O - Orchestrate (~4 min) ----
            {
                "id": "q4-orchestrate",
                "title": "KODEAI Pillar: Orchestrate",
                "goals": [
                    "Explain governance and guardrails in healthcare AI",
                    "Show how accuracy benchmarks and API mediation keep AI safe",
                ],
                "beats": [
                    {
                        "id": "q4-orchestrate.main",
                        "objective": "Shellkode anchors the Orchestrate pillar discussion",
                        "target_role_or_speaker": "Shellkode",
                        "mustAsk": [
                            (
                                "In healthcare, a wrong recommendation is not just a bad user "
                                "experience, it is a liability. How did you orchestrate guardrails "
                                "to ensure the AI stayed accurate, safe, and within bounds, "
                                "especially when dealing with medicine suggestions and health advice?"
                            ),
                        ],
                        "optionalAsk": [
                            (
                                "You mentioned Shadow AI being the new Shadow IT. How did "
                                "controlled prompt engineering and API mediation prevent "
                                "unmonitored agent behavior?"
                            ),
                            (
                                "How was Policy as Code enforced? IAM permissions, resource "
                                "policies, and token usage metering?"
                            ),
                            (
                                "Varun, what boundaries did you define for what the AI is "
                                "allowed to do versus what it is not?"
                            ),
                        ],
                        "allowedTangents": [
                            "shadow AI", "guardrails", "medical hallucination",
                            "accuracy benchmarks", "API mediation", "policy as code",
                            "inference tax", "token usage", "OTP authentication",
                        ],
                        "exitCriteria": "Audience understands how governance and guardrails were orchestrated.",
                    },
                ],
            },
            # ---- Q5: KODEAI Pillar D - Design (~4 min) ----
            {
                "id": "q5-design",
                "title": "KODEAI Pillar: Design",
                "goals": [
                    "Explain domain-aware design vs generic chatbot wrapper",
                    "Show the integration mesh and domain-specific prompt design",
                ],
                "beats": [
                    {
                        "id": "q5-design.main",
                        "objective": "Shellkode anchors the Design pillar discussion",
                        "target_role_or_speaker": "Shellkode",
                        "mustAsk": [
                            (
                                "Generic AI fails at scale, especially in a domain as specific "
                                "as pharmaceutical retail. How was the system designed to be "
                                "deeply domain-aware, integrating with Medkart's inventory, "
                                "prescription formats, and customer health profiles rather than "
                                "being a generic chatbot wrapper?"
                            ),
                        ],
                        "optionalAsk": [
                            (
                                "You said you did not need a better model, you needed a better "
                                "way for the model to talk to Medkart's systems. Can you unpack "
                                "that integration mesh?"
                            ),
                            (
                                "Varun, how did you shift from thinking about a chatbot to "
                                "thinking about a domain agent that processes prescriptions, "
                                "matches inventory, and schedules reminders?"
                            ),
                            (
                                "How do Bedrock Knowledge Bases and RAG patterns ensure the AI "
                                "is grounded in Medkart's actual data?"
                            ),
                        ],
                        "allowedTangents": [
                            "integration mesh", "domain-specific prompts", "medical terminology",
                            "prescription processing", "medicine alternatives", "drug equivalencies",
                            "multi-language NLP", "personalization", "RAG patterns",
                        ],
                        "exitCriteria": "Audience understands domain-aware design and integration depth.",
                    },
                ],
            },
            # ---- Q6: KODEAI Pillar E - Engineer (~4 min) ----
            {
                "id": "q6-engineer",
                "title": "KODEAI Pillar: Engineer",
                "goals": [
                    "Explain production engineering decisions",
                    "Show milestone-gated rollout and cost-per-request modeling",
                ],
                "beats": [
                    {
                        "id": "q6-engineer.main",
                        "objective": "Shellkode anchors the Engineer pillar discussion",
                        "target_role_or_speaker": "Shellkode",
                        "mustAsk": [
                            (
                                "Production exposes everything pilots hide. What engineering "
                                "decisions were made to ensure this system could handle "
                                "real-world traffic, concurrent users, variable document quality, "
                                "and cost predictability without breaking?"
                            ),
                        ],
                        "optionalAsk": [
                            (
                                "You moved beyond the project mindset to PlatformOps, merging "
                                "MLOps, DevOps, and CloudOps. How did milestone-gated rollout "
                                "work in practice?"
                            ),
                            (
                                "How did Lambda handle elastic compute and concurrency without "
                                "manual scaling?"
                            ),
                            (
                                "Varun, what were the defined constraints like file size limits, "
                                "supported formats, and processing time expectations?"
                            ),
                        ],
                        "allowedTangents": [
                            "PlatformOps", "CI/CD pipeline", "milestone-gated rollout",
                            "cost-per-request", "UAT", "extraction accuracy",
                            "Lambda", "CloudWatch", "S3 lifecycle", "production isolation",
                        ],
                        "exitCriteria": "Audience understands production engineering and gated rollout approach.",
                    },
                ],
            },
            # ---- Q7: KODEAI Pillar A - Accelerate (~4 min) ----
            {
                "id": "q7-accelerate",
                "title": "KODEAI Pillar: Accelerate",
                "goals": [
                    "Explain acceleration through the Pilot Factory model",
                    "Show how KODE readiness stabilized risk before acceleration",
                ],
                "beats": [
                    {
                        "id": "q7-accelerate.main",
                        "objective": "Medkart CTO leads the Accelerate pillar discussion",
                        "target_role_or_speaker": "Medkart CTO",
                        "mustAsk": [
                            (
                                "The A in KODEAI is Accelerate, but acceleration without the "
                                "prior layers of Know, Orchestrate, Design, and Engineer is just "
                                "accumulating risk. How was the rollout structured to move fast "
                                "without breaking things, and what metrics defined success at "
                                "each stage?"
                            ),
                        ],
                        "optionalAsk": [
                            (
                                "Can you walk through how KODE readiness stabilized risk before "
                                "you accelerated? What did the phased rollout across use cases "
                                "actually look like?"
                            ),
                            (
                                "Shellkode, you described acceleration as gated progression, "
                                "not parallel chaos. What were the week-by-week milestones?"
                            ),
                            (
                                "From a CEO perspective, why was unmanaged acceleration an "
                                "existential risk in healthcare?"
                            ),
                        ],
                        "allowedTangents": [
                            "pilot factory", "gated progression", "phased rollout",
                            "kill criteria", "extraction accuracy targets", "cost-per-action",
                            "serverless sandboxes", "telemetry-driven decisions", "rollback paths",
                        ],
                        "exitCriteria": "Audience understands structured acceleration and success metrics.",
                    },
                ],
            },
            # ---- Q8: Future AI Initiatives (~5 min) ----
            {
                "id": "q8-future",
                "title": "Future AI Initiatives",
                "goals": [
                    "Discuss what is next for Medkart's AI journey",
                    "Show how KODE foundation enables rapid expansion",
                ],
                "beats": [
                    {
                        "id": "q8-future.main",
                        "objective": "Medkart CEO leads discussion on future AI vision",
                        "target_role_or_speaker": "Medkart CEO",
                        "mustAsk": [
                            (
                                "Now that the Health Assistant is live and the KODE foundation "
                                "is stable, what is next for Medkart's AI journey? How will "
                                "the principles from this implementation shape your future "
                                "AI initiatives as you expand beyond these three use cases?"
                            ),
                        ],
                        "optionalAsk": [
                            (
                                "You mentioned voice-based AI interactions for customers who "
                                "are not comfortable typing. How important is that for Tier 2 "
                                "and Tier 3 city demographics?"
                            ),
                            (
                                "Varun, what does the technical roadmap look like? Agentic "
                                "expansion, advanced OCR, real-time inventory intelligence?"
                            ),
                            (
                                "Shellkode, how does the Pilot Factory model mean Medkart can "
                                "now spin up new AI use cases in weeks, not months?"
                            ),
                        ],
                        "allowedTangents": [
                            "proactive health management", "voice AI", "loyalty intelligence",
                            "agentic expansion", "advanced OCR", "demand forecasting",
                            "conversational commerce", "AI platform vs AI project",
                        ],
                        "exitCriteria": "Audience understands Medkart's AI vision and how KODE enables it.",
                    },
                ],
            },
            # ---- Q9: KODEAI Pillar I - Iterate (~4 min) ----
            {
                "id": "q9-iterate",
                "title": "KODEAI Pillar: Iterate",
                "goals": [
                    "Explain continuous improvement and feedback loops",
                    "Show how the system gets smarter over time",
                ],
                "beats": [
                    {
                        "id": "q9-iterate.main",
                        "objective": "Shellkode anchors the Iterate pillar discussion",
                        "target_role_or_speaker": "Shellkode",
                        "mustAsk": [
                            (
                                "The final pillar of KODEAI is Iterate, the idea that AI systems "
                                "must continuously learn, improve, and adapt. How is the Medkart "
                                "Health Assistant designed to get smarter over time, and what "
                                "feedback loops are in place to drive continuous improvement?"
                            ),
                        ],
                        "optionalAsk": [
                            (
                                "You treat prompts like code, versioned, tested, and rolled out "
                                "through controlled pipelines. How does that work in practice "
                                "alongside accuracy tracking dashboards?"
                            ),
                            (
                                "Varun, how does the pharmacist-in-the-loop feedback work? "
                                "When OCR gets a medicine name wrong, how do corrections feed "
                                "back into prompt optimization?"
                            ),
                            (
                                "How does Bedrock's model evaluation tooling help you benchmark "
                                "new model versions before switching?"
                            ),
                        ],
                        "allowedTangents": [
                            "feedback architecture", "prompt versioning", "accuracy dashboards",
                            "model evolution readiness", "pharmacist-in-the-loop",
                            "A/B testing", "regional language iteration", "cost-per-iteration",
                        ],
                        "exitCriteria": "Audience understands continuous iteration and feedback loops.",
                    },
                ],
            },
            # ---- Q10: Synthesis and CTA (~4-5 min) ----
            {
                "id": "q10-synthesis",
                "title": "Synthesis and CTA",
                "goals": [
                    "Each participant shares one key insight",
                    "Shellkode closes with KODEAI Readiness Assessment CTA",
                ],
                "beats": [
                    {
                        "id": "q10-synthesis.main",
                        "objective": "Each participant delivers one key insight, Shellkode closes with CTA",
                        "target_role_or_speaker": "All",
                        "mustAsk": [
                            (
                                "Let us bring it all together. If you were advising another "
                                "enterprise, whether in healthcare, retail, or any domain, that "
                                "is sitting on valuable data and considering AI but unsure where "
                                "to start, what would be your single most important piece of "
                                "advice? And how does the KODEAI Readiness Assessment help them "
                                "take that first structured step?"
                            ),
                        ],
                        "optionalAsk": [
                            (
                                "For anyone watching who wants to take that first step, how "
                                "can they reach out for the KODEAI Readiness Assessment Workshop?"
                            ),
                        ],
                        "allowedTangents": [
                            "readiness assessment", "problem-first approach",
                            "governance as steering wheel", "data readiness",
                            "platform thinking", "cost predictability",
                            "KODEAI workshop", "call to action",
                        ],
                        "exitCriteria": "Each speaker has shared one key insight and CTA is delivered.",
                    },
                ],
            },
        ],
    }


def python_to_dynamodb(value):
    """Convert Python value to DynamoDB AttributeValue format."""
    from boto3.dynamodb.types import TypeSerializer
    serializer = TypeSerializer()
    return serializer.serialize(value)


def upsert_run_of_show(client, item: dict):
    """Insert or update the RunOfShow item in DynamoDB."""
    dynamo_item = {}
    for k, v in item.items():
        dynamo_item[k] = python_to_dynamodb(v)
    client.put_item(TableName=TABLE_NAME, Item=dynamo_item)
    sections = item.get("sections", [])
    must_ask_count = sum(
        len(b.get("mustAsk", []))
        for s in sections
        for b in s.get("beats", [])
    )
    print(f"✓ Upserted RunOfShow: pk={item['pk']}, sk={item['sk']}")
    print(f"  Sections: {len(sections)}, mustAsk questions: {must_ask_count}")
    print(f"  Topic: {item.get('topic', 'N/A')}")


def ensure_table(client):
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
        print(f"Created table {TABLE_NAME}. Waiting for it to be active...")
        waiter = client.get_waiter("table_exists")
        waiter.wait(TableName=TABLE_NAME)
    except ClientError as e:
        if e.response["Error"]["Code"] != "ResourceInUseException":
            raise


def main():
    client = boto3.client("dynamodb", region_name=AWS_REGION)
    ensure_table(client)
    ros = get_kodeai_run_of_show()
    try:
        upsert_run_of_show(client, ros)
        print("\nDone. Default script_id=aws-serverless-best-practices, version=1.")
    except ClientError as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
