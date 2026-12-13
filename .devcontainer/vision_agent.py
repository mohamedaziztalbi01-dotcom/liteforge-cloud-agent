import os
os.environ["DISPLAY"] = ":1"

import base64
import io
import mss
import pyautogui
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

app = FastAPI()
SECRET_TOKEN = "Bearer my_private_secret_9988"

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

pyautogui.FAILSAFE = False

def verify_token(authorization: str = Header(None)):
    if authorization != SECRET_TOKEN:
        raise HTTPException(status_code=401, detail="Unauthorized")

class ActionRequest(BaseModel):
    action: str
    x: int = 0
    y: int = 0
    text: str = ""

@app.get("/screenshot")
def get_screenshot(authorization: str = Header(None)):
    verify_token(authorization)
    try:
        with mss.mss() as sct:
            monitor = sct.monitors[1]
            sct_img = sct.grab(monitor)
            img = pyautogui.Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
            img.thumbnail((1280, 720))
            buffer = io.BytesIO()
            img.save(buffer, format="JPEG", quality=65)
            img_base64 = base64.b64encode(buffer.getvalue()).decode("utf-8")
            return {
                "image": f"data:image/jpeg;base64,{img_base64}",
                "width": monitor["width"],
                "height": monitor["height"]
            }
    except Exception as e:
        return {"error": str(e)}

@app.post("/action")
def perform_action(req: ActionRequest, authorization: str = Header(None)):
    verify_token(authorization)
    try:
        screen_w, screen_h = pyautogui.size()
        real_x = int((req.x / 1000) * screen_w)
        real_y = int((req.y / 1000) * screen_h)

        if req.action == "click":
            pyautogui.click(real_x, real_y)
        elif req.action == "double_click":
            pyautogui.doubleClick(real_x, real_y)
        elif req.action == "write":
            pyautogui.write(req.text, interval=0.03)
        elif req.action == "press":
            pyautogui.press(req.text)
        elif req.action == "chat_reply":
            pyautogui.press("/")
            pyautogui.write(f"[LiteForge AI]: {req.text}", interval=0.02)
            pyautogui.press("enter")

        return {"status": "done", "executed": req.action}
    except Exception as e:
        return {"status": "error", "message": str(e)}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=3005)
