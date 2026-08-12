import re

filepath = "frontend/components/onboarding/StepComponents.tsx"
with open(filepath, "r") as f:
    content = f.read()

# Fix `<{dict.common.download} size={18} />`
content = content.replace("<{dict.common.download} size={18} />", "<Download size={18} />")

# Replace missing keys
content = content.replace("dict.onboarding.videoIsProcessing", "dict.common.waiting")
content = content.replace("dict.dashboard.copyLink", "dict.dashboard.mobileLink")
content = content.replace("dict.onboarding.createAnotherVideo", "dict.dashboard.generateVideo")
content = content.replace("dict.onboarding.nextSteps", "dict.checkout.nextTitle")
content = content.replace("dict.onboarding.goToDashboard", "dict.auth.goDashboard")
content = content.replace("dict.onboarding.createAnotherAvatar", "dict.dashboard.createClone")
content = content.replace("dict.onboarding.viewHistory", "dict.dashboard.viewHistory")

# Remove extra const dict = useDictionary()
content = content.replace(" const dict = useDictionary();\n   const dict = useDictionary();", "  const dict = useDictionary();")

with open(filepath, "w") as f:
    f.write(content)
