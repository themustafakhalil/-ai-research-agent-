"""The AI research agent: one LLM, one search tool, one task."""

import os
from datetime import date

# Turn off CrewAI's usage tracking. This must come before importing crewai.
os.environ["CREWAI_DISABLE_TELEMETRY"] = "true"
os.environ["CREWAI_TRACING_ENABLED"] = "false"

from crewai import LLM, Agent, Crew, Task
from crewai.tools import BaseTool
from ddgs import DDGS
from pydantic import BaseModel, Field


# ---------- 1. The search tool ----------
class SearchInput(BaseModel):
    query: str = Field(..., description="A short web search query")


class DuckDuckGoSearchTool(BaseTool):
    name: str = "web_search"
    description: str = "Search the web. Returns titles, links and short summaries."
    args_schema: type[BaseModel] = SearchInput
    sources: list = Field(default_factory=list)  # links we found, shown in the app

    def _run(self, query: str) -> str:
        results = []
        # Try DuckDuckGo first. If it is blocked or busy, let ddgs pick another engine.
        for backend in ("duckduckgo", "auto"):
            try:
                results = DDGS(timeout=15).text(query, max_results=5, backend=backend)
                if results:
                    break
            except Exception as error:
                print(f"Search with '{backend}' failed: {error}")

        if not results:
            return "No search results found. Say this clearly. Do not invent facts or links."

        lines = []
        for item in results:
            title = item.get("title", "")
            link = item.get("href", "")
            summary = item.get("body", "")[:300]  # keep it short to save tokens
            lines.append(f"Title: {title}\nLink: {link}\nSummary: {summary}")
            if link and link not in [s["link"] for s in self.sources]:
                self.sources.append({"title": title, "link": link})
        return "\n\n".join(lines)


# ---------- 2. Run the research ----------
def run_research(topic: str, api_key: str) -> tuple[str, list]:
    """Research a topic. Returns (report in Markdown, list of sources)."""

    # Groq speaks the same "language" as OpenAI, so we use CrewAI's OpenAI
    # connector and simply point it at Groq's web address.
    llm = LLM(
        model="openai/gpt-oss-120b",
        provider="openai",
        base_url="https://api.groq.com/openai/v1",
        api_key=api_key,
        temperature=0.3,             # low = more factual, less creative
        reasoning_effort="low",      # less "thinking" = fewer tokens used
        max_completion_tokens=3000,  # longest answer allowed
        max_retries=5,               # wait and retry if Groq says "too fast"
    )

    # A new tool for every run, so old sources never mix with new ones.
    search_tool = DuckDuckGoSearchTool(max_usage_count=2)

    researcher = Agent(
        role="Research Analyst",
        goal="Write accurate, easy-to-read research reports",
        backstory=(
            "You are a careful researcher. You use only facts found in your "
            "searches and you never make up links."
        ),
        llm=llm,
        tools=[search_tool],
        max_iter=5,   # maximum thinking steps
        max_rpm=8,    # maximum requests per minute
        verbose=True,
    )

    report_task = Task(
        description=(
            "Today's date is {today}. Research this topic: {topic}\n"
            "Use the web_search tool once or twice, then write the report."
        ),
        expected_output=(
            "A Markdown report of 500 to 700 words with these headings: "
            "Title, Summary, Key Findings, Real-World Examples, Challenges, "
            "Conclusion, Sources. Under Sources, list only links returned by "
            "the search tool."
        ),
        agent=researcher,
    )

    crew = Crew(agents=[researcher], tasks=[report_task])
    result = crew.kickoff(inputs={"topic": topic, "today": date.today().isoformat()})

    return result.raw, search_tool.sources
