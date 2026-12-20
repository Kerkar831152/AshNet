
import time

import typer
from rich.console import Console, Group
from rich.table import Table
from rich.panel import Panel
from rich.live import Live

from ashnet.core.traceroute import trace_route

from ashnet.core.connectivity import (
    check_gateway_connectivity,
    check_external_connectivity,
    check_dns_resolution,
    assess_network_health,
    analyze_latency,
    analyze_packet_loss,
)

from ashnet.core.network_info import (
    get_network_interfaces,
    inspect_interface_mtu,
    calculate_interface_mss,
)

from ashnet.core.interface_monitor import detect_interface_changes

from ashnet.core.tcp_monitor import (
    inspect_tcp_connections,
    inspect_tcp_configuration,
)

from ashnet.core.network_stats import inspect_network_statistics

from ashnet.core.diagnostics import generate_diagnostic_findings

from ashnet.core.troubleshooting import generate_troubleshooting_plan

from ashnet.core.repairs import (
    flush_dns_cache,
    renew_dhcp_lease,
    restart_network_adapter,
    restore_automatic_dns,
)


app = typer.Typer(
    name="ashnet",
    help="AshNet - Network diagnostics and monitoring utility."
)

console = Console()


@app.callback()
def main():
    """AshNet - Network diagnostics and monitoring utility."""
    pass


@app.command("scan")
def scan(
    count: int = typer.Option(
        4,
        "--count",
        "-c",
        help="Number of ping packets to send."
    ),
    domain: str = typer.Option(
        ...,
        "--domain",
        "-d",
        help="Domain to use for DNS resolution testing."
    )
):
    """Run active network connectivity diagnostics."""

    if count < 1 or count > 30:
        console.print("[red]Count must be between 1 and 30.[/red]")
        raise typer.Exit(code=1)

    console.print(
        Panel.fit(
            "[bold cyan]ASHNET NETWORK SCAN[/bold cyan]\n"
            "Running read-only network diagnostics...",
            border_style="cyan"
        )
    )

    console.print("\n[bold]1. Gateway Connectivity[/bold]")

    gateway_results = check_gateway_connectivity(count=count)

    gateway_table = Table()
    gateway_table.add_column("Interface")
    gateway_table.add_column("Gateway")
    gateway_table.add_column("Packet Loss")
    gateway_table.add_column("Average Latency")

    for result in gateway_results:
        stats = result.get("packet_stats") or {}
        latency = result.get("latency") or {}

        gateway_table.add_row(
            str(result.get("interface", "Unknown")),
            str(result.get("gateway", "Unknown")),
            f"{stats.get('packet_loss', 'N/A')}%",
            f"{latency.get('average_latency', 'N/A')} ms"
        )

    if gateway_results:
        console.print(gateway_table)
    else:
        console.print("[yellow]No default gateway was available.[/yellow]")

    console.print("\n[bold]2. Internet Connectivity[/bold]")

    external_result = check_external_connectivity(
        host="8.8.8.8",
        count=count
    )

    stats = external_result.get("packet_stats") or {}
    latency = external_result.get("latency") or {}

    external_table = Table()
    external_table.add_column("Destination")
    external_table.add_column("Status")
    external_table.add_column("Packet Loss")
    external_table.add_column("Average Latency")

    external_table.add_row(
        external_result.get("host", "Unknown"),
        external_result.get("network_status", "Unknown"),
        f"{stats.get('packet_loss', 'N/A')}%",
        f"{latency.get('average_latency', 'N/A')} ms"
    )

    console.print(external_table)

    console.print("\n[bold]3. DNS Resolution[/bold]")

    try:
        dns_result = check_dns_resolution(domain)
    except ValueError as error:
        console.print(f"[red]Invalid domain: {error}[/red]")
        raise typer.Exit(code=1)

    dns_table = Table()
    dns_table.add_column("Domain")
    dns_table.add_column("Status")
    dns_table.add_column("Response Time")
    dns_table.add_column("Resolved Addresses")

    dns_table.add_row(
        dns_result["domain"],
        "Success" if dns_result["success"] else "Failed",
        f"{dns_result['response_time_ms']} ms",
        ", ".join(dns_result["resolved_addresses"]) or "None"
    )

    console.print(dns_table)

    health = assess_network_health(
        gateway_results=gateway_results,
        external_result=external_result,
        dns_result=dns_result
    )

    status = health["overall_status"].replace("_", " ").upper()

    console.print("\n[bold]4. Network Health Report[/bold]")

    console.print(
        Panel(
            f"[bold]{status}[/bold]\n\n"
            f"Gateway: {health['gateway_status']}\n"
            f"Internet: {health['external_status']}\n"
            f"DNS: {health['dns_status']}",
            title="AshNet Assessment",
            border_style="green" if status == "HEALTHY" else "yellow"
        )
    )

    console.print("[bold]Findings:[/bold]")

    for finding in health["findings"]:
        console.print(f" - {finding}")

    latency_result = analyze_latency(
        gateway_results,
        [external_result]
    )

    console.print("\n[bold]5. Latency Analysis[/bold]")

    latency_table = Table()
    latency_table.add_column("Destination")
    latency_table.add_column("Type")
    latency_table.add_column("Average")
    latency_table.add_column("Jitter")
    latency_table.add_column("Spikes")

    for item in latency_result["results"]:
        latency_table.add_row(
            str(item["destination"]),
            str(item["type"]),
            (
                f'{item["average_latency_ms"]} ms'
                if item["average_latency_ms"] is not None
                else "N/A"
            ),
            (
                f'{item["jitter_ms"]} ms'
                if item["jitter_ms"] is not None
                else "N/A"
            ),
            str(len(item["spikes"]))
        )

    console.print(latency_table)

    packet_loss_result = analyze_packet_loss(
        gateway_results,
        [external_result]
    )

    console.print("\n[bold]6. Packet Loss Analysis[/bold]")

    console.print(
        Panel(
            packet_loss_result["status"].replace("_", " ").upper()
            + "\n"
            + "\n".join(packet_loss_result["findings"]),
            title="Packet Loss Assessment"
        )
    )

    advanced_findings = generate_diagnostic_findings(
        gateway_results=gateway_results,
        external_result=external_result,
        dns_result=dns_result,
        latency_result=latency_result,
        packet_loss_result=packet_loss_result
    )

    console.print("\n[bold]7. Diagnostic Recommendations[/bold]")

    if not advanced_findings:
        console.print("[green]No additional issues identified.[/green]")
    else:
        for finding in advanced_findings:
            severity = finding.get("severity", "info").upper()

            console.print(
                f"[yellow]{severity}[/yellow] "
                f"{finding['message']}"
            )

            console.print(
                f"  [cyan]Recommendation:[/cyan] "
                f"{finding['recommendation']}"
            )


@app.command("trace")
def trace(
    destination: str = typer.Argument(
        ...,
        help="Hostname or IP address to trace."
    ),
    max_hops: int = typer.Option(
        15,
        "--max-hops",
        "-h",
        help="Maximum number of network hops."
    ),
    timeout_ms: int = typer.Option(
        1000,
        "--timeout",
        "-t",
        help="Wait time for each network hop in milliseconds."
    )
):
    """Trace the network route to a destination."""

    console.print(
        Panel.fit(
            f"[bold cyan]ASHNET TRACEROUTE[/bold cyan]\n"
            f"Destination: {destination}",
            border_style="cyan"
        )
    )

    try:
        result = trace_route(
            destination=destination,
            max_hops=max_hops,
            timeout_ms=timeout_ms
        )

    except ValueError as error:
        console.print(f"[red]Invalid input: {error}[/red]")
        raise typer.Exit(code=1)

    if result["error"]:
        console.print(f"[red]{result['error']}[/red]")
        raise typer.Exit(code=1)

    if result["output"]:
        console.print(result["output"], markup=False)

    if not result["success"]:
        console.print(
            "[yellow]Traceroute did not complete successfully.[/yellow]"
        )


@app.command("diagnose")
def diagnose():
    """Run passive network configuration and statistics analysis."""

    console.print(
        Panel.fit(
            "[bold cyan]ASHNET DIAGNOSTIC ANALYSIS[/bold cyan]\n"
            "Analysing existing network information...",
            border_style="cyan"
        )
    )

    interfaces = get_network_interfaces()
    tcp_result = inspect_tcp_connections()
    network_stats = inspect_network_statistics()
    mtu_result = inspect_interface_mtu()
    mss_result = calculate_interface_mss(mtu_result)

    findings = generate_diagnostic_findings(
        interfaces=interfaces,
        tcp_result=tcp_result,
        network_stats=network_stats,
        mtu_result=mtu_result,
        mss_result=mss_result
    )

    if not findings:
        console.print(
            Panel(
                "[bold green]No potential problems detected.[/bold green]\n"
                "The inspected network configuration and available "
                "statistics appear normal.",
                title="Diagnostic Result",
                border_style="green"
            )
        )
        return

    findings_table = Table(title="Diagnostic Findings")

    findings_table.add_column("Severity")
    findings_table.add_column("Category")
    findings_table.add_column("Interface")
    findings_table.add_column("Finding")
    findings_table.add_column("Recommendation")

    severity_styles = {
        "critical": "bold red",
        "warning": "yellow",
        "info": "cyan"
    }

    for finding in findings:
        severity = finding.get("severity", "info")
        style = severity_styles.get(severity, "white")

        findings_table.add_row(
            f"[{style}]{severity.upper()}[/{style}]",
            finding.get("category", "General"),
            finding.get("interface") or "N/A",
            finding.get("message", "No description available."),
            finding.get(
                "recommendation",
                "No recommendation available."
            )
        )

    console.print(findings_table)

    console.print(
        "\n[dim]Passive diagnosis does not establish gateway or "
        "internet reachability. Use 'ashnet scan' for active tests.[/dim]"
    )


def format_transfer_rate(current, previous, elapsed):
    """Calculate transfer rate from consecutive network counter samples."""

    if previous is None or elapsed is None or elapsed <= 0:
        return "N/A"

    difference = current - previous

    if difference < 0:
        return "N/A"

    rate = difference / elapsed

    if rate >= 1024 * 1024:
        return f"{rate / (1024 * 1024):.2f} MB/s"

    if rate >= 1024:
        return f"{rate / 1024:.2f} KB/s"

    return f"{rate:.0f} B/s"


def build_monitor_display(
    previous_stats=None,
    elapsed=None,
    previous_interfaces=None
):
    """Collect and build one passive network-monitor snapshot."""

    sections = []

    sections.append(
        Panel.fit(
            "[bold cyan]ASHNET NETWORK MONITOR[/bold cyan]\n"
            "Passive network monitoring",
            border_style="cyan"
        )
    )

    interfaces = get_network_interfaces()

    interface_table = Table(title="1. Network Interfaces")

    interface_table.add_column("Interface")
    interface_table.add_column("IPv4 Addresses")
    interface_table.add_column("Gateway")
    interface_table.add_column("DNS")
    interface_table.add_column("Speed")

    for interface in interfaces:
        interface_table.add_row(
            interface.get("name", "Unknown"),
            ", ".join(interface.get("ipv4", [])) or "N/A",
            ", ".join(interface.get("gateway", [])) or "N/A",
            ", ".join(interface.get("dns", [])) or "N/A",
            f"{interface.get('speed', 0)} Mbps"
        )

    if not interfaces:
        interface_table.add_row(
            "N/A", "N/A", "N/A", "N/A", "N/A"
        )

    sections.append(interface_table)

    interface_changes = detect_interface_changes(
        previous_interfaces,
        interfaces
    )

    changes_table = Table(title="Network Interface Events")

    changes_table.add_column("Event")
    changes_table.add_column("Interface")
    changes_table.add_column("Details")

    for change in interface_changes:
        event_type = change["type"]

        if event_type == "connected":
            style = "green"
            label = "CONNECTED"

        elif event_type == "disconnected":
            style = "red"
            label = "DISCONNECTED"

        else:
            style = "yellow"
            label = "CHANGED"

        changes_table.add_row(
            f"[{style}]{label}[/{style}]",
            change["interface"],
            change["message"]
        )

    if interface_changes:
        sections.append(changes_table)

    mtu_result = inspect_interface_mtu()
    mss_result = calculate_interface_mss(mtu_result)

    mtu_table = Table(title="2. MTU and MSS Analysis")

    mtu_table.add_column("Interface")
    mtu_table.add_column("Protocol")
    mtu_table.add_column("MTU")
    mtu_table.add_column("Theoretical MSS")

    for interface in mss_result.get("interfaces", []):
        mtu_table.add_row(
            str(interface.get("name", "Unknown")),
            str(interface.get("protocol", "Unknown")),
            str(interface.get("mtu", "N/A")),
            str(interface.get("mss", "N/A"))
        )

    if not mss_result.get("success"):
        mtu_table.add_row("Unavailable", "-", "-", "-")

    sections.append(mtu_table)

    tcp_result = inspect_tcp_connections()

    tcp_table = Table(title="3. Existing TCP Connections")

    tcp_table.add_column("TCP State")
    tcp_table.add_column("Connection Count", justify="right")

    if tcp_result.get("success"):
        for state, total in tcp_result.get("states", {}).items():
            tcp_table.add_row(state, str(total))

        tcp_table.add_row(
            "[bold]TOTAL[/bold]",
            str(tcp_result.get("total_connections", 0))
        )
    else:
        tcp_table.add_row("Unavailable", "N/A")

    sections.append(tcp_table)

    config_result = inspect_tcp_configuration()

    config_table = Table(title="4. Windows TCP Configuration")

    config_table.add_column("Setting")
    config_table.add_column("Value")

    if config_result.get("success"):
        for setting, value in config_result.get(
            "configuration", {}
        ).items():
            config_table.add_row(str(setting), str(value))
    else:
        config_table.add_row(
            "Unavailable",
            str(config_result.get("error"))
        )

    sections.append(config_table)

    stats_result = inspect_network_statistics()

    stats_table = Table(title="5. Network Traffic Statistics")

    stats_table.add_column("Interface")
    stats_table.add_column("Sent (MB)")
    stats_table.add_column("Received (MB)")
    stats_table.add_column("Upload")
    stats_table.add_column("Download")
    stats_table.add_column("Errors")
    stats_table.add_column("Dropped")

    current_stats = None

    if stats_result.get("success"):
        current_stats = stats_result.get("interfaces", {})
        old_stats = previous_stats or {}

        for name, stats in current_stats.items():
            sent = stats.get("bytes_sent", 0)
            received = stats.get("bytes_received", 0)

            old_interface = old_stats.get(name)

            previous_sent = (
                old_interface.get("bytes_sent")
                if old_interface is not None else None
            )

            previous_received = (
                old_interface.get("bytes_received")
                if old_interface is not None else None
            )

            upload = format_transfer_rate(
                sent,
                previous_sent,
                elapsed
            )

            download = format_transfer_rate(
                received,
                previous_received,
                elapsed
            )

            errors = (
                stats.get("errors_in", 0)
                + stats.get("errors_out", 0)
            )

            dropped = (
                stats.get("dropped_in", 0)
                + stats.get("dropped_out", 0)
            )

            stats_table.add_row(
                name,
                f"{sent / (1024 * 1024):.2f}",
                f"{received / (1024 * 1024):.2f}",
                upload,
                download,
                str(errors),
                str(dropped)
            )

    else:
        stats_table.add_row(
            "Unavailable", "-", "-", "-", "-", "-", "-"
        )

    sections.append(stats_table)

    return Group(*sections), current_stats, interfaces


@app.command("monitor")
def monitor(
    watch: bool = typer.Option(
        False,
        "--watch",
        help="Continuously refresh network information."
    )
):
    """Inspect current network configuration and passive diagnostics."""

    if not watch:
        display, _, _ = build_monitor_display()

        console.print(display)

        console.print(
            "\n[bold green]Passive network inspection completed.[/bold green]"
        )

        return

    previous_stats = None
    previous_interfaces = None
    previous_sample_time = None

    try:
        with Live(
            console=console,
            refresh_per_second=4
        ) as live:

            while True:
                current_time = time.monotonic()

                elapsed = (
                    current_time - previous_sample_time
                    if previous_sample_time is not None
                    else None
                )

                (
                    display,
                    current_stats,
                    current_interfaces
                ) = build_monitor_display(
                    previous_stats=previous_stats,
                    elapsed=elapsed,
                    previous_interfaces=previous_interfaces
                )

                live.update(display, refresh=True)

                previous_stats = current_stats
                previous_interfaces = current_interfaces
                previous_sample_time = time.monotonic()

                time.sleep(2)

    except KeyboardInterrupt:
        console.print(
            "\n[bold yellow]AshNet monitoring stopped.[/bold yellow]"
        )


@app.command("troubleshoot")
def troubleshoot():
    """Analyse network problems and recommend troubleshooting actions."""

    console.print(
        Panel.fit(
            "[bold cyan]ASHNET TROUBLESHOOTING[/bold cyan]\n"
            "Analysing current network configuration and statistics...",
            border_style="cyan"
        )
    )

    interfaces = get_network_interfaces()
    tcp_result = inspect_tcp_connections()
    network_stats = inspect_network_statistics()
    mtu_result = inspect_interface_mtu()
    mss_result = calculate_interface_mss(mtu_result)

    findings = generate_diagnostic_findings(
        interfaces=interfaces,
        tcp_result=tcp_result,
        network_stats=network_stats,
        mtu_result=mtu_result,
        mss_result=mss_result
    )

    if not findings:
        console.print(
            Panel(
                "[green]No potential problems detected.[/green]",
                title="Troubleshooting Result",
                border_style="green"
            )
        )
        return

    console.print("\n[bold]1. Detected Problems[/bold]")

    for finding in findings:
        severity = finding.get("severity", "info").upper()

        console.print(
            f"\n[yellow]{severity}[/yellow] "
            f"{finding.get('message', 'Unknown issue')}"
        )

        console.print(
            f"  [cyan]Recommendation:[/cyan] "
            f"{finding.get('recommendation', 'Investigate manually.')}"
        )

    plan = generate_troubleshooting_plan(findings)

    repair_actions = [
        item for item in plan
        if item.get("action") != "manual_investigation"
    ]

    console.print("\n[bold]2. Suggested Repair Actions[/bold]")

    if not repair_actions:
        console.print(
            "[yellow]No automatic repair action could be matched "
            "to these findings. Follow the recommendations above.[/yellow]"
        )
        return

    action_names = {
        "flush_dns_cache": "Flush DNS cache",
        "renew_dhcp_lease": "Renew DHCP lease",
        "restart_network_adapter": "Restart network adapter",
        "restore_automatic_dns": "Restore automatic DNS"
    }

    for item in repair_actions:
        action = item["action"]

        console.print(
            f"\n[bold cyan]{action_names.get(action, action)}[/bold cyan]"
        )
        console.print(f"  Reason: {item['reason']}")

        if item.get("interface"):
            console.print(f"  Interface: {item['interface']}")

        if item.get("warning"):
            console.print(f"  [yellow]Warning: {item['warning']}[/yellow]")

    console.print(
        "\n[dim]To execute a repair, use 'ashnet repair' "
        "with the appropriate action. No changes were made.[/dim]"
    )


@app.command("repair")
def repair(
    action: str = typer.Argument(
        ...,
        help=(
            "Repair action: flush-dns, renew-dhcp, "
            "restart-adapter, restore-dns."
        )
    ),
    interface: str = typer.Option(
        None,
        "--interface",
        "-i",
        help="Network adapter name, such as Wi-Fi."
    )
):
    """Execute a selected network repair after user confirmation."""

    import ctypes
    import os
    import subprocess
    import sys

    actions = {
        "flush-dns": flush_dns_cache,
        "renew-dhcp": renew_dhcp_lease,
        "restart-adapter": restart_network_adapter,
        "restore-dns": restore_automatic_dns
    }

    if action not in actions:
        console.print(
            "[red]Unknown repair action.[/red]\n"
            "Available actions: flush-dns, renew-dhcp, "
            "restart-adapter, restore-dns."
        )
        raise typer.Exit(code=1)

    interface_actions = {
        "renew-dhcp",
        "restart-adapter",
        "restore-dns"
    }

    if action in interface_actions and not interface:
        console.print(
            "[red]This repair requires an interface name.[/red]\n"
            "Example: ashnet repair restart-adapter --interface Wi-Fi"
        )
        raise typer.Exit(code=1)

    # Check Administrator privileges.
    try:
        is_admin = ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        is_admin = False

    if not is_admin:
        console.print(
            "\n[yellow]Administrator privileges are required "
            "for network repairs.[/yellow]"
        )

        if not typer.confirm(
            "Relaunch AshNet as Administrator?",
            default=False
        ):
            console.print(
                "[yellow]Repair cancelled. No changes made.[/yellow]"
            )
            raise typer.Exit()

        # Rebuild the original repair command.
        if getattr(sys, "frozen", False):
            command_args = ["repair", action]
        else:
            command_args = ["-m", "ashnet.cli.main", "repair", action]

        if interface:
            command_args.extend(["--interface", interface])

        parameters = subprocess.list2cmdline(command_args)

        console.print(
            "\n[cyan]Requesting Administrator access...[/cyan]"
        )

        try:
            result = ctypes.windll.shell32.ShellExecuteW(
                None,
                "runas",
                sys.executable,
                parameters,
                os.getcwd(),
                1
            )

            if result <= 32:
                console.print(
                    "[red]Could not relaunch AshNet as Administrator. "
                    "The operation was cancelled or Windows denied access.[/red]"
                )
                raise typer.Exit(code=1)

        except typer.Exit:
            raise
        except Exception as error:
            console.print(
                f"[red]Administrator relaunch failed: {error}[/red]"
            )
            raise typer.Exit(code=1)

        # The elevated process will continue the repair.
        raise typer.Exit()

    console.print(
        Panel.fit(
            f"[bold cyan]ASHNET NETWORK REPAIR[/bold cyan]\n"
            f"Action: {action}\n"
            f"Interface: {interface or 'Not required'}",
            border_style="cyan"
        )
    )

    warnings = {
        "flush-dns": (
            "This clears the Windows DNS cache. "
            "It does not disconnect your network."
        ),
        "renew-dhcp": (
            "This requests renewed network configuration from the router. "
            "Connectivity may be interrupted briefly."
        ),
        "restart-adapter": (
            "This temporarily disables and re-enables the selected "
            "network adapter. Your connection will disconnect temporarily."
        ),
        "restore-dns": (
            "This removes manually configured DNS addresses and restores "
            "automatically provided DNS settings. Manual DNS settings "
            "will be lost."
        )
    }

    console.print(
        f"\n[yellow]Warning:[/yellow] {warnings[action]}"
    )

    if action == "restore-dns":
        interfaces = get_network_interfaces()

        selected = next(
            (
                item for item in interfaces
                if item.get("name", "").casefold() == interface.casefold()
            ),
            None
        )

        if selected is None:
            console.print(
                "[red]Could not find this interface in the current "
                "network configuration. DNS settings were not changed.[/red]"
            )
            raise typer.Exit(code=1)

        current_dns = selected.get("dns", [])

        console.print(
            "\n[bold]Current DNS configuration:[/bold] "
            + (
                ", ".join(current_dns)
                if current_dns
                else "No DNS addresses reported."
            )
        )

    if not typer.confirm(
        "\nDo you want to continue with this repair?",
        default=False
    ):
        console.print(
            "[yellow]Repair cancelled. No changes made.[/yellow]"
        )
        raise typer.Exit()

    console.print("\n[cyan]Executing repair...[/cyan]")

    if action in interface_actions:
        result = actions[action](interface)
    else:
        result = actions[action]()

    if result.get("success"):
        console.print(
            Panel(
                "[bold green]Repair command completed successfully.[/bold green]\n"
                + (result.get("output") or "No additional output."),
                title="Repair Result",
                border_style="green"
            )
        )
    else:
        console.print(
            Panel(
                "[bold red]Repair failed.[/bold red]\n"
                + (result.get("error") or "Unknown error."),
                title="Repair Result",
                border_style="red"
            )
        )
        raise typer.Exit(code=1)



if __name__ == "__main__":
    app()
