from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import os, json, time, io
from concurrent.futures import ThreadPoolExecutor
import pyzipper

app = FastAPI(title="Fast ZIP Password Cracker")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

with open("passwords.json") as f:
    PASSWORDS = json.load(f)

print(f"✅ Loaded {len(PASSWORDS)} passwords into RAM")

def try_password(args):
    file_bytes, pwd = args
    try:
        with pyzipper.AESZipFile(io.BytesIO(file_bytes)) as zf:
            zf.extractall(pwd=pwd.encode('utf-8'))
            return pwd
    except Exception:
        return None

@app.get("/")
def home():
    return {"status": "ok", "passwords_loaded": len(PASSWORDS)}

@app.post("/crack")
async def crack_zip(file: UploadFile = File(...)):
    if not file.filename.endswith(".zip"):
        raise HTTPException(400, "Only .zip files are allowed")

    file_bytes = await file.read()
    start_time = time.time()
    
    # ১০,০০০ পাসওয়ার্ডের লিস্ট
    passwords_to_try = [f"{i:04d}" for i in range(10000)]
    args = [(file_bytes, p) for p in passwords_to_try]
    
    # ThreadPoolExecutor ব্যবহার করে ফাস্ট চেকিং (ফ্রি টায়ারের জন্যও ভালো)
    with ThreadPoolExecutor(max_workers=20) as executor:
        for result in executor.map(try_password, args):
            if result:
                executor.shutdown(wait=False, cancel_futures=True)
                elapsed = round(time.time() - start_time, 2)
                return {
                    "success": True,
                    "password": result,
                    "time_taken": f"{elapsed}s",
                }

    elapsed = round(time.time() - start_time, 2)
    return {
        "success": False,
        "message": "Password not found in 0000-9999",
        "time_taken": f"{elapsed}s",
    }
