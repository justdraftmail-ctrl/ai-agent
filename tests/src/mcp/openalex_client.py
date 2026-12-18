import sys
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[2]

async def search_openalex(query: str, per_page: int = 5):
    """Запускает локальный MCP-сервер OpenAlex и вызывает его tool."""
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "src.mcp.openalex_server"],
        cwd=str(ROOT),
        env=None
    )
    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(
                "search_works",
                {"query": query, "per_page": per_page}
            )
            if result.isError:
                raise RuntimeError(str(result.content))
            pieces = []
            for block in result.content:
                if hasattr(block, "text"):
                    pieces.append(block.text)
            return "\n".join(pieces) if pieces else str(result.content)
