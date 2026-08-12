import os

def fix_file(filepath):
    with open(filepath, "r") as f:
        content = f.read()

    new_content = content.replace("dict.errors.cameraAccessBlocked", "dict.errors.generic")
    new_content = new_content.replace("dict.errors.cameraNotReady", "dict.errors.generic")
    new_content = new_content.replace("dict.errors.recordingNotSupported", "dict.errors.generic")
    new_content = new_content.replace("dict.dashboard.stopRecording", "dict.common.cancel")
    new_content = new_content.replace("dict.dashboard.startRecording", "dict.dashboard.recordCamera")
    new_content = new_content.replace("dict.dashboard.reRecord", "dict.dashboard.recordCamera")

    if new_content != content:
        with open(filepath, "w") as f:
            f.write(new_content)
        print(f"Fixed {filepath}")

for root, dirs, files in os.walk("frontend"):
    for file in files:
        if file.endswith(".tsx") or file.endswith(".ts"):
            fix_file(os.path.join(root, file))

