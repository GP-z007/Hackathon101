import docker

client = docker.from_env()

def list_containers(all=True):
    """
    Returns a list of container objects.
    If all=True, includes stopped containers.
    """
    try:
        containers = client.containers.list(all=all)
        return containers
    except APIError as e:
        print(f"Error listing containers: {e}")
        return []
    return client.containers.list(all=True)

def list_images():
    """
    Returns a list of dicts: {'id': short_image_id, 'tags': image_tags_str}
    """
    try:
        images = client.images.list()
        image_list = []
        for img in images:
            tags = img.tags[0] if img.tags else "<untagged>"
            image_list.append({"id": img.id[7:19], "tags": tags})
        return image_list
    except APIError as e:
        print(f"Error listing images: {e}")
        return []
    images = client.images.list()
    image_names = []
    for img in images:
        if img.tags:
            image_names.extend(img.tags)
        else:
            image_names.append(img.short_id)
    return sorted(set(image_names))

def start_container(image_name: str) -> str:
    """
    Starts a container from given image_name.
    If container already running with same image, just starts it.
    """
    try:
        container = client.containers.run(image_name, detach=True, name=None)
        return f"Started container {container.short_id} from image {image_name}"
    except Exception as e:
        return f"Error starting container: {str(e)}"

def stop_container(container_id: str) -> str:
    """
    Stops container by container_id.
    """
    try:
        container = client.containers.get(container_id)
        container.stop()
        return f"Stopped container {container_id}"
    except Exception as e:
        return f"Error stopping container: {str(e)}"

def get_logs(container_id: str) -> str:
    """
    Gets container logs as string.
    """
    try:
        container = client.containers.get(container_id)
        return container.logs(tail=200).decode("utf-8", errors="replace")
    except Exception as e:
        return f"Error getting logs: {str(e)}"

def safe_get_first_image_tag(container) -> str:
    """
    Returns first tag or image id from container's image.
    """
    try:
        tags = container.image.tags
        if tags:
            return tags[0]
        else:
            return container.image.id[7:19]
    except Exception:
        return "<unknown>"

def get_container_stats(container_id: str) -> dict:
    """
    Returns container stats dictionary with keys:
    - cpu_percent (float)
    - mem_percent (float)
    - mem_usage (int bytes)
    - mem_limit (int bytes)
    - net_io (int bytes)
    """
    try:
        container = client.containers.get(container_id)
        stats = container.stats(stream=False)
        cpu_delta = float(stats["cpu_stats"]["cpu_usage"]["total_usage"]) - float(stats["precpu_stats"]["cpu_usage"]["total_usage"])
        system_cpu_delta = float(stats["cpu_stats"]["system_cpu_usage"]) - float(stats["precpu_stats"]["system_cpu_usage"])
        cpu_percent = (cpu_delta / system_cpu_delta) * float(len(stats["cpu_stats"]["cpu_usage"]["percpu_usage"])) * 100.0 if system_cpu_delta > 0 else 0.0

        mem_usage = int(stats["memory_stats"].get("usage", 0))
        mem_limit = int(stats["memory_stats"].get("limit", 0))
        mem_percent = (mem_usage / mem_limit) * 100.0 if mem_limit > 0 else 0.0

        net_rx = 0
        net_tx = 0
        networks = stats.get("networks", {})
        if networks:
            for net in networks.values():
                net_rx += net.get("rx_bytes", 0)
                net_tx += net.get("tx_bytes", 0)

        return {
            "cpu_percent": round(cpu_percent, 2),
            "mem_usage": mem_usage,
            "mem_limit": mem_limit,
            "mem_percent": round(mem_percent, 2),
            "net_io": net_rx + net_tx
        }
    except Exception as e:
        return {"error": f"Stats error: {str(e)}"}

def pull_image(image_name: str) -> str:
    """
    Pulls image from registry.
    """
    try:
        image = client.images.pull(image_name)
        tags = ", ".join(image.tags) if image.tags else "<untagged>"
        return f"Image pulled successfully: {tags}"
    except APIError as e:
        return f"Error pulling image: {e.explanation or str(e)}"

def remove_image(image_id_or_name: str) -> str:
    """
    Removes image by id or name.
    """
    try:
        client.images.remove(image=image_id_or_name)
        return f"Image '{image_id_or_name}' removed successfully."
    except ImageNotFound:
        return f"Image '{image_id_or_name}' not found."
    except APIError as e:
        return f"Error removing image: {e.explanation or str(e)}"
