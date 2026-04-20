import argparse
import ast
import json
import re
from pathlib import Path

from pydantic import ValidationError

from agent import agent
from schemas import ResearchReport, report_to_markdown


def slugify(text: str, max_length: int = 80) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return (slug[:max_length].strip("-") or "research-report")


def extract_json_object(text: str) -> str:
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("No JSON object found in agent response.")
    return text[start : end + 1]


def message_content_to_text(content: object) -> str:
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return str(content)

    text_parts = []
    for item in content:
        if isinstance(item, str):
            text_parts.append(item)
        elif isinstance(item, dict) and item.get("type") == "text":
            text_parts.append(str(item.get("text", "")))

    return "\n".join(part for part in text_parts if part)


def coerce_research_report(result: dict, query: str) -> ResearchReport:
    structured_response = result.get("structured_response")
    if isinstance(structured_response, ResearchReport):
        return structured_response
    if isinstance(structured_response, dict):
        return ResearchReport.model_validate(structured_response)

    content = message_content_to_text(result["messages"][-1].content)

    try:
        return ResearchReport.model_validate_json(extract_json_object(str(content)))
    except (ValidationError, ValueError) as error:
        try:
            return ResearchReport.model_validate(
                ast.literal_eval(extract_json_object(str(content)))
            )
        except (SyntaxError, ValidationError, ValueError) as fallback_error:
            raise ValueError(
                "Agent response did not match the ResearchReport schema."
            ) from fallback_error


def write_outputs(report: ResearchReport, output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = report.generated_at.strftime("%Y%m%d-%H%M%S")
    stem = f"{timestamp}-{slugify(report.query)}"
    json_path = output_dir / f"{stem}.json"
    markdown_path = output_dir / f"{stem}.md"

    json_path.write_text(
        json.dumps(report.model_dump(mode="json"), indent=2) + "\n",
        encoding="utf-8",
    )
    markdown_path.write_text(report_to_markdown(report), encoding="utf-8")
    return json_path, markdown_path


def main():
    parser = argparse.ArgumentParser(description="Run the research agent.")
    parser.add_argument(
        "query",
        nargs="?",
        default="What is langgraph?",
        help="Research question to answer.",
    )
    parser.add_argument(
        "--output-dir",
        default="outputs",
        help="Directory where JSON and Markdown reports are written.",
    )
    args = parser.parse_args()

    print(f"Researching: {args.query}")

    result = agent.invoke({"messages": [{"role": "user", "content": args.query}]})
    report = coerce_research_report(result, args.query)
    json_path, markdown_path = write_outputs(report, Path(args.output_dir))

    print(report_to_markdown(report))
    print(f"JSON written to: {json_path}")
    print(f"Markdown written to: {markdown_path}")


if __name__ == "__main__":
    main()
