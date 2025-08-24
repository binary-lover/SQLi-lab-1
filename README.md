
# Complex SQLi Challenge Suite - Multi-route, Big Data

## Overview
This project contains several intentionally vulnerable routes demonstrating different SQL Injection techniques across a larger dataset.
It is educational only — **do not** deploy publicly.

## Included challenges
- Union-based extraction (search) - `/challenge/union`
- Login bypass (auth) - `/challenge/login`
- Error-based extraction - `/challenge/error`
- Boolean blind (true/false) - `/challenge/blind`
- Time-based (simulated) - `/challenge/time`
- Second-order (feedback stored, executed later) - `/challenge/second` & `/admin/view_feedback`
- Big dataset API with pagination - `/api/users?page=1&per=50`

## Quickstart
```bash
python3 -m venv venv && . venv/bin/activate
pip install -r requirements.txt
python create_db.py
python app.py
# open http://127.0.0.1:5000
```

## Docker
```bash
docker build -t complex-sqli-challenges .
docker run -d --name csqli -p 5000:5000 complex-sqli-challenges
```

## Notes
- The `create_db.py` generates 3000 users to simulate big data and multiple secrets.
- The time-based challenge simulates server delay using a special token in the input (`/*SLEEP:n*/`). This is done for portability across SQLite.
