
import sys
import json
import struct

from ashnet.core.network_info import (
    get_network_interfaces,
    inspect_interface_mtu,
    calculate_interface_mss,
)

from ashnet.core.tcp_monitor import inspect_tcp_connections
from ashnet.core.network_stats import inspect_network_statistics
from ashnet.core.diagnostics import generate_diagnostic_findings


def read_message():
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
    encoded_message = json.dumps(message).encode("utf-8")

    sys.stdout.buffer.write(struct.pack("<I", len(encoded_message)))
    sys.stdout.buffer.write(encoded_message)
    sys.stdout.buffer.flush()


def process_message(message):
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

        return {
            "success": True,
            "website": {
                "hostname": hostname,
                "protocol": protocol,
                "tabId": tab_id
            },
            "findings": findings
        }

    except Exception as error:
        return {
            "success": False,
            "error": str(error)
        }


def main():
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
