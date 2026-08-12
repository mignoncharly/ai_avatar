import re

filepath = "frontend/components/onboarding/StepComponents.tsx"
with open(filepath, "r") as f:
    content = f.read()

# Add const dict = useDictionary(); to all components
components = [
    "Step1Welcome", "Step2Intent", "Step3TrainingVideo", "Step4VoiceAudio",
    "Step5Consent", "Step6Review", "Step7AvatarProgress", "Step8AvatarReady",
    "Step9VideoSetup", "Step10VideoPreview", "Step11VideoProgress", "Step12Result"
]

for comp in components:
    pattern = r'(export function ' + comp + r'\([^)]*\)\s*\{\s*)(?!const dict = useDictionary\(\);)'
    content = re.sub(pattern, r'\1const dict = useDictionary();\n  ', content)

# Fix Step1Welcome main title
content = content.replace('{dict.onboarding.step1Title.split("<br />")[0]} <br /> {dict.onboarding.step1Title.split("<br />")[1]}', '{dict.onboarding.welcomeTitle.split("<br />")[0]} <br /> {dict.onboarding.welcomeTitle.split("<br />")[1]}')
content = content.replace('dict.onboarding.step1Desc', 'dict.onboarding.welcomeDesc')

# Fix Step1Welcome icons
content = content.replace('dict.onboarding.upload{dict.dashboard.source}Desc', 'dict.onboarding.step1Desc')
content = content.replace('dict.onboarding.upload{dict.dashboard.source}', 'dict.onboarding.step1Title')
content = content.replace('dict.onboarding.createAvatarDesc', 'dict.onboarding.step2Desc')
content = content.replace('dict.onboarding.createAvatar', 'dict.onboarding.step2Title')
content = content.replace('dict.onboarding.generateVideosDesc', 'dict.onboarding.step3Desc')
content = content.replace('dict.onboarding.generateVideos', 'dict.onboarding.step3Title')

# Fix Step2Intent
content = content.replace('dict.onboarding.step2Title', 'dict.onboarding.intentTitle')
# Wait, welcomeDesc is used for Step1. Step2Desc was already replaced by intentDesc? Let's assume stepXTitle is what we have.
content = re.sub(r'dict\.onboarding\.step2Title', 'dict.onboarding.intentTitle', content)
content = re.sub(r'dict\.onboarding\.step2Desc', 'dict.onboarding.intentDesc', content)

# Fix Step3TrainingVideo
content = re.sub(r'dict\.onboarding\.step3Title', 'dict.onboarding.trainingTitle', content)
content = re.sub(r'dict\.onboarding\.step3Desc', 'dict.onboarding.trainingDesc', content)

# Fix Step4VoiceAudio
content = re.sub(r'dict\.onboarding\.step4Title', 'dict.onboarding.voiceTitle', content)
content = re.sub(r'dict\.onboarding\.step4Desc', 'dict.onboarding.voiceDesc', content)

# Fix Step5Consent
content = re.sub(r'dict\.onboarding\.step5Title', 'dict.onboarding.consentTitle', content)
content = re.sub(r'dict\.onboarding\.step5Desc', 'dict.onboarding.consentDesc', content)

# Fix Step6Review
content = re.sub(r'dict\.onboarding\.step6Title', 'dict.onboarding.reviewTitle', content)
content = re.sub(r'dict\.onboarding\.step6Desc', 'dict.onboarding.reviewDesc', content)

# Fix Step7AvatarProgress
content = re.sub(r'dict\.onboarding\.step7Title', 'dict.onboarding.creatingTitle', content)
content = re.sub(r'dict\.onboarding\.step7Desc', 'dict.onboarding.creatingDesc', content)

# Fix Step12Result
content = re.sub(r'dict\.onboarding\.step12Title', 'dict.onboarding.avatarReadyTitle', content)
content = re.sub(r'dict\.onboarding\.step12Desc', 'dict.onboarding.avatarReadyDesc', content)

# Fix req20Min, req10MinVoice, reqWavMp3, uploadVoiceSample, wavMp3Mp4 etc.
content = content.replace('dict.onboarding.req20Min', 'dict.onboarding.reqDuration')
content = content.replace('dict.onboarding.uploadVoiceSample', 'dict.onboarding.uploadVoice')
content = content.replace('dict.onboarding.wavMp3Mp4', 'dict.onboarding.voiceFormats')
content = content.replace('dict.onboarding.req10MinVoice', 'dict.onboarding.reqVoiceDuration')
content = content.replace('dict.onboarding.reqWavMp3', 'dict.onboarding.reqVoiceFormats')
content = content.replace('dict.onboarding.consentCheckbox', 'dict.onboarding.confirmConsentCheckbox')
content = content.replace('dict.onboarding.reviewWarning', 'dict.onboarding.creationNote')

# Fix datasetQuality
content = content.replace('dict.onboarding.datasetQuality', 'dict.onboarding.datasetCheck')

with open(filepath, "w") as f:
    f.write(content)
