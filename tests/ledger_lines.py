"""Lines of a ledger file in version 1 of the format that `docs/ledger-format.md` gives, for the
tests of the format, of capture and of the report.

Every value is made up: no call, person or run gave one.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping

# The value of a field that a line leaves out.
ABSENT = object()


def call_id(message: str) -> str:
    """The id of the call whose message id is given (R163)."""
    return hashlib.sha256(message.encode()).hexdigest()


def first_line(**changes: object) -> dict[str, object]:
    """A ledger file's first line, with the changes given."""
    line: dict[str, object] = {
        "ledger_format": 1,
        "release": "1.0.0",
        "refused_calls": 0,
        "left_out_consent": False,
        "left_out_age": False,
        "left_out_unknown_repository": False,
    }
    return changed(line, changes)


def entry(**changes: object) -> dict[str, object]:
    """The entry of a typical call, with the changes given."""
    line: dict[str, object] = {
        "call_id": call_id("msg_made_up"),
        "utc_day": "2026-12-31",
        "agent": "claude-code",
        "provider": "unknown",
        "model": "claude-opus-4-1-20250805",
        "subagent": False,
        "activity_type": "code-generation",
        "input_tokens": 12,
        "output_tokens": 1843,
        "cache_read_tokens": 98765,
        "cache_write_5m_tokens": 4321,
        "cache_write_1h_tokens": 0,
        "cache_write_unknown_lifetime_tokens": 0,
        "service_tier": "standard",
        "speed": "standard",
        "inference_region": "global",
        "web_search_requests": 0,
        "web_fetch_requests": 0,
        "read_without_stop_reason": False,
        "unknown_usage_field": False,
    }
    return changed(line, changes)


def changed(line: dict[str, object], changes: Mapping[str, object]) -> dict[str, object]:
    """The line with the changes given, a field of the value `ABSENT` left out and one that it
    lacks put last."""
    return {name: value for name, value in {**line, **changes}.items() if value is not ABSENT}


def written(line: Mapping[str, object]) -> str:
    """The line as capture writes it, with its line feed."""
    return json.dumps(line, separators=(",", ":")) + "\n"


def with_text(line: Mapping[str, object], **texts: str) -> str:
    """The line as capture writes it, but for each field given, whose value is the JSON text
    given for it, as `1e999` or `5.0`, which Python would write otherwise."""
    held = {name: f"<{name}>" if name in texts else value for name, value in line.items()}
    text = written(held)
    for name, value in texts.items():
        assert name in line, f"the line has no field {name}"
        text = text.replace(json.dumps(f"<{name}>"), value)
    return text
