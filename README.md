# DevOps MCP Server

A Model Context Protocol (MCP) server that exposes DevOps tools to any MCP-compatible AI client — Claude Desktop, Open WebUI, or any agent framework.

## What is MCP?

MCP is an open standard by Anthropic — like USB for AI tools. Instead of writing custom integrations for every AI client, you build one MCP server and any compatible client can use your tools without additional code.

```
Without MCP:  Claude → custom code → kubectl
              GPT    → custom code → kubectl   (3 integrations)
              WebUI  → custom code → kubectl

With MCP:     Claude → MCP → devops-mcp-server → kubectl
              GPT    → MCP → devops-mcp-server → kubectl   (1 server)
              WebUI  → MCP → devops-mcp-server → kubectl
```

## Tools Exposed

| Tool | Description |
|---|---|
| `get_disk_usage(path)` | df -h on any path |
| `get_memory_usage()` | System RAM usage |
| `get_system_uptime()` | Uptime + load average |
| `get_running_processes(filter)` | ps aux with optional filter |
| `list_docker_containers(all)` | docker ps |
| `get_container_logs(name, lines)` | docker logs |
| `get_container_stats(name)` | CPU + memory per container |
| `get_pod_status(namespace)` | kubectl get pods |
| `get_k8s_services(namespace)` | kubectl get svc |
| `describe_pod(name, namespace)` | kubectl describe pod |
| `get_k8s_events(namespace)` | kubectl get events |
| `check_http_health(url)` | HTTP health check |
| `search_runbooks(query)` | ChromaDB vector search |

## Run Locally

```bash
pip install -r requirements.txt
python3 server.py
```

## Connect to Claude Desktop

Add to `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "devops-mcp-server": {
      "command": "python3",
      "args": ["/path/to/devops-mcp-server/server.py"],
      "env": {
        "CHROMA_PATH": "/path/to/devops-mcp-server/vectordb"
      }
    }
  }
}
```

Restart Claude Desktop. Tools appear automatically — Claude will use them when relevant.

## MCP vs LangChain @tool

This project's `@mcp.tool()` decorator is conceptually identical to LangChain's `@tool`:
- Docstring = LLM instruction (when to use this tool)
- Type hints = input schema
- Return value = what the AI sees

The difference: `@tool` works only inside LangChain agents. `@mcp.tool()` works with any MCP client.

## Docker

```bash
docker build -t devops-mcp-server .
docker run -v $(pwd)/vectordb:/app/vectordb devops-mcp-server
```
