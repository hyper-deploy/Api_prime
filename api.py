from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import os, json, time, io
import asyncio
import pyzipper

app = FastAPI(title="Stable ZIP Password Cracker")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.api_route("/", methods=["GET", "HEAD"])
def home():
    return {"status": "ok", "message": "API is running perfectly"}

@app.api_route("/health", methods=["GET", "HEAD"])
def health():
    return {"status": "healthy"}

# =========================================================
# ⭐ পাসওয়ার্ড লোড করার নতুন লজিক
# =========================================================
PASSWORDS = set()  # set ব্যবহার করলে ডুপ্লিকেট পাসওয়ার্ড দ্রুত বাদ যায়

def load_passwords_from_json(filename, start_key=None):
    """JSON ফাইল থেকে পাসওয়ার্ড লোড করার হেল্পার ফাংশন"""
    if not os.path.exists(filename):
        return []
    
    try:
        with open(filename, "r", encoding="utf-8") as f:
            data = json.load(f)
            
            # যদি ডেটা সরাসরি লিস্ট হয় (যেমন: ["000", "001", ...])
            if isinstance(data, list):
                return [str(p) for p in data]
            
            # যদি ডেটা ডিকশনারি হয় এবং ভেতরে 'codes' বা 'passwords' কি থাকে
            if isinstance(data, dict):
                for key in ['codes', 'passwords', 'data']:
                    if key in data and isinstance(data[key], list):
                        return [str(p) for p in data[key]]
                        
            return []
    except Exception as e:
        print(f"⚠️ Error reading {filename}: {e}")
        return []

# ১. ৩ ডিজিটের পাসওয়ার্ড লোড করা
print("⏳ Loading 3-digit passwords...")
three_digit = load_passwords_from_json("3digit_codes.json")
PASSWORDS.update(three_digit)
print(f"✅ Loaded {len(three_digit)} passwords from 3digit_codes.json")

# ২. ৪ ডিজিটের পাসওয়ার্ড লোড করা (যদি passwords.json থাকে)
print("⏳ Loading 4-digit passwords...")
four_digit = load_passwords_from_json("passwords.json")
PASSWORDS.update(four_digit)
print(f"✅ Loaded {len(four_digit)} passwords from passwords.json")

# লিস্টে রূপান্তর করা এবং সর্ট করা (ছোট থেকে বড়)
PASSWORDS = sorted(list(PASSWORDS))

if PASSWORDS:
    print(f"🎉 Total {len(PASSWORDS)} unique passwords loaded successfully!")
else:
    print("❌ No passwords loaded. Please check your JSON files.")


def check_passwords(file_bytes, passwords_to_try):
    """ব্যাকগ্রাউন্ডে পাসওয়ার্ড চেক করার ফাংশন"""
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
    
    # এখানে passwords_to_try হিসেবে আপনার সব লোড করা পাসওয়ার্ড যাবে
    # আমরা লিমিট 20000 দিলাম যাতে ৩ ডিজিট + ৪ ডিজিট (মোট প্রায় ১১০০০) সব চেক হয়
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
            "message": f"Password not found in {len(passwords_to_try)} checked passwords.", 
            "time_taken": f"{elapsed}s"
        }
