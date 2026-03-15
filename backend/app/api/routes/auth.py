from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.services.broker.kite_service import kite_service
from app.models.user import User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/kite/login")
async def kite_login():
    """Redirect to Kite Connect login page."""
    return RedirectResponse(url=kite_service.get_login_url())


@router.get("/kite/callback")
async def kite_callback(request_token: str, db: AsyncSession = Depends(get_db)):
    """Handle Kite OAuth callback."""
    try:
        session_data = kite_service.generate_session(request_token)
        access_token = session_data["access_token"]

        # Upsert user
        result = await db.execute(
            select(User).where(User.email == "default@aitrade.local")
        )
        user = result.scalar_one_or_none()

        if not user:
            user = User(
                email="default@aitrade.local",
                broker="zerodha",
                kite_access_token=access_token,
                kite_request_token=request_token,
            )
            db.add(user)
        else:
            user.kite_access_token = access_token
            user.kite_request_token = request_token

        await db.commit()
        # Redirect to frontend dashboard after successful auth
        return RedirectResponse(url="http://localhost:5173/?auth=success")

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/kite/token")
async def set_token_manually(request_token: str, db: AsyncSession = Depends(get_db)):
    """Manually set request token for local dev (paste from URL bar after Kite login)."""
    try:
        session_data = kite_service.generate_session(request_token)
        access_token = session_data["access_token"]

        result = await db.execute(
            select(User).where(User.email == "default@aitrade.local")
        )
        user = result.scalar_one_or_none()

        if not user:
            user = User(
                email="default@aitrade.local",
                broker="zerodha",
                kite_access_token=access_token,
                kite_request_token=request_token,
            )
            db.add(user)
        else:
            user.kite_access_token = access_token
            user.kite_request_token = request_token

        await db.commit()
        return {"status": "authenticated", "access_token": access_token}

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/status")
async def auth_status():
    """Check broker authentication status."""
    return {
        "authenticated": kite_service.access_token is not None,
        "broker": "zerodha",
    }
