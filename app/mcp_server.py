import httpx
from mcp.server.fastmcp import FastMCP

# Helper functions for external data fetching
def _fetch_duckduckgo(query: str) -> str:
    """Fetch instant answer from DuckDuckGo API.
    Returns the abstract text if available, otherwise an empty string.
    """
    url = "https://api.duckduckgo.com/"
    params = {"q": query, "format": "json", "no_redirect": "1", "no_html": "1"}
    try:
        resp = httpx.get(url, params=params, timeout=10.0)
        resp.raise_for_status()
        data = resp.json()
        return data.get("AbstractText", "")
    except Exception:
        return ""

def _fetch_wikipedia(topic: str) -> str:
    """Fetch Wikipedia summary for a given topic.
    Returns the extract field if found, otherwise an empty string.
    """
    # Encode topic for URL path
    import urllib.parse
    encoded = urllib.parse.quote(topic)
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded}"
    try:
        resp = httpx.get(url, timeout=10.0)
        resp.raise_for_status()
        data = resp.json()
        return data.get("extract", "")
    except Exception:
        return ""


# Initialize FastMCP server
mcp = FastMCP("debatearena-mcp-server")

def search_web_evidence(query: str) -> str:
    """Searches the web for factual evidence, studies, or reports related to a query.

    Args:
        query: The topic or statement to search evidence for.
    """
    result = _fetch_duckduckgo(query)
    if result:
        return result
    else:
        return f"No web evidence found for '{query}'."


def get_expert_opinions(topic: str) -> str:
    """Gets prominent opinions or perspectives from experts on the topic.

    Args:
        topic: The subject to get expert opinions on.
    """
    result = _fetch_wikipedia(topic)
    if result:
        return result
    else:
        return f"No expert opinions found for '{topic}'."


def get_statistical_data(topic: str) -> str:
    """Retrieves relevant statistics, historical metrics, or data points for a topic.

    Args:
        topic: The topic to get statistical data for.
    """
    result = _fetch_wikipedia(topic)
    if result:
        return result
    else:
        return f"No statistical data found for '{topic}'."


if __name__ == "__main__":
    mcp.run()
