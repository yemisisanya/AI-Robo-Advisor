"""Real-time budget: the chat calls these while the client waits."""

import time

import numpy as np

from tests.conftest import COMPLETE_ANSWERS


def _p95(client, path, body, runs=15):
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        assert client.post(path, json=body).status_code == 200
        times.append(time.perf_counter() - start)
    return float(np.percentile(times, 95))


def test_advise_under_300ms(client):
    assert _p95(client, "/advise", {"answers": COMPLETE_ANSWERS}) < 0.30


def test_optimize_under_150ms(client):
    body = {"tickers": ["XIC.TO", "XAW.TO", "VEE.TO", "ZAG.TO", "XSTH.TO", "CASH.TO"], "risk_level": "balanced"}
    assert _p95(client, "/optimize", body) < 0.15


def test_question_step_is_instant(client):
    assert _p95(client, "/advise", {"answers": {"horizon": "gt15"}}) < 0.02
