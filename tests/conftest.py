"""What every test here runs under: a guard that fails a test which reaches for the network,
and the Hypothesis profile that CI loads.

R325 and R326 in `project-standards`, design decision 27 of `add-pr-cost-calculator` and
DR-329 give what this file holds. From `pytest_configure` on, the socket module's calls
that open a connection, send to an address or look up a host raise `NetworkRefusedError` and
record what they were given, and each phase of a test that made one fails, naming each
address or host, even where the code under test caught the error, as a client that retries
on `OSError` does. The guard sees only this process: CI runs the tests in a network
namespace of their own, which holds the processes that they start too (DR-329).

Hypothesis registers a profile named `ci` itself, which derandomises every property-based
test and keeps no database of examples. This file loads it where the variable `CI` is
`true`, as GitHub sets it, and Hypothesis's default profile elsewhere, whatever else
Hypothesis reads to guess that it runs in CI (R326).
"""

from __future__ import annotations

import os
import socket
from collections.abc import Callable, Generator, Mapping
from typing import Any, NoReturn

import pytest
from hypothesis import settings


class NetworkRefusedError(OSError):
    """What the guard raises in place of a connection, a send or a lookup."""


# What the guard refused since the last phase of a test was reported.
REFUSED: list[str] = []


def named(address: object) -> str:
    """An address as a reader names it: a host and its port, with an IPv6 host in brackets,
    or the address as it is."""
    if isinstance(address, tuple) and len(address) >= 2:
        host, port = address[0], address[1]
        return f"[{host}]:{port}" if ":" in str(host) else f"{host}:{port}"
    return str(address)


def refuse(what: str) -> NoReturn:
    REFUSED.append(what)
    raise NetworkRefusedError(f"no test may reach the network, and this one {what}")


def connect(self: socket.socket, address: Any) -> None:
    refuse(f"connects to {named(address)}")


def connect_ex(self: socket.socket, address: Any) -> int:
    refuse(f"connects to {named(address)}")


def sendto(self: socket.socket, data: Any, *rest: Any) -> int:
    # `sendto(data, address)` or `sendto(data, flags, address)`: the address comes last.
    refuse(f"sends to {named(rest[-1])}")


def sendmsg(self: socket.socket, buffers: Any, *rest: Any) -> int:
    # `sendmsg(buffers, ancdata, flags, address)`: with no address, or None, a socket sends
    # only where it is connected, which `connect` refuses, as to the other of a pair.
    if len(rest) >= 3 and rest[2] is not None:
        refuse(f"sends to {named(rest[2])}")
    return super(socket.socket, self).sendmsg(buffers, *rest)


def getaddrinfo(host: Any, *rest: Any, **options: Any) -> Any:
    refuse(f"looks up {named(host)}")


def gethostbyname(host: str) -> str:
    refuse(f"looks up {host}")


def gethostbyname_ex(host: str) -> Any:
    refuse(f"looks up {host}")


def gethostbyaddr(address: str) -> Any:
    refuse(f"looks up {address}")


def getnameinfo(address: Any, flags: int) -> Any:
    refuse(f"looks up {named(address)}")


# Each call that the guard takes the place of, by what holds it and its name. A TLS socket
# connects through `socket.socket.connect`, and `socket.create_connection` and every client
# of the standard library look the host up first.
GUARDS: tuple[tuple[object, str, Callable[..., Any]], ...] = (
    (socket.socket, "connect", connect),
    (socket.socket, "connect_ex", connect_ex),
    (socket.socket, "sendto", sendto),
    (socket.socket, "sendmsg", sendmsg),
    (socket, "getaddrinfo", getaddrinfo),
    (socket, "gethostbyname", gethostbyname),
    (socket, "gethostbyname_ex", gethostbyname_ex),
    (socket, "gethostbyaddr", gethostbyaddr),
    (socket, "getnameinfo", getnameinfo),
)


def pytest_configure(config: pytest.Config) -> None:
    for owner, name, guard in GUARDS:
        setattr(owner, name, guard)


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_makereport(
    item: pytest.Item, call: pytest.CallInfo[None]
) -> Generator[None, pytest.TestReport, pytest.TestReport]:
    """Fails each phase of a test that reached for the network, after every other plugin,
    such as the one that marks a test expected to fail, has made its report. What a test
    reached is named beside the reason that it failed for, where it failed already."""
    report = yield
    refused = list(REFUSED)
    REFUSED.clear()
    if refused:
        message = "\n".join(
            f"No test may reach the network, and this one {what}." for what in refused
        )
        if report.failed:
            report.sections.append(("the network", message))
        else:
            report.outcome = "failed"
            report.longrepr = message
    return report


def hypothesis_profile(environ: Mapping[str, str]) -> str:
    """The Hypothesis profile that the tests load: `ci` where `CI` is `true`, and the
    default profile elsewhere."""
    return "ci" if environ.get("CI") == "true" else "default"


settings.load_profile(hypothesis_profile(os.environ))
