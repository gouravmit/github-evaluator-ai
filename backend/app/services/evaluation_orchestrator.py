from __future__ import annotations

from datetime import datetime, timezone

from backend.app.models.schemas import (
    EvaluateRequest,
    EvaluateResponse,
    RepositoryPreview,
)
from backend.app.services.ai_service import AIReviewService
from backend.app.services.feature_extractor import FeatureExtractor
from backend.app.services.github_service import GitHubDataService
from backend.app.services.scoring_engine import ScoringEngine


class EvaluationOrchestrator:
    def __init__(
        self,
        github_service: GitHubDataService,
        feature_extractor: FeatureExtractor,
        ai_review_service: AIReviewService,
        scoring_engine: ScoringEngine,
    ) -> None:
        self.github_service = github_service
        self.feature_extractor = feature_extractor
        self.ai_review_service = ai_review_service
        self.scoring_engine = scoring_engine

    async def evaluate(self, payload: EvaluateRequest) -> EvaluateResponse:
        profile = await self.github_service.fetch_profile(payload.username)
        features = self.feature_extractor.extract(profile)

        raw_evaluation = await self.ai_review_service.evaluate(
            features=features,
            featured_repositories=profile.featured_repositories,
            persona=payload.persona,
        )

        evaluation, evaluation_source, normalization_warnings = self.scoring_engine.finalize(
            raw_evaluation,
            features,
        )

        return EvaluateResponse(
            username=profile.username,
            persona=payload.persona,
            features=features,
            featured_repositories=[
                RepositoryPreview(
                    name=repository.name,
                    html_url=repository.html_url,
                    description=repository.description,
                    stars=repository.stars,
                    primary_language=repository.primary_language,
                    last_updated=repository.last_updated,
                    readme_excerpt=self._excerpt(repository.readme_content),
                )
                for repository in profile.featured_repositories
            ],
            evaluation=evaluation,
            evaluation_source=evaluation_source,
            warnings=self._deduplicate(normalization_warnings),
            generated_at=datetime.now(timezone.utc),
        )

    @staticmethod
    def _excerpt(content: str | None, max_length: int = 260) -> str | None:
        if not content:
            return None
        compact = " ".join(content.split())
        return compact[: max_length - 3] + "..." if len(compact) > max_length else compact

    @staticmethod
    def _deduplicate(values: list[str]) -> list[str]:
        ordered: list[str] = []
        for value in values:
            if value and value not in ordered:
                ordered.append(value)
        return ordered
