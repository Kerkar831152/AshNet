
import re
import subprocess


def trace_route(destination, max_hops=15, timeout_ms=1000):
    """
    Trace the network route to a destination using Windows tracert.

    This function performs read-only network diagnostics.
    """

    # Validate destination
    if (
        not isinstance(destination, str)
        or not destination.strip()
        or destination.startswith("-")
        or not re.fullmatch(r"[A-Za-z0-9.:%_-]+", destination)
    ):
        raise ValueError("Enter a valid hostname or IP address.")

    # Validate maximum hops
    if (
        not isinstance(max_hops, int)
        or isinstance(max_hops, bool)
        or not 1 <= max_hops <= 30
    ):
        raise ValueError("Maximum hops must be between 1 and 30.")

    # Validate timeout
    if (
        not isinstance(timeout_ms, int)
        or isinstance(timeout_ms, bool)
        or not 100 <= timeout_ms <= 5000
    ):
        raise ValueError("Timeout must be between 100 and 5000 milliseconds.")

    command = [
        "tracert.exe",
        "-d",
        "-h", str(max_hops),
        "-w", str(timeout_ms),
        destination
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=(max_hops * 3 * timeout_ms / 1000) + 10,
            check=False
        )

        return {
            "destination": destination,
            "success": result.returncode == 0,
            "return_code": result.returncode,
            "output": result.stdout,
            "error": result.stderr or None
        }

    except subprocess.TimeoutExpired:
        return {
            "destination": destination,
            "success": False,
            "return_code": None,
            "output": "",
            "error": "Traceroute operation timed out."
        }

    except FileNotFoundError:
        return {
            "destination": destination,
            "success": False,
            "return_code": None,
            "output": "",
            "error": "Windows tracert command was not found."
        }

    except OSError as error:
        return {
            "destination": destination,
            "success": False,
            "return_code": None,
            "output": "",
            "error": str(error)
        }
