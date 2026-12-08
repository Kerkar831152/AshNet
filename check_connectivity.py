from ashnet.core.connectivity import check_gateway_connectivity

results = check_gateway_connectivity(count=30)

for result in results:

    print(f"\nInterface: {result['interface']}")
    print(f"Gateway: {result['gateway']}")

    print("\nPacket statistics:")

    if result["packet_stats"]:
        for metric, value in result["packet_stats"].items():
            print(f"{metric}: {value}")
    else:
        print("Could not extract packet statistics.")

    print("\nLatency metrics:")

    if result["latency"]:
        for metric, value in result["latency"].items():
            print(f"{metric}: {value} ms")
    else:
        print("Could not extract latency metrics.")

    print("\nFull ping output:")
    print(result["output"])