import logging
from container_manager import client

logging.basicConfig(level=logging.DEBUG)

def get_container_stats(container_id: str) -> dict:
    try:
        container = client.containers.get(container_id)
        stats = container.stats(stream=False)
        logging.debug(f"Raw stats for {container_id}: {stats}")

        # CPU calculation
        cpu_delta = stats["cpu_stats"]["cpu_usage"].get("total_usage", 0) - stats.get("precpu_stats", {}).get("cpu_usage", {}).get("total_usage", 0)
        system_cpu_delta = stats["cpu_stats"].get("system_cpu_usage", 0) - stats.get("precpu_stats", {}).get("system_cpu_usage", 0)
        cpu_percent = 0.0
        if system_cpu_delta > 0 and cpu_delta > 0:
            cpu_count = len(stats["cpu_stats"]["cpu_usage"].get("percpu_usage", [])) or 1
            cpu_percent = (cpu_delta / system_cpu_delta) * cpu_count * 100.0

        # Memory usage
        mem_usage = stats["memory_stats"].get("usage", 0)
        mem_limit = stats["memory_stats"].get("limit", 0)
        mem_percent = (mem_usage / mem_limit) * 100.0 if mem_limit > 0 else 0.0

        # Network I/O
        net_io = 0
        networks = stats.get("networks", {})
        if networks:
            for iface, data in networks.items():
                net_io += data.get("rx_bytes", 0) + data.get("tx_bytes", 0)

        return {
            "cpu_percent": round(cpu_percent, 2),
            "mem_usage": mem_usage,
            "mem_limit": mem_limit,
            "mem_percent": round(mem_percent, 2),
            "net_io": net_io
        }
    except Exception as e:
        logging.error(f"Error getting container stats for {container_id}: {e}")
        return {"error": f"Error getting stats: {e}"}
