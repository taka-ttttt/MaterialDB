from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException, status

from materialdb.api.core.config import get_settings

ADMIN_GROUP = "material-db-admin"
VIEWER_GROUP = "material-db-viewer"


@dataclass(frozen=True)
class AuthenticatedUser:
    username: str
    groups: tuple[str, ...]

    @property
    def is_admin(self) -> bool:
        return ADMIN_GROUP in self.groups

    @property
    def can_view(self) -> bool:
        return self.is_admin or VIEWER_GROUP in self.groups


def get_current_user(
    x_dev_user: str | None = Header(default=None, alias="X-Dev-User"),
    x_dev_groups: str | None = Header(default=None, alias="X-Dev-Groups"),
) -> AuthenticatedUser:
    """Resolve the current user.

    Local development uses explicit headers. The non-mock branch is intentionally
    not implemented yet so Cognito can be added without changing routers.
    """
    settings = get_settings()
    if settings.auth_mode != "mock":
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Cognito authentication is not implemented yet",
        )

    groups = tuple(
        group.strip() for group in (x_dev_groups or VIEWER_GROUP).split(",") if group.strip()
    )
    return AuthenticatedUser(username=x_dev_user or "local-viewer", groups=groups)


def require_viewer(user: AuthenticatedUser = Depends(get_current_user)) -> AuthenticatedUser:
    if not user.can_view:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Viewer permission required",
        )
    return user


def require_admin(user: AuthenticatedUser = Depends(get_current_user)) -> AuthenticatedUser:
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin permission required",
        )
    return user
