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



def inspect_interface_mtu():
    """
    Inspect configured MTU values for network interfaces.

    This function only reads Windows network configuration.
    """

    powershell_command = """
    Get-NetIPInterface |
        Select-Object InterfaceAlias, AddressFamily, NlMtu |
        ConvertTo-Json -Compress
    """

    try:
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

        interfaces = []

        for config in configurations:
            interfaces.append({
                "name": config.get("InterfaceAlias"),
                "address_family": config.get("AddressFamily"),
                "mtu": config.get("NlMtu")
            })

        return {
            "success": True,
            "interfaces": interfaces,
            "error": None
        }

    except (
        subprocess.SubprocessError,
        OSError,
        json.JSONDecodeError
    ) as error:
        return {
            "success": False,
            "interfaces": [],
            "error": str(error)
        }



def calculate_interface_mss(mtu_result):
    """
    Calculate theoretical TCP MSS values from interface MTU.

    Assumes standard IP and TCP headers without options.
    """

    if not isinstance(mtu_result, dict):
        raise ValueError("Invalid MTU result.")

    if not mtu_result.get("success"):
        return {
            "success": False,
            "interfaces": [],
            "error": "MTU information is unavailable."
        }

    results = []

    for interface in mtu_result.get("interfaces", []):
        mtu = interface.get("mtu")
        address_family = interface.get("address_family")

        if not isinstance(mtu, int) or mtu <= 0 or mtu > 65535:
            continue

        if address_family == 2:
            ip_header = 20
            protocol = "IPv4"

        elif address_family == 23:
            ip_header = 40
            protocol = "IPv6"

        else:
            continue

        tcp_header = 20
        mss = mtu - ip_header - tcp_header

        results.append({
            "name": interface.get("name"),
            "protocol": protocol,
            "mtu": mtu,
            "mss": mss
        })

    return {
        "success": True,
        "interfaces": results,
        "error": None
    }
