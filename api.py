from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import os, json, time, io
import multiprocessing as mp
import pyzipper

app = FastAPI(title="Stable ZIP Password Cracker")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ১. হেলথ চেক (Render ও UptimeRobot এর জন্য)
@app.get("/")
def home():
    return {"status": "ok", "message": "API is running perfectly"}

@app.get("/health")
def health():
    return {"status": "healthy"}

# ২. পাসওয়ার্ড লোড (সার্ভার চালু হওয়ার পর একবারই হবে)
PASSWORDS = []
try:
    with open("passwords.json") as f:
        PASSWORDS = json.load(f)
    print(f"✅ Loaded {len(PASSWORDS)} passwords")
except Exception as e:
    print(f"❌ Error loading passwords: {e}")

# ৩. পাসওয়ার্ড চেকিং ফাংশন (Hugging Face / Render Friendly)
def try_password(args):
    file_bytes, pwd = args
    try:
        with pyzipper.AESZipFile(io.BytesIO(file_bytes)) as zf:
            zf.extractall(pwd=pwd.encode('utf-8'))
            return pwd
    except Exception:
        return None

# ৪. ক্র্যাক এন্ডপয়েন্ট
@app.post("/crack")
async def crack_zip(file: UploadFile = File(...)):
    if not file.filename.endswith(".zip"):
        raise HTTPException(400, "Only .zip files are allowed")

    if not PASSWORDS:
        raise HTTPException(500, "Passwords database not loaded properly.")

    file_bytes = await file.read()
    start_time = time.time()
    
    # ১০ হাজার পাসওয়ার্ড
    passwords_to_try = [f"{i:04d}" for i in range(10000)]
    args = [(file_bytes, p) for p in passwords_to_try]
    
    # মাল্টিপ্রসেসিং (Render এর ১ কোরেও ফাস্ট কাজ করে)
    with mp.Pool(processes=2) as pool: 
        for result in pool.imap_unordered(try_password, args, chunksize=100):
            if result:
                pool.terminate()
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
