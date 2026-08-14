"""WhatsApp webhook endpoint for Pizza Flow."""

from fastapi import APIRouter, Request, HTTPException
import hmac
import hashlib
import json

from app.core.config import get_settings

settings = get_settings()
router = APIRouter()


def verify_webhook_signature(payload: bytes, signature: str) -> bool:
    """Verify Meta webhook signature using APP_SECRET."""
    if not signature:
        return False
    
    secret = settings.META_APP_SECRET.encode("utf-8") if settings.META_APP_SECRET else b""
    if not secret:
        return False
    
    # Meta sends signature as sha256=hex_hmac
    mac = hmac.new(secret, payload, hashlib.sha256)
    expected = "sha256=" + mac.hexdigest()
    return hmac.compare_digest(expected, signature)


@router.post("/webhook/whatsapp")
async def whatsapp_webhook(request: Request):
    """Handle Meta WhatsApp webhook POST.
    
    - Verify signature using META_APP_SECRET
    - Parse: text, voice, location, button replies
    - Immediately return 200 OK to Meta
    - Queue to Celery: process_whatsapp_message.delay(payload)
    """
    payload = await request.body()
    signature = request.headers.get("X-Hub-Signature-256", "")
    
    # Verify signature
    if not verify_webhook_signature(payload, signature):
        raise HTTPException(status_code=400, detail="Invalid webhook signature")
    
    # Parse the webhook payload
    try:
        webhook_data = json.loads(payload)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")
    
    # Extract message data
    message_data = extract_message_data(webhook_data)
    
    # Queue for processing via Celery
    # TODO: Uncomment when Celery is configured
    # from tasks import process_whatsapp_message
    # process_whatsapp_message.delay(message_data)
    
    # Return 200 OK immediately to Meta
    return {"status": "ok"}


def extract_message_data(webhook_data: dict) -> dict:
    """Extract relevant message data from webhook payload."""
    entry = webhook_data.get("entry", [])
    if not entry:
        return {}
    
    changes = entry[0].get("changes", [])
    if not changes:
        return {}
    
    value = changes[0].get("value", {})
    contacts = value.get("contacts", [])
    messages = value.get("messages", [])
    
    if not messages:
        return {}
    
    message = messages[0]
    wa_id = value.get("contacts", [{}])[0].get("wa_id", "") if contacts else ""
    
    msg_type = message.get("type", "text")
    
    extracted = {
        "wa_id": wa_id,
        "message_type": msg_type,
        "timestamp": message.get("timestamp"),
    }
    
    if msg_type == "text":
        extracted["text"] = message.get("text", {}).get("body", "")
    elif msg_type == "voice":
        extracted["voice_id"] = message.get("voice", {}).get("id")
        extracted["voice_duration"] = message.get("voice", {}).get("duration")
    elif msg_type == "location":
        extracted["location_lat"] = message.get("location", {}).get("latitude")
        extracted["location_lon"] = message.get("location", {}).get("longitude")
        extracted["location_name"] = message.get("location", {}).get("name", "")
    elif msg_type == "button":
        extracted["button_title"] = message.get("button", {}).get("title", "")
        extracted["button_payload"] = message.get("button", {}).get("payload", "")
    
    return extracted