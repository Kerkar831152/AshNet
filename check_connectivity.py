
from ashnet.core.connectivity import (
    check_gateway_connectivity,
    check_external_connectivity,
    check_dns_resolution,
    assess_network_health,
    analyze_packet_loss,
    analyze_latency
)
from ashnet.core.dns import inspect_dns_cache
from ashnet.core.neighbor import inspect_neighbor_table


# ==================================================
# NEIGHBOUR TABLE SUMMARY FUNCTION
# ==================================================

def display_neighbor_summary(neighbor_result):

    print("\n========== NEIGHBOUR TABLE SUMMARY ==========\n")

    if not neighbor_result["success"]:
        print("Inspection failed:", neighbor_result["error"])
        return

    entries = neighbor_result["entries"]

    print("Total entries:", len(entries))

    categories = [
        "IPv4",
        "IPv6",
        "Multicast",
        "Broadcast",
        "Unresolved",
        "Unicast neighbour",
        "Unknown"
    ]

    for category in categories:

        if category in ("IPv4", "IPv6"):
            count = sum(
                entry.get("AddressFamily") == category
                for entry in entries
            )
        else:
            count = sum(
                entry.get("EntryType") == category
                for entry in entries
            )

        print(f"{category}: {count}")

    print("\nNeighbour states:")

    states = [
        "Reachable",
        "Stale",
        "Unreachable",
        "Incomplete",
        "Probe",
        "Delay",
        "Permanent"
    ]

    for state in states:

        count = sum(
            entry.get("State") == state
            for entry in entries
        )

        print(f"{state}: {count}")


# ==================================================
# 1. GATEWAY CONNECTIVITY
# ==================================================

results = check_gateway_connectivity(count=30)

for result in results:

    print("\n=============================================")
    print("GATEWAY CONNECTIVITY")
    print("=============================================")

    print("Interface:", result["interface"])
    print("Gateway:", result["gateway"])

    print("\nCommand successful:", result["command_success"])

    if result["error"]:
        print("Error:", result["error"])

    if result["stderr"]:
        print("Standard error:", result["stderr"])

    if result["packet_stats"]:

        print("\nPacket statistics:")

        for key, value in result["packet_stats"].items():
            print(f"{key}: {value}")

    if result["latency"]:

        print("\nLatency metrics:")

        for key, value in result["latency"].items():
            print(f"{key}: {value} ms")

    if result["output"]:
        print("\nFull ping output:\n")
        print(result["output"])


# ==================================================
# 2. EXTERNAL INTERNET CONNECTIVITY - GOOGLE
# ==================================================

internet_result = check_external_connectivity(
    host="8.8.8.8",
    count=30
)

print("\n=============================================")
print("EXTERNAL INTERNET CONNECTIVITY - GOOGLE")
print("=============================================")

print("Target IP:", internet_result["host"])
print("Network status:", internet_result["network_status"])
print("Command successful:", internet_result["command_success"])

if internet_result["error"]:
    print("Error:", internet_result["error"])

if internet_result["packet_stats"]:

    print("\nPacket statistics:")

    for key, value in internet_result["packet_stats"].items():
        print(f"{key}: {value}")

if internet_result["latency"]:

    print("\nLatency metrics:")

    for key, value in internet_result["latency"].items():
        print(f"{key}: {value} ms")


# ==================================================
# 3. EXTERNAL INTERNET CONNECTIVITY - CLOUDFLARE
# ==================================================

cloudflare_result = check_external_connectivity(
    host="1.1.1.1",
    count=30
)

print("\n=============================================")
print("SECOND EXTERNAL CONNECTIVITY TEST - CLOUDFLARE")
print("=============================================")

print("Target IP:", cloudflare_result["host"])
print("Network status:", cloudflare_result["network_status"])
print("Command successful:", cloudflare_result["command_success"])

if cloudflare_result["error"]:
    print("Error:", cloudflare_result["error"])

if cloudflare_result["packet_stats"]:

    print("\nPacket statistics:")

    for key, value in cloudflare_result["packet_stats"].items():
        print(f"{key}: {value}")

if cloudflare_result["latency"]:

    print("\nLatency metrics:")

    for key, value in cloudflare_result["latency"].items():
        print(f"{key}: {value} ms")


# ==================================================
# 4. DNS RESOLUTION
# ==================================================

dns_result = check_dns_resolution("google.com")

print("\n=============================================")
print("DNS RESOLUTION")
print("=============================================")

print("Domain:", dns_result["domain"])
print("DNS resolution successful:", dns_result["success"])

if dns_result["success"]:

    print("\nResolved IP addresses:")

    for address in dns_result["resolved_addresses"]:
        print(address)

    print("\nResolution time:", dns_result["response_time_ms"], "ms")

else:
    print("DNS error:", dns_result["error"])


# ==================================================
# 5. NETWORK HEALTH ASSESSMENT
# ==================================================

health = assess_network_health(
    gateway_results=results,
    external_result=internet_result,
    dns_result=dns_result
)

print("\n=============================================")
print("ASHNET NETWORK HEALTH REPORT")
print("=============================================")

print("Overall status:", health["overall_status"])
print("Gateway status:", health["gateway_status"])
print("External status:", health["external_status"])
print("DNS status:", health["dns_status"])

print("\nFindings:")

for finding in health["findings"]:
    print("-", finding)


# ==================================================
# 6. PACKET LOSS ANALYSIS
# ==================================================

packet_loss_analysis = analyze_packet_loss(
    gateway_results=results,
    external_results=[
        internet_result,
        cloudflare_result
    ]
)

print("\n=============================================")
print("PACKET LOSS ANALYSIS")
print("=============================================")

print("Status:", packet_loss_analysis["status"])

gateway_loss = packet_loss_analysis["gateway_packet_loss_percent"]

if gateway_loss is not None:
    print("Gateway packet loss:", gateway_loss, "%")
else:
    print("Gateway packet loss: Unavailable")

print("\nExternal destination results:")

for item in packet_loss_analysis["external_results"]:

    print(
        f'{item["host"]}: '
        f'{item["packet_loss_percent"]}% loss '
        f'({item["packets_lost"]}/{item["packets_sent"]} packets lost)'
    )

print("\nFindings:")

for finding in packet_loss_analysis["findings"]:
    print("-", finding)


# ==================================================
# 7. DNS CACHE INSPECTION
# ==================================================

cache_result = inspect_dns_cache()

print("\n=============================================")
print("DNS CACHE INSPECTION")
print("=============================================")

if cache_result["success"]:

    print("Inspection successful")
    print("Cached entries:", cache_result["entry_count"])

    for entry in cache_result["entries"]:

        print("\n---------------------------------------------")
        print("Domain:", entry.get("Name"))
        print("Type:", entry.get("Type"))
        print("Status:", entry.get("Status"))
        print("TTL:", entry.get("TimeToLive"))
        print("Data:", entry.get("Data"))

else:
    print("DNS cache inspection failed:")
    print(cache_result["error"])


# ==================================================
# 8. LATENCY AND JITTER ANALYSIS
# ==================================================

latency_analysis = analyze_latency(
    gateway_results=results,
    external_results=[
        internet_result,
        cloudflare_result
    ]
)

print("\n=============================================")
print("LATENCY AND JITTER ANALYSIS")
print("=============================================")

for item in latency_analysis["results"]:

    print("\nDestination:", item["destination"])
    print("Type:", item["type"])

    if item["error"]:
        print("Error:", item["error"])
        continue

    print("Samples:", item["samples"])
    print("Minimum latency:", item["minimum_latency_ms"], "ms")
    print("Average latency:", item["average_latency_ms"], "ms")
    print("Maximum latency:", item["maximum_latency_ms"], "ms")
    print("Jitter:", item["jitter_ms"], "ms")
    print("Spike threshold:", item["spike_threshold_ms"], "ms")
    print("Latency spikes:", item["spikes"])

print("\nFindings:")

for finding in latency_analysis["findings"]:
    print("-", finding)


# ==================================================
# 9. NEIGHBOUR TABLE INSPECTION
# ==================================================

neighbor_result = inspect_neighbor_table()

print("\n=============================================")
print("NEIGHBOUR TABLE INSPECTION")
print("=============================================")

if neighbor_result["success"]:

    print("Inspection successful")
    print("Total entries:", neighbor_result["entry_count"])

    # Display summary
    display_neighbor_summary(neighbor_result)

    # Display detailed entries
    print("\n========== DETAILED NEIGHBOUR ENTRIES ==========")

    for entry in neighbor_result["entries"]:

        print("\n---------------------------------------------")
        print("IP Address:", entry.get("IPAddress"))
        print("MAC Address:", entry.get("LinkLayerAddress"))
        print("Address Family:", entry.get("AddressFamily"))
        print("Entry Type:", entry.get("EntryType"))
        print("State:", entry.get("State"))
        print("Interface Name:", entry.get("InterfaceName"))
        print("Interface Index:", entry.get("InterfaceIndex"))
        print("Policy Store:", entry.get("PolicyStore"))

else:
    print("Neighbour table inspection failed:")
    print(neighbor_result["error"])


# ==================================================
# 10. DIAGNOSTICS COMPLETED
# ==================================================

print("\n=============================================")
print("ASHNET DIAGNOSTICS COMPLETED")
print("=============================================")
