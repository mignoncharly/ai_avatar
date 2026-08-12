import re

filepath = "frontend/components/avatar/SourceVideoCapture.tsx"
with open(filepath, "r") as f:
    content = f.read()

# Fix the dictionary references in SourceVideoCapture
replacements = {
    "dict.dashboard.webcam": "dict.avatar.webcam",
    "dict.dashboard.phone": "dict.avatar.phone",
    "dict.dashboard.recording": "dict.avatar.recording",
    "dict.dashboard.live": "dict.avatar.live",
    "dict.dashboard.landscape": "dict.avatar.landscape",
    "dict.dashboard.portrait": "dict.avatar.portrait",
    "dict.dashboard.defaultCamera": "dict.avatar.defaultCamera",
    "dict.dashboard.recordCamera": "dict.avatar.recordCameraBtn",
    "dict.dashboard.videoCaptured": "dict.avatar.videoCaptured",
    "dict.dashboard.uploadFootageDesc": "dict.avatar.uploadFootageDesc",
    "dict.dashboard.uploadFootage": "dict.avatar.uploadFootage",
    "dict.dashboard.recordOnPhoneDesc": "dict.avatar.recordPhoneDesc",
    "dict.dashboard.recordOnPhone": "dict.avatar.recordPhone",
    "dict.dashboard.generatingLink": "dict.avatar.generating",
    "dict.dashboard.generateMobileLink": "dict.avatar.generateMobileLink",
    "dict.dashboard.mobileLink": "dict.avatar.mobileLink",
    "dict.dashboard.receivedContinue": "dict.avatar.received",
    "dict.dashboard.scanQr": "dict.avatar.scanQr",
    "dict.dashboard.resetGenerateLink": "dict.avatar.resetNewLink",
}

for old, new in replacements.items():
    content = content.replace(old, new)

with open(filepath, "w") as f:
    f.write(content)
