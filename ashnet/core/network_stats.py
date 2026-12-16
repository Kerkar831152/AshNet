
import psutil


def inspect_network_statistics():
    """
    Inspect network traffic counters and packet errors.

    Reads existing system counters without generating network traffic.
    """

    try:
        counters = psutil.net_io_counters(pernic=True)

        interfaces = {}

        for name, stats in counters.items():
            interfaces[name] = {
                "bytes_sent": stats.bytes_sent,
                "bytes_received": stats.bytes_recv,
                "packets_sent": stats.packets_sent,
                "packets_received": stats.packets_recv,
                "errors_in": stats.errin,
                "errors_out": stats.errout,
                "dropped_in": stats.dropin,
                "dropped_out": stats.dropout
            }

        return {
            "success": True,
            "interfaces": interfaces,
            "error": None
        }

    except (psutil.Error, OSError) as error:
        return {
            "success": False,
            "interfaces": {},
            "error": str(error)
        }
