from pathlib import Path
from mcp.server.fastmcp import FastMCP
import sys

server = FastMCP("Research library", host="127.0.0.1", port=8765)
document = Path(__file__).parent / "library" / "guide.txt"


@server.tool()
def lookup_document(topic: str) -> str:
    """Find matching paragraphs in the local research guide."""
    if not 2 <= len(topic.strip()) <= 200:
        raise ValueError("Use 2 to 200 characters")
    words = {word.lower() for word in topic.split() if len(word) > 2}
    return "\n".join(
        line
        for line in document.read_text(encoding="utf8").splitlines()
        if words.intersection(line.lower().split())
    )[:3000]


if __name__ == "__main__":
    server.run(transport="streamable-http" if "--http" in sys.argv else "stdio")
