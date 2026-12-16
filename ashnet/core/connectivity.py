
import re
import subprocess
import socket
import time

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
    Ping a host and safely return the command output.
    """

    if not isinstance(count, int) or isinstance(count, bool) or count < 1:
        raise ValueError("Ping count must be a positive integer.")

    if not isinstance(host, str) or not host.strip():
        raise ValueError("A valid gateway address is required.")

    try:
        result = subprocess.run(
            ["ping.exe", "-n", str(count), host],
            capture_output=True,
            text=True,
            timeout=(count * 5) + 5
        )

        return {
            "success": result.returncode == 0,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "return_code": result.returncode,
            "error": None
        }

    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "stdout": "",
            "stderr": "",
            "return_code": None,
            "error": "Ping command timed out."
        }

    except FileNotFoundError:
        return {
            "success": False,
            "stdout": "",
            "stderr": "",
            "return_code": None,
            "error": "Windows ping command was not found."
        }

    except OSError as error:
        return {
            "success": False,
            "stdout": "",
            "stderr": "",
            "return_code": None,
            "error": str(error)
        }


def check_gateway_connectivity(count=4):
    """
    Automatically find and ping the default gateway
    of each active network interface.
    """

    interfaces = get_network_interfaces()

    results = []

    for interface in interfaces:

        for gateway in interface["gateway"]:

            ping_result = ping_host(gateway, count)

            output = ping_result["stdout"]

            latency = extract_latency(output)
            packet_stats = extract_packet_stats(output)

            results.append({
                "interface": interface["name"],
                "gateway": gateway,
                "command_success": ping_result["success"],
                "return_code": ping_result["return_code"],
                "error": ping_result["error"],
                "stderr": ping_result["stderr"],
                "output": output,
                "latency": latency,
                "packet_stats": packet_stats
            })

    return results


def check_external_connectivity(host="8.8.8.8", count=4):
    """
    Check whether the computer can reach an external IP address.
    This function only performs a read-only ping test.
    """

    ping_result = ping_host(host, count)

    output = ping_result["stdout"]

    latency = extract_latency(output)
    packet_stats = extract_packet_stats(output)

    if ping_result["error"]:
        network_status = "execution_error"
    elif packet_stats is None:
        network_status = "unknown"
    elif packet_stats["packets_received"] == 0:
        network_status = "unreachable"
    elif packet_stats["packets_lost"] > 0:
        network_status = "partial_packet_loss"
    else:
        network_status = "reachable"

    return {
        "host": host,
        "network_status": network_status,
        "command_success": ping_result["success"],
        "return_code": ping_result["return_code"],
        "error": ping_result["error"],
        "stderr": ping_result["stderr"],
        "output": output,
        "latency": latency,
        "packet_stats": packet_stats
    }


def check_dns_resolution(domain):
    """
    Resolve the hostname of the currently accessed website.

    Uses the computer's configured DNS resolution system.
    Returns resolved IP addresses and resolution time.
    """

    if not isinstance(domain, str) or not domain.strip():
        raise ValueError("A valid website hostname is required.")

    domain = domain.strip().rstrip(".")

    if (
        "://" in domain
        or "/" in domain
        or any(character.isspace() for character in domain)
    ):
        raise ValueError("Provide a hostname, not a complete URL.")

    start_time = time.perf_counter()

    try:
        results = socket.getaddrinfo(
            domain,
            None,
            type=socket.SOCK_STREAM
        )

        response_time = (time.perf_counter() - start_time) * 1000

        addresses = sorted({
            result[4][0]
            for result in results
        })

        return {
            "domain": domain,
            "success": bool(addresses),
            "resolved_addresses": addresses,
            "response_time_ms": round(response_time, 2),
            "error": None if addresses else "No IP addresses were returned."
        }

    except socket.gaierror as error:
        response_time = (time.perf_counter() - start_time) * 1000

        return {
            "domain": domain,
            "success": False,
            "resolved_addresses": [],
            "response_time_ms": round(response_time, 2),
            "error": str(error)
        }

    except OSError as error:
        response_time = (time.perf_counter() - start_time) * 1000

        return {
            "domain": domain,
            "success": False,
            "resolved_addresses": [],
            "response_time_ms": round(response_time, 2),
            "error": str(error)
        }


def assess_network_health(gateway_results, external_result, dns_result):
    """
    Combine gateway, external IP and DNS results
    to assess overall network health.
    """

    findings = []

    # 1. Assess gateway connectivity

    gateway_states = []

    for result in gateway_results:
        stats = result["packet_stats"]

        if result["error"]:
            gateway_states.append("execution_error")

        elif stats is None:
            gateway_states.append("unknown")

        elif stats["packets_received"] == 0:
            gateway_states.append("unreachable")

        elif stats["packets_lost"] > 0:
            gateway_states.append("partial_packet_loss")

        else:
            gateway_states.append("reachable")

    if not gateway_states:
        gateway_status = "unknown"
        findings.append("No default gateway was available for testing.")

    elif any(state in ("reachable", "partial_packet_loss")
             for state in gateway_states):

        gateway_status = (
            "partial_packet_loss"
            if "partial_packet_loss" in gateway_states
            else "reachable"
        )

    elif all(state == "unreachable" for state in gateway_states):
        gateway_status = "unreachable"
        findings.append("The default gateway could not be reached.")

    else:
        gateway_status = "unknown"
        findings.append("Gateway connectivity could not be determined.")

    # 2. Assess external connectivity

    external_status = external_result["network_status"]

    if external_status == "unreachable":
        findings.append(
            "The external IP could not be reached. "
            "There may be an upstream connectivity or ICMP issue."
        )

    elif external_status == "partial_packet_loss":
        findings.append(
            "The external IP test experienced packet loss."
        )

    elif external_status == "execution_error":
        findings.append(
            "The external connectivity test could not execute."
        )

    elif external_status == "unknown":
        findings.append(
            "External connectivity could not be determined."
        )

    # 3. Assess DNS resolution

    if not dns_result["success"]:
        findings.append(
            "DNS resolution failed. Domain names may not resolve correctly."
        )

    # 4. Determine overall network status

    if gateway_status == "unreachable":
        overall_status = "local_connectivity_issue"

    elif gateway_status == "unknown":
        overall_status = "inconclusive"

    elif external_status == "unreachable":
        overall_status = "external_connectivity_issue"

    elif external_status in ("execution_error", "unknown"):
        overall_status = "inconclusive"

    elif gateway_status == "partial_packet_loss":
        overall_status = "local_packet_loss"

    elif external_status == "partial_packet_loss":
        overall_status = "external_packet_loss"

    elif not dns_result["success"]:
        overall_status = "dns_resolution_issue"

    else:
        overall_status = "healthy"

    if overall_status == "healthy":
        findings.append(
            "Gateway, external IP and DNS checks all succeeded."
        )

    return {
        "overall_status": overall_status,
        "gateway_status": gateway_status,
        "external_status": external_status,
        "dns_status": (
            "success" if dns_result["success"] else "failed"
        ),
        "findings": findings
    }


def analyze_packet_loss(gateway_results, external_results):
    """
    Compare packet loss at the gateway and external destinations.

    This function only analyses existing diagnostic results.
    It does not execute network commands.
    """

    findings = []

    gateway_sent = 0
    gateway_lost = 0
    gateway_tests = 0

    for result in gateway_results:
        stats = result.get("packet_stats")

        if stats:
            gateway_sent += stats["packets_sent"]
            gateway_lost += stats["packets_lost"]
            gateway_tests += 1

    external_data = []

    for result in external_results:
        stats = result.get("packet_stats")

        if stats:
            external_data.append({
                "host": result["host"],
                "sent": stats["packets_sent"],
                "lost": stats["packets_lost"]
            })

    gateway_loss = (
        gateway_lost > 0 if gateway_tests > 0 else None
    )

    affected_destinations = [
        item for item in external_data
        if item["lost"] > 0
    ]

    if gateway_loss is None:
        status = "inconclusive"
        findings.append(
            "Gateway packet-loss information was unavailable."
        )

    elif gateway_loss:
        status = "possible_local_network_packet_loss"
        findings.append(
            "Packet loss was observed when communicating with the gateway."
        )

    elif not external_data:
        status = "inconclusive"
        findings.append(
            "No valid external packet statistics were available."
        )

    elif not affected_destinations:
        status = "no_packet_loss_detected"
        findings.append(
            "No packet loss was detected in the tested destinations."
        )

    elif len(affected_destinations) == 1 and len(external_data) > 1:
        status = "possible_destination_or_route_specific_loss"
        findings.append(
            "Packet loss was observed at only one external destination."
        )

    else:
        status = "possible_upstream_packet_loss"
        findings.append(
            "Multiple external destinations experienced packet loss "
            "while the gateway test showed no loss."
        )

    external_summary = []

    for item in external_data:
        percentage = (
            item["lost"] / item["sent"] * 100
            if item["sent"] > 0 else 0
        )

        external_summary.append({
            "host": item["host"],
            "packets_lost": item["lost"],
            "packets_sent": item["sent"],
            "packet_loss_percent": round(percentage, 2)
        })

    gateway_percentage = (
        gateway_lost / gateway_sent * 100
        if gateway_sent > 0 else None
    )

    return {
        "status": status,
        "gateway_packet_loss_percent": (
            round(gateway_percentage, 2)
            if gateway_percentage is not None else None
        ),
        "external_results": external_summary,
        "findings": findings
    }


def extract_ping_times(output):
    """
    Extract individual ping response times from Windows ping output.

    A response displayed as <1ms is represented as 0.5ms
    for calculation purposes.
    """

    if not isinstance(output, str):
        return []

    matches = re.findall(
        r"time([=<])(\d+(?:\.\d+)?)ms",
        output,
        re.IGNORECASE
    )

    response_times = []

    for operator, value in matches:
        latency = float(value)

        if operator == "<":
            latency = latency / 2

        response_times.append(latency)

    return response_times


def analyze_latency(gateway_results, external_results):
    """
    Analyse latency variation and detect unusually high responses.

    Jitter is calculated as the average absolute difference
    between consecutive ping response times.
    """

    analysis_results = []
    findings = []

    all_results = []

    for result in gateway_results:
        all_results.append({
            "destination": result.get("gateway", "Unknown gateway"),
            "type": "gateway",
            "output": result.get("output", "")
        })

    for result in external_results:
        all_results.append({
            "destination": result.get("host", "Unknown destination"),
            "type": "external",
            "output": result.get("output", "")
        })

    for result in all_results:

        times = extract_ping_times(result["output"])

        if not times:
            analysis_results.append({
                "destination": result["destination"],
                "type": result["type"],
                "samples": 0,
                "average_latency_ms": None,
                "minimum_latency_ms": None,
                "maximum_latency_ms": None,
                "jitter_ms": None,
                "spikes": [],
                "error": "No ping response times were available."
            })

            continue

        average = sum(times) / len(times)
        minimum = min(times)
        maximum = max(times)

        differences = [
            abs(times[i] - times[i - 1])
            for i in range(1, len(times))
        ]

        jitter = (
            sum(differences) / len(differences)
            if differences else 0
        )

        spike_threshold = max(average * 3, average + 20)

        spikes = [
            round(value, 2)
            for value in times
            if value > spike_threshold
        ]

        analysis_results.append({
            "destination": result["destination"],
            "type": result["type"],
            "samples": len(times),
            "average_latency_ms": round(average, 2),
            "minimum_latency_ms": round(minimum, 2),
            "maximum_latency_ms": round(maximum, 2),
            "jitter_ms": round(jitter, 2),
            "spike_threshold_ms": round(spike_threshold, 2),
            "spikes": spikes,
            "error": None
        })

        if spikes:
            findings.append(
                f"Unusually high latency responses detected for "
                f'{result["destination"]}.'
            )

        if jitter >= 20:
            findings.append(
                f'High latency variation detected for '
                f'{result["destination"]}.'
            )

    if not findings:
        findings.append(
            "No significant latency spikes or high jitter were detected."
        )

    return {
        "results": analysis_results,
        "findings": findings
    }
