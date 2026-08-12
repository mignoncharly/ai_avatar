import os
import re

def process_file(filepath, replacements):
    with open(filepath, 'r') as f:
        content = f.read()
    
    # Add useDictionary import if needed
    if 'useDictionary' not in content and 'getDictionary' not in content:
        if '"use client"' in content:
            if 'import { useDictionary }' not in content:
                content = content.replace('"use client";\n', '"use client";\n\nimport { useDictionary } from "@/lib/i18n-client";\n')
        else:
            if 'import { getDictionary }' not in content:
                # Add after imports
                pass

    # Insert const dict = useDictionary(); inside component
    if 'useDictionary' in content:
        # Find the main export default function
        match = re.search(r'export default function (\w+)\(([^)]*)\) {', content)
        if match and 'const dict = useDictionary();' not in content:
            insert_pos = match.end()
            content = content[:insert_pos] + '\n  const dict = useDictionary();' + content[insert_pos:]

    for old, new in replacements:
        content = content.replace(old, new)
        
    with open(filepath, 'w') as f:
        f.write(content)
    print(f"Processed {filepath}")

# Legal pages
legal_files = {
    'frontend/app/[locale]/terms/page.tsx': [
        ('Terms of Use', '{dict.legal.termsTitle}'),
        ('Terms of ', '{dict.legal.termsTitle.split(" ")[0]} '),
        ('<span className="text-teal-600">Use</span>', '<span className="text-teal-600">{dict.legal.termsTitle.split(" ")[2]}</span>'),
        ('Last updated: April 26, 2026. Please read these terms carefully before using our services.', '{dict.legal.termsUpdated}'),
        ('Questions about our terms?', '{dict.legal.termsQuestions}'),
        ('Our legal team is here to help clarify any points.', '{dict.legal.termsQuestionsDesc}'),
        ('Contact Legal Team', '{dict.legal.contactLegal}'),
        # Handle sections dynamically or string replace manually
    ],
    'frontend/app/[locale]/privacy/page.tsx': [
        ('Privacy Policy', '{dict.legal.privacyTitle}'),
        ('Privacy <span className="text-teal-600">Policy</span>', '{dict.legal.privacyTitle.split(" ")[0]} <span className="text-teal-600">{dict.legal.privacyTitle.split(" ")[1]}</span>'),
        ('Your privacy is our priority. Learn how we protect your digital identity and training data.', '{dict.legal.privacyUpdated}'),
        ('Dedicated to Privacy', '{dict.legal.dedicatedPrivacy}'),
        ('We are GDPR and CCPA compliant in our data processing practices.', '{dict.legal.dedicatedPrivacyDesc}'),
        ('Download Data Summary', '{dict.legal.downloadData}'),
    ],
    'frontend/app/[locale]/refund/page.tsx': [
        ('Refund Policy', '{dict.legal.refundTitle}'),
        ('Refund <span className="text-teal-600">Policy</span>', '{dict.legal.refundTitle.split(" ")[0]} <span className="text-teal-600">{dict.legal.refundTitle.split(" ")[1]}</span>'),
        ('Transparent and fair policies for our digital services and credit system.', '{dict.legal.refundUpdated}'),
        ('Need a refund?', '{dict.legal.needRefund}'),
        ('Our support team reviews all requests within 24 hours.', '{dict.legal.needRefundDesc}'),
        ('Submit Refund Request', '{dict.legal.submitRefund}'),
    ],
    'frontend/app/[locale]/cookies/page.tsx': [
        ('Cookie Policy', '{dict.legal.cookiesTitle}'),
        ('Cookie <span className="text-teal-600">Policy</span>', '{dict.legal.cookiesTitle.split(" ")[0]} <span className="text-teal-600">{dict.legal.cookiesTitle.split(" ")[1]}</span>'),
        ('How we use cookies to improve your experience while keeping your data secure.', '{dict.legal.cookiesUpdated}'),
        ('Questions about your data?', '{dict.legal.cookieQuestions}'),
        ('Our privacy officer is available to answer any questions.', '{dict.legal.cookieQuestionsDesc}'),
        ('Contact Privacy Officer', '{dict.legal.contactPrivacy}'),
    ]
}

# Apply to legal files
for filepath, replacements in legal_files.items():
    process_file(filepath, replacements)
    
