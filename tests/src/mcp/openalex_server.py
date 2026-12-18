import os
import requests
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv()
mcp = FastMCP("openalex-research")

@mcp.tool()
def search_works(query: str, per_page: int = 5) -> dict:
    """Ищет научные публикации в OpenAlex по текстовому запросу."""
    per_page = max(1, min(int(per_page), 10))
    params = {"search": query, "per-page": per_page}
    email = os.getenv("OPENALEX_EMAIL", "")
    if email:
        params["mailto"] = email
    response = requests.get("https://api.openalex.org/works", params=params, timeout=30)
    response.raise_for_status()
    payload = response.json()
    works = []
    for item in payload.get("results", []):
        authors = []
        for authorship in item.get("authorships", [])[:5]:
            author = authorship.get("author", {})
            if author.get("display_name"):
                authors.append(author["display_name"])
        works.append({
            "title": item.get("title"),
            "year": item.get("publication_year"),
            "doi": item.get("doi"),
            "openalex_id": item.get("id"),
            "cited_by_count": item.get("cited_by_count"),
            "authors": authors,
            "url": item.get("primary_location", {}).get("landing_page_url")
                   if item.get("primary_location") else None
        })
    return {"query": query, "count": payload.get("meta", {}).get("count", 0), "works": works}

if __name__ == "__main__":
    mcp.run(transport="stdio")
