from app.integrations.msg91.client import MSG91Client, msg91_client

async def verify_msg91_access_token(access_token: str):
    return await msg91_client.verify_access_token(access_token)

__all__ = ["MSG91Client", "msg91_client", "verify_msg91_access_token"]
