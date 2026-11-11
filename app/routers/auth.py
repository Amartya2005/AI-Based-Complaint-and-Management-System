from fastapi import APIRouter, Depends, Request, Response
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.auth.dependencies import oauth2_scheme
from app.auth.jwt_handler import blacklist_token, create_access_token, decode_token
from app.config import get_settings
from app.dependencies import get_db
from app.rate_limiter import limiter
from app.schemas.token import Token
from app.services.user_service import authenticate_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=Token, summary="Login and receive a JWT token")
@limiter.limit(get_settings().RATE_LIMIT_AUTH)
def login(
    request: Request,
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """
    Authenticate with email (username field) + password.
    Returns a Bearer JWT token with role, user_id, and college_id embedded.
    """
    user = authenticate_user(db, email=form_data.username, password=form_data.password)
    token_data = {
        "sub": str(user.id),
        "role": user.role.value,
        "college_id": user.college_id,
    }
    access_token = create_access_token(data=token_data)
    return Token(access_token=access_token)


@router.post("/logout", status_code=204, summary="Revoke the current JWT")
def logout(token: str = Depends(oauth2_scheme)):
    """Blacklist the presented token so it can no longer be used."""
    payload = decode_token(token)
    blacklist_token(payload.get("jti"), payload.get("exp"))
    return Response(status_code=204)
