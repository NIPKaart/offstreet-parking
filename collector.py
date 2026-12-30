"""Deliver a complete offstreet catalog or observation object to private R2."""

from __future__ import annotations

import argparse
import asyncio
import base64
import fcntl
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING
from uuid import UUID

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.cli import add_selection, selection
from app.datasets import DATASETS, Dataset, cities_for
from app.export import MAX_BYTES, encode, export_dataset, validate_payload
from app.observations import collect_observations
from app.records import SourceError

if TYPE_CHECKING:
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


def delivery_dataset(city: str, kind: str) -> Dataset:
    """Reject disabled deliveries before accessing files or fetching data."""
    dataset = DATASETS[city]
    if not dataset.enabled_for(kind):
        msg = f"{city} delivery disabled for {kind}"
        raise SourceError(msg)
    return dataset


def upload(
    client: BaseClient, bucket: str, pending: Path, city: str = "amsterdam"
) -> str:
    """Validate the persisted catalog and upload exactly those bytes."""
    dataset = delivery_dataset(city, "catalog")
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


def run_once(
    client: BaseClient, bucket: str, directory: Path, city: str = "amsterdam"
) -> str:
    """Keep the pending catalog until acknowledged; never fetch its replacement."""
    dataset = delivery_dataset(city, "catalog")
    directory = directory / dataset.code
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "delivery.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        pending = directory / "pending.json"
        if not pending.exists():
            for temporary in directory.glob(".parking-*.tmp"):
                temporary.unlink()
            asyncio.run(export_dataset(city, pending))
        sync_directory(directory)
        key = upload(client, bucket, pending, city)
        pending.replace(directory / "last.json")
        sync_directory(directory)
        print(f"Delivered {key}", flush=True)
        return key


def deliver_observations(
    client: BaseClient, bucket: str, city: str = "amsterdam"
) -> str:
    """Fetch and upload once; on failure nothing is kept, the next run is newer."""
    delivery_dataset(city, "observations")
    payload = asyncio.run(collect_observations(city))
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


def main(argv: list[str] | None = None) -> int:
    """Require R2 credentials and keep credential-bearing errors out of logs."""
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    configure(parser, required=False)
    return deliver(parser, parser.parse_args(argv))


def configure(parser: argparse.ArgumentParser, *, required: bool = True) -> None:
    """Only legacy invocations default to all enabled datasets."""
    add_selection(parser, required=required)
    parser.add_argument("--directory", type=Path, default=Path("/data"))


def deliver(parser: argparse.ArgumentParser, args: argparse.Namespace) -> int:
    """Check delivery flags before credentials, pending files or source requests."""
    cities = cities_for(args.kind)
    if selected := selection(args):
        if selected not in cities:
            parser.error(f"{selected} delivery disabled for {args.kind}")
        cities = [selected]
    if not cities:
        return 0
    try:
        endpoint = os.environ["R2_ENDPOINT"]
        bucket = os.environ["R2_BUCKET"]
        if not endpoint.startswith("https://") or not bucket:
            parser.error("R2_ENDPOINT must use HTTPS and R2_BUCKET must be set")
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
        failed = False
        for city in cities:
            try:
                if args.kind == "observations":
                    deliver_observations(client, bucket, city)
                else:
                    run_once(client, bucket, args.directory, city)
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
                    f"{city} {args.kind} failed ({type(error).__name__}); "
                    "nothing new delivered",
                    flush=True,
                )
                failed = True
    except (
        BotoCoreError,
        ClientError,
        SourceError,
        OSError,
        ValueError,
        TypeError,
        KeyError,
    ) as error:
        parser.exit(
            1, f"Collector failed ({type(error).__name__}); nothing new delivered\n"
        )
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
