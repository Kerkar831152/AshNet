
import sys
import json
import struct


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
    """Receive and validate website information from Edge."""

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

    website_info = {
        "hostname": hostname,
        "protocol": protocol,
        "tabId": tab_id
    }

    return {
        "success": True,
        "message": "Website information received by AshNet.",
        "website": website_info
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
            print(f"Native host error: {error}", file=sys.stderr)
            break


if __name__ == "__main__":
    main()
