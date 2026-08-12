import re

filepath = "frontend/lib/i18n.ts"
with open(filepath, "r") as f:
    content = f.read()

# Add Step 11 processing keys
new_keys_en = """
      scriptReady: "Script ready",
      voiceGenerated: "Voice generated",
      avatarVideoRendering: "Avatar video rendering",
      finalProcessing: "Final processing",
"""

new_keys_fr = """
      scriptReady: "Script prêt",
      voiceGenerated: "Voix générée",
      avatarVideoRendering: "Rendu de la vidéo",
      finalProcessing: "Traitement final",
"""

new_keys_de = """
      scriptReady: "Skript bereit",
      voiceGenerated: "Stimme generiert",
      avatarVideoRendering: "Video-Rendering",
      finalProcessing: "Abschließende Verarbeitung",
"""

# Insert into EN onboarding
content = re.sub(r'(en:\s*\{.*?onboarding:\s*\{)', r'\1' + new_keys_en, content, flags=re.DOTALL)
# Insert into FR onboarding
content = re.sub(r'(fr:\s*\{.*?onboarding:\s*\{)', r'\1' + new_keys_fr, content, flags=re.DOTALL)
# Insert into DE onboarding
content = re.sub(r'(de:\s*\{.*?onboarding:\s*\{)', r'\1' + new_keys_de, content, flags=re.DOTALL)

with open(filepath, "w") as f:
    f.write(content)
