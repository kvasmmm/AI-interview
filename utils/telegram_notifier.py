# utils/telegram_notifier.py
import requests
import os
from dotenv import load_dotenv

load_dotenv()

def send_telegram_notification(message):
    """
    Send a notification message to a Telegram chat.
    
    Args:
        message: The message to send
        
    Returns:
        Boolean indicating success or failure
    """
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "HTML"
    }
    
    try:
        response = requests.post(url, data=payload)
        if response.status_code == 200:
            print("Telegram notification sent successfully")
            return True
        else:
            print(f"Failed to send Telegram notification: {response.text}")
            return False
    except Exception as e:
        print(f"Error sending Telegram notification: {str(e)}")
        return False