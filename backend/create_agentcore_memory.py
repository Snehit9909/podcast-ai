#!/usr/bin/env python3
import os
import time
import uuid
import boto3
from botocore.exceptions import ClientError

# Region forced to ap-south-1 unless overridden
REGION = os.getenv("AWS_REGION", os.getenv("AWS_DEFAULT_REGION", "ap-south-1"))
# The desired logical name from your code/.env (may contain chars invalid for control-plane 'name')
ORIGINAL_NAME = os.getenv("AGENTCORE_MEMORY_ID", "PodcastAgentMemory-C82Mbb6cTH").strip()
ENDPOINT = os.getenv("BEDROCK_AGENTCORE_CONTROL_ENDPOINT", f"https://bedrock-agentcore-control.{REGION}.amazonaws.com")
MEM_EXEC_ROLE = os.getenv("AGENTCORE_MEMORY_ROLE_ARN")  # optional
EVENT_EXPIRY_DAYS = int(os.getenv("AGENTCORE_EVENT_EXPIRY_DAYS", "90"))
POLL_INTERVAL = int(os.getenv("AGENTCORE_POLL_INTERVAL", "5"))
MAX_WAIT = int(os.getenv("AGENTCORE_MAX_WAIT", "300"))

def client():
    return boto3.client("bedrock-agentcore-control", region_name=REGION, endpoint_url=ENDPOINT)

def create_memory():
    c = client()
    # The control-plane enforces: [a-zA-Z][a-zA-Z0-9_]{0,47}
    # Build a sanitized name that conforms and keep the original name in description
    import re

    def sanitize(name: str) -> str:
        s = re.sub(r'[^A-Za-z0-9_]', '_', name)
        if not re.match(r'^[A-Za-z]', s):
            s = 'M' + s
        return s[:48]

    safe_name = sanitize(ORIGINAL_NAME)
    params = {"name": safe_name, "eventExpiryDuration": EVENT_EXPIRY_DAYS, "clientToken": str(uuid.uuid4())}
    # include original name in description so it's easy to correlate
    if ORIGINAL_NAME and ORIGINAL_NAME != safe_name:
        params["description"] = f"displayName={ORIGINAL_NAME}"

    if MEM_EXEC_ROLE:
        params["memoryExecutionRoleArn"] = MEM_EXEC_ROLE

    print("Creating memory with control-plane name:", safe_name)
    try:
        resp = c.create_memory(**params)
    except ClientError as e:
        # If validation still fails for some reason, try a generated fallback name
        code = e.response.get('Error', {}).get('Code', '')
        print(f"create_memory failed ({code}): {e}, attempting fallback name...")
        fallback = 'memory_' + str(uuid.uuid4())[:8]
        params['name'] = fallback
        params.pop('description', None)
        resp = c.create_memory(**params)

    memory = resp.get("memory", {})
    memory_id = memory.get("id") or memory.get("memoryId") or safe_name
    print("Create response id:", memory_id)
    return memory_id

def wait_for_active(memory_id):
    c = client()
    print("Waiting for memory to become ACTIVE (timeout:", MAX_WAIT, "s)...")
    start = time.time()
    while time.time() - start < MAX_WAIT:
        try:
            resp = c.get_memory(memoryId=memory_id)
            mem = resp.get("memory", {})
            status = mem.get("status", "").upper()
            print("Status:", status)
            if status == "ACTIVE":
                print("Memory ACTIVE:", memory_id)
                return mem
        except ClientError as e:
            print("get_memory error, retrying:", e)
        time.sleep(POLL_INTERVAL)
    raise TimeoutError(f"Memory {memory_id} did not become ACTIVE within {MAX_WAIT} seconds")

if __name__ == "__main__":
    mid = create_memory()
    mem = wait_for_active(mid)
    final_id = mem.get("id", mid)
    print("\nFINAL_MEMORY_ID=" + final_id)
    # Update backend/.env with the exact memory id used by the SDK
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    try:
        line = f"AGENTCORE_MEMORY_ID={final_id}\n"
        if os.path.exists(env_path):
            with open(env_path, "r", encoding="utf-8") as f:
                contents = f.read()

            if "AGENTCORE_MEMORY_ID" in contents:
                import re

                contents = re.sub(r"^AGENTCORE_MEMORY_ID.*$", line.strip(), contents, flags=re.M)
            else:
                contents = contents.rstrip() + "\n" + line

            with open(env_path, "w", encoding="utf-8") as f:
                f.write(contents)
            print("Updated", env_path)
        else:
            with open(env_path, "w", encoding="utf-8") as f:
                f.write(line)
            print("Created", env_path)
    except Exception as e:
        print("Failed to update .env:", e)