# AI-Driven Standardization and Harmonization of Material Codes Across CPSEs

Production-oriented Django REST Framework + AI/ML backend (`material_harmonization`) for standardizing, deduplicating, and harmonizing material catalogs across Central Public Sector Enterprises (CPSEs).

## Tech Stack
- **Python 3.11+**, **Django**, **Django REST Framework (DRF)**
- **PostgreSQL** (`psycopg`)
- **Simple JWT** (`djangorestframework-simplejwt`)
- **Pandas & OpenPyXL** (CSV/Excel ingestion & error reports)
- **Sentence Transformers** (`sentence-transformers/all-MiniLM-L6-v2`) + **Scikit-learn** + **NumPy**
- **Django Filters** (`django-filter`) & **drf-spectacular** (Swagger/OpenAPI)
- **Celery + Redis** (optional background task execution)

## Architecture
```
material_harmonization/
├── config/             # settings, urls, celery
├── accounts/           # Custom User (SUPERADMIN, ADMIN, OFFICER, REVIEWER), JWT Auth, RBAC
├── organizations/      # CPSE Organization model & APIs
├── materials/          # Material master, org-isolated CRUD, seed_cpse_data command
├── data_import/        # CSV/Excel upload, column mapping, error reports, Celery task
├── deduplication/      # DuplicateCandidate, review workflow, run_deduplication command
├── standardization/    # NamingTemplate, StandardMaterial, common code generation
├── harmonization/      # MaterialMapping (active history + transaction safety)
├── analytics/          # Real DB-backed overview, org, category, and duplicate analytics
├── audit/              # Immutable AuditLog
├── ai_engine/          # Reusable AI services (preprocessing, embeddings, specs, similarity, clustering)
└── sample_data/        # Sample CSV & Excel datasets for CPSE_A, CPSE_B, CPSE_C
```

## Local Setup & Commands

1. **Configure Environment**:
   Copy `.env.example` to `.env` and set your PostgreSQL credentials (`DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`).
   ```powershell
   cd d:\projects\djangoproject\material_harmonization
   copy .env.example .env
   ```

2. **Install Dependencies**:
   ```powershell
   python -m pip install -r requirements.txt
   ```

3. **Create PostgreSQL Database & Run Migrations**:
   ```sql
   CREATE DATABASE material_harmonization;
   ```
   ```powershell
   python manage.py migrate
   ```

4. **Seed Initial CPSEs, Naming Templates, and Superadmin**:
   ```powershell
   python manage.py seed_cpse_data
   ```

5. **Run Deduplication Management Command (Optional CLI)**:
   ```powershell
   python manage.py run_deduplication
   ```

6. **Run Development Server**:
   ```powershell
   python manage.py runserver
   ```
   - Swagger UI: `http://127.0.0.1:8000/api/docs/`
   - ReDoc: `http://127.0.0.1:8000/api/redoc/`
   - OpenAPI Schema: `http://127.0.0.1:8000/api/schema/`

7. **Run Tests**:
   ```powershell
   python manage.py test accounts organizations materials data_import deduplication standardization harmonization --verbosity=2
   ```

