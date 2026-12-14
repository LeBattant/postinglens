"""The RDS idle stop (infra/idle_stop/handler.py, ADR-030): when it stops the database, and when
it must not."""

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from infra.idle_stop.handler import PERIOD_SECONDS, Datapoint, decide, run

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
IDLE = timedelta(hours=2)
FULL = int(IDLE.total_seconds() // PERIOD_SECONDS)  # 24 datapoints in two hours


def points(*maxima: float) -> list[Datapoint]:
    """Datapoints for the window, oldest first, one per period."""
    return [
        Datapoint(NOW - IDLE + timedelta(seconds=PERIOD_SECONDS * i), m)
        for i, m in enumerate(maxima)
    ]


def test_stops_a_database_with_no_connections_for_the_whole_window() -> None:
    decision = decide("available", points(*[0] * FULL), idle=IDLE)

    assert decision.stop
    assert decision.reason == "no connections in the last 2 h"


def test_one_connection_anywhere_in_the_window_keeps_it_running() -> None:
    maxima = [0.0] * FULL
    maxima[3] = 1  # someone used it an hour and three quarters ago

    decision = decide("available", points(*maxima), idle=IDLE)

    assert not decision.stop
    assert decision.reason == "up to 1 connections in the last 2 h"


def test_a_few_late_datapoints_are_tolerated() -> None:
    assert decide("available", points(*[0] * (FULL - 2)), idle=IDLE).stop


@pytest.mark.parametrize("count", [0, 6, FULL - 3], ids=["none", "half-hour", "gap"])
def test_a_database_running_for_less_than_the_window_is_left_alone(count: int) -> None:
    # Just started (by hand or by a deploy), or stopped for part of the window: a stopped
    # database publishes no datapoints.
    decision = decide("available", points(*[0] * count), idle=IDLE)

    assert not decision.stop
    assert decision.reason.startswith("running for less than 2 h")


@pytest.mark.parametrize("status", ["stopped", "stopping", "starting", "backing-up"])
def test_only_an_available_database_is_stopped(status: str) -> None:
    decision = decide(status, points(*[0] * FULL), idle=IDLE)

    assert not decision.stop
    assert decision.reason == f"status is {status}"


class FakeRds:
    def __init__(self, status: str) -> None:
        self.status = status
        self.stopped: list[str] = []

    def describe_db_instances(self, *, DBInstanceIdentifier: str) -> dict[str, Any]:
        return {"DBInstances": [{"DBInstanceStatus": self.status}]}

    def stop_db_instance(self, *, DBInstanceIdentifier: str) -> None:
        self.stopped.append(DBInstanceIdentifier)


class FakeCloudWatch:
    def __init__(self, maxima: list[float]) -> None:
        self.maxima = maxima
        self.requests: list[dict[str, Any]] = []

    def get_metric_statistics(self, **request: Any) -> dict[str, Any]:
        self.requests.append(request)
        return {
            "Datapoints": [
                {"Timestamp": p.timestamp, "Maximum": p.maximum} for p in points(*self.maxima)
            ]
        }


def test_run_stops_an_idle_database_and_asks_for_the_right_metric() -> None:
    rds, cloudwatch = FakeRds("available"), FakeCloudWatch([0] * FULL)

    result = run(rds, cloudwatch, db="postinglens", idle=IDLE, now=NOW)

    assert rds.stopped == ["postinglens"]
    assert result == {
        "db": "postinglens",
        "status": "available",
        "stopped": True,
        "reason": "no connections in the last 2 h",
    }
    (request,) = cloudwatch.requests
    assert (request["Namespace"], request["MetricName"]) == ("AWS/RDS", "DatabaseConnections")
    assert request["Dimensions"] == [{"Name": "DBInstanceIdentifier", "Value": "postinglens"}]
    assert (request["StartTime"], request["EndTime"]) == (NOW - IDLE, NOW)
    assert request["Statistics"] == ["Maximum"]


def test_run_leaves_a_used_database_running() -> None:
    rds = FakeRds("available")

    result = run(rds, FakeCloudWatch([0] * (FULL - 1) + [2]), db="postinglens", idle=IDLE, now=NOW)

    assert rds.stopped == []
    assert result["stopped"] is False


def test_run_does_not_read_metrics_for_a_stopped_database() -> None:
    rds, cloudwatch = FakeRds("stopped"), FakeCloudWatch([])

    result = run(rds, cloudwatch, db="postinglens", idle=IDLE, now=NOW)

    assert cloudwatch.requests == []
    assert rds.stopped == []
    assert result["reason"] == "status is stopped"
