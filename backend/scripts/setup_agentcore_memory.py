#!/usr/bin/env python3
"""
One-time setup: add memory strategies to the existing AgentCore memory.

Adds:
  - semanticMemoryStrategy  (namespace: podcast/insights)
    Extracts key facts and speaker insights from each conversation turn.
  - summaryMemoryStrategy   (namespace: podcast/summaries)
    Summarises completed sections for cross-session recall.

Run once after creating the memory:
  cd aws_transcribe/backend
  python scripts/setup_agentcore_memory.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))

import boto3
from botocore.exceptions import ClientError

AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")
MEMORY_ID = os.getenv("AGENTCORE_MEMORY_ID", "")

if not MEMORY_ID:
    print("ERROR: AGENTCORE_MEMORY_ID not set in .env")
    sys.exit(1)


def main():
    control = boto3.client("bedrock-agentcore-control", region_name=AWS_REGION)

    # Check current state
    resp = control.get_memory(memoryId=MEMORY_ID)
    mem = resp.get("memory", {})
    existing = mem.get("memoryStrategies", [])
    print(f"Memory: {mem.get('name')}  status={mem.get('status')}")
    print(f"Existing strategies: {len(existing)}")
    for s in existing:
        print(f"  id={s.get('memoryStrategyId')} name={s.get('name')} type={s.get('type')}")

    if existing:
        print("\nStrategies already exist — nothing to do.")
        print("If you want to re-add them, delete the memory and recreate it first.")
        return

    strategies = [
        (
            "semanticMemoryStrategy",
            {
                "semanticMemoryStrategy": {
                    "name": "PodcastInsights",
                    "description": (
                        "Extracts key speaker insights, facts, and technical points "
                        "shared during each podcast turn so they can be recalled in "
                        "future sessions."
                    ),
                    "namespaces": ["podcast/insights"],
                }
            },
        ),
        (
            "summaryMemoryStrategy",
            {
                "summaryMemoryStrategy": {
                    "name": "PodcastSummaries",
                    "description": (
                        "Summarises completed podcast sections so the orchestrator "
                        "can quickly recall what was covered when restarting a shoot."
                    ),
                    "namespaces": ["podcast/summaries/{sessionId}"],
                }
            },
        ),
    ]

    for name, strategy in strategies:
        print(f"Adding {name} ...")
        try:
            control.update_memory(
                memoryId=MEMORY_ID,
                memoryStrategies={"addMemoryStrategies": [strategy]},
            )
            print(f"  ✓ {name} added.")
        except ClientError as e:
            print(f"  ERROR adding {name}: {e}")
            sys.exit(1)

    # Verify
    resp2 = control.get_memory(memoryId=MEMORY_ID)
    for s in resp2.get("memory", {}).get("memoryStrategies", []):
        print(f"  ✓ {s.get('name')} (id={s.get('memoryStrategyId')})")


if __name__ == "__main__":
    main()
