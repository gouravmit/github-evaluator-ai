from __future__ import annotations

import re
from datetime import datetime
from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator

Persona = Literal["faang", "startup", "ai_lab"]

GITHUB_USERNAME_PATTERN = re.compile(r"^[A-Za-z\d](?:[A-Za-z\d-]{0,37}[A-Za-z\d])?$")


def normalize_github_username(value: str) -> str:
    candidate = value.strip()

    if not candidate:
        raise ValueError("GitHub username is required.")

    if candidate.startswith("@"):
        candidate = candidate[1:]

    if candidate.startswith("http://") or candidate.startswith("https://"):
        parsed = urlparse(candidate)
        if "github.com" not in parsed.netloc.lower():
            raise ValueError("Please enter a valid GitHub profile URL or username.")
        parts = [part for part in parsed.path.split("/") if part]
        if not parts:
            raise ValueError("GitHub profile URL must include a username.")
        candidate = parts[0]

    if not GITHUB_USERNAME_PATTERN.fullmatch(candidate):
        raise ValueError("GitHub username is invalid.")

    return candidate


class EvaluateRequest(BaseModel):
    username: str = Field(..., examples=["octocat", "https://github.com/octocat"])
    persona: Persona = Field(default="faang")

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        return normalize_github_username(value)


class GitHubRepository(BaseModel):
    owner: str
    name: str
    full_name: str
    html_url: str
    description: str | None = None
    is_fork: bool = False
    stars: int = 0
    forks: int = 0
    primary_language: str | None = None
    languages: dict[str, int] = Field(default_factory=dict)
    last_updated: datetime
    has_readme: bool = False
    readme_content: str | None = None


class GitHubProfile(BaseModel):
    username: str
    repositories: list[GitHubRepository] = Field(default_factory=list)
    featured_repositories: list[GitHubRepository] = Field(default_factory=list)


class ExtractedFeatures(BaseModel):
    repo_count: int = 0
    avg_stars: float = 0.0
    top_languages: list[str] = Field(default_factory=list)
    readme_presence_ratio: float = 0.0
    demo_presence: bool = False
    architecture_presence: bool = False
    recent_activity_ratio: float = 0.0
    featured_repository_count: int = 0


class ScoreBreakdown(BaseModel):
    activity: float
    project_quality: float
    architecture_depth: float
    presentation: float
    community: float


class EvaluationResult(BaseModel):
    scores: ScoreBreakdown
    overall_score: float
    verdict: Literal["HIRE", "MAYBE", "NO"]
    confidence: float
    strengths: list[str] = Field(default_factory=list)
    red_flags: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)


class RepositoryPreview(BaseModel):
    name: str
    html_url: str
    description: str | None = None
    stars: int = 0
    primary_language: str | None = None
    last_updated: datetime
    readme_excerpt: str | None = None


class EvaluateResponse(BaseModel):
    username: str
    persona: Persona
    features: ExtractedFeatures
    featured_repositories: list[RepositoryPreview] = Field(default_factory=list)
    evaluation: EvaluationResult
    evaluation_source: Literal["llm", "fallback"]
    warnings: list[str] = Field(default_factory=list)
    generated_at: datetime
