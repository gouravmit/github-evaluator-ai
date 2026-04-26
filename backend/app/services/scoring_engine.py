from __future__ import annotations

from statistics import mean

from backend.app.models.schemas import EvaluationResult, ExtractedFeatures, ScoreBreakdown


class ScoringEngine:
    SCORE_KEYS = (
        "activity",
        "project_quality",
        "architecture_depth",
        "presentation",
        "community",
    )

    def finalize(
        self,
        raw_evaluation: dict | None,
        features: ExtractedFeatures,
    ) -> tuple[EvaluationResult, str, list[str]]:
        warnings: list[str] = []
        fallback = self._fallback(features)

        if raw_evaluation is None:
            return fallback, "fallback", warnings

        try:
            scores_payload = raw_evaluation.get("scores", {})
            normalized_scores = {
                key: self._normalize_score(scores_payload.get(key, getattr(fallback.scores, key)))
                for key in self.SCORE_KEYS
            }
            score_breakdown = ScoreBreakdown(**normalized_scores)

            overall_score = raw_evaluation.get("overall_score")
            if not isinstance(overall_score, (int, float)):
                overall_score = mean(normalized_scores.values())

            overall_score = self._normalize_score(overall_score)

            verdict = raw_evaluation.get("verdict")
            if verdict not in {"HIRE", "MAYBE", "NO"}:
                verdict = self._derive_verdict(overall_score)

            confidence = raw_evaluation.get("confidence")
            if not isinstance(confidence, (int, float)):
                confidence = fallback.confidence

            return (
                EvaluationResult(
                    scores=score_breakdown,
                    overall_score=overall_score,
                    verdict=verdict,
                    confidence=self._clamp(confidence, 0.0, 1.0),
                    strengths=self._normalize_list(raw_evaluation.get("strengths"), fallback.strengths),
                    red_flags=self._normalize_list(raw_evaluation.get("red_flags"), fallback.red_flags),
                    improvements=self._normalize_list(
                        raw_evaluation.get("improvements"),
                        fallback.improvements,
                    ),
                ),
                "llm",
                warnings,
            )
        except Exception:
            warnings.append(
                "The AI evaluator returned incomplete data, so the report falls back to a safe normalized scorer."
            )
            return fallback, "fallback", warnings

    def _fallback(self, features: ExtractedFeatures) -> EvaluationResult:
        activity = self._normalize_score(
            1.8 + min(features.repo_count, 24) * 0.18 + features.recent_activity_ratio * 4.0
        )
        project_quality = self._normalize_score(
            2.2 + min(features.avg_stars, 60) * 0.07 + features.readme_presence_ratio * 2.3
        )
        architecture_depth = self._normalize_score(
            2.4
            + (2.2 if features.architecture_presence else 0.0)
            + min(len(features.top_languages), 4) * 0.65
        )
        presentation = self._normalize_score(
            2.0 + features.readme_presence_ratio * 4.5 + (1.5 if features.demo_presence else 0.0)
        )
        community = self._normalize_score(
            1.7 + min(features.avg_stars, 80) * 0.045 + min(features.repo_count, 12) * 0.2
        )

        scores = ScoreBreakdown(
            activity=activity,
            project_quality=project_quality,
            architecture_depth=architecture_depth,
            presentation=presentation,
            community=community,
        )
        overall = self._normalize_score(mean(scores.model_dump().values()))

        strengths: list[str] = []
        red_flags: list[str] = []
        improvements: list[str] = []

        if features.repo_count >= 5:
            strengths.append("Maintains a portfolio with multiple repositories, suggesting repeated execution.")
        if features.recent_activity_ratio >= 0.4:
            strengths.append("Shows recent repository activity, which is a positive signal for current engagement.")
        if features.top_languages:
            strengths.append(
                f"Demonstrates language breadth with evidence in {', '.join(features.top_languages[:3])}."
            )
        if features.architecture_presence:
            strengths.append("README content references architecture or diagrams, indicating system design intent.")
        if features.demo_presence:
            strengths.append("Includes demo-oriented links, improving the presentation and usability signal.")

        if features.readme_presence_ratio < 0.34:
            red_flags.append("Limited README coverage across the sampled repositories makes the work harder to assess.")
        if not features.demo_presence:
            red_flags.append("No Loom or YouTube demo links were detected in the featured repositories.")
        if not features.architecture_presence:
            red_flags.append("Architecture documentation is not clearly visible in the sampled README content.")
        if features.avg_stars < 1 and features.repo_count > 0:
            red_flags.append("There is little public community traction based on repository stars alone.")

        if features.readme_presence_ratio < 0.67:
            improvements.append("Add richer README files that explain setup, tradeoffs, and project outcomes.")
        if not features.demo_presence:
            improvements.append("Record short Loom or YouTube walkthroughs for flagship repositories.")
        if not features.architecture_presence:
            improvements.append("Include architecture sections or Mermaid diagrams to show system thinking.")
        if features.repo_count < 4:
            improvements.append("Expand the portfolio with more complete end-to-end projects.")

        if not strengths:
            strengths.append("Repository history provides at least some evidence of hands-on project work.")
        if not improvements:
            improvements.append("Continue increasing project polish with stronger docs, metrics, and delivery evidence.")

        return EvaluationResult(
            scores=scores,
            overall_score=overall,
            verdict=self._derive_verdict(overall),
            confidence=0.45,
            strengths=strengths[:5],
            red_flags=red_flags[:5],
            improvements=improvements[:5],
        )

    @staticmethod
    def _normalize_list(value: object, fallback: list[str]) -> list[str]:
        if not isinstance(value, list):
            return fallback[:5]

        normalized = [str(item).strip() for item in value if str(item).strip()]
        return normalized[:5] if normalized else fallback[:5]

    @staticmethod
    def _clamp(value: float, lower: float, upper: float) -> float:
        return max(lower, min(upper, value))

    def _normalize_score(self, value: float) -> float:
        return round(self._clamp(float(value), 0.0, 10.0), 1)

    @staticmethod
    def _derive_verdict(overall_score: float) -> str:
        if overall_score >= 7.5:
            return "HIRE"
        if overall_score >= 5.5:
            return "MAYBE"
        return "NO"
