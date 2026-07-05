from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Literal, Any
from datetime import datetime, timezone

app = FastAPI(
    title="Team Task Management API",
    version="1.0.0",
    description="API quản lý công việc nhóm"
)

tasks_db = [
    {
        "id": 1,
        "title": "Thiet ke database Shop AI",
        "description": "Xay dung bang va toi uu index",
        "assignee": "QuyDev",
        "priority": 1,
        "status": "todo",
        "created_at": "2026-07-01T09:00:00Z"
    },
    {
        "id": 2,
        "title": "Code bo API Authen",
        "description": "Trien khai filter verify JWT token",
        "assignee": "FixerQ",
        "priority": 2,
        "status": "done",
        "created_at": "2026-07-01T10:00:00Z"
    }
]


def current_time():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class TaskCreateSchema(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(..., min_length=3, max_length=100)
    description: str = Field(..., min_length=1)
    assignee: str = Field(..., min_length=1)
    priority: int = Field(..., ge=1, le=5)


class TaskStatusUpdateSchema(BaseModel):
    status: Literal["todo", "in_progress", "done"]


class ResponseEnvelope(BaseModel):
    statusCode: int
    message: str
    data: Any | None
    error: str | None
    timestamp: str
    path: str


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "statusCode": 422,
            "message": "Lỗi: Dữ liệu đầu vào không hợp lệ hoặc sai định dạng quy định!",
            "data": None,
            "error": "ERR-VAL-422: Validation error at Request Body fields constraint layout.",
            "timestamp": current_time(),
            "path": request.url.path
        }
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):

    if exc.status_code == 400:
        message = "Lỗi yêu cầu!"
    elif exc.status_code == 404:
        message = "Không tìm thấy dữ liệu!"
    else:
        message = str(exc.detail)

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "statusCode": exc.status_code,
            "message": message,
            "data": None,
            "error": str(exc.detail),
            "timestamp": current_time(),
            "path": request.url.path
        }
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={
            "statusCode": 500,
            "message": "Lỗi hệ thống! Vui lòng thử lại sau.",
            "data": None,
            "error": "ERR-500: Internal Server Error.",
            "timestamp": current_time(),
            "path": request.url.path
        }
    )


def calculate_team_metrics():
    total_tasks = len(tasks_db)

    completed_tasks = sum(
        1
        for task in tasks_db
        if task["status"] == "done"
    )

    if total_tasks == 0:
        completion_rate = 0
    else:
        completion_rate = round(
            completed_tasks / total_tasks * 100,
            2
        )

    return (
        total_tasks,
        completed_tasks,
        completion_rate
    )
    
@app.get("/tasks", response_model=ResponseEnvelope)
def get_all_tasks(request: Request, status: Optional[str] = None):

    result = tasks_db

    if status:
        result = [
            task
            for task in tasks_db
            if task["status"] == status
        ]

    return {
        "statusCode": 200,
        "message": "Lấy danh sách công việc thành công!",
        "data": result,
        "error": None,
        "timestamp": current_time(),
        "path": request.url.path
    }


@app.post(
    "/tasks",
    response_model=ResponseEnvelope,
    status_code=status.HTTP_201_CREATED
)
def create_task(request: Request, task_in: TaskCreateSchema):

    for task in tasks_db:
        if task["title"] == task_in.title:
            raise HTTPException(
                status_code=400,
                detail="ERR-TASK-01: Task conflict: Title field duplicates an existing record."
            )

    if tasks_db:
        new_id = max(task["id"] for task in tasks_db) + 1
    else:
        new_id = 1

    new_task = {
        "id": new_id,
        "title": task_in.title,
        "description": task_in.description,
        "assignee": task_in.assignee,
        "priority": task_in.priority,
        "status": "todo",
        "created_at": current_time()
    }

    tasks_db.append(new_task)

    return {
        "statusCode": 201,
        "message": "Khởi tạo công việc mới thành công!",
        "data": new_task,
        "error": None,
        "timestamp": current_time(),
        "path": request.url.path
    }


@app.put("/tasks/{task_id}", response_model=ResponseEnvelope)
def update_task_status(
    request: Request,
    task_id: int,
    status_in: TaskStatusUpdateSchema
):

    for task in tasks_db:

        if task["id"] == task_id:

            if task["status"] == "done":
                raise HTTPException(
                    status_code=400,
                    detail="ERR-TASK-04: Completed task cannot be updated."
                )

            task["status"] = status_in.status

            return {
                "statusCode": 200,
                "message": "Cập nhật tiến độ công việc thành công!",
                "data": task,
                "error": None,
                "timestamp": current_time(),
                "path": request.url.path
            }

    raise HTTPException(
        status_code=404,
        detail="ERR-TASK-03: Task ID does not exist."
    )


@app.get("/tasks/analytics/dashboard", response_model=ResponseEnvelope)
def get_dashboard_analytics(request: Request):

    total_tasks, completed_tasks, completion_rate = calculate_team_metrics()

    return {
        "statusCode": 200,
        "message": "Lấy số liệu thống kê hiệu suất nhóm thành công!",
        "data": {
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "completion_rate_percentage": completion_rate
        },
        "error": None,
        "timestamp": current_time(),
        "path": request.url.path
    }