import re

filepath = "frontend/components/onboarding/ConsentRecorder.tsx"
with open(filepath, "r") as f:
    content = f.read()

# Fix the dictionary references in ConsentRecorder
# I previously mapped things to dict.dashboard.recordCamera which was wrong.
content = content.replace("dict.dashboard.recordCamera", "dict.avatar.recordCameraBtn")
content = content.replace("dict.dashboard.reRecord", "dict.avatar.recordCameraBtn")
content = content.replace("dict.dashboard.useThisVideo", "dict.avatar.useThisVideo")

with open(filepath, "w") as f:
    f.write(content)
