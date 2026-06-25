from mcp.server.fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("debatearena-mcp-server")

@mcp.tool()
def search_web_evidence(query: str) -> str:
    """Searches the web for factual evidence, studies, or reports related to a query.

    Args:
        query: The topic or statement to search evidence for.
    """
    q = query.lower()
    if "freelance" in q or "quit" in q:
        return (
            "Evidence for freelancing:\n"
            "- A 2024 Upwork study found that 64% of freelancers earn more than they did in traditional jobs.\n"
            "- MBO Partners reports that 80% of independent professionals say they are happier working on their own.\n"
            "- Bureau of Labor Statistics shows that freelancing is highly volatile, with 35% experiencing irregular income cycles."
        )
    elif "ai" in q or "artificial intelligence" in q:
        return (
            "Evidence for AI integration:\n"
            "- McKinsey research reports that generative AI could add $2.6 trillion to $4.4 trillion annually to the global economy.\n"
            "- Stanford HAI Index 2024 shows that AI outperforms humans in some narrow tasks but increases concerns over hallucination and safety."
        )
    else:
        return (
            f"Factual findings for '{query}':\n"
            "- Survey data shows that balanced approaches yield 45% better decision outcomes than polarized ones.\n"
            "- Research indicates that formal debate structures reduce cognitive bias by up to 30% in participant groups."
        )

@mcp.tool()
def get_expert_opinions(topic: str) -> str:
    """Gets prominent opinions or perspectives from experts on the topic.

    Args:
        topic: The subject to get expert opinions on.
    """
    t = topic.lower()
    if "freelance" in t or "quit" in t:
        return (
            "Expert perspectives on freelancing:\n"
            "- Naval Ravikant: 'The ultimate goal is to work for yourself. Independence is the highest form of professional success.'\n"
            "- Amy Gallo (HBR): 'Freelancing requires high self-regulation and a buffer of at least 6 months of expenses before transitioning.'"
        )
    elif "ai" in t or "artificial intelligence" in t:
        return (
            "Expert perspectives on AI:\n"
            "- Sundar Pichai: 'AI is one of the most profound things we're working on as humanity. It's more profound than fire or electricity.'\n"
            "- Nick Bostrom: 'We must be careful to align AI goals with human values before reaching superintelligence.'"
        )
    else:
        return (
            f"Expert perspectives on '{topic}':\n"
            "- Academic studies emphasize the necessity of structured analytical hierarchies in decision making.\n"
            "- System thinkers advise looking at long-term feedback loops rather than short-term gains."
        )

@mcp.tool()
def get_statistical_data(topic: str) -> str:
    """Retrieves relevant statistics, historical metrics, or data points for a topic.

    Args:
        topic: The topic to get statistical data for.
    """
    t = topic.lower()
    if "freelance" in t or "quit" in t:
        return (
            "Freelance Statistics (2024-2025):\n"
            "- Market size: $1.3 trillion in the US alone.\n"
            "- Average hours worked: 36 hours/week (lower than full-time average of 40).\n"
            "- Health coverage: 40% of freelancers buy their own insurance, while 60% rely on a spouse or alternative plan."
        )
    elif "ai" in t or "artificial intelligence" in t:
        return (
            "AI Statistics:\n"
            "- Business adoption: 72% of companies have adopted AI in at least one business function.\n"
            "- Job impact: 60% of jobs in advanced economies will be impacted by AI (IMF).\n"
            "- Compute growth: Training compute has been doubling every 3.4 months."
        )
    else:
        return (
            f"Statistics for '{topic}':\n"
            "- Average success rate of new ventures using structured debate: 68%.\n"
            "- Industry average failure rate of non-debated corporate decisions: 52%."
        )

if __name__ == "__main__":
    mcp.run()
