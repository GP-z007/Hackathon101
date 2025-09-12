import docker

try:
    client = docker.from_env()
except Exception as e:
    client = None
    print(f"Failed to initialize Docker client: {e}")

def list_containers():
    if client is None:
        return []
    return client.containers.list(all=True)

def list_images():
    if client is None:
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
    if client is None:
        return "Docker is not available. Is the daemon running?"
    try:
        container = client.containers.run(image_name, detach=True, name=None)
        return f"Started container {container.short_id} from image {image_name}"
    except Exception as e:
        return f"Error starting container: {str(e)}"

def stop_container(container_id: str) -> str:
    if client is None:
        return "Docker is not available. Is the daemon running?"
    try:
        container = client.containers.get(container_id)
        container.stop()
        return f"Stopped container {container_id}"
    except Exception as e:
        return f"Error stopping container: {str(e)}"

def get_logs(container_id: str) -> str:
    if client is None:
        return "Docker is not available. Is the daemon running?"
    try:
        container = client.containers.get(container_id)
        return container.logs(tail=200).decode("utf-8", errors="replace")
    except Exception as e:
        return f"Error getting logs: {str(e)}"

def safe_get_first_image_tag(container) -> str:
    tags = getattr(container.image, "tags", [])
    if tags and isinstance(tags, list):
        for tag in tags:
            if isinstance(tag, str) and tag:
                return tag
    return "untagged"
