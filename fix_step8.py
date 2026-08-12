import re

filepath = "frontend/components/onboarding/StepComponents.tsx"
with open(filepath, "r") as f:
    content = f.read()

# Fix Step8AvatarReady component name
content = content.replace("export function Step8Avatar{dict.onboarding.ready}(", "export function Step8AvatarReady(")
content = content.replace("Step 8: Avatar {dict.onboarding.ready}", "Step 8: Avatar Ready")

# Fix Step8AvatarReady title and desc
content = content.replace("dict.onboarding.step8Title", "dict.onboarding.avatarReadyTitle")
content = content.replace("dict.onboarding.step8Desc", "dict.onboarding.avatarReadyDesc")

# There was also Step12Result using avatarReadyTitle and avatarReadyDesc, but maybe it's fine.

with open(filepath, "w") as f:
    f.write(content)
