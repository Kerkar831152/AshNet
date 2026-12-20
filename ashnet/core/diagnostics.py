
def _create_finding(severity, category, interface, message, recommendation):
    return {
        "severity": severity,
        "category": category,
        "interface": interface,
        "message": message,
        "recommendation": recommendation
    }


def diagnose_network_interfaces(interfaces):
    findings = []

    if not interfaces:
        findings.append(
            _create_finding(
                "critical",
                "network",
                None,
                "No active network interfaces with IPv4 addresses were detected.",
                "Check whether the network adapter is enabled and configured."
            )
        )
        return findings

    for interface in interfaces:
        name = interface.get("name", "Unknown")

        if name.lower().startswith("loopback"):
            continue

        if not interface.get("is_up", False):
            findings.append(
                _create_finding(
                    "warning",
                    "network",
                    name,
                    f"Network interface '{name}' is not active.",
                    "Check the adapter status and physical or wireless connection."
                )
            )
            continue

        ipv4_addresses = interface.get("ipv4") or []
        gateways = interface.get("gateway") or []
        dns_servers = interface.get("dns") or []

        if not ipv4_addresses:
            findings.append(
                _create_finding(
                    "warning",
                    "ip_configuration",
                    name,
                    "No IPv4 address is configured.",
                    "Check DHCP configuration or the manually assigned IP address."
                )
            )

        for address in ipv4_addresses:
            if address.startswith("169.254."):
                findings.append(
                    _create_finding(
                        "warning",
                        "ip_configuration",
                        name,
                        f"Address {address} is an IPv4 link-local address.",
                        "Check DHCP availability and whether the adapter obtained a normal network address."
                    )
                )

            elif address == "0.0.0.0":
                findings.append(
                    _create_finding(
                        "warning",
                        "ip_configuration",
                        name,
                        "An unspecified IPv4 address was detected.",
                        "Check the adapter's IP configuration."
                    )
                )

        if not gateways:
            findings.append(
                _create_finding(
                    "warning",
                    "gateway",
                    name,
                    "No default gateway is configured.",
                    "Check the router configuration and the adapter's gateway settings."
                )
            )

        if not dns_servers:
            findings.append(
                _create_finding(
                    "warning",
                    "dns",
                    name,
                    "No DNS servers are configured.",
                    "Check the DNS configuration provided by DHCP or configured manually."
                )
            )

    return findings


def diagnose_dns_resolution(result):
    findings = []

    if not result:
        return findings

    if not result.get("success", False):
        hostname = result.get(
            "domain",
            result.get("hostname", "Unknown")
        )

        findings.append(
            _create_finding(
                "warning",
                "dns",
                None,
                f"DNS resolution failed for '{hostname}'.",
                "Check DNS server configuration and network connectivity. Retry the lookup before changing DNS settings."
            )
        )

    return findings


def diagnose_tcp_connections(result):
    findings = []

    if not result or not result.get("success", False):
        return findings

    states = result.get("states", {})
    close_wait = states.get("CLOSE_WAIT", 0)

    if close_wait >= 10:
        findings.append(
            _create_finding(
                "info",
                "tcp",
                None,
                f"{close_wait} TCP connections are in CLOSE_WAIT state.",
                "Check whether applications are leaving connections open. Investigate if the count remains high or continues increasing."
            )
        )

    return findings


def diagnose_network_statistics(result, previous_stats=None):
    """
    Analyse network error and drop counters.

    Without a previous sample, counters are cumulative and cannot
    establish whether errors are currently increasing.
    """

    findings = []

    if not result or not result.get("success", False):
        return findings

    current_interfaces = result.get("interfaces", {})

    for name, current in current_interfaces.items():
        previous = (
            previous_stats.get(name)
            if isinstance(previous_stats, dict)
            else None
        )

        error_total = (
            current.get("errors_in", 0)
            + current.get("errors_out", 0)
        )

        drop_total = (
            current.get("dropped_in", 0)
            + current.get("dropped_out", 0)
        )

        if previous is None:
            if error_total > 0 or drop_total > 0:
                findings.append(
                    _create_finding(
                        "info",
                        "network_statistics",
                        name,
                        f"Cumulative counters show {error_total} errors and {drop_total} dropped packets.",
                        "These are historical counters, not proof of a current problem. Run 'ashnet monitor --watch' and check whether the counters increase."
                    )
                )
            continue

        previous_errors = (
            previous.get("errors_in", 0)
            + previous.get("errors_out", 0)
        )

        previous_drops = (
            previous.get("dropped_in", 0)
            + previous.get("dropped_out", 0)
        )

        new_errors = error_total - previous_errors
        new_drops = drop_total - previous_drops

        if new_errors > 0:
            findings.append(
                _create_finding(
                    "warning",
                    "network_statistics",
                    name,
                    f"{new_errors} new network errors appeared during the sampling period.",
                    "Inspect adapter health, driver status and the physical or wireless connection."
                )
            )

        if new_drops > 0:
            findings.append(
                _create_finding(
                    "warning",
                    "network_statistics",
                    name,
                    f"{new_drops} new packets were dropped during the sampling period.",
                    "Monitor whether packet drops persist. Investigate adapter load, driver issues and link quality."
                )
            )

    return findings


def diagnose_mtu(mtu_result, mss_result, active_interfaces=None):
    findings = []

    if not mtu_result or not mtu_result.get("success", False):
        return findings

    active_names = {
        interface.get("name")
        for interface in (active_interfaces or [])
    }

    for interface in mtu_result.get("interfaces", []):
        name = interface.get("name", "Unknown")
        address_family = interface.get("address_family")
        mtu = interface.get("mtu")

        if active_names and name not in active_names:
            continue

        if not isinstance(mtu, int) or mtu <= 0:
            continue

        if address_family == 2 and mtu < 576:
            findings.append(
                _create_finding(
                    "warning",
                    "mtu",
                    name,
                    f"IPv4 MTU is unusually low at {mtu}.",
                    "Verify the adapter and network requirements before considering an MTU change."
                )
            )

        elif address_family == 23 and mtu < 1280:
            findings.append(
                _create_finding(
                    "warning",
                    "mtu",
                    name,
                    f"IPv6 MTU is below the IPv6 minimum of 1280 bytes.",
                    "Verify the adapter and network configuration. Do not change MTU without confirming the correct network requirements."
                )
            )

    if mss_result and mss_result.get("success", False):
        for interface in mss_result.get("interfaces", []):
            mss = interface.get("mss")
            name = interface.get("name", "Unknown")

            if isinstance(mss, int) and mss <= 0:
                findings.append(
                    _create_finding(
                        "warning",
                        "mss",
                        name,
                        "The calculated theoretical TCP MSS is not positive.",
                        "Verify the MTU and address-family information for this interface."
                    )
                )

    return findings


def diagnose_connectivity(
    gateway_results=None,
    external_result=None,
    dns_result=None
):
    findings = []

    if gateway_results is not None:
        valid_gateway_results = [
            result for result in gateway_results
            if result.get("packet_stats") is not None
        ]

        if not valid_gateway_results:
            findings.append(
                _create_finding(
                    "info",
                    "gateway",
                    None,
                    "Gateway reachability could not be determined.",
                    "Check whether a default gateway exists. Some routers may block ICMP ping requests."
                )
            )
        else:
            for result in valid_gateway_results:
                stats = result["packet_stats"]
                interface = result.get("interface")

                if stats.get("packets_received", 0) == 0:
                    findings.append(
                        _create_finding(
                            "warning",
                            "gateway",
                            interface,
                            f"Gateway {result.get('gateway')} did not respond to the ping test.",
                            "Check local connectivity and router availability. ICMP filtering can also cause this result."
                        )
                    )

                elif stats.get("packets_lost", 0) > 0:
                    findings.append(
                        _create_finding(
                            "warning",
                            "packet_loss",
                            interface,
                            f"Gateway test reported {stats.get('packet_loss')}% packet loss.",
                            "Repeat the test and investigate local Wi-Fi or adapter stability if packet loss persists."
                        )
                    )

    if external_result is not None:
        status = external_result.get("network_status")

        if status == "unreachable":
            findings.append(
                _create_finding(
                    "warning",
                    "internet",
                    None,
                    "The tested external IP address did not respond.",
                    "Check gateway connectivity and retry. The destination may block ICMP, so this alone does not prove internet failure."
                )
            )

        elif status == "partial_packet_loss":
            stats = external_result.get("packet_stats") or {}

            findings.append(
                _create_finding(
                    "warning",
                    "packet_loss",
                    None,
                    f"External connectivity test reported {stats.get('packet_loss', 'unknown')}% packet loss.",
                    "Repeat the test and compare results with gateway packet loss to help identify where the problem may occur."
                )
            )

        elif status in ("unknown", "execution_error"):
            findings.append(
                _create_finding(
                    "info",
                    "internet",
                    None,
                    "External connectivity could not be determined.",
                    "Check the test output and retry. A failed ping command does not necessarily mean the internet is unavailable."
                )
            )

    findings.extend(diagnose_dns_resolution(dns_result))

    return findings


def diagnose_latency(result):
    findings = []

    if not result:
        return findings

    for item in result.get("results", []):
        if item.get("samples", 0) == 0:
            continue

        destination = item.get("destination", "Unknown")
        average = item.get("average_latency_ms")
        jitter = item.get("jitter_ms")

        if item.get("spikes"):
            findings.append(
                _create_finding(
                    "info",
                    "latency",
                    None,
                    f"Latency spikes were detected when testing {destination}.",
                    "Repeat the test and compare gateway and external latency to identify whether variation is local or beyond the local network."
                )
            )

        if isinstance(jitter, (int, float)) and jitter >= 20:
            findings.append(
                _create_finding(
                    "warning",
                    "latency",
                    None,
                    f"High latency variation was detected for {destination} ({jitter:.2f} ms jitter).",
                    "Repeat the test and check for persistent wireless interference, congestion or upstream variation."
                )
            )

        if isinstance(average, (int, float)) and average >= 150:
            findings.append(
                _create_finding(
                    "info",
                    "latency",
                    None,
                    f"Average latency to {destination} was {average:.2f} ms.",
                    "Compare with a gateway test and repeat at different times. High latency can depend on destination and routing."
                )
            )

    return findings


def diagnose_packet_loss(result):
    findings = []

    if not result:
        return findings

    status = result.get("status")

    if status == "possible_local_network_packet_loss":
        findings.append(
            _create_finding(
                "warning",
                "packet_loss",
                None,
                "Packet loss was detected when testing the local gateway.",
                "Check Wi-Fi signal quality, adapter stability and local network congestion."
            )
        )

    elif status == "possible_upstream_packet_loss":
        findings.append(
            _create_finding(
                "warning",
                "packet_loss",
                None,
                "Multiple external destinations showed packet loss while the gateway test did not.",
                "Repeat the tests. If the pattern persists, investigate the upstream route or contact the ISP."
            )
        )

    elif status == "possible_destination_or_route_specific_loss":
        findings.append(
            _create_finding(
                "info",
                "packet_loss",
                None,
                "Packet loss was observed at only one external destination.",
                "Repeat the test and compare with other destinations. The issue may be destination-specific or route-specific."
            )
        )

    return findings


def generate_diagnostic_findings(
    interfaces=None,
    dns_result=None,
    tcp_result=None,
    network_stats=None,
    previous_stats=None,
    mtu_result=None,
    mss_result=None,
    gateway_results=None,
    external_result=None,
    latency_result=None,
    packet_loss_result=None
):
    findings = []

    if interfaces is not None:
        findings.extend(diagnose_network_interfaces(interfaces))

    if dns_result is not None:
        findings.extend(diagnose_dns_resolution(dns_result))

    if tcp_result is not None:
        findings.extend(diagnose_tcp_connections(tcp_result))

    if network_stats is not None:
        findings.extend(
            diagnose_network_statistics(
                network_stats,
                previous_stats
            )
        )

    if mtu_result is not None:
        findings.extend(
            diagnose_mtu(
                mtu_result,
                mss_result,
                interfaces
            )
        )

    findings.extend(
        diagnose_connectivity(
            gateway_results,
            external_result,
            dns_result
        )
    )

    if latency_result is not None:
        findings.extend(diagnose_latency(latency_result))

    if packet_loss_result is not None:
        findings.extend(diagnose_packet_loss(packet_loss_result))

    return findings
