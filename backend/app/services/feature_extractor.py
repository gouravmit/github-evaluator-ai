from __future__ import annotations

import re
from collections import Counter
from datetime import datetime, timedelta, timezone

from backend.app.models.schemas import ExtractedFeatures, GitHubProfile


class FeatureExtractor:
    DEMO_PATTERN = re.compile(r"(loom\.com|youtube\.com|youtu\.be)", re.IGNORECASE)
    ARCHITECTURE_PATTERN = re.compile(r"\barchitecture\b|mermaid", re.IGNORECASE)

    def extract(self, profile: GitHubProfile) -> ExtractedFeatures:
        repositories = profile.repositories
        featured_repositories = profile.featured_repositories
        repository_count = len(repositories)

        language_totals: Counter[str] = Counter()
        recent_cutoff = datetime.now(timezone.utc) - timedelta(days=180)
        recently_active_count = 0

        for repository in repositories:
            if repository.last_updated >= recent_cutoff:
                recently_active_count += 1

            if repository.languages:
                language_totals.update(repository.languages)
            elif repository.primary_language:
                language_totals[repository.primary_language] += 1

        combined_readmes = "\n\n".join(
            repository.readme_content or "" for repository in featured_repositories if repository.readme_content
        )

        readme_count = sum(1 for repository in featured_repositories if repository.has_readme)
        featured_repository_count = len(featured_repositories)

        return ExtractedFeatures(
            repo_count=repository_count,
            avg_stars=round(
                sum(repository.stars for repository in repositories) / repository_count,
                2,
            )
            if repository_count
            else 0.0,
            top_languages=[language for language, _ in language_totals.most_common(5)],
            readme_presence_ratio=round(readme_count / featured_repository_count, 2)
            if featured_repository_count
            else 0.0,
            demo_presence=bool(self.DEMO_PATTERN.search(combined_readmes)),
            architecture_presence=bool(self.ARCHITECTURE_PATTERN.search(combined_readmes)),
            recent_activity_ratio=round(recently_active_count / repository_count, 2)
            if repository_count
            else 0.0,
            featured_repository_count=featured_repository_count,
        )

