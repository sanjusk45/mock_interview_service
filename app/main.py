# app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
  
                  #middleware imports 
from app.middleware.logging_middleware import LoggingMiddleware
from app.middleware.request_middleware import RequestIDMiddleware
from app.middleware.rate_limit_middleware import RateLimitMiddleware
from app.middleware.security_middleware import SecurityHeadersMiddleware
from app.exceptions.exception_handlers import register_exception_handlers
                     
                     #route imports
from app.routes.auth import router as auth_router
from app.routes.countries import router as countries_router
from app.routes.state import router as state_router
from app.routes.district import router as district_router
from app.routes.city import router as city_router
from app.routes.university import router as university_router
from app.routes.college_master import router as college_master_router
from app.routes.college import router as college_router
from app.routes.college_admin import router as college_admin_router
from app.routes.student import router as student_router
from app.routes.department import router as department_router
from app.routes.domain import router as domain_router
from app.routes.topic import router as topic_router
from app.routes.question import router as question_router
from app.routes.module import router as module_router
from app.routes.schedule import router as schedule_router
from app.routes.result import router as result_router
from app.routes.upload import router as upload_router
from app.routes.billing import router as billing_router
from app.routes.analytics import router as analytics_router
from app.routes.dashboard import router as dashboard_router
from app.routes.college_dashboard import router as college_dashboard_router
from app.routes.student_dashboard import router as student_dashboard_router
from app.routes.interviews import router as interviews_router
from app.routes.report import router as report_router
from app.routes.student_performance import router as student_performance_router

app = FastAPI(title="Mock Interview API", version="1.0.0")

# ── Serve uploaded files as static files ──────────────────────────
app.mount("/uploads", StaticFiles(directory="app/uploads"), name="uploads")

# ── Middleware (order matters — outermost runs first) ─────────────
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(LoggingMiddleware)
app.add_middleware(RequestIDMiddleware)
app.add_middleware(RateLimitMiddleware, max_requests=60, window_seconds=60)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://192.168.0.2:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Exception handlers ────────────────────────────────────────────
register_exception_handlers(app)

# ── Routers ───────────────────────────────────────────────────────
app.include_router(auth_router,         prefix="/api")
app.include_router(countries_router,    prefix="/api")
app.include_router(state_router, prefix="/api")
app.include_router(district_router, prefix="/api")
app.include_router(city_router, prefix="/api")
app.include_router(university_router, prefix="/api")
app.include_router(college_master_router, prefix="/api")
app.include_router(college_router,      prefix="/api")
app.include_router(college_admin_router, prefix="/api")
app.include_router(student_router,      prefix="/api")
app.include_router(department_router,   prefix="/api")
app.include_router(domain_router, prefix="/api")
app.include_router(topic_router, prefix="/api")
app.include_router(question_router, prefix="/api")
app.include_router(module_router, prefix="/api")
app.include_router(schedule_router, prefix="/api")
app.include_router(result_router,         prefix="/api")
app.include_router(upload_router,         prefix="/api")
app.include_router(billing_router,        prefix="/api")
app.include_router(analytics_router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")
app.include_router(college_dashboard_router, prefix="/api")
app.include_router(student_dashboard_router, prefix="/api")
app.include_router(interviews_router, prefix="/api")
app.include_router(report_router, prefix="/api")
app.include_router(student_performance_router, prefix="/api")

@app.get("/")
async def root():
    return {"message": "Mock Interview API running"}