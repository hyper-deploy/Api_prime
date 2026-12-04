from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import os, json, time, io
import multiprocessing as mp
import pyzipper

app = FastAPI(title="ZIP Password Cracker API")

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

    # ফাইলটি রিড করা হচ্ছে
    file_bytes = await file.read()
    start_time = time.time()
    
    passwords_to_try = [f"{i:04d}" for i in range(10000)]
    args = [(file_bytes, p) for p in passwords_to_try]
    
    # multiprocessing ব্যবহার (ফ্রি টায়ারে সবচেয়ে স্ট্যাবল)
    with mp.Pool(processes=2) as pool: 
        for result in pool.imap_unordered(try_password, args, chunksize=50):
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
