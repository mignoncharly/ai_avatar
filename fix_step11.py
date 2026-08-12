import re

filepath = "frontend/components/onboarding/StepComponents.tsx"
with open(filepath, "r") as f:
    content = f.read()

content = content.replace("<{dict.common.download}UrlResponse>", "<DownloadUrlResponse>")

with open(filepath, "w") as f:
    f.write(content)
