"""
Storage helpers for podcast run-of-show and (optionally) session data.

For the demo we keep things simple and only read the script (RunOfShow)
from a single DynamoDB table:

  Table name: PODCAST_TABLE_NAME env or "PodcastData"
  PK: pk (string)
  SK: sk (string)

Scripts are stored as:
  pk = f"SCRIPT#{script_id}"
  sk = f"VERSION#{version}"

The item should contain at least:
  - title
  - topic
  - version
  - sections: [ { id, title, goals, beats: [ ... ] } ]

This module is deliberately small so it is easy to evolve later
to also store sessions / turns if needed.
"""

from __future__ import annotations

import os
import logging
from typing import Any, Dict, Optional

import boto3
from botocore.exceptions import ClientError

from config import AWS_REGION

logger = logging.getLogger("podcast_storage")

TABLE_NAME = os.getenv("PODCAST_TABLE_NAME", "PodcastData")


def _dynamodb():
    """Create a DynamoDB client for the configured region."""
    return boto3.client("dynamodb", region_name=AWS_REGION)


def get_run_of_show(script_id: str, version: int = 1) -> Optional[Dict[str, Any]]:
    """
    Fetch a RunOfShow (script) document from DynamoDB.

    The table must contain an item with:
      pk = f"SCRIPT#{script_id}"
      sk = f"VERSION#{version}"
    and a top-level JSON structure in DynamoDB's attribute map form.

    Returns a plain Python dict (after type deserialisation) or None
    if the item is not found or an error occurs.
    """
    pk = f"SCRIPT#{script_id}"
    sk = f"VERSION#{version}"

    logger.info(
        "Fetching RunOfShow from DynamoDB",
        extra={"table": TABLE_NAME, "pk": pk, "sk": sk, "script_id": script_id, "version": version},
    )

    client = _dynamodb()
    try:
        resp = client.get_item(
            TableName=TABLE_NAME,
            Key={"pk": {"S": pk}, "sk": {"S": sk}},
        )
    except ClientError as e:
        logger.error(f"❌ Failed to fetch RunOfShow from DynamoDB: {e}")
        return None

    item = resp.get("Item")
    if not item:
        logger.warning(
            "No RunOfShow item found in DynamoDB",
            extra={"table": TABLE_NAME, "pk": pk, "sk": sk},
        )
        return None

    # Use the built-in TypeDeserializer to convert DynamoDB JSON to Python types
    from boto3.dynamodb.types import TypeDeserializer

    deserializer = TypeDeserializer()
    result: Dict[str, Any] = {}
    for key, value in item.items():
        result[key] = deserializer.deserialize(value)

    logger.info(
        "Loaded RunOfShow from DynamoDB",
        extra={
            "script_id": script_id,
            "version": version,
            "sections": len(result.get("sections", [])),
        },
    )
    return result

