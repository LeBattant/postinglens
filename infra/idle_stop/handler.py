"""Stops the RDS database after a stretch with no connections (step 3.10, ADR-030).

A Lambda function of its own (`postinglens-db-idle-stop`, infra/README.md step 13), run every
15 minutes by an EventBridge rule. It stops the database when it has been running for at least
IDLE_HOURS and had no connection at any moment of that time, going by RDS's own
DatabaseConnections metric (RDS's internal sessions are not counted, so idle is exactly 0).

"Running for at least IDLE_HOURS" is read from the same metric: a stopped database publishes
nothing, so a window with gaps means it was stopped for part of it. A database just started, by
hand or by a deploy, is therefore left alone for IDLE_HOURS, whatever happens.

Only the standard library and boto3, which the Lambda Python runtime provides: deployed as a
zip of this one file.
"""

import json
import logging
import os
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import boto3

logger = logging.getLogger()
logger.setLevel(logging.INFO)

PERIOD_SECONDS = 300  # one datapoint per 5 minutes; RDS publishes the metric every minute
# Missing datapoints tolerated in a full window: CloudWatch can be a few minutes late with the
# newest ones. More missing than this means the database was not running the whole time.
MISSING_TOLERATED = 2


@dataclass(frozen=True, slots=True)
class Datapoint:
    timestamp: datetime
    maximum: float  # the most connections open at once in this period


@dataclass(frozen=True, slots=True)
class Decision:
    stop: bool
    reason: str


def decide(status: str, points: list[Datapoint], *, idle: timedelta) -> Decision:
    """Pure: the database's status and its connection datapoints over the last `idle` period."""
    hours = f"{idle.total_seconds() / 3600:g} h"
    if status != "available":
        return Decision(stop=False, reason=f"status is {status}")
    expected = int(idle.total_seconds() // PERIOD_SECONDS)
    if len(points) < expected - MISSING_TOLERATED:
        return Decision(
            stop=False,
            reason=f"running for less than {hours} ({len(points)} of {expected} datapoints)",
        )
    busiest = max(p.maximum for p in points)
    if busiest > 0:
        return Decision(stop=False, reason=f"up to {busiest:g} connections in the last {hours}")
    return Decision(stop=True, reason=f"no connections in the last {hours}")


def connections(cloudwatch: Any, db: str, *, start: datetime, end: datetime) -> list[Datapoint]:
    response = cloudwatch.get_metric_statistics(
        Namespace="AWS/RDS",
        MetricName="DatabaseConnections",
        Dimensions=[{"Name": "DBInstanceIdentifier", "Value": db}],
        StartTime=start,
        EndTime=end,
        Period=PERIOD_SECONDS,
        Statistics=["Maximum"],
    )
    return [Datapoint(d["Timestamp"], float(d["Maximum"])) for d in response["Datapoints"]]


def run(rds: Any, cloudwatch: Any, *, db: str, idle: timedelta, now: datetime) -> dict[str, Any]:
    status = rds.describe_db_instances(DBInstanceIdentifier=db)["DBInstances"][0][
        "DBInstanceStatus"
    ]
    # Metrics only matter for a running database (and are not fetched otherwise).
    points = connections(cloudwatch, db, start=now - idle, end=now) if status == "available" else []
    decision = decide(status, points, idle=idle)
    if decision.stop:
        rds.stop_db_instance(DBInstanceIdentifier=db)
    result = {"db": db, "status": status, "stopped": decision.stop, "reason": decision.reason}
    logger.info(json.dumps({"message": "idle check", **result}))
    return result


def handler(event: object, context: object) -> dict[str, Any]:
    return run(
        boto3.client("rds"),
        boto3.client("cloudwatch"),
        db=os.environ.get("DB_INSTANCE_ID", "postinglens"),
        idle=timedelta(hours=float(os.environ.get("IDLE_HOURS", "2"))),
        now=datetime.now(UTC),
    )
