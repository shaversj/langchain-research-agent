from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field


class Source(BaseModel):
    """Source metadata used to support a research claim."""

    title: str = Field(description="Human-readable title of the source.")
    url: str = Field(description="Canonical URL for the source.")
    publisher: str | None = Field(
        default=None,
        description="Publisher, organization, or site name when known.",
    )
    accessed_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="When the source was accessed.",
    )


class KeyFinding(BaseModel):
    """A concrete finding backed by evidence and source URLs."""

    claim: str = Field(description="Specific claim or conclusion.")
    evidence: str = Field(description="Short explanation of the supporting evidence.")
    sources: list[str] = Field(
        default_factory=list,
        description="URLs from the sources list that support this finding.",
    )


class ResearchReport(BaseModel):
    """Canonical structured output for a research run."""

    query: str = Field(description="The user research question.")
    generated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="When the report was generated.",
    )
    summary: str = Field(description="Concise answer to the research question.")
    key_findings: list[KeyFinding] = Field(
        default_factory=list,
        description="Important findings with evidence and source references.",
    )
    sources: list[Source] = Field(
        default_factory=list,
        description="Sources consulted or cited in the report.",
    )
    limitations: list[str] = Field(
        default_factory=list,
        description="Known uncertainties, gaps, or caveats.",
    )


def report_to_markdown(report: ResearchReport) -> str:
    """Render a validated research report as human-readable Markdown."""
    lines = [
        f"# {report.query}",
        "",
        f"Generated: {report.generated_at.isoformat()}",
        "",
        "## Summary",
        "",
        report.summary,
        "",
    ]

    if report.key_findings:
        lines.extend(["## Key Findings", ""])
        for index, finding in enumerate(report.key_findings, start=1):
            lines.extend(
                [
                    f"{index}. **{finding.claim}**",
                    f"   - Evidence: {finding.evidence}",
                ]
            )
            if finding.sources:
                lines.append(f"   - Sources: {', '.join(finding.sources)}")
        lines.append("")

    if report.sources:
        lines.extend(["## Sources", ""])
        for source in report.sources:
            publisher = f" ({source.publisher})" if source.publisher else ""
            lines.append(f"- [{source.title}]({source.url}){publisher}")
        lines.append("")

    if report.limitations:
        lines.extend(["## Limitations", ""])
        lines.extend(f"- {limitation}" for limitation in report.limitations)
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def model_json_schema() -> dict[str, Any]:
    """Expose the JSON schema for prompt instructions without leaking Pydantic APIs."""
    return ResearchReport.model_json_schema()
