
from ashnet.core.network_info import get_network_interfaces

interfaces = get_network_interfaces()

for interface in interfaces:

    print(f"\nAdapter: {interface['name']}")
    print(f"IPv4: {interface['ipv4']}")
    print(f"Gateway: {interface['gateway']}")
    print(f"DNS: {interface['dns']}")
    print(f"Active: {interface['is_up']}")
    print(f"Speed: {interface['speed']} Mbps")
