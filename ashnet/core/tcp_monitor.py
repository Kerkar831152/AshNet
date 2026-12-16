
import psutil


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
