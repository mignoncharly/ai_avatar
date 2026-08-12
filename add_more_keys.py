import re

filepath = "frontend/lib/i18n.ts"
with open(filepath, "r") as f:
    content = f.read()

# Add more missing keys
new_keys_en = """
      generateFromTopic: "Generate from topic",
      pasteMyScript: "Paste my script",
"""

new_keys_fr = """
      generateFromTopic: "Générer à partir d'un sujet",
      pasteMyScript: "Coller mon script",
"""

new_keys_de = """
      generateFromTopic: "Vom Thema generieren",
      pasteMyScript: "Mein Skript einfügen",
"""

# Insert into EN onboarding
content = re.sub(r'(en:\s*\{.*?onboarding:\s*\{)', r'\1' + new_keys_en, content, flags=re.DOTALL)
# Insert into FR onboarding
content = re.sub(r'(fr:\s*\{.*?onboarding:\s*\{)', r'\1' + new_keys_fr, content, flags=re.DOTALL)
# Insert into DE onboarding
content = re.sub(r'(de:\s*\{.*?onboarding:\s*\{)', r'\1' + new_keys_de, content, flags=re.DOTALL)

with open(filepath, "w") as f:
    f.write(content)
