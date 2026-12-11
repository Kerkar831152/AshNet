
import os
import subprocess


def flush_dns_cache():
    """
    Clear the Windows DNS resolver cache.

    This operation does not disconnect or reset the network adapter.
    """

    if os.name != "nt":
        return {
            "success": False,
            "output": "",
            "error": "This operation is supported only on Windows."
        }

    try:
        result = subprocess.run(
            ["ipconfig.exe", "/flushdns"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False
        )

        return {
            "success": result.returncode == 0,
            "output": result.stdout.strip(),
            "error": result.stderr.strip() or None
        }

    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "output": "",
            "error": "DNS cache clearing operation timed out."
        }

    except FileNotFoundError:
        return {
            "success": False,
            "output": "",
            "error": "Windows ipconfig command was not found."
        }

    except OSError as error:
        return {
            "success": False,
            "output": "",
            "error": str(error)
        }
