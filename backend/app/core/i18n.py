SUPPORTED_LOCALES = ("en", "fr", "de")
DEFAULT_LOCALE = "en"


ERROR_MESSAGES: dict[str, dict[str, str]] = {
    "ACCOUNT_LOCKED": {
        "fr": "Trop de tentatives de connexion ont échoué. Réessayez plus tard.",
        "de": "Zu viele fehlgeschlagene Anmeldeversuche. Versuchen Sie es später erneut.",
    },
    "API_KEY_PLAN_FORBIDDEN": {
        "fr": "L'accès par clé API nécessite l'offre Pro.",
        "de": "Der API-Schlüsselzugriff erfordert den Pro-Tarif.",
    },
    "API_KEY_QUOTA_EXCEEDED": {
        "fr": "Le quota mensuel de clé API a été dépassé.",
        "de": "Das monatliche API-Schlüsselkontingent wurde überschritten.",
    },
    "API_KEY_REQUIRED": {
        "fr": "Une clé API Bearer est requise.",
        "de": "Ein Bearer-API-Schlüssel ist erforderlich.",
    },
    "API_KEY_SUBSCRIPTION_REQUIRED": {
        "fr": "L'accès par clé API nécessite un abonnement Pro actif.",
        "de": "Der API-Schlüsselzugriff erfordert ein aktives Pro-Abonnement.",
    },
    "AUDIO_TOO_LARGE": {
        "fr": "Le fichier audio dépasse la taille autorisée.",
        "de": "Der Audio-Upload überschreitet die erlaubte Größe.",
    },
    "AVATAR_NOT_FOUND": {
        "fr": "L'avatar est introuvable.",
        "de": "Der Avatar wurde nicht gefunden.",
    },
    "AVATAR_NOT_READY": {
        "fr": "L'avatar doit être prêt avant de générer des vidéos.",
        "de": "Der Avatar muss bereit sein, bevor Videos generiert werden.",
    },
    "AVATAR_PROVIDER_IDS_MISSING": {
        "fr": "Les identifiants fournisseur de l'avatar ne sont pas encore prêts.",
        "de": "Die Anbieter-IDs des Avatars sind noch nicht bereit.",
    },
    "AVATAR_RETRY_NOT_ALLOWED": {
        "fr": "Seuls les avatars en échec peuvent être relancés.",
        "de": "Nur fehlgeschlagene Avatare können erneut versucht werden.",
    },
    "CAPTURE_SESSION_EXPIRED": {
        "fr": "Le lien de capture a expiré. Lancez un nouvel enregistrement mobile.",
        "de": "Der Aufnahmelink ist abgelaufen. Starten Sie eine neue Handyaufnahme.",
    },
    "CAPTURE_SESSION_NOT_FOUND": {
        "fr": "La session de capture est introuvable.",
        "de": "Die Aufnahmesitzung wurde nicht gefunden.",
    },
    "CONSENT_VIDEO_REQUIRED": {
        "fr": "Importez ou enregistrez une vidéo de consentement avant de créer un avatar.",
        "de": "Laden Sie vor dem Erstellen eines Avatars ein Einwilligungsvideo hoch oder nehmen Sie es auf.",
    },
    "CREDIT_PACK_NOT_FOUND": {
        "fr": "Le pack de crédits est introuvable.",
        "de": "Das Guthabenpaket wurde nicht gefunden.",
    },
    "CSRF_TOKEN_MISSING": {
        "fr": "Le jeton de sécurité est manquant.",
        "de": "Das Sicherheitstoken fehlt.",
    },
    "DATASET_NOT_FOUND": {
        "fr": "Le jeu de données est introuvable.",
        "de": "Der Datensatz wurde nicht gefunden.",
    },
    "DATASET_NOT_VALID": {
        "fr": "Le jeu de données doit être validé avant de créer un avatar.",
        "de": "Der Datensatz muss validiert sein, bevor ein Avatar erstellt wird.",
    },
    "EMAIL_ALREADY_REGISTERED": {
        "fr": "Un compte existe déjà avec cette adresse e-mail.",
        "de": "Mit dieser E-Mail-Adresse existiert bereits ein Konto.",
    },
    "EMAIL_DELIVERY_FAILED": {
        "fr": "L'envoi de l'e-mail est temporairement indisponible.",
        "de": "Der E-Mail-Versand ist vorübergehend nicht verfügbar.",
    },
    "EMAIL_DELIVERY_NOT_CONFIGURED": {
        "fr": "L'envoi d'e-mails n'est pas configuré.",
        "de": "Der E-Mail-Versand ist nicht konfiguriert.",
    },
    "EMAIL_PROVIDER_UNSUPPORTED": {
        "fr": "Le fournisseur d'e-mail configuré n'est pas pris en charge.",
        "de": "Der konfigurierte E-Mail-Anbieter wird nicht unterstützt.",
    },
    "EMAIL_VERIFICATION_REQUIRED": {
        "fr": "Vérifiez votre adresse e-mail avant d'utiliser cette fonctionnalité.",
        "de": "Bestätigen Sie Ihre E-Mail-Adresse, bevor Sie diese Funktion nutzen.",
    },
    "INSUFFICIENT_CREDITS": {
        "fr": "Vous n'avez pas assez de crédits pour cette action.",
        "de": "Sie haben nicht genügend Guthaben für diese Aktion.",
    },
    "INVALID_API_KEY": {
        "fr": "La clé API est invalide.",
        "de": "Der API-Schlüssel ist ungültig.",
    },
    "INVALID_CREDENTIALS": {
        "fr": "Adresse e-mail ou mot de passe invalide.",
        "de": "Ungültige E-Mail-Adresse oder ungültiges Passwort.",
    },
    "INVALID_EMAIL_VERIFICATION_TOKEN": {
        "fr": "Le lien de vérification e-mail est invalide ou expiré.",
        "de": "Der E-Mail-Bestätigungslink ist ungültig oder abgelaufen.",
    },
    "INVALID_PASSWORD_RESET_TOKEN": {
        "fr": "Le lien de réinitialisation du mot de passe est invalide ou expiré.",
        "de": "Der Link zum Zurücksetzen des Passworts ist ungültig oder abgelaufen.",
    },
    "INVALID_REFRESH_TOKEN": {
        "fr": "La session est invalide ou expirée.",
        "de": "Die Sitzung ist ungültig oder abgelaufen.",
    },
    "PLAN_LIMIT_EXCEEDED": {
        "fr": "Votre offre a atteint sa limite.",
        "de": "Ihr Tarif hat sein Limit erreicht.",
    },
    "RATE_LIMIT_EXCEEDED": {
        "fr": "Trop de requêtes. Ralentissez puis réessayez.",
        "de": "Zu viele Anfragen. Bitte verlangsamen Sie die Nutzung und versuchen Sie es erneut.",
    },
    "RESOURCE_FORBIDDEN": {
        "fr": "Vous n'avez pas accès à cette ressource.",
        "de": "Sie haben keinen Zugriff auf diese Ressource.",
    },
    "STRIPE_REQUEST_FAILED": {
        "fr": "La requête Stripe a échoué.",
        "de": "Die Stripe-Anfrage ist fehlgeschlagen.",
    },
    "TEAM_FORBIDDEN": {
        "fr": "Vous n'avez pas l'autorisation pour cette équipe.",
        "de": "Sie haben keine Berechtigung für dieses Team.",
    },
    "TEAM_USER_NOT_FOUND": {
        "fr": "L'utilisateur doit créer un compte avant d'être ajouté à une équipe.",
        "de": "Der Benutzer muss sich registrieren, bevor er einem Team hinzugefügt werden kann.",
    },
    "UNAUTHORIZED": {
        "fr": "Authentification requise.",
        "de": "Authentifizierung erforderlich.",
    },
    "VIDEO_NOT_FOUND": {
        "fr": "La vidéo est introuvable.",
        "de": "Das Video wurde nicht gefunden.",
    },
    "VIDEO_NOT_READY": {
        "fr": "La vidéo n'est pas encore prête au téléchargement.",
        "de": "Das Video ist noch nicht zum Herunterladen bereit.",
    },
    "WEAK_PASSWORD": {
        "fr": "Choisissez un mot de passe plus fort.",
        "de": "Wählen Sie ein stärkeres Passwort.",
    },
}


EMAIL_MESSAGES = {
    "email_verification": {
        "en": {
            "subject": "Verify your ItsMe email",
            "heading": "Verify your email",
            "intro": "Confirm this email address before using paid or provider-heavy ItsMe features.",
            "button": "Verify email",
            "note": "This link expires soon and can only be used once.",
            "text": "Verify your ItsMe email address by opening this link:",
        },
        "fr": {
            "subject": "Vérifiez votre e-mail ItsMe",
            "heading": "Vérifiez votre e-mail",
            "intro": "Confirmez cette adresse e-mail avant d'utiliser les fonctionnalités payantes ou les fournisseurs IA.",
            "button": "Vérifier l'e-mail",
            "note": "Ce lien expire bientôt et ne peut être utilisé qu'une seule fois.",
            "text": "Vérifiez votre adresse e-mail ItsMe en ouvrant ce lien :",
        },
        "de": {
            "subject": "Bestätigen Sie Ihre ItsMe-E-Mail",
            "heading": "E-Mail bestätigen",
            "intro": "Bestätigen Sie diese E-Mail-Adresse, bevor Sie kostenpflichtige oder anbieterintensive ItsMe-Funktionen nutzen.",
            "button": "E-Mail bestätigen",
            "note": "Dieser Link läuft bald ab und kann nur einmal verwendet werden.",
            "text": "Bestätigen Sie Ihre ItsMe-E-Mail-Adresse über diesen Link:",
        },
    },
    "password_reset": {
        "en": {
            "subject": "Reset your ItsMe password",
            "heading": "Reset your password",
            "intro": "Use this single-use link to choose a new ItsMe password.",
            "button": "Reset password",
            "note": "This link expires soon and can only be used once. If you did not request this, ignore this email.",
            "text": "Reset your ItsMe password by opening this link:",
        },
        "fr": {
            "subject": "Réinitialisez votre mot de passe ItsMe",
            "heading": "Réinitialisez votre mot de passe",
            "intro": "Utilisez ce lien à usage unique pour choisir un nouveau mot de passe ItsMe.",
            "button": "Réinitialiser le mot de passe",
            "note": "Ce lien expire bientôt et ne peut être utilisé qu'une seule fois. Si vous n'avez rien demandé, ignorez cet e-mail.",
            "text": "Réinitialisez votre mot de passe ItsMe en ouvrant ce lien :",
        },
        "de": {
            "subject": "Setzen Sie Ihr ItsMe-Passwort zurück",
            "heading": "Passwort zurücksetzen",
            "intro": "Nutzen Sie diesen einmaligen Link, um ein neues ItsMe-Passwort zu wählen.",
            "button": "Passwort zurücksetzen",
            "note": "Dieser Link läuft bald ab und kann nur einmal verwendet werden. Falls Sie dies nicht angefordert haben, ignorieren Sie diese E-Mail.",
            "text": "Setzen Sie Ihr ItsMe-Passwort über diesen Link zurück:",
        },
    },
}


def normalize_locale(locale: str | None) -> str:
    if not locale:
        return DEFAULT_LOCALE
    short = locale.lower().split("-", 1)[0]
    return short if short in SUPPORTED_LOCALES else DEFAULT_LOCALE


def locale_from_accept_language(header: str | None) -> str:
    if not header:
        return DEFAULT_LOCALE
    for item in header.split(","):
        locale = normalize_locale(item.split(";", 1)[0].strip())
        if locale in SUPPORTED_LOCALES:
            return locale
    return DEFAULT_LOCALE


def translate_error(code: str, fallback: str, locale: str | None) -> str:
    normalized = normalize_locale(locale)
    if normalized == DEFAULT_LOCALE:
        return fallback
    return ERROR_MESSAGES.get(code, {}).get(normalized, fallback)


def email_copy(template: str, locale: str | None) -> dict[str, str]:
    normalized = normalize_locale(locale)
    return EMAIL_MESSAGES[template].get(normalized, EMAIL_MESSAGES[template][DEFAULT_LOCALE])
