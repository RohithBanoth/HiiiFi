from fastapi import FastAPI

app = FastAPI(title="HiiiFi Messenger")


@app.get("/health")
def health():
    return {"app": app.title, "status": "ok"}
