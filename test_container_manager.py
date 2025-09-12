from container_manager import pull_image, start_container, get_logs, stop_container

if __name__ == "__main__":
    pull_image("nginx:latest")
    container = start_container("nginx:latest", "test-nginx")
    print(get_logs("test-nginx"))
    input("Press Enter to stop container...")
    stop_container("test-nginx")
