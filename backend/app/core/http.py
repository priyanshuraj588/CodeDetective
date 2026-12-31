"""Size- and time-bounded JSON transport for the two fixed service adapters."""

import json
import time

import httpx


def read_json(url, *, timeout, payload=None):
    deadline = time.monotonic() + timeout
    with (
        httpx.Client(
            trust_env=False,
            follow_redirects=False,
            timeout=timeout,
            headers={"Accept-Encoding": "identity"},
        ) as client,
        client.stream("GET" if payload is None else "POST", url, json=payload) as response,
    ):
        response.raise_for_status()
        if response.headers.get("content-encoding", "identity") != "identity":
            raise ValueError("Unsupported response encoding")
        body = bytearray()
        for chunk in response.iter_bytes():
            if len(body) + len(chunk) > 512_000 or time.monotonic() > deadline:
                raise ValueError("Service response exceeds limits")
            body.extend(chunk)
    try:
        data = json.loads(body)
    except RecursionError as exc:
        raise ValueError("Invalid service JSON") from exc
    if not isinstance(data, dict):
        raise TypeError("Expected a JSON object")
    return data
