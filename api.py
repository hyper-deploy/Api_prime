from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
import os, json, time, io, asyncio, pyzipper

app = FastAPI(title="ZIP Cracker API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ১. পাসওয়ার্ড লোড
PASSWORDS = set()
for file in ["3digit_codes.json", "passwords.json"]:
    if os.path.exists(file):
        try:
            with open(file, "r") as f:
                data = json.load(f)
                if isinstance(data, list):
                    PASSWORDS.update([str(p) for p in data])
                elif isinstance(data, dict):
                    for k in ['codes', 'passwords', 'data']:
                        if k in data and isinstance(data[k], list):
                            PASSWORDS.update([str(p) for p in data[k]])
        except:
            pass
PASSWORDS = list(PASSWORDS)

# ২. রুট চেক (GET এবং HEAD আলাদা করা হয়েছে)
@app.get("/")
def home():
    return {"status": "ok", "passwords_loaded": len(PASSWORDS)}

@app.head("/")
def home_head():
    return Response(status_code=200)  # HEAD এর জন্য খালি 200 OK

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.head("/health")
def health_head():
    return Response(status_code=200)

# ৩. পাসওয়ার্ড চেকিং
def check_pwd(file_bytes, pwds):
    try:
        with pyzipper.AESZipFile(io.BytesIO(file_bytes)) as zf:
            for pwd in pwds:
                try:
                    zf.extractall(pwd=pwd.encode('utf-8'))
                    return pwd
                except:
                    pass
    except:
        return None
    return None

@app.post("/crack")
async def crack(file: UploadFile = File(...)):
    if not file.filename.endswith(".zip"):
        raise HTTPException(400, "Only .zip files are allowed")
    
    file_bytes = await file.read()
    start = time.time()
    
    loop = asyncio.get_running_loop()
    found = await loop.run_in_executor(None, check_pwd, file_bytes, PASSWORDS)
    
    elapsed = round(time.time() - start, 2)
    if found:
        return {"success": True, "password": found, "time_taken": f"{elapsed}s"}
    return {"success": False, "message": "Password not found", "time_taken": f"{elapsed}s"}
