import os
import tempfile
import cv2
from fastapi import FastAPI, UploadFile, File, HTTPException, Request, Form
from fastapi.responses import JSONResponse, FileResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import math

if __package__:
    from .cors import parse_cors_origins
    from .fourier import compute_fourier
    from .paths import safe_upload_name, safe_upload_path
    from .ranges import parse_range
    from .uploads import UploadTooLarge, write_upload_capped
else:
    from cors import parse_cors_origins
    from fourier import compute_fourier
    from paths import safe_upload_name, safe_upload_path
    from ranges import parse_range
    from uploads import UploadTooLarge, write_upload_capped

app = FastAPI(title="Video Flicker Tool API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=parse_cors_origins(os.getenv("VIDEO_FLICKER_CORS_ORIGINS")),
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Range"],
    expose_headers=["Content-Range", "Accept-Ranges", "Content-Length"],
)

UPLOAD_DIR = "uploads"
MAX_UPLOAD_MB = int(os.getenv("VIDEO_FLICKER_MAX_UPLOAD_MB", "512"))
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024
os.makedirs(UPLOAD_DIR, exist_ok=True)


def resolve_upload_path(filename: str) -> str:
    """Validate a client-supplied filename and resolve it inside UPLOAD_DIR."""
    try:
        return safe_upload_path(UPLOAD_DIR, filename)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid filename")

class ProcessRequest(BaseModel):
    filename: str
    start_frame: int
    end_frame: int
    x: int
    y: int
    width: int
    height: int

@app.post("/upload")
async def upload_video(file: UploadFile = File(...)):
    try:
        filename = safe_upload_name(file.filename or "")
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid filename")
    if not filename.endswith(".mp4"):
        raise HTTPException(status_code=400, detail="Only .mp4 files are supported")

    filepath = os.path.join(UPLOAD_DIR, filename)
    # Keep an existing video intact until its replacement has been validated.
    with tempfile.TemporaryDirectory(dir=UPLOAD_DIR) as staging_dir:
        staged_path = os.path.join(staging_dir, "upload.mp4")
        try:
            await write_upload_capped(file, staged_path, MAX_UPLOAD_BYTES)
        except UploadTooLarge:
            raise HTTPException(
                status_code=413, detail=f"Upload exceeds {MAX_UPLOAD_MB} MiB limit"
            )

        cap = cv2.VideoCapture(staged_path)
        try:
            if not cap.isOpened():
                raise HTTPException(status_code=400, detail="Could not open video file")

            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        finally:
            cap.release()
        os.replace(staged_path, filepath)

    return {
        "filename": filename,
        "fps": fps,
        "total_frames": total_frames,
        "width": width,
        "height": height
    }

@app.get("/video/{filename}")
async def get_video(filename: str, request: Request):
    """
    Serves video with Range requests support (206 Partial Content),
    which is absolutely required for HTML5 exact frame seeking.
    """
    filepath = resolve_upload_path(filename)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="File not found")

    range_header = request.headers.get("range")
    if range_header is None:
        return FileResponse(filepath, media_type="video/mp4")

    file_size = os.path.getsize(filepath)
    try:
        start, end = parse_range(range_header, file_size)
    except ValueError:
        raise HTTPException(
            status_code=416,
            detail="Range not satisfiable",
            headers={"Content-Range": f"bytes */{file_size}"},
        )

    length = end - start + 1

    def file_iterator():
        with open(filepath, "rb") as f:
            f.seek(start)
            remaining = length
            while remaining:
                chunk = f.read(min(64 * 1024, remaining))
                if not chunk:
                    break
                remaining -= len(chunk)
                yield chunk

    headers = {
        "Content-Range": f"bytes {start}-{end}/{file_size}",
        "Accept-Ranges": "bytes",
        "Content-Length": str(length),
        "Content-Type": "video/mp4",
    }
    return StreamingResponse(file_iterator(), status_code=206, headers=headers)

@app.post("/process")
async def process_video(req: ProcessRequest):
    input_path = resolve_upload_path(req.filename)
    if not os.path.exists(input_path):
        raise HTTPException(status_code=404, detail="Original video not found")
        
    name, ext = os.path.splitext(req.filename)
    output_filename = f"{name}_cropped_{req.start_frame}_{req.end_frame}{ext}"
    output_path = os.path.join(UPLOAD_DIR, output_filename)
    temp_path = os.path.join(UPLOAD_DIR, "temp_" + output_filename)
    
    cap = cv2.VideoCapture(input_path)
    fps = cap.get(cv2.CAP_PROP_FPS)

    # User requested logic: if max edge < 256, set short edge to 256 and scale long edge proportionally
    out_w = req.width
    out_h = req.height
    
    if req.width > 0 and req.height > 0:
        max_edge = max(req.width, req.height)
        min_edge = min(req.width, req.height)
        
        if max_edge < 256:
            scale_factor = 256.0 / min_edge
            if req.width <= req.height:
                out_w = 256
                out_h = int(req.height * scale_factor)
            else:
                out_h = 256
                out_w = int(req.width * scale_factor)

    # Force even dimensions for strictly compliant H.264 Web encoding
    out_w = int((out_w + 1) // 2 * 2)
    out_h = int((out_h + 1) // 2 * 2)

    # Setup Video Writer (writing to a temporary file first)
    out = cv2.VideoWriter(temp_path, cv2.VideoWriter_fourcc(*'mp4v'), fps, (out_w, out_h))
    
    # Seek to start frame
    cap.set(cv2.CAP_PROP_POS_FRAMES, req.start_frame)
    current_frame = req.start_frame
    
    while True:
        ret, frame = cap.read()
        if not ret or current_frame > req.end_frame:
            break
            
        # Crop frame to bounding box [y:y+h, x:x+w]
        cropped = frame[req.y : req.y + req.height, req.x : req.x + req.width]
        
        # Apply scaling if dimensions were adjusted
        if out_w != req.width or out_h != req.height:
            cropped = cv2.resize(cropped, (out_w, out_h), interpolation=cv2.INTER_NEAREST)
            
        out.write(cropped)
        
        current_frame += 1
        
    cap.release()
    out.release()
    
    # Transcode the mp4v encoding to browser-friendly H.264 using FFmpeg (requires FFmpeg on system PATH)
    import subprocess
    target_path = output_path
    
    try:
        subprocess.run([
            'ffmpeg', '-y', '-i', temp_path, 
            '-c:v', 'libx264', '-crf', '18', '-g', '1', '-pix_fmt', 'yuv420p', 
            target_path
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        # Cleanup temporary opencv file
        if os.path.exists(temp_path):
            os.remove(temp_path)
    
    return {"message": "Success", "output_file": output_filename, "path": output_path}

class AnalyzeRequest(BaseModel):
    filename: str

@app.post("/analyze")
async def analyze_video(req: AnalyzeRequest):
    input_path = resolve_upload_path(req.filename)
    if not os.path.exists(input_path):
        raise HTTPException(status_code=404, detail="Video not found")
        
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        raise HTTPException(status_code=400, detail="Could not open video file")
        
    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    
    data = []
    current_frame = 0
    raw_intensities = []
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
            
        # Convert to grayscale
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        # Calculate mean pixel intensity
        mean_val = gray.mean()
        
        data.append({"frame": current_frame, "intensity": round(mean_val, 2)})
        raw_intensities.append(mean_val)
        current_frame += 1
        
    cap.release()

    return {
        "filename": req.filename,
        "fps": fps,
        "total_frames": total_frames,
        "data": data,
        "fourier": compute_fourier(raw_intensities)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)

