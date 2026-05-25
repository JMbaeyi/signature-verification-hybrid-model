import requests
import numpy as np
from PIL import Image

# Create a dummy image
img = Image.new('L', (224, 224), color=255)
img.save("dummy.png")

print("Enrolling...")
with open("dummy.png", "rb") as f:
    res = requests.post("http://localhost:8000/enroll", data={"user_id": "John", "model_type": "Hybrid RNN"}, files={"file": f})
    print("Enroll response:", res.status_code, res.text)

print("Verifying...")
with open("dummy.png", "rb") as f:
    res = requests.post("http://localhost:8000/verify-against-enrollment", data={"user_id": "John", "threshold": 0.5}, files={"file": f})
    print("Verify response:", res.status_code, res.text)
