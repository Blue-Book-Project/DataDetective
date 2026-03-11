# 🔍 DataDetective

> Upload any CSV and get an automated, AI-powered Exploratory Data Analysis report — instantly.

![DataDetective Banner](https://img.shields.io/badge/DataDetective-EDA%20App-6366f1?style=for-the-badge&logo=python)

## ✨ Features

| Feature | Description |
|---|---|
| 📂 **Drag & Drop Upload** | Simple CSV upload with file validation |
| 📊 **Dataset Profiling** | Shape, dtypes, missing values, duplicates, memory |
| ⚠️ **Anomaly Detection** | IQR outliers, skewed distributions, high correlation, zero-variance |
| 📈 **Auto Charts** | Histograms, correlation heatmap, box plots, missing value bars |
| 💬 **AI Summary** | Human-readable natural language insights |
| 📄 **HTML Report** | Downloadable, self-contained dark-themed report |

## 🏗️ Stack

- **Backend**: Python · FastAPI · pandas · seaborn · matplotlib · scipy
- **Frontend**: Next.js 14 · TypeScript · Vanilla CSS

## 📁 Project Structure

```
DataDetective/
├── backend/
│   ├── main.py                  # FastAPI entry point
│   ├── requirements.txt
│   ├── routers/
│   │   └── upload.py            # POST /api/upload, GET /api/report/{id}
│   ├── services/
│   │   ├── profiler.py          # Dataset profiling
│   │   ├── anomaly.py           # Anomaly detection
│   │   ├── charts.py            # Chart generation (base64 PNG)
│   │   ├── summarizer.py        # NL summary
│   │   └── reporter.py          # HTML report builder
│   └── utils/
└── frontend/
    └── src/
        ├── app/
        │   ├── page.tsx          # Main page (upload + results)
        │   ├── layout.tsx
        │   └── globals.css
        └── components/
            ├── UploadZone.tsx
            ├── ProfileCard.tsx
            ├── AnomalyPanel.tsx
            ├── ChartGrid.tsx
            ├── SummaryPanel.tsx
            └── DownloadButton.tsx
```

## 🚀 Getting Started

### 1. Backend

```bash
cd DataDetective/backend

# Create & activate virtual environment (recommended)
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

# Install dependencies
pip install -r requirements.txt

# Start the API server
uvicorn main:app --reload --port 8000
```

API is live at: http://localhost:8000  
Interactive docs: http://localhost:8000/docs

### 2. Frontend

```bash
cd DataDetective/frontend

npm install   # (already done if you used create-next-app)
npm run dev
```

App is live at: http://localhost:3000

## 📡 API Reference

| Endpoint | Method | Description |
|---|---|---|
| `/api/upload` | `POST` | Upload CSV, returns full analysis JSON |
| `/api/report/{session_id}` | `GET` | Download the HTML report |
| `/docs` | `GET` | Interactive Swagger UI |

### Upload Response Shape

```json
{
  "session_id": "uuid",
  "filename": "mydata.csv",
  "profile": { "shape": {...}, "columns": [...], ... },
  "anomalies": [{ "type": "outliers", "severity": "high", ... }],
  "charts": { "histograms": "<base64>", "correlation_heatmap": "<base64>" },
  "summary": "📊 Dataset Overview: ..."
}
```

## ⚙️ Configuration

| Setting | Default | Location |
|---|---|---|
| Max upload size | 50 MB | `backend/routers/upload.py` |
| Max chart columns | 10 | `backend/services/charts.py` |
| CORS origin | `localhost:3000` | `backend/main.py` |

## 📝 License

MIT
