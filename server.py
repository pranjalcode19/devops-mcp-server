"""
DevOps MCP Server

Exposes DevOps tools via the Model Context Protocol (MCP).
Any MCP-compatible AI client (Claude Desktop, Open WebUI) can use these tools
without custom integration code — that's the point of MCP.

Tools exposed:
  - get_disk_usage        → df -h on any path
  - get_memory_usage      → free -h
  - get_cpu_info          → uptime + cpu count
  - list_docker_containers → docker ps
  - get_container_logs    → docker logs <name>
  - get_pod_status        → kubectl get pods -n <namespace>
  - get_k8s_services      → kubectl get svc -n <namespace>
  - check_service_health  → pgrep / http health check
  - search_runbooks       → ChromaDB vector search over ingested docs

MCP vs LangChain @tool:
  @tool works only inside LangChain agents.
  MCP exposes the same tools as a standard protocol — any AI uses them.
"""

import os
import subprocess
import chromadb
from mcp.server.fastmcp import FastMCP

CHROMA_PATH = os.getenv("CHROMA_PATH", "./vectordb")

mcp = FastMCP("devops-mcp-server")

chroma = chromadb.PersistentClient(path=CHROMA_PATH)
collection = chroma.get_or_create_collection("runbooks")


# ── System Tools ──────────────────────────────────────────────────────────────

@mcp.tool()
def get_disk_usage(path: str = "/") -> str:
    """
    Get disk usage for a given path.
    Use when asked about storage, disk space, or how full a volume is.
    """
    result = subprocess.run(
        f"df -h {path}", shell=True, capture_output=True, text=True, timeout=10
    )
    return result.stdout or result.stderr


@mcp.tool()
def get_memory_usage() -> str:
    """
    Get current memory usage of the system.
    Use when asked about RAM, memory pressure, or available memory.
    """
    result = subprocess.run(
        "free -h", shell=True, capture_output=True, text=True, timeout=10
    )
    return result.stdout or "free command not available (macOS: use vm_stat)"


@mcp.tool()
def get_system_uptime() -> str:
    """
    Get system uptime and load average.
    Use when asked how long the system has been running or current load.
    """
    result = subprocess.run(
        "uptime", shell=True, capture_output=True, text=True, timeout=10
    )
    return result.stdout or result.stderr


@mcp.tool()
def get_running_processes(filter_name: str = "") -> str:
    """
    List running processes, optionally filtered by name.
    Use when asked what's running, if a process is alive, or to find a PID.
    """
    cmd = f"ps aux | grep {filter_name}" if filter_name else "ps aux | head -20"
    result = subprocess.run(
        cmd, shell=True, capture_output=True, text=True, timeout=10
    )
    return result.stdout or result.stderr


# ── Docker Tools ─────────────────────────────────────────────────────────────

@mcp.tool()
def list_docker_containers(all_containers: bool = False) -> str:
    """
    List Docker containers. Set all_containers=True to include stopped ones.
    Use when asked what containers are running or their status.
    """
    flag = "-a" if all_containers else ""
    result = subprocess.run(
        f"docker ps {flag} --format 'table {{{{.Names}}}}\\t{{{{.Status}}}}\\t{{{{.Ports}}}}'",
        shell=True, capture_output=True, text=True, timeout=10
    )
    return result.stdout or result.stderr


@mcp.tool()
def get_container_logs(container_name: str, lines: int = 50) -> str:
    """
    Get recent logs from a Docker container.
    Use when asked about errors, what a container is doing, or to debug a service.
    """
    result = subprocess.run(
        f"docker logs --tail {lines} {container_name}",
        shell=True, capture_output=True, text=True, timeout=15
    )
    return result.stdout + result.stderr or f"No logs found for container: {container_name}"


@mcp.tool()
def get_container_stats(container_name: str) -> str:
    """
    Get CPU and memory usage of a running Docker container.
    Use when asked how much resources a container is consuming.
    """
    result = subprocess.run(
        f"docker stats {container_name} --no-stream --format 'CPU: {{{{.CPUPerc}}}} | MEM: {{{{.MemUsage}}}}'",
        shell=True, capture_output=True, text=True, timeout=15
    )
    return result.stdout or result.stderr


# ── Kubernetes Tools ──────────────────────────────────────────────────────────

@mcp.tool()
def get_pod_status(namespace: str = "default") -> str:
    """
    Get status of all Kubernetes pods in a namespace.
    Use when asked if pods are running, crashing, or pending.
    """
    result = subprocess.run(
        f"kubectl get pods -n {namespace} --no-headers",
        shell=True, capture_output=True, text=True, timeout=15
    )
    return result.stdout or result.stderr or f"No pods found in namespace: {namespace}"


@mcp.tool()
def get_k8s_services(namespace: str = "default") -> str:
    """
    List Kubernetes services and their cluster IPs and ports in a namespace.
    Use when asked about service endpoints, ports, or networking.
    """
    result = subprocess.run(
        f"kubectl get svc -n {namespace}",
        shell=True, capture_output=True, text=True, timeout=15
    )
    return result.stdout or result.stderr


@mcp.tool()
def describe_pod(pod_name: str, namespace: str = "default") -> str:
    """
    Get detailed info about a specific Kubernetes pod including events and resource usage.
    Use when a pod is failing and you need to understand why.
    """
    result = subprocess.run(
        f"kubectl describe pod {pod_name} -n {namespace}",
        shell=True, capture_output=True, text=True, timeout=15
    )
    return result.stdout or result.stderr


@mcp.tool()
def get_k8s_events(namespace: str = "default") -> str:
    """
    Get recent Kubernetes events in a namespace — shows warnings, failures, scheduling issues.
    Use when something is wrong in the cluster and you need to find out why.
    """
    result = subprocess.run(
        f"kubectl get events -n {namespace} --sort-by='.lastTimestamp'",
        shell=True, capture_output=True, text=True, timeout=15
    )
    return result.stdout or result.stderr


# ── Service Health ────────────────────────────────────────────────────────────

@mcp.tool()
def check_http_health(url: str) -> str:
    """
    Check if an HTTP service is healthy by hitting its health endpoint.
    Use when asked if a service is up or responding.
    """
    import urllib.request
    try:
        with urllib.request.urlopen(url, timeout=5) as r:
            return f"healthy — HTTP {r.status}: {r.read(200).decode()}"
    except Exception as e:
        return f"unhealthy — {str(e)}"


# ── Runbook Search ────────────────────────────────────────────────────────────

@mcp.tool()
def search_runbooks(query: str, n_results: int = 3) -> str:
    """
    Search internal DevOps runbooks and documentation for procedures and guidelines.
    Use when asked how to do something, what a process is, or company best practices.
    """
    try:
        results = collection.query(query_texts=[query], n_results=n_results)
        if not results["documents"][0]:
            return "No relevant documentation found in runbooks."
        return "\n\n---\n\n".join(results["documents"][0])
    except Exception as e:
        return f"Runbook search error: {str(e)}"


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    mcp.run()
