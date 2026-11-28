# Event Sync Service (ESS)

## About the Project

This project compares meeting data from CRM and Calendar.

Sometimes both systems have the same meeting but different details, such as title, date, time, or location.

This application finds matching meetings, checks duplicate records, and shows differences between the two systems.

Technologies Used: Python, FastAPI, React.js, Vite, Pydantic, Pytest, and JSON.ChatGPT can make mistakes. Check important info.

## How It Works

1. Read meeting data from CRM and Calendar JSON files.
2. Check whether the data is valid.
3. Clean the titles, dates, times, and other details.
4. Compare records from both systems.
5. Find matching meetings and possible duplicates.
6. Check differences in meeting details.
7. Keep track of which system provided each field.
8. Show the results on the frontend.

## Project Structure

```text
ESS/
├── app/
│   ├── schemas/
│   ├── services/
│   └── main.py
├── data/
│   ├── crm_events.json
│   └── calendar_events.json
├── tests/
├── frontend/
├── requirements.txt
└── README.md
```

## Run Backend

```bash
cd ESS
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Backend: http://127.0.0.1:8000

API documentation: http://127.0.0.1:8000/docs

## Run Frontend

Open another terminal:

```bash
cd ESS/frontend
npm install
npm run dev
```

Frontend: http://localhost:5173

## Run Tests

```bash
pytest -v
```

## Note

Meeting results are currently stored in memory. They are not permanently saved in a database.