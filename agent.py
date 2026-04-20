from datetime import datetime

from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend

from prompts import (
    RESEARCH_WORKFLOW_INSTRUCTIONS,
    STRUCTURED_OUTPUT_INSTRUCTIONS,
    SUBAGENT_DELEGATION_INSTRUCTIONS,
    RESEARCHER_INSTRUCTIONS,
)
from schemas import ResearchReport
from tools import tavily_search, think_tool


max_concurrent_research_units = 3
max_researcher_iterations = 3
current_date = datetime.now().strftime("%Y-%m-%d")

INSTRUCTIONS = (
    RESEARCH_WORKFLOW_INSTRUCTIONS
    + "\n\n"
    + "=" * 80
    + "\n\n"
    + SUBAGENT_DELEGATION_INSTRUCTIONS.format(
        max_concurrent_research_units=max_concurrent_research_units,
        max_researcher_iterations=max_researcher_iterations,
    )
    + "\n\n"
    + "=" * 80
    + "\n\n"
    + STRUCTURED_OUTPUT_INSTRUCTIONS
)

research_sub_agent = {
    "name": "research-agent",
    "description": "Delegate research to the sub-agent researcher. Only give this researcher one topic at a time.",
    "system_prompt": RESEARCHER_INSTRUCTIONS.format(date=current_date),
    "tools": [tavily_search, think_tool],
}

agent = create_deep_agent(
    model="anthropic:MiniMax-M2.7",
    tools=[tavily_search, think_tool],
    system_prompt=INSTRUCTIONS,
    subagents=[research_sub_agent],
    response_format=ResearchReport,
    backend=FilesystemBackend(root_dir=".", virtual_mode=True),
)
