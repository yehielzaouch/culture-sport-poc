from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import InterfaceError, OperationalError, TimeoutError

from app.api.ai import router as ai_router
from app.api.health import router as health_router
from app.api.saved_queries import router as saved_router
from app.api.support_requests import router as support_router

app = FastAPI(title="Culture and Sport Support API", version="0.1.0")
app.include_router(health_router, prefix="/api/v1", tags=["Health"])
app.include_router(support_router, prefix="/api/v1", tags=["Support requests"])
app.include_router(saved_router, prefix="/api/v1", tags=["Saved searches"])
app.include_router(ai_router, prefix="/api/v1", tags=["Smart search"])


@app.exception_handler(RequestValidationError)
async def invalid_input(request: Request, exc: RequestValidationError):
    messages = {
        "question": "יש להזין שאלה באורך של 1 עד 500 תווים.",
        "name": "יש להזין שם תקין לחיפוש באורך של 1 עד 100 תווים.",
        "filters": "יש לשלוח את תנאי החיפוש כאובייקט.",
        "id": "מזהה החיפוש אינו תקין.",
        "page": "מספר העמוד חייב להיות מספר שלם חיובי.",
        "page_size": "יש לבחור בין 1 ל־100 תוצאות בעמוד.",
        "support_year": "יש להזין שנת תמיכה בת ארבע ספרות.",
        "sort_by": "שדה המיון אינו נתמך.",
        "sort_order": "יש לבחור סדר עולה או יורד.",
        "organization_type": "סוג הגוף אינו תקין.",
        "support_domain": "תחום התמיכה אינו תקין.",
        "status": "סטטוס הבקשה אינו תקין.",
    }
    field = exc.errors()[0]["loc"][-1]
    return JSONResponse(
        {"detail": messages.get(field, "פרמטר לא תקין.")}, status_code=422
    )


@app.exception_handler(TimeoutError)
@app.exception_handler(InterfaceError)
@app.exception_handler(OperationalError)
async def unavailable(request: Request, exc: Exception):
    return JSONResponse({"detail": "מסד הנתונים אינו זמין כרגע."}, status_code=503)


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception):
    return JSONResponse({"detail": "אירעה שגיאה פנימית."}, status_code=500)
