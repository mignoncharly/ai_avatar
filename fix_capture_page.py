import re

filepath = "frontend/app/[locale]/avatar-capture/[token]/page.tsx"
with open(filepath, "r") as f:
    content = f.read()

# Fix the dictionary references in avatar-capture page
content = content.replace("dict.dashboard.phoneCapture", "dict.avatar.phoneCaptureTitle")
content = content.replace("dict.dashboard.recordSourceVideo", "dict.avatar.recordSourceVideo")
content = content.replace("dict.dashboard.phoneCaptureDesc", "dict.avatar.phoneCaptureDesc")
content = content.replace("dict.dashboard.recordCamera", "dict.avatar.recordCameraBtn")
content = content.replace("dict.dashboard.uploadVideo", "dict.avatar.uploadVideoBtn")
content = content.replace("dict.dashboard.chooseVideoFootage", "dict.avatar.chooseFootage")
content = content.replace("dict.dashboard.readThisDesc", "dict.avatar.readScriptText")
content = content.replace("dict.dashboard.readThis", "dict.avatar.readScriptTitle")
content = content.replace("dict.dashboard.selected", "dict.avatar.selected")
content = content.replace("dict.dashboard.chooseAgain", "dict.avatar.chooseFootage")
content = content.replace("dict.dashboard.uploadToDesktop", "dict.avatar.uploadToDesktop")
content = content.replace("dict.dashboard.uploadCompleteReturn", "dict.avatar.uploadCompleteDesktop")

with open(filepath, "w") as f:
    f.write(content)
