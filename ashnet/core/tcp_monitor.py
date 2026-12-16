
import psutil
import json
import subprocess


def inspect_tcp_connections():
    """
    Inspect existing TCP connections without creating new connections.

    Returns connection counts grouped by TCP state.
    Does not collect remote IP addresses or browsing details.
    """

    try:
        connections = psutil.net_connections(kind="tcp")

        state_counts = {}

        for connection in connections:
            state = connection.status or "UNKNOWN"

            state_counts[state] = state_counts.get(state, 0) + 1

        return {
            "success": True,
            "total_connections": len(connections),
            "states": state_counts,
            "error": None
        }

    except (psutil.AccessDenied, psutil.Error, OSError) as error:
        return {
            "success": False,
            "total_connections": 0,
            "states": {},
            "error": str(error)
        }


def inspect_tcp_configuration():
    """
    Inspect readable Windows TCP configuration.

    Uses PowerShell formatting to retrieve human-readable
    configuration values without modifying system settings.
    """

    powershell_command = """
    Get-NetTCPSetting -SettingName Internet |
        Format-List SettingName,
                    CongestionProvider,
                    AutoTuningLevelLocal,
                    AutoTuningLevelGroupPolicy,
                    AutoTuningLevelEffective,
                    EcnCapability,
                    Timestamps,
                    ScalingHeuristics,
                    CwndRestart,
                    MemoryPressureProtection,
                    InitialCongestionWindow,
                    InitialRto,
                    MinRto,
                    MaxSynRetransmissions,
                    DelayedAckFrequency,
                    DelayedAckTimeout,
                    DynamicPortRangeStartPort,
                    DynamicPortRangeNumberOfPorts |
        Out-String -Width 4096
    """

    try:
        result = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                powershell_command
            ],
            capture_output=True,
            text=True,
            check=True,
            timeout=10
        )

        configuration = {}

        for line in result.stdout.splitlines():
            if ":" in line:
                setting, value = line.split(":", 1)
                configuration[setting.strip()] = value.strip()

        if not configuration:
            raise ValueError("No TCP configuration was returned.")

        return {
            "success": True,
            "configuration": configuration,
            "error": None
        }

    except (
        subprocess.SubprocessError,
        OSError,
        ValueError
    ) as error:
        return {
            "success": False,
            "configuration": {},
            "error": str(error)
        }
