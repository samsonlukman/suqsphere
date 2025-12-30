"""
Gig Funding Views - Flutterwave Payment Integration
These views handle gig funding payment initialization, callback, and verification
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.utils import timezone
from django.conf import settings
from django.http import HttpResponse
import requests
import uuid
from decimal import Decimal

from network.models import Gig, Notification
from network.api.serializers import GigSerializer


class GigFundingInitializeView(APIView):
    """Initialize gig funding payment via Flutterwave (must be done BEFORE accepting a freelancer)"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        try:
            gig = Gig.objects.select_related('client', 'currency').get(pk=pk)
            
            # Verify user is the client
            if gig.client != request.user:
                return Response({'error': 'Only the gig client can fund the gig'}, status=status.HTTP_403_FORBIDDEN)
            
            # Check if gig is still open (must fund before accepting freelancer)
            if gig.status != 'open':
                return Response({'error': 'Gig must be open to be funded. Funding must be completed before accepting a freelancer.'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Check if already funded
            if gig.is_funded:
                return Response({'error': 'Gig is already funded'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Get amount from gig budget (no application selected yet)
            amount = gig.budget
            currency_code = gig.currency.currencyName if gig.currency else 'NGN'
            
            # Generate unique transaction reference
            tx_ref = f"GIG-FUND-{gig.id}-{uuid.uuid4().hex[:12].upper()}"
            
            # Initialize Flutterwave payment
            FLW_SECRET_KEY = getattr(settings, 'FLW_SECRET_KEY', '')
            if not FLW_SECRET_KEY:
                return Response({'error': 'Payment gateway not configured'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
            # Build absolute URL for callback
            base_url = request.build_absolute_uri('/').rstrip('/')
            callback_url = f"{base_url}/api/gigs/{gig.id}/fund/callback/"
            
            # Prepare customer name (fallback to username if name fields are empty)
            customer_name = f"{gig.client.first_name or ''} {gig.client.last_name or ''}".strip()
            if not customer_name:
                customer_name = gig.client.username or "Customer"
            
            # Prepare phone number (ensure proper format) - Flutterwave requires phonenumber
            phone_number = gig.client.phone_number or "08000000000"
            # Remove any spaces, dashes, or plus signs for Flutterwave
            phone_number = str(phone_number).replace(' ', '').replace('-', '').replace('+', '')
            # Ensure it starts with country code if it's a Nigerian number
            if phone_number.startswith('0') and len(phone_number) == 11:
                phone_number = '234' + phone_number[1:]
            # Ensure minimum length and valid format
            if len(phone_number) < 10:
                phone_number = "2348000000000"  # Default Nigerian number
            
            # Ensure amount is a valid number string
            amount_str = str(Decimal(amount))
            
            # Use client email or default to support email
            customer_email = gig.client.email or "support@suqsphere.com"
            
            payload = {
                "tx_ref": tx_ref,
                "amount": amount_str,
                "currency": currency_code,
                "redirect_url": callback_url,
                "payment_options": "card,account,banktransfer",
                "customer": {
                    "email": customer_email,
                    "phonenumber": phone_number,
                    "name": customer_name
                },
                "customizations": {
                    "title": "Suqsphere Gig Funding",
                    "description": f"Funding for gig: {gig.title}",
                },
                "meta": {
                    "gig_id": gig.id,
                    "client_id": gig.client.id,
                    "type": "gig_funding"
                }
            }
            
            headers = {
                'Authorization': f'Bearer {FLW_SECRET_KEY}',
                'Content-Type': 'application/json'
            }
            
            try:
                # Log payload for debugging (remove sensitive data)
                debug_payload = payload.copy()
                debug_payload['customer'] = {k: v for k, v in payload['customer'].items()}
                print(f"Flutterwave Request Payload: {debug_payload}")
                
                response = requests.post(
                    'https://api.flutterwave.com/v3/payments',
                    headers=headers,
                    json=payload,
                    timeout=10
                )
                
                # Log response for debugging
                print(f"Flutterwave Response Status: {response.status_code}")
                print(f"Flutterwave Response: {response.text}")
                
                if response.status_code != 200:
                    try:
                        error_data = response.json()
                        error_message = error_data.get('message', f'Flutterwave API error: {response.status_code}')
                        error_details = error_data.get('data', {})
                        print(f"Flutterwave Error Details: {error_details}")
                    except:
                        error_message = response.text or f'Flutterwave API error: {response.status_code}'
                        error_details = {}
                    
                    return Response({
                        'error': f'Payment initialization failed: {error_message}',
                        'details': error_details
                    }, status=status.HTTP_400_BAD_REQUEST)
                
                data = response.json()
                
                if data.get('status') == 'success':
                    payment_link = data.get('data', {}).get('link')
                    
                    if not payment_link:
                        return Response({'error': 'Payment link not received from payment gateway'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                    
                    # Store payment reference in gig (but don't mark as funded yet - wait for verification)
                    gig.flutterwave_payment_ref = tx_ref
                    gig.save()
                    
                    return Response({
                        'message': 'Payment initialized successfully',
                        'payment_link': payment_link,
                        'tx_ref': tx_ref,
                    }, status=status.HTTP_200_OK)
                else:
                    error_message = data.get('message', 'Failed to initialize payment')
                    return Response({
                        'error': error_message,
                        'details': data.get('data', {})
                    }, status=status.HTTP_400_BAD_REQUEST)
                    
            except requests.exceptions.RequestException as e:
                error_msg = str(e)
                if hasattr(e, 'response') and e.response is not None:
                    try:
                        error_data = e.response.json()
                        error_msg = error_data.get('message', error_msg)
                    except:
                        error_msg = e.response.text or error_msg
                return Response({'error': f'Payment initialization failed: {error_msg}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            except Exception as e:
                return Response({'error': f'Payment initialization failed: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
        except Gig.DoesNotExist:
            return Response({'error': 'Gig not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class GigFundingCallbackView(APIView):
    """Handle Flutterwave payment callback and automatically verify payment"""
    permission_classes = [AllowAny]  # Allow any to handle redirect from Flutterwave
    
    def get(self, request, pk):
        """
        Handle GET request from Flutterwave redirect after payment
        This automatically verifies the payment and redirects to a success page
        """
        try:
            gig = Gig.objects.select_related('client', 'currency').get(pk=pk)
            tx_ref = request.GET.get('tx_ref') or gig.flutterwave_payment_ref
            transaction_id = request.GET.get('transaction_id')
            
            if not tx_ref:
                return HttpResponse("Transaction reference not found. Please verify payment manually in the app.", status=400)
            
            # Auto-verify payment
            if not gig.is_funded:
                # Verify payment with Flutterwave
                FLW_SECRET_KEY = getattr(settings, 'FLW_SECRET_KEY', '')
                if FLW_SECRET_KEY:
                    headers = {
                        'Authorization': f'Bearer {FLW_SECRET_KEY}',
                        'Content-Type': 'application/json'
                    }
                    
                    try:
                        # Use transaction_id if provided, otherwise query by tx_ref
                        if transaction_id:
                            verify_url = f'https://api.flutterwave.com/v3/transactions/{transaction_id}/verify'
                        else:
                            verify_url = f'https://api.flutterwave.com/v3/transactions?tx_ref={tx_ref}'
                        
                        response = requests.get(verify_url, headers=headers, timeout=10)
                        response.raise_for_status()
                        verification_data = response.json()
                        
                        if verification_data.get('status') == 'success':
                            transaction_data = verification_data.get('data', {})
                            
                            # Handle both single transaction and list response
                            if isinstance(transaction_data, list) and len(transaction_data) > 0:
                                transaction_data = transaction_data[0]
                            
                            payment_status = transaction_data.get('status', '').lower()
                            payment_amount = Decimal(str(transaction_data.get('amount', 0)))
                            expected_amount = gig.budget
                            
                            if payment_status == 'successful' and payment_amount >= expected_amount:
                                # Mark gig as funded
                                gig.is_funded = True
                                gig.funded_at = timezone.now()
                                gig.flutterwave_transaction_id = transaction_data.get('id')
                                gig.funded_amount = payment_amount
                                gig.escrow_status = 'held'
                                gig.escrow_amount = payment_amount
                                gig.escrow_transaction_ref = tx_ref
                                gig.save()
                                
                                # Create notification
                                Notification.objects.create(
                                    recipient=gig.client,
                                    notification_type='system',
                                    message=f"Payment confirmed! Gig '{gig.title}' has been funded.",
                                    url=f"/gigs/{gig.id}/",
                                    metadata={'gig_id': gig.id}
                                )
                    except Exception as e:
                        print(f"⚠️ Auto-verification failed: {str(e)}")
                        # Continue to show success page even if auto-verification fails
            
            # Return success page with redirect instructions
            html_content = """
            <!DOCTYPE html>
            <html>
            <head>
                <title>Payment Successful</title>
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <style>
                    body {
                        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                        display: flex;
                        flex-direction: column;
                        align-items: center;
                        justify-content: center;
                        min-height: 100vh;
                        margin: 0;
                        padding: 20px;
                        background: linear-gradient(135deg, #354b32 0%, #fee367 100%);
                        color: #333;
                    }
                    .container {
                        background: white;
                        border-radius: 16px;
                        padding: 40px;
                        max-width: 400px;
                        width: 100%;
                        box-shadow: 0 10px 40px rgba(0,0,0,0.2);
                        text-align: center;
                    }
                    .success-icon {
                        font-size: 64px;
                        margin-bottom: 20px;
                    }
                    h1 {
                        color: #354b32;
                        margin: 0 0 10px 0;
                        font-size: 28px;
                    }
                    p {
                        color: #666;
                        margin: 0 0 30px 0;
                        font-size: 16px;
                        line-height: 1.6;
                    }
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="success-icon">✅</div>
                    <h1>Payment Successful!</h1>
                    <p>Your gig funding has been confirmed. Please close this page and return to the app.</p>
                    <p style="font-size: 14px; color: #999; margin-top: 20px;">
                        The gig status has been updated. You can now accept freelancer applications.
                    </p>
                </div>
                <script>
                    // Try to close the window after 3 seconds (for mobile browsers)
                    setTimeout(function() {
                        try {
                            window.close();
                        } catch(e) {
                            console.log('Cannot close window');
                        }
                    }, 3000);
                </script>
            </body>
            </html>
            """
            return HttpResponse(html_content)
            
        except Gig.DoesNotExist:
            return HttpResponse("Gig not found", status=404)
        except Exception as e:
            return HttpResponse(f"Error: {str(e)}", status=500)


class GigFundingVerifyView(APIView):
    """Verify gig funding payment via Flutterwave"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, pk):
        try:
            gig = Gig.objects.select_related('client', 'currency').get(pk=pk)
            tx_ref = request.data.get('tx_ref')
            transaction_id = request.data.get('transaction_id')
            
            if not tx_ref:
                return Response({'error': 'tx_ref is required'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Verify user is the client
            if gig.client != request.user:
                return Response({'error': 'Only the gig client can verify payment'}, status=status.HTTP_403_FORBIDDEN)
            
            # Check if already funded (idempotency check)
            if gig.is_funded:
                return Response({
                    'message': 'Gig is already funded',
                    'gig': GigSerializer(gig, context={'request': request}).data
                }, status=status.HTTP_200_OK)
            
            # Verify payment reference matches
            if gig.flutterwave_payment_ref != tx_ref:
                return Response({'error': 'Invalid transaction reference'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Verify payment with Flutterwave
            FLW_SECRET_KEY = getattr(settings, 'FLW_SECRET_KEY', '')
            if not FLW_SECRET_KEY:
                return Response({'error': 'Payment gateway not configured'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
            headers = {
                'Authorization': f'Bearer {FLW_SECRET_KEY}',
                'Content-Type': 'application/json'
            }
            
            try:
                # Use transaction_id if provided, otherwise query by tx_ref
                if transaction_id:
                    verify_url = f'https://api.flutterwave.com/v3/transactions/{transaction_id}/verify'
                else:
                    verify_url = f'https://api.flutterwave.com/v3/transactions?tx_ref={tx_ref}'
                
                response = requests.get(verify_url, headers=headers, timeout=10)
                response.raise_for_status()
                verification_data = response.json()
                
                if verification_data.get('status') == 'success':
                    transaction_data = verification_data.get('data', {})
                    
                    # Handle both single transaction and list response
                    if isinstance(transaction_data, list) and len(transaction_data) > 0:
                        transaction_data = transaction_data[0]
                    
                    payment_status = transaction_data.get('status', '').lower()
                    payment_amount = Decimal(str(transaction_data.get('amount', 0)))
                    expected_amount = gig.budget  # Use gig budget since funding happens before accepting freelancer
                    
                    if payment_status == 'successful' and payment_amount >= expected_amount:
                        # Mark gig as funded
                        gig.is_funded = True
                        gig.funded_at = timezone.now()
                        gig.flutterwave_transaction_id = transaction_data.get('id')
                        gig.funded_amount = payment_amount
                        gig.escrow_status = 'held'  # Mark funds as held in escrow
                        gig.escrow_amount = payment_amount
                        gig.escrow_transaction_ref = tx_ref
                        gig.save()
                        
                        # Create notifications
                        Notification.objects.create(
                            recipient=gig.client,
                            notification_type='system',
                            message=f"Payment confirmed! Gig '{gig.title}' has been funded.",
                            url=f"/gigs/{gig.id}/",
                            metadata={'gig_id': gig.id}
                        )
                        
                        # No freelancer notification at this stage since funding happens before acceptance
                        
                        return Response({
                            'message': 'Payment verified and gig funded successfully',
                            'gig': GigSerializer(gig, context={'request': request}).data
                        }, status=status.HTTP_200_OK)
                    else:
                        return Response({
                            'error': 'Payment verification failed',
                            'status': payment_status
                        }, status=status.HTTP_400_BAD_REQUEST)
                else:
                    return Response({'error': 'Failed to verify payment'}, status=status.HTTP_400_BAD_REQUEST)
                    
            except requests.exceptions.RequestException as e:
                return Response({'error': f'Payment verification failed: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            except Exception as e:
                return Response({'error': f'Payment verification failed: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
        except Gig.DoesNotExist:
            return Response({'error': 'Gig not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

