import re

filepath = "frontend/components/onboarding/StepComponents.tsx"
with open(filepath, "r") as f:
    content = f.read()

# Comprehensive fix for StepComponents dictionary references
replacements = {
    "dict.dashboard.dragDropVideo": "dict.onboarding.dragDropVideo",
    "dict.dashboard.orClickBrowse": "dict.onboarding.browseFiles",
    "dict.dashboard.recordCamera": "dict.onboarding.recordCamera",
    "dict.dashboard.record10s": "dict.onboarding.recordCameraDesc",
    "dict.dashboard.uploadDevice": "dict.onboarding.uploadDevice",
    "dict.dashboard.choosePreRecorded": "dict.onboarding.uploadDeviceDesc",
    "dict.dashboard.avatarName": "dict.onboarding.avatarName",
    "dict.dashboard.voiceSample": "dict.onboarding.uploadVoice",
    "dict.dashboard.consentVideo": "dict.onboarding.recordCamera",
    "dict.dashboard.source": '\"Source\"',
    "dict.dashboard.tone": '\"Tone\"',
    "dict.dashboard.creditCost": "dict.dashboard.estimatedCredits",
    '"{dict.dashboard.calculating}"': '\"Calculating...\"',
    "dict.dashboard.mobileLink": "dict.avatar.mobileLink",
}

for old, new in replacements.items():
    content = content.replace(old, new)

with open(filepath, "w") as f:
    f.write(content)
