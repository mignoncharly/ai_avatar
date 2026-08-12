import re

filepath = "frontend/components/onboarding/StepComponents.tsx"
with open(filepath, "r") as f:
    content = f.read()

# Fix corrupted variable names caused by earlier naieve replacements
content = content.replace("set{dict.dashboard.tone}", "setTone")
content = content.replace("video{dict.dashboard.tone}", "videoTone")
content = content.replace("data.video{dict.dashboard.tone}", "data.videoTone")
content = content.replace("\\n{dict.dashboard.tone}:", "\\nTone:")
content = content.replace("set{dict.dashboard.source}", "setSource")
content = content.replace("video{dict.dashboard.source}", "videoSource")
content = content.replace("data.video{dict.dashboard.source}", "data.videoSource")

with open(filepath, "w") as f:
    f.write(content)
