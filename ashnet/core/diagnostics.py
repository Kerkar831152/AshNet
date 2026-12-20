
def _create_finding(severity, category, interface, message):
    """Create a standard diagnostic finding."""

    return {
        "severity": severity,
        "category": category,
        "interface": interface,
        "message": message
    }


def diagnose_network_interfaces(interfaces):
    """
    Analyse network interfaces for potential configuration problems.

    Checks:
    - Interface availability
    - IPv4 address configuration
    - Default gateway configuration
    - DNS server configuration

    Loopback interfaces are excluded.
    """

    findings = []

    if not interfaces:
        findings.append(
            _create_finding(
                "critical",
                "network",
                None,
                "No network interfaces were detected."
            )
        )

        return findings

    for interface in interfaces:
        name = interface.get("name", "Unknown")
        is_up = interface.get("is_up", False)

        if name.lower().startswith("loopback"):
            continue

        if not is_up:
            findings.append(
                _create_finding(
                    "warning",
                    "network",
                    name,
                    f"Network interface '{name}' is not active."
                )
            )

            # No need to diagnose the configuration of an inactive adapter.
            continue

        ipv4_addresses = interface.get("ipv4", [])
        gateway = interface.get("gateway", [])
        dns_servers = interface.get("dns", [])

        if not ipv4_addresses:
            findings.append(
                _create_finding(
                    "warning",
                    "ip_configuration",
                    name,
                    f"Interface '{name}' has no IPv4 address."
                )
            )

        if not gateway:
            findings.append(
                _create_finding(
                    "warning",
                    "gateway",
                    name,
                    f"Interface '{name}' has no configured default gateway."
                )
            )

        if not dns_servers:
            findings.append(
                _create_finding(
                    "warning",
                    "dns",
                    name,
                    f"Interface '{name}' has no configured DNS servers."
                )
            )

    return findings


def diagnose_dns_resolution(result):
    """
    Analyse the result of an explicitly requested DNS resolution check.
    """

    findings = []

    if not result:
        return findings

    if not result.get("success", False):
        hostname = result.get("hostname", "Unknown")

        findings.append(
            _create_finding(
                "warning",
                "dns",
                None,
                f"DNS resolution failed for '{hostname}'. "
                "Check DNS configuration and connectivity."
            )
        )

    return findings


def diagnose_tcp_connections(result):
    """
    Analyse existing TCP connection states.

    Connection states alone do not prove a network problem.
    Only report unusually large CLOSE_WAIT counts as something
    worth investigating.
    """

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
                f"There are {close_wait} TCP connections in "
                "CLOSE_WAIT state. Investigate applications "
                "if this count persists or increases."
            )
        )

    return findings


def generate_diagnostic_findings(
    interfaces=None,
    dns_result=None,
    tcp_result=None
):
    """
    Generate diagnostic findings from previously collected data.

    This function does not collect network information itself.
    """

    findings = []

    if interfaces is not None:
        findings.extend(
            diagnose_network_interfaces(interfaces)
        )

    if dns_result is not None:
        findings.extend(
            diagnose_dns_resolution(dns_result)
        )

    if tcp_result is not None:
        findings.extend(
            diagnose_tcp_connections(tcp_result)
        )

    return findings
