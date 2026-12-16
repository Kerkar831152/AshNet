
import sys
import json
import struct
import subprocess

from ashnet.core.connectivity import check_dns_resolution
from ashnet.core.network_info import get_network_interfaces
from ashnet.core.tcp_monitor import inspect_tcp_connections
from ashnet.core.network_stats import inspect_network_statistics


def read_message():
    """Read a length-prefixed JSON message from Edge."""

    raw_length = sys.stdin.buffer.read(4)

    if len(raw_length) == 0:
        return None

    if len(raw_length) != 4:
        raise ValueError("Invalid message header.")

    message_length = struct.unpack("<I", raw_length)[0]

    if message_length > 1024 * 1024:
        raise ValueError("Message is too large.")

    message = sys.stdin.buffer.read(message_length)

    if len(message) != message_length:
        raise ValueError("Incomplete message received.")

    return json.loads(message.decode("utf-8"))


def send_message(message):
    """Send a length-prefixed JSON response to Edge."""

    encoded_message = json.dumps(message).encode("utf-8")

    sys.stdout.buffer.write(struct.pack("<I", len(encoded_message)))
    sys.stdout.buffer.write(encoded_message)
    sys.stdout.buffer.flush()


def process_message(message):
    """Process website information and collect diagnostics."""

    if not isinstance(message, dict):
        return {
            "success": False,
            "error": "Invalid message format."
        }

    if message.get("type") != "website_detected":
        return {
            "success": False,
            "error": "Unknown message type."
        }

    hostname = message.get("hostname")
    protocol = message.get("protocol")
    tab_id = message.get("tabId")

    if not isinstance(hostname, str) or not hostname.strip():
        return {
            "success": False,
            "error": "Invalid hostname."
        }

    if protocol not in ("http:", "https:"):
        return {
            "success": False,
            "error": "Invalid protocol."
        }

    if not isinstance(tab_id, int) or isinstance(tab_id, bool):
        return {
            "success": False,
            "error": "Invalid tab ID."
        }

    try:
        dns_result = check_dns_resolution(hostname)

    except (ValueError, OSError) as error:
        dns_result = {
            "domain": hostname,
            "success": False,
            "resolved_addresses": [],
            "response_time_ms": None,
            "error": str(error)
        }

    try:
        network_result = {
            "success": True,
            "interfaces": get_network_interfaces(),
            "error": None
        }

    except (OSError, subprocess.SubprocessError, ValueError) as error:
        network_result = {
            "success": False,
            "interfaces": [],
            "error": str(error)
        }

    tcp_result = inspect_tcp_connections()

    statistics_result = inspect_network_statistics()

    return {
        "success": True,
        "message": "Website information processed by AshNet.",
        "website": {
            "hostname": hostname,
            "protocol": protocol,
            "tabId": tab_id
        },
        "diagnostics": {
            "dns": dns_result,
            "network": network_result,
            "tcp": tcp_result,
            "network_statistics": statistics_result
        }
    }


def main():
    """Receive messages from the Edge extension."""

    while True:
        try:
            message = read_message()

            if message is None:
                break

            response = process_message(message)
            send_message(response)

        except Exception as error:
            print(
                f"Native host error: {error}",
                file=sys.stderr
            )
            break


if __name__ == "__main__":
    main()
