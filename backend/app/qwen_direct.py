"""Optional Windows route for DashScope when a tunnel supplies synthetic DNS answers."""
import asyncio
from ipaddress import IPv4Address
import json
import os
import subprocess
import time

import httpx

HOST = "dashscope.aliyuncs.com"
_LOOKUP = r"""
$ErrorActionPreference = 'Stop'
$nic = [System.Net.NetworkInformation.NetworkInterface]::GetAllNetworkInterfaces() |
    Where-Object { $_.Name -eq $env:STYLEMATE_NIC -and $_.OperationalStatus -eq 'Up' } |
    Select-Object -First 1
$cfg = $nic.GetIPProperties()
$src = $cfg.UnicastAddresses.Address | Where-Object AddressFamily -eq InterNetwork | Select-Object -First 1
$dns = $cfg.DnsAddresses | Where-Object AddressFamily -eq InterNetwork | Select-Object -First 1
if (!$src -or !$dns) { throw 'Interface unavailable' }
$records = @(Resolve-DnsName -Name dashscope.aliyuncs.com -DnsOnly -Type A -QuickTimeout -Server $dns.IPAddressToString |
    Where-Object Type -eq A)
@{source=$src.IPAddressToString; ips=@($records.IPAddress); ttl=($records.TTL | Measure-Object -Minimum).Minimum} | ConvertTo-Json -Compress
"""


def resolve(interface):
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", _LOOKUP],
            capture_output=True, check=True, timeout=6, creationflags=subprocess.CREATE_NO_WINDOW,
            env={**os.environ, "STYLEMATE_NIC": interface},
        )
        data = json.loads(result.stdout)
        addresses = [IPv4Address(ip) for ip in data["ips"]]
        public = [str(ip) for ip in addresses if ip.is_global and not ip.is_multicast]
        if not public:
            raise ValueError("No public DashScope addresses")
        return str(IPv4Address(data["source"])), public, max(1, min(600, int(data["ttl"])))
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError) as exc:
        raise httpx.ConnectError("DashScope direct interface or DNS unavailable") from exc


class DirectQwen(httpx.AsyncBaseTransport):
    def __init__(self, interface):
        self.interface = interface
        self.lock = asyncio.Lock()
        self.expires = 0
        self.index = 0
        self.pools = {}

    async def refresh(self):
        async with self.lock:
            if self.expires <= time.monotonic():
                self.source, self.addresses, ttl = await asyncio.to_thread(resolve, self.interface)
                self.expires = time.monotonic() + ttl
                self.index = 0

    async def handle_async_request(self, request):
        if request.url.host != HOST or request.url.scheme != "https":
            raise httpx.ConnectError("Unexpected destination")
        await self.refresh()
        source = self.source
        if source not in self.pools:
            self.pools[source] = httpx.AsyncHTTPTransport(
                local_address=source, trust_env=False, limits=httpx.Limits(keepalive_expiry=30)
            )
        address = self.addresses[self.index % len(self.addresses)]
        # Only the socket destination changes. Keep the original Host and TLS verification name.
        routed = httpx.Request(request.method, request.url.copy_with(host=address),
                               headers=request.headers, stream=request.stream,
                               extensions={**request.extensions, "sni_hostname": HOST})
        try:
            return await self.pools[source].handle_async_request(routed)
        except httpx.ConnectTimeout:
            self.index += 1
            raise
        except httpx.ConnectError:
            self.expires = 0
            raise

    async def aclose(self):
        for pool in self.pools.values():
            await pool.aclose()


def direct_route():
    interface = os.getenv("QWEN_DIRECT_INTERFACE", "").strip()
    if interface and os.name == "nt" and os.getenv("AI_MODE") == "qwen":
        return DirectQwen(interface)
    return None
