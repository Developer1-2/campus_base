import logging
from typing import Optional
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig
from core.config import settings

logger = logging.getLogger(__name__)


def get_mail_config() -> Optional[ConnectionConfig]:
    """Get email configuration if SMTP credentials are provided."""
    if not settings.smtp_user or not settings.smtp_password:
        logger.warning("Email service not configured (missing SMTP credentials)")
        return None
    
    return ConnectionConfig(
        mail_from=settings.smtp_from_email,
        mail_from_name=settings.smtp_from_name,
        mail_password=settings.smtp_password,
        mail_port=settings.smtp_port,
        mail_server=settings.smtp_host,
        mail_starttls=True,
        mail_ssl_tls=False,
        use_credentials=True,
        validate_certs=True,
    )


async def send_seller_approval_email(seller_email: str, seller_name: str) -> bool:
    """
    Send approval email to seller.
    
    Returns:
        True if email sent successfully, False otherwise.
    """
    config = get_mail_config()
    if not config:
        logger.info(f"Email not sent to {seller_email} (SMTP not configured)")
        return False
    
    try:
        dashboard_url = "https://app.campusly.ug/seller-dashboard.html"  # Adjust as needed
        html_body = f"""
        <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <h2 style="color: #023047;">You're verified on Campusly!</h2>
                <p>Hello {seller_name},</p>
                <p>Great news! Your seller account has been approved and is now active. You can now:</p>
                <ul>
                    <li>Create and manage product listings</li>
                    <li>Receive and process orders from customers</li>
                    <li>Manage your wallet and earnings</li>
                </ul>
                <p>
                    <a href="{dashboard_url}" 
                       style="display: inline-block; padding: 10px 20px; background-color: #023047; 
                              color: white; text-decoration: none; border-radius: 5px;">
                        Go to Dashboard
                    </a>
                </p>
                <p>If you have any questions, please reply to this email or contact our support team.</p>
                <p style="margin-top: 30px; color: #666; font-size: 12px;">
                    Best regards,<br>
                    The Campus Base Team
                </p>
            </body>
        </html>
        """
        
        message = MessageSchema(
            subject="You're verified on Campusly",
            recipients=[seller_email],
            html=html_body,
            subtype="html",
        )
        
        fm = FastMail(config)
        await fm.send_message(message)
        logger.info(f"Approval email sent successfully to {seller_email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send approval email to {seller_email}: {str(e)}")
        return False


async def send_seller_rejection_email(seller_email: str, seller_name: str) -> bool:
    """
    Send rejection email to seller.
    
    Returns:
        True if email sent successfully, False otherwise.
    """
    config = get_mail_config()
    if not config:
        logger.info(f"Email not sent to {seller_email} (SMTP not configured)")
        return False
    
    try:
        reapply_url = "https://app.campusly.ug/seller-registration.html"  # Adjust as needed
        html_body = f"""
        <html>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <h2 style="color: #8A2B0B;">Application Status Update</h2>
                <p>Hello {seller_name},</p>
                <p>Thank you for your interest in becoming a seller on Campusly. After careful review of your application, 
                   we are unable to approve it at this time.</p>
                <p>This may be due to various reasons including document verification or other compliance matters. 
                   We appreciate your understanding.</p>
                <p>You are welcome to re-apply with updated information:</p>
                <p>
                    <a href="{reapply_url}" 
                       style="display: inline-block; padding: 10px 20px; background-color: #023047; 
                              color: white; text-decoration: none; border-radius: 5px;">
                        Re-apply Now
                    </a>
                </p>
                <p>If you believe this is an error or have questions, please reply to this email or contact our support team.</p>
                <p style="margin-top: 30px; color: #666; font-size: 12px;">
                    Best regards,<br>
                    The Campus Base Team
                </p>
            </body>
        </html>
        """
        
        message = MessageSchema(
            subject="Your Campusly seller application",
            recipients=[seller_email],
            html=html_body,
            subtype="html",
        )
        
        fm = FastMail(config)
        await fm.send_message(message)
        logger.info(f"Rejection email sent successfully to {seller_email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send rejection email to {seller_email}: {str(e)}")
        return False
