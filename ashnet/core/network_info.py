import psutil
import socket
import subprocess
import json

def get_windows_network_config():
    """
    Retrieve gateway and DNS information from Windows.
    This function only reads network configuration.
    """

    powershell_command = """
    $configs = @(Get-NetIPConfiguration | ForEach-Object {
        [PSCustomObject]@{
            InterfaceAlias = $_.InterfaceAlias
            Gateway = @($_.IPv4DefaultGateway | ForEach-Object {
                $_.NextHop
            })
            DNS = @($_.DNSServer.ServerAddresses)
        }
    })

    ConvertTo-Json -InputObject $configs -Compress
    """

    result = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            powershell_command
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=10
    )

    configurations = json.loads(result.stdout)

    if isinstance(configurations, dict):
        configurations = [configurations]

    network_config = {}

    for config in configurations:
        network_config[config["InterfaceAlias"]] = {
            "gateway": config.get("Gateway") or [],
            "dns": config.get("DNS") or []
        }

    return network_config


def get_network_interfaces():
    """
    Retrieve active network interfaces and their IPv4 addresses,
    default gateways and DNS servers.
    """

    interfaces = psutil.net_if_addrs()
    interface_stats = psutil.net_if_stats()

    windows_config = get_windows_network_config()

    results = []

    for name, addresses in interfaces.items():

        stats = interface_stats.get(name)

        if not stats or not stats.isup:
            continue

        ipv4_addresses = []

        for address in addresses:
            if address.family == socket.AF_INET:
                ipv4_addresses.append(address.address)

        if not ipv4_addresses:
            continue

        config = windows_config.get(name, {})
        gateways = [
            gateway
            for gateway in (config.get("gateway") or [])
            if isinstance(gateway, str) and gateway.strip()
        ]

        results.append({
            "name": name,
            "ipv4": ipv4_addresses,
            "gateway": gateways,
            "dns": config.get("dns", []),
            "is_up": stats.isup,
            "speed": stats.speed
        })

    return results
