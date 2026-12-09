from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context
import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# Alembic Config object
config = context.config

# Override sqlalchemy.url from .env
# Replace asyncpg with psycopg2 (alembic needs sync driver)
# Escape % to %% to avoid configparser interpolation error with special chars in password
db_url = os.getenv("DATABASE_URL", "").replace(
    "postgresql+asyncpg", "postgresql+psycopg2"
).replace("%", "%%")

config.set_main_option("sqlalchemy.url", db_url)

# Setup loggers
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Import Base and ALL models so alembic can detect them
from app.database.database import Base

from app.models.super_admin_model import SuperAdmin
from app.models.college_model import College
from app.models.college_admin_model import CollegeAdmin
from app.models.student_model import Student
from app.models.department_model import Department
from app.models.domain_model import Domain
from app.models.topic_model import Topic
from app.models.question_model import Question
from app.models.learning_module_model import Module, ModuleQuestion
from app.models.interview_schedule_model import InterviewSchedule, InterviewScheduleStudent
from app.models.result_model import InterviewResult, InterviewRoundResult

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()