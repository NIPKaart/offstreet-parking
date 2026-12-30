"""Deliver a complete offstreet catalog or observation object to private R2."""

from __future__ import annotations

import asyncio
import base64
import fcntl
import hashlib
import json
import os
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.datasets import DATASETS, Dataset
from app.export import MAX_BYTES, encode, export_dataset, validate_payload
from app.observations import collect_observations
from app.records import SourceError

if TYPE_CHECKING:
    from pathlib import Path

    from botocore.client import BaseClient


def put(client: BaseClient, bucket: str, key: str, data: bytes) -> None:
    """Create an immutable object; verify matching bytes after an uncertain PUT."""
    digest = hashlib.sha256(data).hexdigest()
    print(f"Uploading {key} sha256={digest}", flush=True)
    try:
        client.put_object(
            Bucket=bucket,
            Key=key,
            Body=data,
            ContentType="application/json",
            ChecksumSHA256=base64.b64encode(hashlib.sha256(data).digest()).decode(
                "ascii"
            ),
            Metadata={"sha256": digest},
            IfNoneMatch="*",
        )
    except ClientError as error:
        if error.response["ResponseMetadata"]["HTTPStatusCode"] != 412:
            raise
        response = client.get_object(Bucket=bucket, Key=key)
        with response["Body"] as stream:
            existing = stream.read(MAX_BYTES + 1)
        if existing != data:
            message = "Remote delivery identity already exists with different bytes"
            raise ValueError(message) from error


def delivery_dataset(code: str, kind: str) -> Dataset:
    """Reject disabled deliveries before accessing files or fetching data."""
    dataset = DATASETS[code]
    if not dataset.enabled_for(kind):
        msg = f"{code} delivery disabled for {kind}"
        raise SourceError(msg)
    return dataset


def upload(client: BaseClient, bucket: str, pending: Path, code: str) -> str:
    """Validate the persisted catalog and upload exactly those bytes."""
    dataset = delivery_dataset(code, "catalog")
    with pending.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        message = "Pending delivery exceeds 32 MiB"
        raise ValueError(message)
    payload = json.loads(data)
    validate_payload(payload, dataset)
    key = f"offstreet/{payload['dataset']}/{UUID(payload['delivery_id'])}.json"
    put(client, bucket, key, data)
    return key


def run_once(client: BaseClient, bucket: str, directory: Path, code: str) -> str:
    """Keep the pending catalog until acknowledged; never fetch its replacement."""
    dataset = delivery_dataset(code, "catalog")
    directory = directory / dataset.code
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "delivery.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        pending = directory / "pending.json"
        if not pending.exists():
            for temporary in directory.glob(".parking-*.tmp"):
                temporary.unlink()
            asyncio.run(export_dataset(code, pending))
        sync_directory(directory)
        key = upload(client, bucket, pending, code)
        pending.replace(directory / "last.json")
        sync_directory(directory)
        print(f"Delivered {key}", flush=True)
        return key


def deliver_observations(client: BaseClient, bucket: str, code: str) -> str:
    """Fetch and upload once; on failure nothing is kept, the next run is newer."""
    delivery_dataset(code, "observations")
    payload = asyncio.run(collect_observations(code))
    fetched_at = datetime.fromisoformat(payload["fetched_at"])
    key = (
        f"offstreet-observations/{payload['dataset']}/"
        f"{fetched_at:%Y%m%dT%H%M%SZ}-{payload['delivery_id']}.json"
    )
    put(client, bucket, key, encode(payload))
    print(f"Delivered {key}", flush=True)
    return key


def sync_directory(directory: Path) -> None:
    """Persist renames before acknowledging delivery or starting its upload."""
    descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


class ConfigurationError(Exception):
    """Report invalid non-secret delivery settings."""


def failure_reason(error: BaseException) -> str:
    """Describe the underlying failure without logging response text or credentials."""
    for _ in range(5):  # Bound traversal even for cyclic exception chains.
        if error.__cause__ is None:
            break
        error = error.__cause__

    name = type(error).__name__
    status = getattr(error, "status", None)
    if isinstance(error, ClientError):
        status = error.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
    if isinstance(status, int) and 400 <= status < 600:
        return f"{name}, HTTP {status}"

    trace = error.__traceback__
    if trace is None:
        return name
    while trace.tb_next is not None:
        trace = trace.tb_next
    frame = trace.tb_frame
    module = frame.f_globals.get("__name__", "unknown")
    return f"{name} in {module}.{frame.f_code.co_name}:{trace.tb_lineno}"


def deliver(code: str, kind: str, directory: Path) -> bool:
    """Deliver a single enabled dataset and keep credentials out of errors."""
    delivery_dataset(code, kind)
    try:
        endpoint = os.environ["R2_ENDPOINT"]
        bucket = os.environ["R2_BUCKET"]
        if not endpoint.startswith("https://") or not bucket:
            msg = "R2_ENDPOINT must use HTTPS and R2_BUCKET must be set"
            raise ConfigurationError(msg)
        client = boto3.client(
            "s3",
            endpoint_url=endpoint,
            region_name="auto",
            aws_access_key_id=os.environ["AWS_ACCESS_KEY_ID"],
            aws_secret_access_key=os.environ["AWS_SECRET_ACCESS_KEY"],
            config=Config(
                connect_timeout=10,
                read_timeout=30,
                retries={"mode": "standard", "total_max_attempts": 3},
                request_checksum_calculation="when_required",
                response_checksum_validation="when_required",
            ),
        )
        if kind == "observations":
            deliver_observations(client, bucket, code)
        else:
            run_once(client, bucket, directory, code)
    except (
        BotoCoreError,
        ClientError,
        SourceError,
        OSError,
        ValueError,
        TypeError,
        KeyError,
    ) as error:
        print(
            f"{code} {kind} failed ({failure_reason(error)}); nothing new delivered",
            flush=True,
        )
        return False
    return True
