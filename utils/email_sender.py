
import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from dotenv import load_dotenv

load_dotenv()  # Load environment variables

def send_demo_confirmation_email(recipient_email, recipient_name):
    """
    Send a confirmation email to users who request a demo.
    
    Args:
        recipient_email: Email address of the recipient
        recipient_name: Name of the recipient
    
    Returns:
        Boolean indicating success or failure
    """
    sender_email = os.getenv("EMAIL_SENDER")
    smtp_password = os.getenv("EMAIL_PASSWORD")
    
    # HTML content for the email
    html_content = f"""<!DOCTYPE html>
<html>
  <head>
    <meta charset="UTF-8" />
    <title>AI Interview Assistant — Demo Confirmation</title>
    <style>
      body {{
        font-family: "Helvetica Neue", sans-serif;
        color: #222;
        background-color: #f9f9f9;
        padding: 40px;
      }}
      .container {{
        max-width: 600px;
        background: white;
        padding: 30px;
        border-radius: 8px;
        box-shadow: 0 3px 8px rgba(0, 0, 0, 0.05);
        margin: auto;
      }}
      h1 {{
        color: #111;
      }}
      a.button {{
        display: inline-block;
        padding: 12px 24px;
        background-color: #000;
        color: white;
        border-radius: 6px;
        text-decoration: none;
        margin-top: 20px;
      }}
      .footer {{
        margin-top: 40px;
        font-size: 12px;
        color: #888;
      }}
    </style>
  </head>
  <body>
    <div class="container">
      <h1>You're in! 🎉</h1>
      <p>Hello {recipient_name},</p>
      <p>I have received your request for a demo of <strong>AI Interview Assistant</strong>. I'm definitely contacting you to demonstrate soon!</p>
      <p>This tool helps you or your users prepare for interviews through real-time conversation with an AI assistant — powered by GPT-4o + Whisper.</p>
      <p>I'll personally follow up with a short live walkthrough — or you can try a quick self-guided demo anytime.</p>

      <a class="button" href="https://arianawaltz.live" target="_blank">Visit the Demo Page</a>

      <p style="margin-top: 30px;">If you have any questions or want to schedule a Zoom — just reply to this email or connect with me on Telegram: <strong>@alan4ique</strong></p>

      <div class="footer">
        Built by Alan Negmanov — <a href="https://arianawaltz.live">arianawaltz.live</a>
      </div>
    </div>
  </body>
</html>
"""
    
    # Create message
    msg = MIMEMultipart('alternative')
    msg['From'] = sender_email
    msg['To'] = recipient_email
    msg['Subject'] = "AI Interview Assistant — Demo Request Confirmation"
    
    # Add content
    msg.attach(MIMEText(html_content, 'html'))
    
    # Send the email
    try:
        server = smtplib.SMTP('smtp.zoho.com', 587)
        server.starttls()
        server.login(sender_email, smtp_password)
        server.sendmail(sender_email, recipient_email, msg.as_string())
        server.quit()
        print(f"Confirmation email sent to {recipient_email}")
        return True
    except Exception as e:
        print(f"Failed to send email: {str(e)}")
        return False

def send_admin_notification_email(name, email):
    """
    Send a notification email to admin when a new demo request is received.
    
    Args:
        name: Name of the person requesting demo
        email: Email of the person requesting demo
    
    Returns:
        Boolean indicating success or failure
    """
    sender_email = os.getenv("EMAIL_SENDER")
    admin_email = os.getenv("ADMIN_EMAIL")
    smtp_password = os.getenv("EMAIL_PASSWORD",)
    
    # Content for the email
    html_content = f"""<!DOCTYPE html>
<html>
  <head>
    <meta charset="UTF-8" />
    <title>New Demo Request</title>
    <style>
      body {{
        font-family: "Helvetica Neue", sans-serif;
        color: #222;
      }}
      .container {{
        max-width: 600px;
        margin: auto;
      }}
      h2 {{
        color: #111;
      }}
    </style>
  </head>
  <body>
    <div class="container">
      <h2>New Demo Request Received</h2>
      <p>A new demo request has been submitted with the following details:</p>
      <p><strong>Name:</strong> {name}</p>
      <p><strong>Email:</strong> {email}</p>
      <p>You may want to follow up with this lead soon.</p>
    </div>
  </body>
</html>
"""
    
    # Create message
    msg = MIMEMultipart('alternative')
    msg['From'] = sender_email
    msg['To'] = admin_email
    msg['Subject'] = f"New Demo Request from {name}"
    
    # Add content
    msg.attach(MIMEText(html_content, 'html'))
    
    # Send the email
    try:
        server = smtplib.SMTP('smtp.zoho.com', 587)
        server.starttls()
        server.login(sender_email, smtp_password)
        server.sendmail(sender_email, admin_email, msg.as_string())
        server.quit()
        print(f"Admin notification email sent for demo request from {email}")
        return True
    except Exception as e:
        print(f"Failed to send admin notification email: {str(e)}")
        return False

