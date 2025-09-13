import docker
from docker.errors import ImageNotFound, APIError

client = docker.from_env()

def list_images():
    try:
        images = client.images.list()
        image_list = []
        for img in images:
            tags = img.tags if img.tags else ["<none>:<none>"]
            image_list.append({
                "id": img.id,
                "tags": ", ".join(tags),
            })
        return image_list
    except Exception as e:
        raise e

def pull_image(image_name):
    try:
        client.images.pull(image_name)
        return f"Image '{image_name}' pulled successfully."
    except ImageNotFound:
        return f"Image '{image_name}' not found."
    except APIError as e:
        return f"API error during image pull: {str(e)}"
    except Exception as e:
        return f"Unexpected error during image pull: {str(e)}"

def remove_image(image_id):
    try:
        client.images.remove(image=image_id, force=True)
        return f"Image '{image_id}' removed successfully."
    except ImageNotFound:
        return f"Image '{image_id}' not found."
    except APIError as e:
        return f"API error during image removal: {str(e)}"
    except Exception as e:
        return f"Unexpected error during image removal: {str(e)}"
