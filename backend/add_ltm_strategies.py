#!/usr/bin/env python3
# Script to add Long-Term-Memory strategies to an existing Bedrock AgentCore Memory
# Usage: set AWS_REGION (default ap-south-1) and AGENTCORE_MEMORY_ID or pass --memory-id

import os
import time
import uuid
import argparse
import boto3
from botocore.exceptions import ClientError

DEFAULT_REGION = "ap-south-1"

def get_endpoint(region: str) -> str:
    return os.getenv("BEDROCK_AGENTCORE_CONTROL_ENDPOINT", f"https://bedrock-agentcore-control.{region}.amazonaws.com")

def build_strategies():
    return [
        {
            "summaryMemoryStrategy": {
                "name": "SessionSummarizer",
                "namespaces": ["/summaries/{actorId}/{sessionId}/"]
            }
        },
        {
            "userPreferenceMemoryStrategy": {
                "name": "PreferenceLearner",
                "namespaces": ["/preferences/{actorId}/"]
            }
        },
        {
            "semanticMemoryStrategy": {
                "name": "FactExtractor",
                "namespaces": ["/facts/{actorId}/"]
            }
        }
    ]

def client(region: str):
    return boto3.client("bedrock-agentcore-control", region_name=region, endpoint_url=get_endpoint(region))

def add_strategies(memory_id: str, region: str):
    c = client(region)
    strategies = build_strategies()
    params = {
        "memoryId": memory_id,
        "clientToken": str(uuid.uuid4()),
        "memoryStrategies": {"addMemoryStrategies": strategies},
    }
    print(f"Attaching {len(strategies)} strategies to memory {memory_id} in {region}...")
    try:
        resp = c.update_memory(**params)
        print("UpdateMemory response: added strategies (update accepted).")
        return True
    except ClientError as e:
        print("Failed to add strategies:", e)
        return False

def wait_for_strategies_active(memory_id: str, region: str, strategy_names, timeout: int = 300, poll_interval: int = 5):
    c = client(region)
    start = time.time()
    remaining = set(strategy_names)
    print(f"Waiting up to {timeout}s for strategies to become ACTIVE: {strategy_names}")
    while time.time() - start < timeout:
        try:
            resp = c.get_memory(memoryId=memory_id)
            mem = resp.get("memory", {})
            strategies = mem.get("strategies", [])
            for s in strategies:
                name = s.get("name")
                status = s.get("status", "").upper()
                if name in remaining and status == "ACTIVE":
                    print(f"Strategy {name} is ACTIVE")
                    remaining.remove(name)
            if not remaining:
                print("All strategies are ACTIVE")
                return True
        except ClientError as e:
            print("get_memory error while waiting:", e)
        time.sleep(poll_interval)
    if remaining:
        print("Timed out waiting for strategies. Remaining:", remaining)
        return False
    return True

def parse_args():
    p = argparse.ArgumentParser(description="Add LTM strategies to an AgentCore memory")
    p.add_argument("--memory-id", help="Memory ID (overrides AGENTCORE_MEMORY_ID env/.env)")
    p.add_argument("--region", default=os.getenv("AWS_REGION", DEFAULT_REGION), help="AWS region (default ap-south-1)")
    p.add_argument("--wait", action="store_true", help="Wait for strategies to become ACTIVE")
    p.add_argument("--timeout", type=int, default=300, help="Timeout in seconds when waiting for ACTIVE")
    p.add_argument("--poll-interval", type=int, default=5, help="Polling interval seconds when waiting")
    return p.parse_args()

def main():
    args = parse_args()
    memory_id = args.memory_id or os.getenv("AGENTCORE_MEMORY_ID")
    if not memory_id:
        env_path = os.path.join(os.path.dirname(__file__), ".env")
        if os.path.exists(env_path):
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip().startswith("AGENTCORE_MEMORY_ID"):
                        _, val = line.split("=", 1)
                        memory_id = val.strip()
                        break
    if not memory_id:
        print("Memory id not provided; set AGENTCORE_MEMORY_ID or pass --memory-id")
        return

    region = args.region
    success = add_strategies(memory_id, region)
    if not success:
        return

    if args.wait:
        names = ["SessionSummarizer", "PreferenceLearner", "FactExtractor"]
        ok = wait_for_strategies_active(memory_id, region, names, timeout=args.timeout, poll_interval=args.poll_interval)
        if not ok:
            print("Some strategies failed to become ACTIVE within timeout. Check the control-plane console for details.")
        else:
            print("LTM strategies attached and ACTIVE.")
    else:
        print("Strategies attached (not waiting for ACTIVE). Use --wait to poll for activation.")

if __name__ == "__main__":
    main()
