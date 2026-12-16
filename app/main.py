"""FastAPI HTTP service for the coding tasks catalog."""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.ai_provider import AIUnavailableError, propose_task_from_text
from app.models import (
    CodingTask,
    FromTextCreatedResponse,
    FromTextRequest,
    ManualTaskCreate,
    RejectionResponse,
)
from app.storage import TaskStorage
from app.validator import validate_ai_proposal

app = FastAPI(title="Coding Tasks Catalog API", version="1.0.0")


def get_storage() -> TaskStorage:
    """Create a TaskStorage bound to the current TASKS_STORAGE_PATH."""
    return TaskStorage()


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Return contract-compliant 422 JSON for invalid manual or text payloads."""
    details = "; ".join(
        f"{'.'.join(str(loc) for loc in err['loc'])}: {err['msg']}"
        for err in exc.errors()
    )
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "status": "rejected",
            "code": "validation_error",
            "reason": details,
            "saved": False,
        },
    )


@app.get("/tasks", response_model=list[CodingTask], status_code=status.HTTP_200_OK)
def list_tasks() -> list[CodingTask]:
    """Return all saved coding tasks."""
    return get_storage().list_tasks()


@app.post("/tasks", response_model=CodingTask, status_code=status.HTTP_201_CREATED)
def create_task_manual(payload: ManualTaskCreate) -> CodingTask:
    """Create and persist a coding task from manually provided fields."""
    return get_storage().create_task(payload)


@app.post(
    "/tasks/from-text",
    response_model=FromTextCreatedResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        422: {"model": RejectionResponse},
        503: {"model": RejectionResponse},
    },
)
def create_task_from_text(payload: FromTextRequest) -> FromTextCreatedResponse | JSONResponse:
    """Propose a coding task from text via AI, validate it, and save only if valid."""
    try:
        raw_proposal = propose_task_from_text(payload.text)
    except AIUnavailableError as exc:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=RejectionResponse(
                status="ai_unavailable",
                reason=str(exc),
                saved=False,
            ).model_dump(),
        )

    outcome = validate_ai_proposal(payload.text, raw_proposal)
    if outcome.status != "accepted" or outcome.task_payload is None:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=RejectionResponse(
                status=outcome.status,
                reason=outcome.reason,
                saved=False,
            ).model_dump(),
        )

    saved_task = get_storage().create_task(outcome.task_payload)
    return FromTextCreatedResponse(status="created", task=saved_task)
