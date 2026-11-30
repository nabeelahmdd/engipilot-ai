"""Google login and explicit, password-confirmed account linking."""

from dataclasses import dataclass, field

from cryptography.fernet import Fernet
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from engipilot_ai.core.config import get_settings
from engipilot_ai.modules.identity.features import require_google
from engipilot_ai.modules.identity.models.auth_session import AuthSession
from engipilot_ai.modules.identity.models.social import SocialIdentity
from engipilot_ai.modules.identity.models.user import User
from engipilot_ai.modules.identity.passwords import (
    MAX_PASSWORD_LENGTH,
    verify_password_async,
)
from engipilot_ai.modules.identity.repository import IdentityRepository
from engipilot_ai.modules.identity.services.authentication import (
    AuthenticationService,
)
from engipilot_ai.modules.identity.services.sessions import (
    SessionResult,
    SessionService,
)
from engipilot_ai.modules.identity.social.google import (
    GoogleIdentity,
    InvalidGoogleIdentity,
)
from engipilot_ai.modules.identity.social.google_transport import (
    authorization_url,
    exchange_google_code,
)
from engipilot_ai.modules.identity.social.transactions import (
    consume_transaction,
    start_transaction,
)
from engipilot_ai.modules.identity.tokens import AccessClaims, utcnow


@dataclass(frozen=True, slots=True)
class GoogleConfig:
    client_id: str
    client_secret: str = field(repr=False)
    redirect_uri: str
    cipher: Fernet = field(repr=False)


@dataclass(frozen=True, slots=True)
class GoogleStart:
    url: str = field(repr=False)
    browser_secret: str = field(repr=False)


def config() -> GoogleConfig:
    require_google()
    settings = get_settings()
    settings.validate_google_runtime()
    assert settings.google_client_id is not None
    assert settings.google_client_secret is not None
    assert settings.google_redirect_uri is not None
    assert settings.oauth_state_key is not None
    return GoogleConfig(
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret.get_secret_value(),
        redirect_uri=settings.google_redirect_uri,
        cipher=Fernet(settings.oauth_state_key.get_secret_value().encode("ascii")),
    )


def link_binding(claims: AccessClaims) -> str:
    return f"link:{claims.user_uuid}:{claims.session_uuid}:{claims.auth_version}"


async def begin_google(session: AsyncSession, *, binding: str = "login") -> GoogleStart:
    cfg = config()
    started = await start_transaction(
        session, provider="google", cipher=cfg.cipher, binding=binding
    )
    return GoogleStart(
        url=authorization_url(
            client_id=cfg.client_id,
            redirect_uri=cfg.redirect_uri,
            proof=started.proof,
        ),
        browser_secret=started.browser_secret,
    )


async def exchange(
    session: AsyncSession,
    *,
    state: str,
    browser_secret: str,
    code: str,
    binding: str,
) -> GoogleIdentity:
    cfg = config()
    proof = await consume_transaction(
        session,
        provider="google",
        state=state,
        browser_secret=browser_secret,
        cipher=cfg.cipher,
        binding=binding,
    )
    return await exchange_google_code(
        code=code,
        verifier=proof.verifier,
        nonce_digest=proof.nonce_digest,
        client_id=cfg.client_id,
        client_secret=cfg.client_secret,
        redirect_uri=cfg.redirect_uri,
    )


async def google_login(
    session: AsyncSession, *, state: str, browser_secret: str, code: str
) -> SessionResult:
    identity = await exchange(
        session, state=state, browser_secret=browser_secret, code=code, binding="login"
    )
    async with session.begin():
        lookup = select(SocialIdentity).where(
            SocialIdentity.provider == "google",
            SocialIdentity.subject == identity.subject,
        )
        linked = await session.scalar(lookup)
        if linked is None:
            raise InvalidGoogleIdentity()
        user = await IdentityRepository.get_user_by_id_for_update(
            session, user_id=linked.user_id
        )
        current = await session.scalar(lookup.execution_options(populate_existing=True))
        if current is None or user is None or current.user_id != user.id:
            raise InvalidGoogleIdentity()
        if not user.is_active or not user.is_email_verified or user.is_staff:
            raise InvalidGoogleIdentity()
        result = await SessionService.issue_for_authenticated_user(
            session, user=user, client_type="browser"
        )
    return result


async def begin_link(
    session: AsyncSession, *, claims: AccessClaims, password: str
) -> GoogleStart:
    require_google()
    if not 1 <= len(password) <= MAX_PASSWORD_LENGTH:
        raise InvalidGoogleIdentity()
    async with session.begin():
        user = await AuthenticationService.require_authenticated_user(session, claims)
        stored = user.password_hash
        if not user.is_email_verified or user.is_staff:
            raise InvalidGoogleIdentity()
    if stored is None or not await verify_password_async(password, stored):
        raise InvalidGoogleIdentity()
    # The bound auth version is rechecked at completion; password rotation
    # invalidates this authorization even if the change races this start.
    return await begin_google(session, binding=link_binding(claims))


async def locked_link_user(session: AsyncSession, claims: AccessClaims) -> User:
    user = await AuthenticationService.require_authenticated_user(session, claims)
    current = await IdentityRepository.get_user_by_id_for_update(
        session, user_id=user.id
    )
    device = await session.scalar(
        select(AuthSession)
        .where(AuthSession.uuid == claims.session_uuid)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if (
        current is None
        or current.uuid != claims.user_uuid
        or current.auth_version != claims.auth_version
        or not current.is_active
        or not current.is_email_verified
        or current.is_staff
        or device is None
        or device.user_id != current.id
        or device.revoked_at is not None
        or device.expires_at <= utcnow()
    ):
        raise InvalidGoogleIdentity()
    return current


async def finish_link(
    session: AsyncSession,
    *,
    claims: AccessClaims,
    state: str,
    browser_secret: str,
    code: str,
) -> None:
    identity = await exchange(
        session,
        state=state,
        browser_secret=browser_secret,
        code=code,
        binding=link_binding(claims),
    )
    try:
        async with session.begin():
            user = await locked_link_user(session, claims)
            # Email equality is an additional restriction, not ownership proof.
            if user.email is None or user.email.lower() != identity.email.lower():
                raise InvalidGoogleIdentity()
            session.add(
                SocialIdentity(
                    user_id=user.id, provider="google", subject=identity.subject
                )
            )
            await session.flush()
    except IntegrityError as exc:
        raise InvalidGoogleIdentity() from exc
