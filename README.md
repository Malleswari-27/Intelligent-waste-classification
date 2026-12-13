# Intelligent Waste Classification System (EcoSort AI)

A full-stack deep learning web application that classifies waste images into **6 TrashNet categories** (`cardboard`, `glass`, `metal`, `paper`, `plastic`, `trash`), identifies **recyclable vs. non-recyclable status**, provides **disposal recommendations**, and tracks **category-wise analytics** in **MongoDB**.

## Technology Stack

- **ML / Deep Learning:** Python, TensorFlow / Keras, MobileNetV2 (transfer learning + fine-tuning), OpenCV
- **Backend:** FastAPI, Uvicorn, Pydantic
- **Frontend:** React 18, Vite, Lucide Icons
- **Database:** MongoDB (`pymongo`)
- **Dataset:** TrashNet (`cardboard`, `glass`, `metal`, `paper`, `plastic`, `trash`)

## Project Structure

```text
intelligent-waste-classification/
├── ml/
│   ├── config.py
│   ├── dataset_setup.py
│   ├── evaluate.py
│   ├── requirements.txt
│   ├── train_mobilenetv2.py
│   └── models/
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   ├── app/
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── main.py
│   │   ├── schemas.py
│   │   ├── waste_rules.py
│   │   ├── routes/
│   │   │   ├── analytics.py
│   │   │   └── classify.py
│   │   └── services/
│   │       ├── classifier.py
│   │       └── preprocessing.py
│   └── tests/
│       └── test_api.py
└── frontend/
    ├── .env.example
    ├── index.html
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── App.jsx
        ├── index.css
        ├── main.jsx
        ├── api/
        │   └── wasteApi.js
        └── components/
            ├── AnalyticsDashboard.jsx
            ├── Header.jsx
            ├── HistoryTable.jsx
            ├── ImageUploader.jsx
            └── ResultCard.jsx
```

## Quick Start (Windows PowerShell)

### 1. Start MongoDB
Ensure MongoDB Community Server is running locally on `mongodb://localhost:27017` (or set `MONGODB_URI` in `backend/.env` to a MongoDB Atlas connection string).

### 2. Prepare & Train the MobileNetV2 Model on TrashNet
1. Download TrashNet (`dataset-resized.zip`) from the [TrashNet repository](https://github.com/garythung/trashnet) (or Kaggle `feyzazkefe/trashnet`) and extract it.
2. Create a Python virtual environment and run training:
   ```powershell
   cd ml
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python dataset_setup.py --source "C:\path\to\dataset-resized"
   python train_mobilenetv2.py
   python evaluate.py
   ```
   This saves `ml/models/waste_mobilenetv2.keras` and `ml/models/class_indices.json`.

### 3. Run the FastAPI Backend
Open a new terminal in `backend/`:
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
- API Docs: `http://127.0.0.1:8000/docs`
- Health Check: `http://127.0.0.1:8000/api/health`
- *Tip:* If you want to test the full-stack UI/MongoDB flow before training TrashNet, set `DEMO_MODE=true` in `backend/.env`.

### 4. Run the React Frontend
Open a third terminal in `frontend/`:
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.
