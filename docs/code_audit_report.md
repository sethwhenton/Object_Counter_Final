# Code Audit Report

## Methodology
- **Tools**: `ls`, `grep`, `python`, `npm`, `pip`, `tsc` (via `npm run type-check`).
- **Environment**: 
  - Python: 3.11.14
  - Node: v20.19.5
  - OS: Ubuntu Linux
- **Steps**:
  1. Setup environment (create venv, install pip, install requirements).
  2. Install frontend dependencies (`npm install`).
  3. Run backend tests (`backend/tests/test_runner.py`).
  4. Run frontend type check (`npm run type-check`).
  5. Manual inspection of critical files (`app_restructured.py`, `storage/__init__.py`, frontend components).

## Dependency Versions
**Backend (Partial List):**
- Flask: 3.0.0
- SQLAlchemy: >=2.0.23
- torch: >=2.6.0
- transformers: >=4.40.0
- PyMySQL: >=1.1.0

**Frontend:**
- React: ^18.3.1
- Vite: 6.3.5
- TypeScript: ^5.6.3
- TailwindCSS: ^3.4.15

## Failing Tests

### Backend
- **Command**: `python backend/tests/test_runner.py --test all`
- **Result**: `sqlalchemy.exc.OperationalError: (pymysql.err.OperationalError) (2003, "Can't connect to MySQL server on 'localhost' ...")`
- **Root Cause**: Tests run in an environment without a running MySQL server, but the code forces connection to a default `localhost` MySQL instance instead of using the test configuration or mocks, primarily due to environment variable clobbering.

### Frontend
- **Command**: `npm run type-check`
- **Result**: `Found 109 errors in 50 files.`
- **Primary Error**: `error TS2307: Cannot find module '@radix-ui/react-slider@1.2.3' or its corresponding type declarations.`
- **Root Cause**: Import statements include version numbers (e.g., `@1.2.3`), which is invalid syntax in TypeScript/JavaScript imports.

## Prioritized Backend Issues

| Priority | Issue | File(s) | Severity | Description | Remediation |
|----------|-------|---------|----------|-------------|-------------|
| 1 | Env Variable Clobbering | `backend/app_restructured.py` (lines 8-12) | **Critical** | The application forcibly overwrites environment variables (`OBJ_DETECT_MYSQL_USER`, etc.) at the top of the file. This prevents configuration via environment variables (e.g., for CI/CD or production) and breaks testing environments that rely on `OBJ_DETECT_ENV='test'`. | Remove the `os.environ` assignments or wrap them in a check (e.g., `if not os.environ.get(...)`). |
| 2 | Early Database Instantiation | `backend/storage/__init__.py` (lines 12-13) | **High** | The `Engine` is instantiated and `reload()` is called immediately upon importing the `storage` package. This causes a database connection attempt at import time, crashing the application if the DB is unreachable or credentials are missing (as seen in tests). | Move the `database.reload()` call to a lazy initialization function or ensure it doesn't run if the environment is not ready. |
| 3 | Hardcoded AI Models | `backend/models/pipeline.py` (line 85, 88) | Medium | Hardcoded file paths (`sam_vit_b_01ec64.pth`) and download URLs make the pipeline brittle in offline environments or when file structures change. | Move these paths to a configuration file or environment variables. |
| 4 | Implicit CUDA Assumption | `backend/models/pipeline.py` | Medium | The pipeline assumes CUDA if available (`torch.cuda.is_available()`), with limited control to force CPU usage if needed for testing or debugging. | Add a configuration option to force device selection (CPU/CUDA). |
| 5 | Hardcoded API URL | `frontend/src/services/api.ts` (line 2) | Medium | `API_BASE_URL` is hardcoded to `http://127.0.0.1:5000`. | Use an environment variable (e.g., `import.meta.env.VITE_API_URL`) to set the API URL. |

## Prioritized Frontend Issues

| Priority | Issue | File(s) | Severity | Description | Remediation |
|----------|-------|---------|----------|-------------|-------------|
| 1 | Invalid Import Paths | `frontend/src/components/ui/*.tsx` | **Critical** | Numerous components import libraries with version suffixes (e.g., `import ... from "@radix-ui/react-slider@1.2.3"`). This breaks the build and type checking. | Remove the version suffixes from all import statements. (e.g., change `@radix-ui/react-slider@1.2.3` to `@radix-ui/react-slider`). |
| 2 | Implicit Any Types | Multiple components | Medium | `npm run type-check` reports many implicit `any` errors (e.g., `Parameter 'event' implicitly has an 'any' type`). | Add proper type annotations to function parameters and variables. |
| 3 | Missing/Stale React Imports | (Ticket Reported) | Low | The ticket mentioned missing `useState`/`useEffect` imports in `ImageCounter.tsx` and `ResultsDashboard.tsx`. Current inspection shows they are present, but other components might still be affected or the issue was intermittent. | Verify all components using hooks import them from 'react'. |

## Reproduction Steps
1. **Backend Crash**:
   - Run `python backend/tests/test_runner.py --test all`.
   - Observe `sqlalchemy.exc.OperationalError` due to connection failure to `localhost`.
2. **Frontend Build Failure**:
   - Run `npm run type-check` in `frontend/`.
   - Observe `Cannot find module` errors for `@radix-ui/...@x.y.z` packages.
