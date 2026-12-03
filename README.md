# AI-Driven Standardization and Harmonization of Material Codes Across CPSEs

An enterprise-grade AI-powered material standardization and catalog harmonization platform for **Central Public Sector Enterprises (CPSEs)** (e.g., ONGC, IOCL, NTPC, BHEL, SAIL, GAIL, BPCL). 

The system resolves legacy ERP description discrepancies, standardizes divergent internal item codes into a unified canonical **Noun-Modifier-Attribute** taxonomy (UNSPSC aligned), identifies identical materials procured at wildly different prices across enterprises, and unlocks massive public sector bulk procurement savings (arbitrage).

---

## 🏛️ System Architecture

The project is structured with a **Dual Interface Architecture**:
1. **Django MVT (Model-View-Template)**: Full-featured, responsive enterprise portal equipped with Tailwind CSS, Lucide icons, Chart.js visualizations, review queues, an AI sandbox, and cross-enterprise deduplication clusters.
2. **Django REST Framework (DRF) APIs**: Production-ready, JSON endpoints with CORS enabled, designed specifically for rapid integration with a **React frontend** in `frontend/`.
3. **Database**: SQLite (`sqlite3` / `mysqlite` local database).

```
d:\projects\djangoproject\
│
├── backend\
│   ├── config\                     # Project settings, URL routing, CORS, DRF config
│   ├── harmonizer\                 # Core Harmonization Django Application
│   │   ├── models.py               # CPSE, MaterialCategory, HarmonizedStandardCode,
│   │   │                           # CPSEMaterialMaster, HarmonizationBatch, HarmonizationAuditLog
│   │   ├── ai_engine.py            # AI Engine (Normalizer, AttributeExtractor, TF-IDF Matcher,
│   │   │                           # DBSCAN Clustering, SavingsAnalyzer)
│   │   ├── api_views.py            # REST API ViewSets & Analytics Endpoints for React
│   │   ├── api_urls.py             # REST API Routes (/api/...)
│   │   ├── serializers.py          # DRF Serializers
│   │   ├── views.py                # Django MVT Views
│   │   ├── urls.py                 # MVT Routes (/, /workbench, /standard-codes, etc.)
│   │   ├── admin.py                # Django Admin configurations
│   │   └── management/commands/    # Data seeders (populate_cpse_data)
│   ├── templates\                  # Modern responsive MVT HTML templates
│   │   ├── base.html
│   │   └── harmonizer\
│   │       ├── dashboard.html      # Executive KPI charts & price spread table
│   │       ├── workbench.html      # Human-in-the-loop review & approval queue
│   │       ├── standard_codes.html # Master taxonomy catalog browser
│   │       ├── standard_code_detail.html # Cross-CPSE price arbitrage breakdown
│   │       ├── ai_tester.html      # Live NLP test sandbox
│   │       ├── clusters.html       # Cross-CPSE duplicate cluster discovery
│   │       ├── catalog_upload.html # CSV/Catalog ingestion
│   │       ├── material_detail.html# Individual material deep-dive & remap
│   │       └── audit_logs.html     # Chronological compliance log
│   ├── db.sqlite3                  # SQLite database
│   ├── manage.py
│   └── requirements.txt
│
└── frontend\                       # Reserved for React frontend
```

---

## 🧠 AI / NLP Standardization Engine

The backend includes a modular AI engine (`harmonizer/ai_engine.py`) designed specifically for industrial MRO (Maintenance, Repair, Operations) descriptions:

1. **MaterialNormalizer**:
   - Expands cryptic industrial abbreviations (`HEX` &rarr; `HEXAGONAL`, `SS316` &rarr; `STAINLESS STEEL 316`, `PMP` &rarr; `PUMP`, `CNTRFGL` &rarr; `CENTRIFUGAL`, `VLV` &rarr; `VALVE`, `FLG` &rarr; `FLANGE`, `BRG` &rarr; `BEARING`).
   - Normalizes dimension delimiters (e.g. `12*50`, `12 X 50` &rarr; `12X50`).
2. **AttributeExtractor**:
   - Regex-based physical parameter extraction for dimensions (`M12X50`, `2 INCH`, `DN 50`), pressure ratings (`CLASS 150`, `300#`, `PN16`), material grades (`SS316`, `ASTM A105`, `WCB`), and standards (`DIN 933`, `ASME B16.5`, `API 610`).
3. **HarmonizationEngine**:
   - Sublinear TF-IDF vectorization with n-gram tokenization.
   - Cosine similarity matching between incoming raw descriptions and active Master Standard Codes.
   - Attribute overlap scoring bonus for exact dimensional and material grade matches.
4. **CrossCPSEClusterEngine**:
   - Unsupervised DBSCAN clustering on cosine distance matrices to group unmapped items across different CPSEs that are identical in specifications.
5. **CrossCPSESavingsAnalyzer**:
   - Computes price disparities across CPSEs purchasing the same item and projects total public sector savings if demand is consolidated via the lowest discovered benchmark price or GeM portal rate.

---

## 🚀 Quickstart Guide

### 1. Run the Development Server
```powershell
cd d:\projects\djangoproject\backend
python manage.py runserver
```
The server will start at `http://127.0.0.1:8000/`.

### 2. Access Web Interfaces
- **Executive Dashboard**: `http://127.0.0.1:8000/`
- **Harmonization Workbench**: `http://127.0.0.1:8000/workbench/`
- **Master Taxonomy Catalog**: `http://127.0.0.1:8000/standard-codes/`
- **Live AI Playground**: `http://127.0.0.1:8000/ai-tester/`
- **Cross-CPSE Duplicate Clusters**: `http://127.0.0.1:8000/clustering/`
- **Catalog Ingestion**: `http://127.0.0.1:8000/upload/`
- **Audit Trail**: `http://127.0.0.1:8000/audit/`
- **Django Admin Portal**: `http://127.0.0.1:8000/admin/`
  - Default Superuser: `admin`
  - Password: `admin123`

---

## 📡 REST API Reference (For React Frontend)

All endpoints support `CORS` and return standard JSON.

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/analytics/summary/` | Overall dashboard metrics, spend, coverage %, savings, and CPSE stats |
| `GET` | `/api/materials/` | List all CPSE materials with filtering (`cpse`, `status`, `category`, `search`) |
| `GET` | `/api/materials/{id}/` | Get single material details, variance, and alternatives |
| `POST` | `/api/materials/{id}/approve/` | Approve AI recommendation |
| `POST` | `/api/materials/{id}/reject/` | Reject AI recommendation and flag for review |
| `POST` | `/api/materials/{id}/manual-remap/` | Manually assign standard code (`standard_code: "MHC-..."`) |
| `POST` | `/api/materials/harmonize-single/` | Real-time live AI test (Input: `{"description": "..."}`) |
| `POST` | `/api/materials/batch-harmonize/` | Trigger batch AI harmonization across all pending items |
| `POST` | `/api/materials/bulk-upload/` | Bulk import catalog via CSV file or JSON array |
| `GET` | `/api/standard-codes/` | List canonical standard master items |
| `GET` | `/api/standard-codes/{id}/price-analysis/` | Cross-CPSE price disparity & savings analysis for this standard |
| `GET` | `/api/clustering/discover/` | Discover unmapped duplicate material clusters across CPSEs |
| `GET` | `/api/cpses/` | List integrated CPSEs (ONGC, IOCL, NTPC, etc.) |
| `GET` | `/api/categories/` | List material categories |
| `GET` | `/api/audit-logs/` | Compliance audit trail |

---

## 📊 Seeded Benchmark Dataset
The system is pre-loaded with realistic benchmark records across **7 Major CPSEs**:
- **ONGC** (Oil and Natural Gas Corporation)
- **IOCL** (Indian Oil Corporation)
- **NTPC** (NTPC Limited)
- **BHEL** (Bharat Heavy Electricals)
- **SAIL** (Steel Authority of India)
- **GAIL** (GAIL India)
- **BPCL** (Bharat Petroleum)

To re-seed or refresh the database at any time:
```powershell
python manage.py populate_cpse_data
```

