from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import tempfile, os, json, time
import multiprocessing as mp
import pyzipper

app = FastAPI(title="Fast ZIP Password Cracker")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# JSON লোড করা
with open("passwords.json") as f:
    PASSWORDS = json.load(f)

print(f"✅ Loaded {len(PASSWORDS)} passwords into RAM")

# ফাইল থেকে একবারে ডাটা রিড করে মেমরিতে রাখার ফাংশন (ফাইল লক এড়াতে)
def try_password(args):
    file_bytes, pwd = args
    try:
        # BytesIO ব্যবহার করে ফাইল একবারে রিড করা হচ্ছে (সবচেয়ে ফাস্ট)
        import io
        with pyzipper.AESZipFile(io.BytesIO(file_bytes)) as zf:
            zf.extractall(pwd=pwd.encode('utf-8'))
            return pwd
    except Exception:
        return None

@app.get("/")
def home():
    return {"status": "ok", "passwords_loaded": len(PASSWORDS), "message": "Fast API is running"}

@app.post("/crack")
async def crack_zip(file: UploadFile = File(...)):
    if not file.filename.endswith(".zip"):
        raise HTTPException(400, "Only .zip files are allowed")

    # ফাইলটি মেমরিতে রিড করা হচ্ছে
    file_bytes = await file.read()
    
    start = time.time()
    
    # প্রসেসরের কোর সংখ্যা অনুযায়ী পুল তৈরি
    args = [(file_bytes, p) for p in PASSWORDS]
    
    # Multiprocessing ব্যবহার করে দ্রুত চেকিং
    with mp.Pool(mp.cpu_count()) as pool:
        # chunksize=500 দিলে প্রসেসর আরও ফাস্ট কাজ করে
        for result in pool.imap_unordered(try_password, args, chunksize=500):
            if result:
                pool.terminate()
                elapsed = round(time.time() - start, 2)
                return {
                    "success": True,
                    "password": result,
                    "time_taken": f"{elapsed}s",
                }

    elapsed = round(time.time() - start, 2)
    return {
        "success": False,
        "message": "Password not found",
        "time_taken": f"{elapsed}s",
    }
