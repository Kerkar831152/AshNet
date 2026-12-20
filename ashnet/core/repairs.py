import os
import re
import subprocess


def _windows_only():
    if os.name != "nt":
        return {
            "success": False,
            "output": "",
            "error": "This operation is supported only on Windows."
        }

    return None


def _validate_interface_name(interface_name):
    if not isinstance(interface_name, str) or not interface_name.strip():
        return "A valid network interface name is required."

    if len(interface_name) > 256:
        return "Network interface name is too long."

    if re.search(r"[\x00-\x1f]", interface_name):
        return "Network interface name contains invalid characters."

    return None


def _run_command(command, timeout=30):
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False
        )

        output = (result.stdout or "").strip()
        error = (result.stderr or "").strip()

        return {
            "success": result.returncode == 0,
            "output": output,
            "error": error or (
                None if result.returncode == 0
                else f"Command failed with exit code {result.returncode}."
            )
        }

    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "output": "",
            "error": "The operation timed out."
        }

    except FileNotFoundError:
        return {
            "success": False,
            "output": "",
            "error": "Required Windows command was not found."
        }

    except OSError as error:
        return {
            "success": False,
            "output": "",
            "error": str(error)
        }


def flush_dns_cache():
    platform_error = _windows_only()

    if platform_error:
        return platform_error

    return _run_command(
        ["ipconfig.exe", "/flushdns"],
        timeout=15
    )


def renew_dhcp_lease(interface_name):
    platform_error = _windows_only()

    if platform_error:
        return platform_error

    validation_error = _validate_interface_name(interface_name)

    if validation_error:
        return {
            "success": False,
            "output": "",
            "error": validation_error
        }

    return _run_command(
        ["ipconfig.exe", "/renew", interface_name],
        timeout=60
    )


def restart_network_adapter(interface_name):
    platform_error = _windows_only()

    if platform_error:
        return platform_error

    validation_error = _validate_interface_name(interface_name)

    if validation_error:
        return {
            "success": False,
            "output": "",
            "error": validation_error
        }

    safe_name = interface_name.replace("'", "''")

    command = (
        f"$name = '{safe_name}'; "
        "Restart-NetAdapter -Name $name "
        "-Confirm:$false -ErrorAction Stop | Out-String"
    )

    return _run_command(
        [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-ExecutionPolicy", "Bypass",
            "-Command", command
        ],
        timeout=45
    )


def restore_automatic_dns(interface_name):
    platform_error = _windows_only()

    if platform_error:
        return platform_error

    validation_error = _validate_interface_name(interface_name)

    if validation_error:
        return {
            "success": False,
            "output": "",
            "error": validation_error
        }

    safe_name = interface_name.replace("'", "''")

    command = (
        f"$name = '{safe_name}'; "
        "Set-DnsClientServerAddress "
        "-InterfaceAlias $name "
        "-ResetServerAddresses "
        "-ErrorAction Stop | Out-String"
    )

    return _run_command(
        [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-ExecutionPolicy", "Bypass",
            "-Command", command
        ],
        timeout=30
    )