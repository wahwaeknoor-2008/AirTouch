"""Download the MediaPipe hand model into the per-user AirTouch cache."""

from airtouch.model_manager import ensure_model

if __name__ == "__main__":
    print(f"Model ready: {ensure_model()}")
