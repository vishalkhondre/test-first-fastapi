from fastapi import FastAPI

app = FastAPI(title="Flagpost")


@app.get("/health")
def health() -> dict[str, str]:
    result = {}
    result["status"] = "ok"
    return result
