from app.core.errors import AppError
from app.models.plan import Plan
from app.models.user import User


ACTIVE_ENTITLEMENT_STATUSES = {"active", "trialing"}
PRO_FEATURE_PLANS = {"pro"}


def ensure_active_entitlement(user: User, feature: str) -> None:
    if user.plan == "free" or user.subscription_status not in ACTIVE_ENTITLEMENT_STATUSES:
        raise AppError(
            "SUBSCRIPTION_REQUIRED",
            f"{feature} requires an active subscription or trial.",
            402,
        )


def ensure_email_verified(user: User, feature: str) -> None:
    if user.email_verified_at is None:
        raise AppError(
            "EMAIL_VERIFICATION_REQUIRED",
            f"Verify your email before using {feature}.",
            403,
        )


def ensure_pro_feature(user: User, feature: str) -> None:
    ensure_active_entitlement(user, feature)
    ensure_email_verified(user, feature)
    if user.plan not in PRO_FEATURE_PLANS:
        raise AppError(
            "PLAN_FEATURE_FORBIDDEN",
            f"{feature} requires the Pro plan.",
            403,
        )


def ensure_plan_allows_avatar(user: User, current_avatar_count: int, plan: Plan | None) -> None:
    ensure_active_entitlement(user, "Avatar creation")
    ensure_email_verified(user, "avatar creation")
    if plan and plan.included_avatar_count is not None and current_avatar_count >= plan.included_avatar_count:
        raise AppError("PLAN_LIMIT_EXCEEDED", "Your plan has reached its avatar limit.", 403)


def ensure_plan_allows_video(user: User, current_video_count: int, plan: Plan | None) -> None:
    ensure_active_entitlement(user, "Video generation")
    ensure_email_verified(user, "video generation")
    if plan and plan.included_video_count is not None and current_video_count >= plan.included_video_count:
        raise AppError("PLAN_LIMIT_EXCEEDED", "Your plan has reached its monthly video limit.", 403)
