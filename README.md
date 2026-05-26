# Enterprise ITSM Taxonomy Predictor

An AI-powered system for predicting incident taxonomy (Service, Offering, AG, Category, Subcategory) with hierarchical constraints.

## Tech Stack
- **Backend**: FastAPI, SQLAlchemy, PostgreSQL, pgvector
- **AI**: SentenceTransformers (`all-MiniLM-L6-v2`)
- **Frontend**: React, Framer Motion, Lucide-React

## Prerequisites
- PostgreSQL with `pgvector` extension
- Python 3.9+
- Node.js 18+

## Setup Instructions

### 1. Database Setup
Ensure PostgreSQL is running and create a database named `itsm_db`.
Enable the vector extension:
```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

### 2. Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file in `backend/` (optional, defaults are in `config.py`):
```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/itsm_db
EMBEDDING_MODEL=all-MiniLM-L6-v2
```

### 3. Seed the Database
This will create tables and populate them with historical data + embeddings.
```bash
python scripts/seed_db.py
```

### 4. Run Backend
```bash
python main.py
```

### 5. Frontend Setup
```bash
cd ui
npm install
npm run dev
```

## How it Works
1. **Embedding**: Incident text is converted into a 384-dimensional vector.
2. **Similarity Search**: `pgvector` finds the top 20 most similar historical incidents.
3. **WNN Prediction**: A weighted voting algorithm predicts the Service.
4. **Constrained Hierarchy**: Subsequent predictions (Offering, Category, Subcategory) are strictly limited based on the previous stage's selection.
5. **Deterministic Lookup**: Assignment Groups are fetched via a direct mapping from the predicted Offering.
