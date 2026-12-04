from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import os, json, time, io
import asyncio
import pyzipper

app = FastAPI(title="Stable ZIP Password Cracker")   # allow_head বাদ

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.api_route("/", methods=["GET", "HEAD"])          # GET + HEAD
def home():
    return {"status": "ok", "message": "API is running perfectly"}

@app.api_route("/health", methods=["GET", "HEAD"])    # GET + HEAD
def health():
    return {"status": "healthy"}

PASSWORDS = []
try:
    with open("passwords.json", "r", encoding="utf-8") as f:
        PASSWORDS = json.load(f)
    print(f"✅ Loaded {len(PASSWORDS)} passwords")
except Exception as e:
    print(f"❌ Error loading passwords: {e}")

def check_passwords(file_bytes, passwords_to_try):
    try:
        with pyzipper.AESZipFile(io.BytesIO(file_bytes)) as zf:
            for pwd in passwords_to_try:
                try:
                    zf.extractall(pwd=pwd.encode('utf-8'))
                    return pwd
                except Exception:
                    continue
    except Exception:
        return None
    return None

@app.post("/crack")
async def crack_zip(file: UploadFile = File(...)):
    if not file.filename.endswith(".zip"):
        raise HTTPException(400, "Only .zip files are allowed")
    if not PASSWORDS:
        raise HTTPException(500, "Passwords database not loaded properly.")

    file_bytes = await file.read()
    start_time = time.time()
    passwords_to_try = PASSWORDS[:10000]

    loop = asyncio.get_running_loop()
    found_password = await loop.run_in_executor(
        None, check_passwords, file_bytes, passwords_to_try
    )

    elapsed = round(time.time() - start_time, 2)
    if found_password:
        return {"success": True, "password": found_password, "time_taken": f"{elapsed}s"}
    else:
        return {"success": False, "message": f"Password not found in the first {len(passwords_to_try)} passwords.", "time_taken": f"{elapsed}s"}
