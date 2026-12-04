from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import os
import json
import time
import io
import asyncio
import pyzipper

app = FastAPI(title="Stable ZIP Password Cracker")

# CORS সেটআপ
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# হেলথ চেক (UptimeRobot এর জন্য)
@app.api_route("/", methods=["GET", "HEAD"])
def home():
    return {"status": "ok", "message": "API is running perfectly"}

@app.api_route("/health", methods=["GET", "HEAD"])
def health():
    return {"status": "healthy"}

# =========================================================
# ⭐ পাসওয়ার্ড লোড করার মাল্টি-ফাইল সিস্টেম
# =========================================================
PASSWORDS = []

def load_passwords(filename):
    """যেকোনো ফরম্যাটের JSON থেকে পাসওয়ার্ড লোড করার ফাংশন"""
    if not os.path.exists(filename):
        print(f"⚠️ File not found: {filename}")
        return []
    try:
        with open(filename, "r", encoding="utf-8") as f:
            data = json.load(f)
            
            # ফরম্যাট ১: সরাসরি লিস্ট (যেমন: ["000", "001"])
            if isinstance(data, list):
                return [str(p) for p in data]
            
            # ফরম্যাট ২: ডিকশনারির ভেতরে লিস্ট (যেমন: {"codes": ["000", "001"]})
            if isinstance(data, dict):
                for key in ['codes', 'passwords', 'data']:
                    if key in data and isinstance(data[key], list):
                        return [str(p) for p in data[key]]
    except Exception as e:
        print(f"❌ Error reading {filename}: {e}")
    return []

# ১. ৩ ডিজিটের কোড লোড
three_digit = load_passwords("3digit_codes.json")
PASSWORDS.extend(three_digit)
print(f"✅ Loaded {len(three_digit)} 3-digit passwords")

# ২. ৪ ডিজিটের কোড লোড
four_digit = load_passwords("passwords.json")
PASSWORDS.extend(four_digit)
print(f"✅ Loaded {len(four_digit)} 4-digit passwords")

# ডুপ্লিকেট বাদ দেওয়া
PASSWORDS = list(set(PASSWORDS))
print(f"🔥 Total {len(PASSWORDS)} unique passwords loaded.")

# =========================================================
# ⭐ পাসওয়ার্ড চেকিং লজিক
# =========================================================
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
        raise HTTPException(500, "No passwords loaded. Check JSON files.")

    file_bytes = await file.read()
    start_time = time.time()
    
    # ৩ এবং ৪ ডিজিটের সব পাসওয়ার্ড (মোট ১১০০০) চেক করবে
    passwords_to_try = PASSWORDS[:20000]

    loop = asyncio.get_running_loop()
    found_password = await loop.run_in_executor(
        None, check_passwords, file_bytes, passwords_to_try
    )

    elapsed = round(time.time() - start_time, 2)
    
    if found_password:
        return {
            "success": True, 
            "password": found_password, 
            "time_taken": f"{elapsed}s"
        }
    else:
        return {
            "success": False, 
            "message": f"Password not found in {len(passwords_to_try)} passwords.", 
            "time_taken": f"{elapsed}s"
        }
