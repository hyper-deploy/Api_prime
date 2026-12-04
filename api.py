from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import zipfile, tempfile, os, json, time
import multiprocessing as mp

# FastAPI অ্যাপ তৈরি
app = FastAPI(title="ZIP Password Cracker API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# JSON ডেটাবেস লোড করা (একবারই লোড হবে)
with open("passwords.json") as f:
    PASSWORDS = json.load(f)

print(f"✅ Loaded {len(PASSWORDS)} passwords into RAM")

# পাসওয়ার্ড ট্রাই করার ফাংশন
def try_password(args):
    filepath, pwd = args
    try:
        with zipfile.ZipFile(filepath) as zf:
            zf.extractall(pwd=pwd.encode())
            return pwd
    except Exception:
        return None

# ক্র্যাকিং লজিক
def crack(filepath):
    args = [(filepath, p) for p in PASSWORDS]
    with mp.Pool(mp.cpu_count()) as pool:
        for result in pool.imap_unordered(try_password, args, chunksize=100):
            if result:
                pool.terminate()
                return result
    return None

@app.get("/")
def home():
    return {"status": "ok", "passwords_loaded": len(PASSWORDS), "message": "API is running"}

@app.post("/crack")
async def crack_zip(file: UploadFile = File(...)):
    if not file.filename.endswith(".zip"):
        raise HTTPException(400, "Only .zip files are allowed")

    # টেম্পোরারি ফাইলে সেভ করা
    with tempfile.NamedTemporaryFile(delete=False, suffix=".zip") as tmp:
        tmp.write(await file.read())
        path = tmp.name

    start = time.time()
    try:
        password = crack(path)
        elapsed = round(time.time() - start, 2)

        if password:
            return {
                "success": True,
                "password": password,
                "time_taken": f"{elapsed}s",
            }
        return {
            "success": False,
            "message": "Password not found in 0000-9999",
            "time_taken": f"{elapsed}s",
        }
    finally:
        os.unlink(path) # কাজ শেষে ফাইল ডিলিট করে দেবে
