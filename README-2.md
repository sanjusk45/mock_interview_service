# Mock Interview Service

## 🗂️ Folder Responsibilities

| Folder | Responsibility |
|---|---|
| `config/` | Environment variables, settings |
| `dependencies/` | JWT auth, permissions, database dependencies |
| `middleware/` | Logging, CORS, request processing |
| `exceptions/` | Custom error handlers |
| `models/` | Database models |
| `schemas/` | Request/response validation |
| `routes/` | API endpoints |
| `services/` | Business logic |
| `utils/` | Helper functions, JWT, AI helpers |
| `uploads/` | Resume/audio/report files |
| `database/` | Database connection and migration setup |

---

## 📁 Project Structure

```
mock_interview_service/
│
├── .gitignore
├── .env
├── requirements.txt
├── README.md
├── alembic.ini
├── venv/
│
├── app/
│   ├── main.py
│   ├── config/
│   │   ├── config.py
│   │   ├── constants.py
│   │   └── settings.py
│   ├── database/
│   │   └── database.py
│   ├── dependencies/
│   │   └── auth_dependencies.py
│   ├── exceptions/
│   │   └── exception_handlers.py
│   ├── middleware/
│   │   ├── logging_middleware.py
│   │   ├── request_middleware.py
│   │   ├── rate_limit_middleware.py
│   │   └── security_middleware.py
│   ├── models/
│   │   ├── super_admin_model.py
│   │   ├── college_model.py
│   │   ├── college_admin_model.py
│   │   ├── student_model.py
│   │   ├── department_model.py
│   │   ├── domain_model.py
│   │   ├── topic_model.py
│   │   ├── question_model.py
│   │   ├── learning_module_model.py
│   │   ├── interview_schedule_model.py
│   │   └── result_model.py
│   ├── routes/
│   │   ├── auth.py
│   │   ├── college.py
│   │   ├── college_admin.py
│   │   ├── student.py
│   │   ├── department.py
│   │   ├── domain.py
│   │   ├── topic.py
│   │   ├── question.py
│   │   ├── module.py
│   │   ├── schedule.py
│   │   └── result.py
│   ├── schemas/
│   │   ├── auth_schema.py
│   │   ├── college_schema.py
│   │   ├── college_admin_schema.py
│   │   ├── student_schema.py
│   │   ├── department_schema.py
│   │   ├── domain_schema.py
│   │   ├── topic_schema.py
│   │   ├── question_schema.py
│   │   ├── module_schema.py
│   │   ├── schedule_schema.py
│   │   └── result_schema.py
│   ├── services/
│   │   ├── auth_service.py
│   │   ├── college_service.py
│   │   ├── college_admin_service.py
│   │   ├── student_service.py
│   │   ├── department_service.py
│   │   ├── domain_service.py
│   │   ├── topic_service.py
│   │   ├── question_service.py
│   │   ├── module_service.py
│   │   ├── schedule_service.py
│   │   └── result_service.py
│   ├── utils/
│   │   └── auth_utils.py
│   └── uploads/
│
└── alembic/
```

---

## 🗄️ Database Schema Run Order

```
1. colleges_schema.sql
       └── super_admin
       └── colleges

2. college_admins_table.sql
       └── college_admins  → colleges

3. departments_students_table.sql
       └── departments     → colleges
       └── students        → colleges, departments

4. domains_topics_table.sql
       └── domains         → colleges
       └── topics          → domains

5. questions_table.sql
       └── questions       → topics

6. modules_table.sql
       └── modules              → colleges, college_admins
       └── module_questions     → modules, topics

7. schedules_table.sql
       └── interview_schedules         → colleges, departments, domains, college_admins
       └── interview_schedule_students → interview_schedules, students

8. results_table.sql
       └── interview_results       → interview_schedules, students, domains
       └── interview_round_results → interview_results

9. fixes.sql  ← run last
       └── Missing FKs
       └── students.role
       └── students.fcm_token
       └── questions.type fix
```

---

## ⚙️ Installation

```bash
# 1. Create virtual environment
python -m venv venv

# 2. Activate
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# 3. Install dependencies
pip install uvicorn
pip install -r requirements.txt
pip install fastapi uvicorn sqlalchemy psycopg2-binary python-dotenv python-jose passlib[bcrypt] python-multipart
pip install pydantic_settings
---

## 🚀 Run
uvicorn app.main:app --reload

```bash
Z
```

Swagger docs: http://localhost:8000/docs

---

## 🔑 Environment Variables (.env)

```env
DATABASE_URL=postgresql+asyncpg://postgres:Password@123@localhost:5432/mock_interview
SECRET_KEY=mysecretkey123
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

---

## 📡 API Summary

### 🔐 Auth
| Method | Endpoint | Who | What |
|---|---|---|---|
| `POST` | `/api/auth/login` | Public | Single login for all 3 roles — returns token + role |

---

### 🏫 Colleges
| Method | Endpoint | Who | What |
|---|---|---|---|
| `POST` | `/api/colleges/register` | Super Admin | Register new college |
| `GET` | `/api/colleges` | Super Admin | List all colleges (filter by status) |
| `GET` | `/api/colleges/{id}` | Super Admin | Get single college |
| `PATCH` | `/api/colleges/{id}/status` | Super Admin | Approve / Suspend / Reject |
| `DELETE` | `/api/colleges/{id}` | Super Admin | Delete college |

---

### 👨‍💼 College Admins
| Method | Endpoint | Who | What |
|---|---|---|---|
| `POST` | `/api/college-admins` | College Admin | Create staff admin |
| `GET` | `/api/college-admins` | College Admin | List all admins in college |
| `GET` | `/api/college-admins/me` | College Admin | Own profile |
| `GET` | `/api/college-admins/{id}` | College Admin | Get single admin |
| `PATCH` | `/api/college-admins/{id}` | College Admin | Update name/phone |
| `PATCH` | `/api/college-admins/{id}/toggle-active` | College Admin | Enable/disable admin |
| `DELETE` | `/api/college-admins/{id}` | College Admin | Delete admin |

---

### 🎓 Students
| Method | Endpoint | Who | What |
|---|---|---|---|
| `POST` | `/api/students/register` | Public | Student self-registration |
| `GET` | `/api/students/me` | Student | Own profile |
| `PATCH` | `/api/students/me` | Student | Update name/phone |
| `GET` | `/api/students` | College Admin | List students (filter by dept) |
| `GET` | `/api/students/{id}` | College Admin | Get single student |
| `PATCH` | `/api/students/{id}/toggle-active` | College Admin | Enable/disable student |
| `DELETE` | `/api/students/{id}` | College Admin | Delete student |

---

### 🏛️ Departments
| Method | Endpoint | Who | What |
|---|---|---|---|
| `POST` | `/api/departments` | College Admin | Add department |
| `GET` | `/api/departments` | College Admin | List departments in college |
| `GET` | `/api/departments/{id}` | College Admin | Get single department |
| `DELETE` | `/api/departments/{id}` | College Admin | Delete department |

---

### 🌐 Domains
| Method | Endpoint | Who | What |
|---|---|---|---|
| `POST` | `/api/domains` | College Admin | Enable new domain |
| `GET` | `/api/domains` | College Admin | List domains (filter by status) |
| `GET` | `/api/domains/{id}` | College Admin | Get single domain |
| `PATCH` | `/api/domains/{id}/status` | College Admin | Set Active/Inactive |
| `PATCH` | `/api/domains/{id}/toggle` | College Admin | Toggle Active↔Inactive |
| `DELETE` | `/api/domains/{id}` | College Admin | Delete domain |

---

### 📚 Topics
| Method | Endpoint | Who | What |
|---|---|---|---|
| `POST` | `/api/domains/{id}/topics` | College Admin | Add topic to domain |
| `GET` | `/api/domains/{id}/topics` | College Admin | List topics in domain |
| `GET` | `/api/domains/{id}/topics/{id}` | College Admin | Get single topic |
| `PATCH` | `/api/domains/{id}/topics/{id}/attachment` | College Admin | Save file metadata after upload |
| `DELETE` | `/api/domains/{id}/topics/{id}/attachment` | College Admin | Remove attachment |
| `DELETE` | `/api/domains/{id}/topics/{id}` | College Admin | Delete topic |

---

### ❓ Questions
| Method | Endpoint | Who | What |
|---|---|---|---|
| `POST` | `/api/topics/{id}/questions` | College Admin | Add single question |
| `POST` | `/api/topics/{id}/questions/bulk` | College Admin | Bulk import from file parse |
| `GET` | `/api/topics/{id}/questions` | College Admin | List questions (filter type/difficulty) |
| `GET` | `/api/topics/{id}/questions/{id}` | College Admin | Get single question |
| `PATCH` | `/api/topics/{id}/questions/{id}` | College Admin | Update question text/type/difficulty |
| `PATCH` | `/api/topics/{id}/questions/{id}/attachment` | College Admin | Save file metadata |
| `DELETE` | `/api/topics/{id}/questions/{id}` | College Admin | Delete question |
| `DELETE` | `/api/topics/{id}/questions/bulk` | College Admin | Bulk delete questions |

---

### 📦 Modules
| Method | Endpoint | Who | What |
|---|---|---|---|
| `POST` | `/api/modules` | College Admin | Create module |
| `GET` | `/api/modules` | College Admin | List modules (filter by level) |
| `GET` | `/api/modules/{id}` | College Admin | Get single module |
| `PATCH` | `/api/modules/{id}` | College Admin | Update name/level/duration |
| `DELETE` | `/api/modules/{id}` | College Admin | Delete module |
| `POST` | `/api/modules/{id}/questions/import` | College Admin | Import questions from file parse |
| `GET` | `/api/modules/{id}/questions` | College Admin | List module questions |
| `DELETE` | `/api/modules/{id}/questions/{id}` | College Admin | Delete module question |

---

### 📅 Interview Schedules
| Method | Endpoint | Who | What |
|---|---|---|---|
| `POST` | `/api/schedules` | College Admin | Create schedule + auto-enroll all dept students |
| `GET` | `/api/schedules` | College Admin | List schedules (filter by dept/status) |
| `GET` | `/api/schedules/me` | Student | My scheduled interviews |
| `GET` | `/api/schedules/{id}` | College Admin | Get single schedule |
| `PATCH` | `/api/schedules/{id}/status` | College Admin | Update status |
| `DELETE` | `/api/schedules/{id}` | College Admin | Delete schedule |
| `GET` | `/api/schedules/{id}/students` | College Admin | List enrolled students |
| `PATCH` | `/api/schedules/{id}/students/{sid}/notify` | College Admin | Mark student as notified |

---

### 📊 Results
| Method | Endpoint | Who | What |
|---|---|---|---|
| `POST` | `/api/results` | AI Agent | Submit result after interview (with round scores) |
| `GET` | `/api/results` | College Admin | List all results in college |
| `GET` | `/api/results/me` | Student | My own results |
| `GET` | `/api/results/{id}` | College Admin | Get result with per-round breakdown |

---
## user
admin :sachinsanjai545@gmail.com
password :Admin@123

collage :collage@gmail.com
password :Collage@123

Student :Siva@gmail.com
password :Siva@123


**Total: 55 APIs across 11 modules**
