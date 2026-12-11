import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from ashnet.core.traceroute import trace_route

from ashnet.core.connectivity import (
    check_gateway_connectivity,
    check_external_connectivity,
    check_dns_resolution,
    assess_network_health,
)

app = typer.Typer(
    name="ashnet",
    help="AshNet - Network diagnostics and monitoring utility."
)

console = Console()

@app.callback()
def main():
    """
    AshNet - Network diagnostics and monitoring utility.
    """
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
        "google.com",
        "--domain",
        "-d",
        help="Domain to use for DNS resolution testing."
    )
):
    """
    Run network connectivity diagnostics.
    """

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

    # 1. Gateway connectivity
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

    # 2. External connectivity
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

    # 3. DNS resolution
    console.print("\n[bold]3. DNS Resolution[/bold]")

    dns_result = check_dns_resolution(domain)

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

    # 4. Overall network health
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


if __name__ == "__main__":
    app()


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
        help="Wait time for each probe in milliseconds."
    )
):
    """
    Trace the network route to a destination.
    """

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
