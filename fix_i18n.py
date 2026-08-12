import re

filepath = "frontend/lib/i18n.ts"
with open(filepath, 'r') as f:
    content = f.read()

# Fix unescaped newlines in strings
# A quick and dirty way is to replace literal newlines inside double quotes with a space or \n.
# Actually, the user added these strings with newlines like:
# "Create your first \n AI avatar video" but forgot to escape \n, so it became a literal newline.
# We can find pattern: "\n " and replace with " "
content = re.sub(r'"([^"\\]*(?:\\.[^"\\]*)*)\n([^"\\]*(?:\\.[^"\\]*)*)"', r'"\1 \2"', content)
# Run it a few times in case there are multiple
for _ in range(3):
    content = re.sub(r'"([^"\\]*(?:\\.[^"\\]*)*)\n([^"\\]*(?:\\.[^"\\]*)*)"', r'"\1 \2"', content)

with open(filepath, 'w') as f:
    f.write(content)

filepath_step = "frontend/components/onboarding/StepComponents.tsx"
with open(filepath_step, 'r') as f:
    content_step = f.read()

content_step = content_step.replace("{dict.common.download},", "Download,")
with open(filepath_step, 'w') as f:
    f.write(content_step)
