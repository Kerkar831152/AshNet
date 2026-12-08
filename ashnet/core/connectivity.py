import re
import subprocess

from ashnet.core.network_info import get_network_interfaces

def extract_latency(output):
    """
    Extract minimum, maximum and average latency from ping output.
    """

    pattern = r"Minimum = (\d+)ms, Maximum = (\d+)ms, Average = (\d+)ms"

    match = re.search(pattern, output)

    if not match:
        return None

    return {
        "minimum_latency": int(match.group(1)),
        "maximum_latency": int(match.group(2)),
        "average_latency": int(match.group(3))
    }

def extract_packet_stats(output):
    """
    Extract sent, received, lost packets and packet loss percentage.
    """

    pattern = r"Packets:\s+Sent = (\d+), Received = (\d+), Lost = (\d+) \((\d+)% loss\)"

    match = re.search(pattern, output)

    if not match:
        return None

    return {
        "packets_sent": int(match.group(1)),
        "packets_received": int(match.group(2)),
        "packets_lost": int(match.group(3)),
        "packet_loss": int(match.group(4))
    }

def ping_host(host, count=4):
    """
    Ping a host and return the command output.
    """

    if not isinstance(count, int) or isinstance(count, bool) or count < 1:
        raise ValueError("Ping count must be a positive integer.")

    result = subprocess.run(
        ["ping.exe", "-n", str(count), host],
        capture_output=True,
        text=True,
        timeout=(count * 5) + 5
    )

    return result.stdout


def check_gateway_connectivity(count=4):
    """
    Automatically find and ping the default gateway
    of each active network interface.
    """

    interfaces = get_network_interfaces()

    results = []

    for interface in interfaces:

        for gateway in interface["gateway"]:

            output = ping_host(gateway, count)

            latency = extract_latency(output)
            packet_stats = extract_packet_stats(output)

            results.append({
                "interface": interface["name"],
                "gateway": gateway,
                "output": output,
                "latency": latency,
                "packet_stats": packet_stats
            })

    return results