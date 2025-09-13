from container_manager import list_containers, start_container, stop_container, get_logs

def list_sidecars(main_container_id=None):
    """
    Return list of sidecar containers related to the main container.
    For simplicity, assume sidecars are containers with labels or names linking to main_container_id.
    """
    containers = list_containers()
    sidecars = []
    for c in containers:
        # Here, sidecar detection logic, e.g., naming convention or label "sidecar-of=main_id"
        if main_container_id and getattr(c, "labels", {}).get("sidecar-of") == main_container_id:
            sidecars.append(c)
    return sidecars

def start_sidecar(container_id):
    return start_container(container_id)

def stop_sidecar(container_id):
    return stop_container(container_id)

def get_sidecar_logs(container_id):
    return get_logs(container_id)
