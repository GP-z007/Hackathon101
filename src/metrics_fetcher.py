import requests

def fetch_prometheus_metrics(url: str) -> str:
    """
    Fetch Prometheus-style metrics text from a monitoring endpoint.
    """
    try:
        response = requests.get(url, timeout=3)
        response.raise_for_status()
        return response.text
    except requests.RequestException as e:
        return f"Error fetching metrics from {url}: {e}"

# You can add more functions here to fetch logs from sidecars or parse metrics.
