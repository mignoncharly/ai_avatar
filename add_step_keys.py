import re

filepath = "frontend/lib/i18n.ts"
with open(filepath, "r") as f:
    content = f.read()

# Add Step 9-11 keys to onboarding for all languages
new_keys_en = """
      step9Title: "Generate your first video",
      step9Desc: "Enter a topic or a script and let your AI avatar speak.",
      step10Title: "Video Preview",
      step10Desc: "Review your video before finalizing the generation.",
      step11Title: "Generating Video",
      step11Desc: "Our AI is busy creating your video. This usually takes a few minutes.",
"""

new_keys_fr = """
      step9Title: "Générez votre première vidéo",
      step9Desc: "Entrez un sujet ou un script et laissez votre avatar parler.",
      step10Title: "Aperçu de la vidéo",
      step10Desc: "Révisez votre vidéo avant de finaliser la génération.",
      step11Title: "Génération de la vidéo",
      step11Desc: "Notre IA crée votre vidéo. Cela prend généralement quelques minutes.",
"""

new_keys_de = """
      step9Title: "Erstellen Sie Ihr erstes Video",
      step9Desc: "Geben Sie ein Thema oder ein Skript ein und lassen Sie Ihren Avatar sprechen.",
      step10Title: "Video-Vorschau",
      step10Desc: "Überprüfen Sie Ihr Video, bevor Sie die Erstellung abschließen.",
      step11Title: "Video wird generiert",
      step11Desc: "Unsere KI erstellt gerade Ihr Video. Dies dauert normalerweise einige Minuten.",
"""

# Insert into EN onboarding
content = re.sub(r'(en:\s*\{.*?onboarding:\s*\{)', r'\1' + new_keys_en, content, flags=re.DOTALL)
# Insert into FR onboarding
content = re.sub(r'(fr:\s*\{.*?onboarding:\s*\{)', r'\1' + new_keys_fr, content, flags=re.DOTALL)
# Insert into DE onboarding
content = re.sub(r'(de:\s*\{.*?onboarding:\s*\{)', r'\1' + new_keys_de, content, flags=re.DOTALL)

with open(filepath, "w") as f:
    f.write(content)
