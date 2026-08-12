import re

filepath = "frontend/lib/i18n.ts"
with open(filepath, 'r') as f:
    content = f.read()

# Fix unescaped quotes within the script texts
# "..."Je confirme..."..." => "\"Je confirme...\""
content = content.replace('""I confirm this is my own face and voice. I am recording this video so ItsMe can create my personal AI avatar.""', r'"\"I confirm this is my own face and voice. I am recording this video so ItsMe can create my personal AI avatar.\""')
content = content.replace('""Je confirme qu\'il s\'agit de mon propre visage et de ma propre voix. J\'enregistre cette vidéo afin qu\'ItsMe puisse créer mon avatar IA personnel.""', r'"\"Je confirme qu\'il s\'agit de mon propre visage et de ma propre voix. J\'enregistre cette vidéo afin qu\'ItsMe puisse créer mon avatar IA personnel.\""')
content = content.replace('""Ich bestätige, dass dies mein eigenes Gesicht und meine eigene Stimme ist. Ich nehme dieses Video auf, damit ItsMe meinen persönlichen KI-Avatar erstellen kann.""', r'"\"Ich bestätige, dass dies mein eigenes Gesicht und meine eigene Stimme ist. Ich nehme dieses Video auf, damit ItsMe meinen persönlichen KI-Avatar erstellen kann.\""')

content = content.replace('""I confirm that I am creating an AI avatar of myself and authorize its use in this account.""', r'"\"I confirm that I am creating an AI avatar of myself and authorize its use in this account.\""')
content = content.replace('""Je confirme que je crée un avatar IA de moi-même et autorise son utilisation dans ce compte.""', r'"\"Je confirme que je crée un avatar IA de moi-même et autorise son utilisation dans ce compte.\""')
content = content.replace('""Ich bestätige, dass ich einen KI-Avatar von mir selbst erstelle und stimme dessen Verwendung in diesem Konto zu.""', r'"\"Ich bestätige, dass ich einen KI-Avatar von mir selbst erstelle und stimme dessen Verwendung in diesem Konto zu.\""')

with open(filepath, 'w') as f:
    f.write(content)

filepath_step = "frontend/components/onboarding/StepComponents.tsx"
with open(filepath_step, 'r') as f:
    content_step = f.read()

content_step = content_step.replace("waitForAvatar{dict.onboarding.ready},", "waitForAvatarReady,")

with open(filepath_step, 'w') as f:
    f.write(content_step)
