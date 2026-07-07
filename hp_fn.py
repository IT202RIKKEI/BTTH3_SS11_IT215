from fastapi import Request
from fastapi.responses import JSONResponse
from datetime import datetime, timezone
from typing import Any
from pydantic import BaseModel

class StandardResponse(BaseModel):
    statusCode: int
    message: str
    data: Any | None = None
    error: Any | None = None
    timestamp: str
    path: str

def create_success_response(req: Request, status_code: int, message: str, data: Any):
    current_time = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    return JSONResponse(
        status_code=status_code,
        content=StandardResponse(
            statusCode=status_code,
            message=message,
            data=data,
            timestamp=current_time,
            path=req.url.path
        ).model_dump()
    )

def create_fail_response(req: Request, status_code: int, message: str, error: Any):
    current_time = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    return JSONResponse(
        status_code=status_code,
        content=StandardResponse(
            statusCode=status_code,
            message=message,
            error=error,
            timestamp=current_time,
            path=req.url.path
        ).model_dump()
    )