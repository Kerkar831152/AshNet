from ashnet.core.connectivity import (
    check_gateway_connectivity,
    check_external_connectivity,
    check_dns_resolution,
    assess_network_health
)
results = check_gateway_connectivity(count=30)

for result in results:

    print(f"\nInterface: {result['interface']}")
    print(f"Gateway: {result['gateway']}")

    print(f"\nCommand successful: {result['command_success']}")

    if result["error"]:
        print(f"Error: {result['error']}")

    if result["stderr"]:
        print(f"Command error output: {result['stderr']}")

    print("\nPacket statistics:")

    if result["packet_stats"]:
        for metric, value in result["packet_stats"].items():
            print(f"{metric}: {value}")
    else:
        print("Packet statistics unavailable.")

    print("\nLatency metrics:")

    if result["latency"]:
        for metric, value in result["latency"].items():
            print(f"{metric}: {value} ms")
    else:
        print("Latency metrics unavailable.")

    print("\nFull ping output:")
    print(result["output"])


# External internet connectivity test

internet_result = check_external_connectivity(
    host="8.8.8.8",
    count=30
)

print("\n" + "=" * 45)
print("EXTERNAL INTERNET CONNECTIVITY")
print("=" * 45)

print(f"\nTarget IP: {internet_result['host']}")
print(f"Network status: {internet_result['network_status']}")
print(f"Command successful: {internet_result['command_success']}")

if internet_result["error"]:
    print(f"Error: {internet_result['error']}")

if internet_result["packet_stats"]:
    print("\nPacket statistics:")
    for metric, value in internet_result["packet_stats"].items():
        print(f"{metric}: {value}")

if internet_result["latency"]:
    print("\nLatency metrics:")
    for metric, value in internet_result["latency"].items():
        print(f"{metric}: {value} ms")

if internet_result["stderr"]:
    print(f"\nCommand error: {internet_result['stderr']}")


# DNS resolution test

dns_result = check_dns_resolution("google.com")

print("\n" + "=" * 45)
print("DNS RESOLUTION")
print("=" * 45)

print(f"\nDomain: {dns_result['domain']}")
print(f"DNS resolution successful: {dns_result['success']}")

if dns_result["success"]:
    print("\nResolved IP addresses:")

    for address in dns_result["resolved_addresses"]:
        print(address)

    print(
        f"\nResolution time: "
        f"{dns_result['response_time_ms']} ms"
    )
else:
    print(f"\nDNS error: {dns_result['error']}")



# Overall network health assessment

health = assess_network_health(
    gateway_results=results,
    external_result=internet_result,
    dns_result=dns_result
)

print("\n" + "=" * 45)
print("ASHNET NETWORK HEALTH REPORT")
print("=" * 45)

print(f"\nOverall status: {health['overall_status']}")
print(f"Gateway status: {health['gateway_status']}")
print(f"External status: {health['external_status']}")
print(f"DNS status: {health['dns_status']}")

print("\nFindings:")

for finding in health["findings"]:
    print(f"- {finding}")
