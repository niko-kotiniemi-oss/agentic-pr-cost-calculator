"""The probe that CI runs before the tests in their network namespace, which fails where a
network can be reached.

R325 in `project-standards`, design decision 27 of `add-pr-cost-calculator` and DR-329 give
what it does. It fails unless the loopback interface is the only one that it sees and a
connection to each host to which CI's jobs first connect to install their tools fails, naming each
interface and host that it found, and otherwise says what it examined. CI runs it inside
the tests' namespace before them, and outside it, where it must fail.

Run it with `python3 scripts/no_network.py`. It uses the standard library only, and closes
each connection that it opens at once, sending nothing.
"""

from __future__ import annotations

import socket
import sys
from collections.abc import Callable, Sequence

# The hosts to which CI's jobs first connect to install their tools: the Python Package Index
# and the host of its files, GitHub, which serves the actions and ShellCheck's release, whose
# files it sends from a host of its own that the probe does not try, and npm's registry, from
# which a job installs OpenSpec before it runs the probe.
HOSTS = ("pypi.org", "files.pythonhosted.org", "github.com", "registry.npmjs.org")
LOOPBACK = "lo"
PORT = 443
# How long a connection may take before the probe counts its host as out of reach.
TIMEOUT = 10.0


def connects(host: str) -> bool:
    """Whether a connection to `host` opens; it is closed again at once."""
    try:
        with socket.create_connection((host, PORT), timeout=TIMEOUT):
            return True
    except OSError:
        return False


def problems(interfaces: Sequence[str], reachable: Callable[[str], bool]) -> list[str]:
    """What departs from no network: each interface other than the loopback one, and each
    host that a connection reaches. No interface at all is a problem too, since the probe
    would then have examined nothing."""
    if not interfaces:
        return ["found no interface, not even the loopback one"]
    found = [
        f"an interface other than the loopback one: {name}"
        for name in interfaces
        if name != LOOPBACK
    ]
    found += [f"a connection to {host} succeeds" for host in HOSTS if reachable(host)]
    return found


def main() -> int:
    found = problems([name for _, name in socket.if_nameindex()], connects)
    for each in found:
        print(f"no_network: {each}", file=sys.stderr)
    if found:
        return 1
    hosts = f"{', '.join(HOSTS[:-1])} or {HOSTS[-1]}"
    print(f"no_network: the loopback interface alone, and no connection to {hosts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
