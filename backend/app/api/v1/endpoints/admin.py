"""
Admin endpoints.
"""

from __future__ import annotations

import structlog
from fastapi import APIRouter, Depends, HTTPException, status

from backend.app.api.v1.dependencies import require_admin

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.get("/sources")
async def list_sources(current_user: dict = Depends(require_admin)):
    """List all recall sources and their status."""
    from backend.app.core.database import db_manager
    from backend.app.models.recall import RecallSource
    from sqlalchemy import select

    async with db_manager.session() as session:
        result = await session.execute(
            select(RecallSource).order_by(RecallSource.name)
        )
        sources = result.scalars().all()

        return {
            "sources": [
                {
                    "id": str(s.id),
                    "name": s.name,
                    "slug": s.slug,
                    "data_type": s.data_type,
                    "is_active": s.is_active,
                    "last_fetched_at": s.last_fetched_at.isoformat() if s.last_fetched_at else None,
                    "last_successful_at": s.last_successful_at.isoformat() if s.last_successful_at else None,
                    "polling_interval_minutes": s.polling_interval_minutes,
                }
                for s in sources
            ]
        }


@router.post("/ingest/{source_slug}")
async def trigger_ingestion(
    source_slug: str,
    current_user: dict = Depends(require_admin),
):
    """Manually trigger ingestion for a specific source."""
    from backend.app.services.scrapers.registry import get_scraper

    scraper = get_scraper(source_slug)
    if scraper is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown source: {source_slug}",
        )

    try:
        from backend.app.tasks.celery_app import fetch_source_task
        task = fetch_source_task.delay(source_slug)
        return {
            "message": f"Ingestion triggered for {source_slug}",
            "task_id": task.id,
        }
    except Exception as e:
        logger.warning("celery_unavailable", error=str(e))
        return {
            "message": f"Ingestion queued for {source_slug} (async worker unavailable)",
            "task_id": None,
        }


@router.post("/ingest/all")
async def trigger_all_ingestion(current_user: dict = Depends(require_admin)):
    """Trigger ingestion for all active sources."""
    try:
        from backend.app.tasks.celery_app import fetch_all_sources_task
        task = fetch_all_sources_task.delay()
        return {
            "message": "Full ingestion triggered",
            "task_id": task.id,
        }
    except Exception as e:
        logger.warning("celery_unavailable", error=str(e))
        return {"message": "Full ingestion queued (async worker unavailable)", "task_id": None}


@router.post("/match/{store_id}")
async def trigger_matching(
    store_id: str,
    current_user: dict = Depends(require_admin),
):
    """Trigger matching for a specific store."""
    try:
        from backend.app.tasks.celery_app import run_matching_task
        task = run_matching_task.delay(store_id)
        return {
            "message": f"Matching triggered for store {store_id}",
            "task_id": task.id,
        }
    except Exception as e:
        logger.warning("celery_unavailable", error=str(e))
        return {"message": f"Matching queued for store {store_id} (async worker unavailable)", "task_id": None}


@router.post("/sync/{store_id}")
async def trigger_sync(
    store_id: str,
    current_user: dict = Depends(require_admin),
):
    """Trigger product sync for a specific store."""
    try:
        from backend.app.tasks.celery_app import sync_store_products_task
        task = sync_store_products_task.delay(store_id)
        return {
            "message": f"Product sync triggered for store {store_id}",
            "task_id": task.id,
        }
    except Exception as e:
        logger.warning("celery_unavailable", error=str(e))
        return {"message": f"Product sync queued for store {store_id} (async worker unavailable)", "task_id": None}


@router.post("/embeddings/{store_id}")
async def trigger_embeddings(
    store_id: str,
    current_user: dict = Depends(require_admin),
):
    """Trigger embedding generation for a store's products."""
    try:
        from backend.app.tasks.celery_app import generate_product_embeddings_task
        task = generate_product_embeddings_task.delay(store_id)
        return {
            "message": f"Embedding generation triggered for store {store_id}",
            "task_id": task.id,
        }
    except Exception as e:
        logger.warning("celery_unavailable", error=str(e))
        return {"message": f"Embedding generation queued for store {store_id} (async worker unavailable)", "task_id": None}


@router.get("/jobs")
async def list_jobs(
    status_filter: str | None = None,
    current_user: dict = Depends(require_admin),
):
    """List background job metadata."""
    from backend.app.core.database import db_manager
    from backend.app.models.system import JobMetadata
    from sqlalchemy import select

    async with db_manager.session() as session:
        query = select(JobMetadata).order_by(JobMetadata.created_at.desc()).limit(100)
        if status_filter:
            query = query.where(JobMetadata.status == status_filter)

        result = await session.execute(query)
        jobs = result.scalars().all()

        return {
            "jobs": [
                {
                    "id": str(j.id),
                    "task_id": j.task_id,
                    "job_type": j.job_type,
                    "status": j.status,
                    "started_at": j.started_at.isoformat() if j.started_at else None,
                    "completed_at": j.completed_at.isoformat() if j.completed_at else None,
                    "retry_count": j.retry_count,
                }
                for j in jobs
            ]
        }
