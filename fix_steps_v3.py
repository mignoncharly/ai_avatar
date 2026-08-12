import re

filepath = "frontend/components/onboarding/StepComponents.tsx"
with open(filepath, "r") as f:
    content = f.read()

# Fix more dictionary references in StepComponents
content = content.replace("dict.onboarding.topicPlaceholder", "dict.dashboard.topicPlaceholder")
content = content.replace("dict.onboarding.scriptPlaceholder", "dict.dashboard.scriptPlaceholder")
content = content.replace("dict.onboarding.previewScript", "dict.onboarding.scriptPreview")

with open(filepath, "w") as f:
    f.write(content)
