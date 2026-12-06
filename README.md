# Bike Demand frontend

Streamlit sends the uploaded CSV to the Bike Demand API, then displays the returned groups and daily-rental totals. Set the API origin with `BACKEND_URL`.

Build this image by itself with `docker build -t bike-demand-frontend:dev .`. For the complete local application, keep this folder next to `backend` and use the backend's `docker compose up --build`. Compose sets `BACKEND_URL=http://backend:8000` on its internal service network.

For a standalone frontend with an API already running on the host, install `requirements.txt` in a Python 3.12 environment, set `BACKEND_URL=http://127.0.0.1:8000` in that shell, and run `streamlit run app.py`.
