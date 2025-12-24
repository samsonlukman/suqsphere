"""
Email Service Module for Suqsphere
Handles sending HTML emails using templates
"""
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from django.utils.html import strip_tags


class EmailService:
    """
    Service class for sending HTML emails with proper templates
    """
    
    @staticmethod
    def send_html_email(subject, template_name, context, recipient_list, from_email=None):
        """
        Send an HTML email using a template
        
        Args:
            subject: Email subject line
            template_name: Path to the HTML template (e.g., 'emails/verification.html')
            context: Dictionary of context variables for the template
            recipient_list: List of recipient email addresses
            from_email: Sender email (defaults to settings.DEFAULT_FROM_EMAIL)
        
        Returns:
            Number of emails sent
        """
        from_email = from_email or settings.DEFAULT_FROM_EMAIL
        
        # Render HTML template
        html_content = render_to_string(template_name, context)
        
        # Create plain text version (strip HTML tags)
        text_content = strip_tags(html_content)
        
        # Create email message
        msg = EmailMultiAlternatives(
            subject=subject,
            body=text_content,  # Plain text fallback
            from_email=from_email,
            to=recipient_list,
        )
        
        # Attach HTML version
        msg.attach_alternative(html_content, "text/html")
        
        # Send email
        return msg.send()
    
    @staticmethod
    def send_verification_email(user, verification_url):
        """
        Send email verification email to user
        
        Args:
            user: User object
            verification_url: URL for email verification
        """
        context = {
            'username': user.username,
            'verification_url': verification_url,
            'site_name': 'Suqsphere',
            'support_email': 'support@suqsphere.com',
        }
        
        return EmailService.send_html_email(
            subject="Verify your Suqsphere Account",
            template_name='emails/verification.html',
            context=context,
            recipient_list=[user.email],
        )
    
    @staticmethod
    def send_password_reset_email(user, reset_url):
        """
        Send password reset email to user
        
        Args:
            user: User object
            reset_url: URL for password reset
        """
        context = {
            'username': user.username,
            'reset_url': reset_url,
            'site_name': 'Suqsphere',
            'support_email': 'support@suqsphere.com',
        }
        
        return EmailService.send_html_email(
            subject="Password Reset Request - Suqsphere",
            template_name='emails/password_reset.html',
            context=context,
            recipient_list=[user.email],
        )
    
    @staticmethod
    def send_welcome_email(user):
        """
        Send welcome email to newly registered user
        
        Args:
            user: User object
        """
        context = {
            'username': user.username,
            'site_name': 'Suqsphere',
            'support_email': 'support@suqsphere.com',
        }
        
        return EmailService.send_html_email(
            subject="Welcome to Suqsphere!",
            template_name='emails/welcome.html',
            context=context,
            recipient_list=[user.email],
        )
    
    @staticmethod
    def send_admin_notification(subject, message, additional_details=None):
        """
        Send notification email to superusers
        
        Args:
            subject: Email subject
            message: Main message content
            additional_details: Dictionary of additional details to display (optional)
        """
        from network.models import User
        
        superusers = User.objects.filter(is_superuser=True, is_active=True)
        superuser_emails = [su.email for su in superusers if su.email]
        
        if not superuser_emails:
            return 0
        
        template_context = {
            'message': message,
            'additional_details': additional_details,
            'site_name': 'Suqsphere',
        }
        
        return EmailService.send_html_email(
            subject=subject,
            template_name='emails/admin_notification.html',
            context=template_context,
            recipient_list=superuser_emails,
        )

