import re

filepath = "frontend/components/onboarding/StepComponents.tsx"
with open(filepath, 'r') as f:
    content = f.read()

# Add useDictionary import
if "useDictionary" not in content:
    content = content.replace('import { getStoredToken }', 'import { useDictionary } from "@/lib/i18n-client";\nimport { getStoredToken }')

# Insert `const dict = useDictionary();` into every Step component
components = [
    "Step1Welcome", "Step2Intent", "Step3TrainingVideo", "Step4VoiceAudio", "Step5Consent",
    "Step6Review", "Step7AvatarProgress", "Step8AvatarReady", "Step9VideoSetup",
    "Step10VideoPreview", "Step11VideoProgress", "Step12Result"
]

for comp in components:
    # Match export function Comp(
    pattern = r'(export function ' + comp + r'\([^)]*\)\s*{)'
    replacement = r'\1\n  const dict = useDictionary();'
    content = re.sub(pattern, replacement, content)

# Step1Welcome replacements
content = content.replace('Create your first <br /> AI avatar video', '{dict.onboarding.step1Title.split("<br />")[0]} <br /> {dict.onboarding.step1Title.split("<br />")[1]}')
content = content.replace('Welcome to ItsMe. Let us get you set up with your personal digital twin in three simple steps.', '{dict.onboarding.step1Desc}')
content = content.replace('Start setup <ArrowRight size={20} />', '{dict.onboarding.startSetup} <ArrowRight size={20} />')
content = content.replace('title: "Upload source files"', 'title: dict.onboarding.uploadSource')
content = content.replace('desc: "Share a video and voice sample"', 'desc: dict.onboarding.uploadSourceDesc')
content = content.replace('title: "Create your AI avatar"', 'title: dict.onboarding.createAvatar')
content = content.replace('desc: "Our AI builds your digital twin"', 'desc: dict.onboarding.createAvatarDesc')
content = content.replace('title: "Generate videos"', 'title: dict.onboarding.generateVideos')
content = content.replace('desc: "Type a script and see the magic"', 'desc: dict.onboarding.generateVideosDesc')

# Step2Intent
content = content.replace('What would you like <br /> to create?', '{dict.onboarding.step2Title.split("<br />")[0]} <br /> {dict.onboarding.step2Title.split("<br />")[1]}')
content = content.replace('This helps us personalize your experience. You can always change this later.', '{dict.onboarding.step2Desc}')
content = content.replace('label: "Personal brand videos"', 'label: dict.onboarding.intentPersonal')
content = content.replace('label: "Product explainers"', 'label: dict.onboarding.intentExplainer')
content = content.replace('label: "Course or training videos"', 'label: dict.onboarding.intentCourse')
content = content.replace('label: "Agency/client videos"', 'label: dict.onboarding.intentAgency')
content = content.replace('label: "Social media content"', 'label: dict.onboarding.intentSocial')
content = content.replace('>Back</button>', '>{dict.common.back}</button>')
content = content.replace('Continue <ArrowRight size={18} />', '{dict.common.continue} <ArrowRight size={18} />')

# Step3TrainingVideo
content = content.replace('Upload your avatar <br /> training video', '{dict.onboarding.step3Title.split("<br />")[0]} <br /> {dict.onboarding.step3Title.split("<br />")[1]}')
content = content.replace('This video teaches your avatar how you look and move.', '{dict.onboarding.step3Desc}')
content = content.replace('Drag and drop your video', '{dict.dashboard.dragDropVideo}')
content = content.replace('or click to browse your files', '{dict.dashboard.orClickBrowse}')
content = content.replace('Requirements', '{dict.onboarding.requirements}')
content = content.replace('"Clear face and upper body",', 'dict.onboarding.reqFace,')
content = content.replace('"Good lighting",', 'dict.onboarding.reqLighting,')
content = content.replace('"Quiet background",', 'dict.onboarding.reqQuiet,')
content = content.replace('"1080p recommended",', 'dict.onboarding.req1080p,')
content = content.replace('"20-40 minutes recommended",', 'dict.onboarding.req20Min,')
content = content.replace('"No heavy cuts or filters",', 'dict.onboarding.reqNoCuts,')
content = content.replace('Looks good <ArrowRight size={18} />', '{dict.onboarding.looksGood} <ArrowRight size={18} />')

# Step4VoiceAudio
content = content.replace('Upload your <br /> voice sample', '{dict.onboarding.step4Title.split("<br />")[0]} <br /> {dict.onboarding.step4Title.split("<br />")[1]}')
content = content.replace('This audio helps create a voice that sounds like you.', '{dict.onboarding.step4Desc}')
content = content.replace('Upload your voice sample', '{dict.onboarding.uploadVoiceSample}')
content = content.replace('WAV, MP3, or MP4 accepted', '{dict.onboarding.wavMp3Mp4}')
content = content.replace('"10-30 minutes recommended",', 'dict.onboarding.req10MinVoice,')
content = content.replace('"Clear speech",', 'dict.onboarding.reqClearSpeech,')
content = content.replace('"Minimal background noise",', 'dict.onboarding.reqMinNoise,')
content = content.replace('"No music or background audio",', 'dict.onboarding.reqNoMusic,')
content = content.replace('"WAV or MP3 accepted",', 'dict.onboarding.reqWavMp3,')

# Step5Consent
content = content.replace('Confirm avatar <br /> consent', '{dict.onboarding.step5Title.split("<br />")[0]} <br /> {dict.onboarding.step5Title.split("<br />")[1]}')
content = content.replace('To protect your identity, we need a short permission video from the same person shown in the training video.', '{dict.onboarding.step5Desc}')
content = content.replace('Record with camera', '{dict.dashboard.recordCamera}')
content = content.replace('Record a 10-second clip right now', '{dict.dashboard.record10s}')
content = content.replace('Upload from device', '{dict.dashboard.uploadDevice}')
content = content.replace('Choose a pre-recorded video', '{dict.dashboard.choosePreRecorded}')
content = content.replace('Consent Script', '{dict.onboarding.consentScript}')
content = content.replace('&quot;I confirm that I am creating an AI avatar of myself and authorize its use in this account.&quot;', '"{dict.onboarding.consentScriptText}"')
content = content.replace('I confirm this video shows me and that I consent to creating this AI avatar.', '{dict.onboarding.consentCheckbox}')
content = content.replace('Confirm Consent <ArrowRight size={18} />', '{dict.onboarding.confirmConsent} <ArrowRight size={18} />')

# Step6Review
content = content.replace('Review your files', '{dict.onboarding.step6Title}')
content = content.replace('Double check everything before we start building your AI avatar.', '{dict.onboarding.step6Desc}')
content = content.replace('label: "Training Video"', 'label: dict.dashboard.trainingVideoLabel')
content = content.replace('label: "Voice Sample"', 'label: dict.dashboard.voiceSample')
content = content.replace('label: "Consent Video"', 'label: dict.dashboard.consentVideo')
content = content.replace('Ready', '{dict.onboarding.ready}')
content = content.replace('Avatar creation can take time once submitted. We will keep checking and continue when it is ready.', '{dict.onboarding.reviewWarning}')
content = content.replace('Create my avatar <ArrowRight size={20} />', '{dict.onboarding.createMyAvatar} <ArrowRight size={20} />')

# Step7AvatarProgress
content = content.replace('Creating your AI avatar', '{dict.onboarding.step7Title}')
content = content.replace('We are uploading your files, checking quality, and waiting for your avatar to become ready.', '{dict.onboarding.step7Desc}')
content = content.replace('{status === "uploading" ? "Uploading files" : "Upload complete"}', '{status === "uploading" ? dict.onboarding.uploadingFiles : dict.onboarding.uploadComplete}')
content = content.replace('label: "Files uploaded"', 'label: dict.onboarding.filesUploaded')
content = content.replace('label: "Dataset quality check"', 'label: dict.onboarding.datasetQuality')
content = content.replace('label: "Voice creation"', 'label: dict.onboarding.voiceCreation')
content = content.replace('label: "Avatar creation"', 'label: dict.onboarding.avatarCreation')
content = content.replace('"Missing onboarding files. Go back and upload all required files."', 'dict.errors.missingFiles')

# Step8AvatarReady
content = content.replace('Your avatar is ready', '{dict.onboarding.step8Title}')
content = content.replace('Your digital twin is ready. Now generate your first video with the avatar you just created.', '{dict.onboarding.step8Desc}')
content = content.replace('Avatar Preview', '{dict.onboarding.avatarPreview}')
content = content.replace('Avatar Name', '{dict.dashboard.avatarName}')
content = content.replace('Generate first video <ArrowRight size={20} />', '{dict.onboarding.generateFirstVideo} <ArrowRight size={20} />')

# Step9VideoSetup
content = content.replace('Create your first video', '{dict.onboarding.step9Title}')
content = content.replace('Choose whether to generate a script from a topic or paste your exact script.', '{dict.onboarding.step9Desc}')
content = content.replace('{mode === "topic" ? "Generate from topic" : "Paste my own script"}', '{mode === "topic" ? dict.onboarding.generateFromTopic : dict.onboarding.pasteMyScript}')
content = content.replace('{inputType === "topic" ? "Topic" : "Script"}', '{inputType === "topic" ? dict.dashboard.topicLabel : dict.dashboard.scriptLabel}')
content = content.replace('placeholder={inputType === "topic" ? "Example: 5 tips for better productivity" : "Paste your script here"}', 'placeholder={inputType === "topic" ? dict.onboarding.topicPlaceholder : dict.onboarding.scriptPlaceholder}')
content = content.replace('Video Tone', '{dict.onboarding.videoTone}')
content = content.replace('"Professional", "Friendly", "Sales", "Educational", "Social Media"', 'dict.onboarding.toneProfessional, dict.onboarding.toneFriendly, dict.onboarding.toneSales, dict.onboarding.toneEducational, dict.onboarding.toneSocial')
content = content.replace('{isPreparing ? "Preparing..." : "Preview script"} <ArrowRight size={18} />', '{isPreparing ? dict.dashboard.queueing : dict.onboarding.previewScript} <ArrowRight size={18} />')
content = content.replace('"Log in again to continue."', 'dict.errors.unauthorized')

# Step10VideoPreview
content = content.replace('Review your script', '{dict.onboarding.step10Title}')
content = content.replace('Edit the final words before your avatar records the video.', '{dict.onboarding.step10Desc}')
content = content.replace('Script Preview', '{dict.onboarding.scriptPreview}')
content = content.replace('Selected Avatar', '{dict.onboarding.selectedAvatar}')
content = content.replace('Source', '{dict.dashboard.source}')
content = content.replace('{data.videoInputType === "topic" ? "Generated from topic" : "Pasted script"}', '{data.videoInputType === "topic" ? dict.onboarding.generatedFromTopic : dict.onboarding.pastedScript}')
content = content.replace('Tone', '{dict.dashboard.tone}')
content = content.replace('Credit cost', '{dict.dashboard.creditCost}')
content = content.replace('calculating', '{dict.dashboard.calculating}')
content = content.replace('>Edit prompt</button>', '>{dict.onboarding.editPrompt}</button>')
content = content.replace('Generate video <ArrowRight size={20} />', '{dict.dashboard.generateVideo} <ArrowRight size={20} />')

# Step11VideoProgress
content = content.replace('Rendering your video', '{dict.onboarding.step11Title}')
content = content.replace('The backend is generating voice audio, rendering your avatar video, and preparing the final download.', '{dict.onboarding.step11Desc}')
content = content.replace('label: "Script ready"', 'label: dict.onboarding.scriptReady')
content = content.replace('label: "Voice generated"', 'label: dict.onboarding.voiceGenerated')
content = content.replace('label: "Avatar video rendering"', 'label: dict.onboarding.avatarVideoRendering')
content = content.replace('label: "Final processing"', 'label: dict.onboarding.finalProcessing')
content = content.replace('"Missing avatar or script. Go back and complete the setup."', 'dict.errors.missingFiles')

# Step12Result
content = content.replace('Your video is ready', '{dict.onboarding.step12Title}')
content = content.replace('You generated your first AI avatar video with ItsMe.', '{dict.onboarding.step12Desc}')
content = content.replace('Video is processing', '{dict.onboarding.videoIsProcessing}')
content = content.replace('Download', '{dict.common.download}')
content = content.replace('Copy link', '{dict.dashboard.copyLink}')
content = content.replace('Create another video', '{dict.onboarding.createAnotherVideo}')
content = content.replace('Next steps', '{dict.onboarding.nextSteps}')
content = content.replace('label: "Go to Dashboard"', 'label: dict.onboarding.goToDashboard')
content = content.replace('label: "Create another avatar"', 'label: dict.onboarding.createAnotherAvatar')
content = content.replace('label: "View history"', 'label: dict.onboarding.viewHistory')

with open(filepath, 'w') as f:
    f.write(content)
