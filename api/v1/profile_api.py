"""Router for the session user's own profile: /user/photo and /user/password.

Any active user (admin, manager, employee or platform owner) changes only their
own photo and password. It lives apart from user_api because /user is
admin-only, and there is no user id in the path, so nobody can reach someone
else's.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Response, UploadFile

from api.v1.dependencies import CurrentUser, SessionDep, require_plan_feature, start_session
from api.v1.uploads import image_errors, read_image
from schemas.user_schema import PasswordChange, UserResponse
from services import auth_service, profile_service
from services.plan_service import Feature

router = APIRouter(prefix="/user", tags=["user"])


@router.post(
    "/photo/update",
    response_model=UserResponse,
    dependencies=[Depends(require_plan_feature(Feature.IMAGES))],
)
def update_photo(
    session: SessionDep,
    user: CurrentUser,
    file: Annotated[UploadFile, File(description="JPEG, PNG or WebP, up to 2 MB")],
) -> UserResponse:
    """Upload or replace your profile photo (512 px WebP, no metadata)."""
    data = read_image(file)
    with image_errors():
        profile_service.set_photo(session, user, data)
    return UserResponse.model_validate(user)


@router.post("/photo/delete", response_model=UserResponse)
def delete_photo(session: SessionDep, user: CurrentUser) -> UserResponse:
    """Remove your profile photo. Without one it changes nothing."""
    profile_service.remove_photo(session, user)
    return UserResponse.model_validate(user)


@router.post("/password/update", response_model=UserResponse)
def update_password(
    data: PasswordChange, response: Response, session: SessionDep, user: CurrentUser
) -> UserResponse:
    """Change your own password; the current one is required.

    Your sessions on other devices are closed and this one gets a new cookie.
    400 `current_password_invalid`; after too many wrong tries, 429 `login_locked`.
    """
    auth_service.change_own_password(session, user, data.current_password, data.new_password)
    start_session(response, user)
    return UserResponse.model_validate(user)
