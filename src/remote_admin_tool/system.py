from __future__ import annotations

import getpass
import os
import platform
import socket
from dataclasses import asdict, dataclass


@dataclass(slots=True)
class SystemInfo:
    hostname: str
    fqdn: str
    username: str
    platform: str
    release: str
    version: str
    machine: str
    processor: str
    python_version: str
    ip_addresses: list[str]
    cwd: str


def get_ip_addresses(hostname: str) -> list[str]:
    addresses: set[str] = set()
    try:
        _, _, ips = socket.gethostbyname_ex(hostname)
        addresses.update(ips)
    except socket.gaierror:
        pass
    try:
        addresses.add(socket.gethostbyname(socket.gethostname()))
    except socket.gaierror:
        pass
    return sorted(addresses)


def collect_system_info() -> dict[str, object]:
    hostname = socket.gethostname()
    info = SystemInfo(
        hostname=hostname,
        fqdn=socket.getfqdn(),
        username=getpass.getuser(),
        platform=platform.system(),
        release=platform.release(),
        version=platform.version(),
        machine=platform.machine(),
        processor=platform.processor(),
        python_version=platform.python_version(),
        ip_addresses=get_ip_addresses(hostname),
        cwd=os.getcwd(),
    )
    return asdict(info)
