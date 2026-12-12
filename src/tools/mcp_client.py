import asyncio, os, sys
from langchain_mcp_adapters.client import MultiServerMCPClient
from src.config import PROJECT_ROOT as root


async def local(action, query):
    library = root / "mcp_servers/library"
    docs = {
        "transport": "stdio",
        "command": sys.executable,
        "args": [str(root / "mcp_servers/document_server.py")],
    }
    if os.getenv("DOCUMENT_HTTP") == "1":
        docs = {"transport": "streamable_http", "url": "http://127.0.0.1:8765/mcp"}
    client = MultiServerMCPClient(
        {
            "docs": docs,
            "files": {
                "transport": "stdio",
                "command": "node",
                "args": [
                    str(
                        root
                        / "node_modules/@modelcontextprotocol/server-filesystem/dist/index.js"
                    ),
                    str(library),
                ],
            },
        }
    )
    name, server, args = {
        "lookup": ("lookup_document", "docs", {"topic": query[:200]}),
        "guide": ("read_text_file", "files", {"path": str(library / "guide.txt")}),
    }[action]
    async with asyncio.timeout(20):
        tools = await client.get_tools(server_name=server)
        tool = next(t for t in tools if t.name == name)
        result = await tool.ainvoke(args)
        if isinstance(result, list):
            result = " ".join(
                item.get("text", "") for item in result if isinstance(item, dict)
            )
        return {"local:guide": result[:3000]} if result else {}
