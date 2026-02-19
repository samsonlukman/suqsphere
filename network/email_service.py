"""
Email Service Module for Suqsphere
Handles sending HTML emails using templates
"""
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from django.utils.html import strip_tags
from django.db.models import Q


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

    @staticmethod
    def send_payment_success_admin_notification(order):
        """
        Send email to all admin users (is_staff or is_superuser) when a payment is successful.
        Includes seller name(s), buyer name, product name(s), product URL(s), price(s), location, etc.
        """
        from network.models import User

        admin_users = User.objects.filter(
            Q(is_staff=True) | Q(is_superuser=True),
            is_active=True,
        ).exclude(email__isnull=True).exclude(email='').distinct()
        admin_emails = [u.email for u in admin_users]
        if not admin_emails:
            return 0

        buyer = order.buyer
        buyer_name = (buyer.get_full_name() or buyer.username) if buyer else 'Unknown'
        buyer_email = getattr(buyer, 'email', None) or 'N/A'
        buyer_phone = getattr(buyer, 'phone_number', None) or 'N/A'

        lines = [
            ('Order ID', str(order.id)),
            ('Buyer', buyer_name),
            ('Buyer Email', buyer_email),
            ('Buyer Phone', buyer_phone),
            ('Total Amount', f"₦{order.total_amount:,.2f}" if order.total_amount else 'N/A'),
            ('Transaction ID', order.transaction_id or 'N/A'),
            ('Tx Ref', order.flutterwave_tx_ref or 'N/A'),
        ]

        items = order.items.select_related('product', 'seller').all()
        for i, oi in enumerate(items, 1):
            prod = oi.product
            seller = oi.seller
            seller_name = (seller.get_full_name() or getattr(seller, 'username', 'Unknown')) if seller else 'Unknown'
            prod_name = prod.title if prod else 'Deleted Product'
            prod_id = prod.id if prod else 'N/A'
            location = 'N/A'
            if prod:
                loc_parts = [x for x in [getattr(prod, 'city', None), getattr(prod, 'state', None), getattr(prod, 'country', None)] if x]
                location = ', '.join(loc_parts) if loc_parts else 'N/A'
            product_url = f"Product ID: {prod_id}"  # App deep link could be added if you have a base URL
            lines.append((f'Item {i} - Product', prod_name))
            lines.append((f'Item {i} - Product URL/ID', product_url))
            lines.append((f'Item {i} - Seller', seller_name))
            lines.append((f'Item {i} - Price', f"₦{oi.price_at_purchase * oi.quantity:,.2f} (qty {oi.quantity})"))
            lines.append((f'Item {i} - Location', location))

        additional_details = dict(lines)
        template_context = {
            'message': 'A payment was successfully completed. Please contact the buyer for delivery arrangement.',
            'additional_details': additional_details,
            'site_name': 'Suqsphere',
        }
        return EmailService.send_html_email(
            subject=f"Payment Successful – Order #{order.id} – {buyer_name}",
            template_name='emails/admin_notification.html',
            context=template_context,
            recipient_list=admin_emails,
        )
    
    @staticmethod
    def send_gig_completion_admin_notification(gig):
        """
        Send email notification to all admin users when a gig is marked as completed
        
        Args:
            gig: Gig instance that was completed
        """
        from network.models import User
        
        # Get all admin users (is_staff=True or is_superuser=True)
        admin_users = User.objects.filter(
            (Q(is_staff=True) | Q(is_superuser=True)),
            is_active=True
        ).distinct()
        
        admin_emails = [admin.email for admin in admin_users if admin.email]
        
        if not admin_emails:
            return 0
        
        # Prepare context data
        currency_symbol = gig.currency.currencyName if gig.currency else 'NGN'
        if currency_symbol == 'NGN':
            currency_symbol = '₦'
        
        template_context = {
            'gig': gig,
            'client': gig.client,
            'freelancer': gig.selected_freelancer,
            'currency_symbol': currency_symbol,
            'site_name': 'Suqsphere',
        }
        
        subject = f"Gig Completed – Manual Review & Payout Required - {gig.title}"
        
        return EmailService.send_html_email(
            subject=subject,
            template_name='emails/gig_completion_admin.html',
            context=template_context,
            recipient_list=admin_emails,
        )
    
    @staticmethod
    def send_html_email_with_reply_to(subject, template_name, context, recipient_list, reply_to_email, from_email=None):
        """
        Send an HTML email with Reply-To header set
        
        Args:
            subject: Email subject line
            template_name: Path to the HTML template
            context: Dictionary of context variables for the template
            recipient_list: List of recipient email addresses
            reply_to_email: Email address to set as Reply-To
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
            body=text_content,
            from_email=from_email,
            to=recipient_list,
            reply_to=[reply_to_email],  # Set Reply-To header
        )
        
        # Attach HTML version
        msg.attach_alternative(html_content, "text/html")
        
        # Send email
        return msg.send()
    
    @staticmethod
    def send_gig_report_email(gig, reporter, report_message, recipient_email):
        """
        Send gig report email to support
        
        Args:
            gig: Gig instance being reported
            reporter: User who is reporting
            report_message: The report message/reason
            recipient_email: Support email address
        """
        template_context = {
            'gig': gig,
            'reporter': reporter,
            'report_message': report_message,
            'site_name': 'Suqsphere',
        }
        
        subject = f"Gig Report - {gig.title} (Gig ID: {gig.id})"
        
        return EmailService.send_html_email_with_reply_to(
            subject=subject,
            template_name='emails/gig_report.html',
            context=template_context,
            recipient_list=[recipient_email],
            reply_to_email=reporter.email,
        )
    
    @staticmethod
    def send_gig_dispute_email(dispute, gig, recipient_email):
        """
        Send gig dispute email to support
        
        Args:
            dispute: GigDispute instance
            gig: Gig instance
            recipient_email: Support email address
        """
        template_context = {
            'dispute': dispute,
            'gig': gig,
            'complainant': dispute.complainant,
            'site_name': 'Suqsphere',
        }
        
        subject = f"Gig Dispute - {gig.title} (Gig ID: {gig.id}, Dispute ID: {dispute.id})"
        
        return EmailService.send_html_email_with_reply_to(
            subject=subject,
            template_name='emails/gig_dispute.html',
            context=template_context,
            recipient_list=[recipient_email],
            reply_to_email=dispute.complainant.email,
        )
    
    @staticmethod
    def send_bug_report_email(description, reporter, reporter_email, reporter_username, screen_name, device_info, screenshot, recipient_email):
        """
        Send bug report email to support
        
        Args:
            description: Bug description
            reporter: User who is reporting the bug
            reporter_email: Reporter's email address
            reporter_username: Reporter's username
            screen_name: Current screen/route name
            device_info: Dictionary containing device information
            screenshot: File object for screenshot (optional)
            recipient_email: Support email address
        """
        template_context = {
            'description': description,
            'reporter': reporter,
            'reporter_email': reporter_email,
            'reporter_username': reporter_username,
            'screen_name': screen_name,
            'device_info': device_info,
            'site_name': 'Suqsphere',
        }
        
        subject = f"Bug Report - {screen_name}"
        
        # Create email message
        from_email = settings.DEFAULT_FROM_EMAIL
        
        # Render HTML template
        html_content = render_to_string('emails/bug_report.html', template_context)
        
        # Create plain text version
        text_content = strip_tags(html_content)
        
        # Create email message
        msg = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=from_email,
            to=[recipient_email],
            reply_to=[reporter_email] if reporter_email else None,
        )
        
        # Attach HTML version
        msg.attach_alternative(html_content, "text/html")
        
        # Attach screenshot if provided
        if screenshot:
            try:
                screenshot_file = screenshot.read()
                screenshot_name = getattr(screenshot, 'name', None) or 'bug-screenshot.jpg'
                screenshot_content_type = getattr(screenshot, 'content_type', None) or 'image/jpeg'
                msg.attach(
                    screenshot_name,
                    screenshot_file,
                    screenshot_content_type
                )
            except Exception as e:
                # If attachment fails, continue without screenshot
                print(f"Warning: Failed to attach screenshot to bug report email: {e}")
        
        # Send email
        return msg.send()


def send_artisan_request_email(artisan_email, client_name, client_phone, client_email, skill_name, state, city, request_id):
    """Notify an artisan that a client needs their skill in their area."""
    if not artisan_email:
        return
    context = {
        'client_name': client_name,
        'client_phone': client_phone,
        'client_email': client_email,
        'skill_name': skill_name,
        'state': state,
        'city': city,
        'request_id': request_id,
    }
    return EmailService.send_html_email(
        subject=f"New {skill_name} request in {city}, {state}",
        template_name='emails/artisan_request.html',
        context=context,
        recipient_list=[artisan_email],
    )


def send_artisan_application_email(client_email, client_name, artisan_name, skill_name, state, city, request_id):
    """Notify the client that an artisan applied to their request."""
    if not client_email:
        return
    context = {
        'client_name': client_name,
        'artisan_name': artisan_name,
        'skill_name': skill_name,
        'state': state,
        'city': city,
        'request_id': request_id,
        'site_name': 'Suqsphere',
    }
    return EmailService.send_html_email(
        subject=f"{artisan_name} applied to your {skill_name} request in {city}, {state}",
        template_name='emails/artisan_application.html',
        context=context,
        recipient_list=[client_email],
    )
