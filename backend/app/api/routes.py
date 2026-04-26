import logging
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException

from backend.app.models.schemas import EvaluateRequest, EvaluateResponse
from backend.app.services.config import get_settings
from backend.app.services.evaluation_orchestrator import EvaluationOrchestrator
from backend.app.services.ai_service import AIReviewService, AIReviewServiceError
from backend.app.services.feature_extractor import FeatureExtractor
from backend.app.services.github_service import GitHubDataService, GitHubServiceError
from backend.app.services.scoring_engine import ScoringEngine

router = APIRouter()
logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_evaluation_orchestrator() -> EvaluationOrchestrator:
    settings = get_settings()
    return EvaluationOrchestrator(
        github_service=GitHubDataService(settings),
        feature_extractor=FeatureExtractor(),
        ai_review_service=AIReviewService(settings),
        scoring_engine=ScoringEngine(),
    )


@router.post("/evaluate", response_model=EvaluateResponse)
async def evaluate_profile(
    payload: EvaluateRequest,
    orchestrator: EvaluationOrchestrator = Depends(get_evaluation_orchestrator),
) -> EvaluateResponse:
    try:
        return await orchestrator.evaluate(payload)
    except GitHubServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    except AIReviewServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Unexpected error while evaluating GitHub profile for username=%s", payload.username)
        raise HTTPException(
            status_code=500,
            detail="Unexpected error while evaluating the GitHub profile.",
        ) from exc
