from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import os, json, time, io
import asyncio
import pyzipper

# allow_head=True দিলে UptimeRobot এর HEAD রিকোয়েস্টে আর 405 Error আসবে না
app = FastAPI(title="Stable ZIP Password Cracker", allow_head=True)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ১. হেলথ চেক (UptimeRobot এর জন্য)
@app.get("/")
def home():
    return {"status": "ok", "message": "API is running perfectly"}

@app.get("/health")
def health():
    return {"status": "healthy"}

# ২. পাসওয়ার্ড লোড (সার্ভার চালু হওয়ার পর একবারই হবে)
PASSWORDS = []
try:
    with open("passwords.json", "r", encoding="utf-8") as f:
        PASSWORDS = json.load(f)
    print(f"✅ Loaded {len(PASSWORDS)} passwords")
except Exception as e:
    print(f"❌ Error loading passwords: {e}")

# ৩. পাসওয়ার্ড চেকিং ফাংশন (সিঙ্ক্রোনাস, তবে আলাদা থ্রেডে চলবে)
def check_passwords(file_bytes, passwords_to_try):
    try:
        # জিপ ফাইলটি একবারই ওপেন হবে, বারবার নয়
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

# ৪. ক্র্যাক এন্ডপয়েন্ট
@app.post("/crack")
async def crack_zip(file: UploadFile = File(...)):
    if not file.filename.endswith(".zip"):
        raise HTTPException(400, "Only .zip files are allowed")

    if not PASSWORDS:
        raise HTTPException(500, "Passwords database not loaded properly.")

    file_bytes = await file.read()
    start_time = time.time()
    
    # আপনার passwords.json থেকে প্রথম ১০,০০০ পাসওয়ার্ড নেওয়া হচ্ছে
    # যদি আপনার ফাইলে ১০,০০০ এর কম থাকে, তবে যতগুলো আছে ততগুলোই নিবে
    passwords_to_try = PASSWORDS[:10000]
    
    # সার্ভার লক না করার জন্য থ্রেড পুলে কাজটি পাঠানো হচ্ছে
    loop = asyncio.get_running_loop()
    found_password = await loop.run_in_executor(
        None, check_passwords, file_bytes, passwords_to_try
    )

    elapsed = round(time.time() - start_time, 2)
    
    if found_password:
        return {
            "success": True,
            "password": found_password,
            "time_taken": f"{elapsed}s",
        }
    else:
        return {
            "success": False,
            "message": f"Password not found in the first {len(passwords_to_try)} passwords.",
            "time_taken": f"{elapsed}s",
        }
