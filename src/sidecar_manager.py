from container_manager import list_containers, start_container, stop_container, get_logs

def list_sidecars(main_container_id=None):
    """
    Temporary: return all containers as sidecars for testing GUI.
    Replace this with label or naming based filtering when ready.
    """
    return list_containers()

def start_sidecar(container_id):
    return start_container(container_id)

def stop_sidecar(container_id):
    return stop_container(container_id)

def get_sidecar_logs(container_id):
    return get_logs(container_id)
