# Dispatch Frontend

A Streamlit web frontend for dispatch incident management. It communicates with the Dispatch backend only over HTTP and shows the backend's current state on every rerun.

## Prerequisites

Install the dependencies:

```bash
pip install -r requirements.txt
```

The backend must be running. Start it from `../backend`:

```bash
uvicorn app.main:app --port 8006
```

## Running the app

```bash
streamlit run streamlit_app.py --server.port 8506
```

Then open http://localhost:8506.

To use a different backend URL, set the `DISPATCH_API_URL` environment variable.

## Running tests

```bash
python -m pytest tests/
```

## Features

- **Incidents:** the incident management section, shown by default.
- **Reference data:** the section for the application's reference data.