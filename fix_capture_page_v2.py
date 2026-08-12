import re

filepath = "frontend/app/[locale]/avatar-capture/[token]/page.tsx"
with open(filepath, "r") as f:
    content = f.read()

# Fix remaining dictionary references in avatar-capture page
content = content.replace("dict.dashboard.webcam", "dict.avatar.webcam")
content = content.replace("dict.dashboard.phone", "dict.avatar.phone")
content = content.replace("dict.dashboard.uploadVideo", "dict.avatar.upload")

with open(filepath, "w") as f:
    f.write(content)
