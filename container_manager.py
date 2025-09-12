import docker

client = docker.from_env()

def pull_image(image_name):
    # Pull a Docker image from registry
    client.images.pull(image_name)

def start_container(image_name, container_name):
    # Start container from image
    return client.containers.run(image_name, name=container_name, detach=True)

def stop_container(container_name):
    # Stop and remove a container by name
    try:
        container = client.containers.get(container_name)
        container.stop()
        container.remove()
    except docker.errors.NotFound:
        print(f"Container {container_name} not found.")

def get_logs(container_name):
    # Get logs of a running container
    container = client.containers.get(container_name)
    return container.logs().decode()
