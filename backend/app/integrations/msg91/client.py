import logging
from typing import Any, Dict, Optional
import httpx

from app.core.config import settings

logger = logging.getLogger("app.integrations.msg91")


class MSG91Client:
    """Client for MSG91 API communications (OTP, token verification)."""

    def __init__(self, auth_key: Optional[str] = None):
        self.auth_key = auth_key or settings.MSG91_AUTH_KEY
        # self.verify_url = "https://control.msg91.com/api/v5/widget/verifyAccessToken"
        self.verify_url = settings.MSG91_VERIFY_URL
        self.timeout = 10.0

    async def verify_access_token(self, access_token: str) -> Optional[Dict[str, Any]]:
        """Verify MSG91 widget access token against MSG91 API."""
        payload = {
            "authkey": self.auth_key,
            "access-token": access_token,
        }
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self.verify_url,
                    json=payload,
                    headers=headers,
                )

            if response.status_code != 200:
                logger.warning("MSG91 token verification failed with status: %d", response.status_code)
                return None

            return response.json()
        except (httpx.RequestError, httpx.TimeoutException) as exc:
            logger.error("Network or timeout error contacting MSG91: %s", exc)
            return None
        except Exception as exc:
            logger.error("Unexpected error verifying MSG91 token: %s", exc)
            return None


msg91_client = MSG91Client()
