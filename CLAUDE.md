# Dental X-Ray AI Analysis System

AI-powered dental X-ray analysis using YOLO object detection. Detects cavities, abscesses, fillings, implants, and other pathologies. Provides risk scores, confidence levels, clinical recommendations, and PDF reports.

## Tech Stack

- **Backend**: Python 3.10+, Flask 3.1.2, Ultralytics YOLO, OpenCV, PyJWT, Flask-CORS
- **Web Frontend**: React 19.1, Vite 7.1, Tailwind CSS 3.4, React Router 7.9, Axios, jsPDF
- **Mobile**: React Native 0.81.5 (Expo 54), NativeWind, Tailwind CSS
- **Infrastructure**: AWS Lambda (container image + Lambda Web Adapter), DynamoDB, S3, Cognito (with Google sign-in); web on Vercel

## Directory Structure

```
backend/             Flask API — routes/, services/, middleware/, config/, utils/, data/
dental-ai-web/       React web app — src/pages/, src/components/, src/services/
mobile/              Expo React Native app — app/(auth)/, (doctor)/, (patient)/, (admin)/
infrastructure/      boto3 scripts: setup_aws.py (S3, Cognito), deploy_lambda.py (backend deploy)
```

Key files:
- `backend/app.py` — Flask entry point
- `backend/best_final.pt` — YOLO model weights (tracked in git, ~22 MB)
- `backend/config/settings.py` — Dev/Prod/Test config classes

## Running Locally

**Backend:**
```bash
cd backend && python app.py   # http://localhost:5000
```

**Web:**
```bash
cd dental-ai-web && npm run dev   # http://localhost:5173
```

**Mobile:**
```bash
cd mobile && npm start
```

**Deploy:**
```bash
python infrastructure/deploy_lambda.py --profile dental-admin --cors-origin <frontend-url>   # backend → Lambda
vercel deploy --prod   # web; run from the repo root (Vercel Root Directory = dental-ai-web, see .vercelignore)
```
Pushing `main` also redeploys the web app (Vercel is connected to GitHub).

## Environment Variables

**`backend/.env`:**
```
See backend/.env.example (AWS, S3_BUCKET_NAME, COGNITO_*, CORS_ORIGINS, GEMINI_*, ADMIN_INVITE_CODE)
```

**`dental-ai-web/.env`:**
```
VITE_API_BASE_URL=http://localhost:5000   # plus VITE_COGNITO_*; see .env.example
```

## API Routes

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/register` | Register |
| POST | `/api/login` | Login (returns JWT) |
| GET | `/api/me` | Current user |
| POST | `/api/analyze` | Upload X-ray for YOLO analysis |
| GET | `/api/history` | Analysis history |
| GET | `/api/analysis/<id>` | Single analysis result |
| * | `/api/organizations` | Org CRUD |
| * | `/api/patients` | Patient CRUD |
| * | `/api/notes` | Notes CRUD |
| GET | `/api/health` | Health check |

## Storage

- AWS DynamoDB tables `DentalAI_*` (auto-created on startup by `utils/dynamodb_client.py`)
- X-ray images in S3, served via presigned URLs
- AWS credentials come from boto3's default chain: `.env` keys locally, the execution role on Lambda

## Roles

`admin`, `doctor`, `patient` — enforced via JWT middleware.

## Notes

- Lambda has a read-only filesystem; only `/tmp` is writable (`UPLOAD_FOLDER`, Ultralytics config dirs point there)
- Function URL request limit is ~6 MB, so very large X-ray uploads fail
- Web dark mode supported
