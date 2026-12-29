import os
import stripe
from typing import Dict, Any, Optional
from decimal import Decimal
from datetime import datetime
from ..database.connection import get_db_context
from ..models.client import Client
from ..models.usage_tracking import BillingPeriod
from ..services.billing import billing_service
import logging

logger = logging.getLogger(__name__)

class StripeService:
    def __init__(self):
        stripe.api_key = os.getenv("STRIPE_SECRET_KEY")
        self.webhook_secret = os.getenv("STRIPE_WEBHOOK_SECRET")
        self.is_configured = bool(stripe.api_key)
        
        if not self.is_configured:
            logger.warning("Stripe is not configured. Set STRIPE_SECRET_KEY environment variable.")
    
    async def create_payment_intent(
        self,
        client_id: str,
        amount: Decimal,
        currency: str = "usd",
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Create a Stripe PaymentIntent for an invoice"""
        try:
            if not self.is_configured:
                return {
                    "success": False,
                    "error": "Stripe is not configured"
                }
            
            with get_db_context() as db:
                client = db.query(Client).filter(Client.id == client_id).first()
                if not client:
                    return {"success": False, "error": "Client not found"}
            
            # Convert Decimal to cents (Stripe uses smallest currency unit)
            amount_cents = int(float(amount) * 100)
            
            # Create payment intent
            intent = stripe.PaymentIntent.create(
                amount=amount_cents,
                currency=currency.lower(),
                metadata={
                    "client_id": client_id,
                    "client_name": client.name,
                    **(metadata or {})
                },
                automatic_payment_methods={
                    "enabled": True
                }
            )
            
            return {
                "success": True,
                "client_secret": intent.client_secret,
                "payment_intent_id": intent.id
            }
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating payment intent: {str(e)}")
            return {
                "success": False,
                "error": f"Stripe error: {str(e)}"
            }
        except Exception as e:
            logger.error(f"Error creating payment intent: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def create_checkout_session(
        self,
        client_id: str,
        invoice_id: str,
        amount: Decimal,
        currency: str = "usd",
        success_url: str = None,
        cancel_url: str = None
    ) -> Dict[str, Any]:
        """Create a Stripe Checkout session for an invoice"""
        try:
            if not self.is_configured:
                return {
                    "success": False,
                    "error": "Stripe is not configured"
                }
            
            with get_db_context() as db:
                client = db.query(Client).filter(Client.id == client_id).first()
                if not client:
                    return {"success": False, "error": "Client not found"}
                
                billing_period = db.query(BillingPeriod).filter(BillingPeriod.id == invoice_id).first()
                if not billing_period:
                    return {"success": False, "error": "Invoice not found"}
            
            # Convert Decimal to cents
            amount_cents = int(float(amount) * 100)
            
            # Build URLs
            base_url = os.getenv("FRONTEND_URL", "http://localhost:3000")
            if not success_url:
                success_url = f"{base_url}/billing?payment=success"
            if not cancel_url:
                cancel_url = f"{base_url}/billing?payment=cancelled"
            
            # Create checkout session
            session = stripe.checkout.Session.create(
                payment_method_types=["card"],
                line_items=[{
                    "price_data": {
                        "currency": currency.lower(),
                        "product_data": {
                            "name": f"Invoice #{invoice_id[:8]}",
                            "description": f"Billing period: {billing_period.period_start.strftime('%Y-%m-%d')} to {billing_period.period_end.strftime('%Y-%m-%d')}"
                        },
                        "unit_amount": amount_cents
                    },
                    "quantity": 1
                }],
                mode="payment",
                success_url=success_url,
                cancel_url=cancel_url,
                metadata={
                    "client_id": client_id,
                    "invoice_id": invoice_id,
                    "billing_period_id": invoice_id
                },
                customer_email=client.contact_email
            )
            
            return {
                "success": True,
                "session_id": session.id,
                "url": session.url
            }
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating checkout session: {str(e)}")
            return {
                "success": False,
                "error": f"Stripe error: {str(e)}"
            }
        except Exception as e:
            logger.error(f"Error creating checkout session: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def handle_webhook(
        self,
        payload: bytes,
        signature: str
    ) -> Dict[str, Any]:
        """Handle Stripe webhook events"""
        try:
            if not self.is_configured or not self.webhook_secret:
                return {
                    "success": False,
                    "error": "Stripe webhook secret not configured"
                }
            
            # Verify webhook signature
            event = stripe.Webhook.construct_event(
                payload, signature, self.webhook_secret
            )
            
            # Handle different event types
            if event["type"] == "payment_intent.succeeded":
                return await self._handle_payment_succeeded(event["data"]["object"])
            elif event["type"] == "checkout.session.completed":
                return await self._handle_checkout_completed(event["data"]["object"])
            elif event["type"] == "payment_intent.payment_failed":
                return await self._handle_payment_failed(event["data"]["object"])
            else:
                logger.info(f"Unhandled Stripe event type: {event['type']}")
                return {
                    "success": True,
                    "message": f"Event {event['type']} received but not handled"
                }
                
        except stripe.error.SignatureVerificationError as e:
            logger.error(f"Stripe webhook signature verification failed: {str(e)}")
            return {
                "success": False,
                "error": "Invalid webhook signature"
            }
        except Exception as e:
            logger.error(f"Error handling Stripe webhook: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _handle_payment_succeeded(self, payment_intent: Dict[str, Any]) -> Dict[str, Any]:
        """Handle successful payment"""
        try:
            client_id = payment_intent.get("metadata", {}).get("client_id")
            invoice_id = payment_intent.get("metadata", {}).get("invoice_id")
            
            if not client_id or not invoice_id:
                logger.warning("Payment succeeded but missing metadata")
                return {"success": True, "message": "Payment processed but metadata missing"}
            
            with get_db_context() as db:
                billing_period = db.query(BillingPeriod).filter(BillingPeriod.id == invoice_id).first()
                if billing_period:
                    billing_period.status = "paid"
                    billing_period.paid_at = datetime.utcnow()
                    db.commit()
                    logger.info(f"Marked invoice {invoice_id} as paid")
            
            return {
                "success": True,
                "message": "Payment processed successfully",
                "invoice_id": invoice_id
            }
            
        except Exception as e:
            logger.error(f"Error handling payment succeeded: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def _handle_checkout_completed(self, session: Dict[str, Any]) -> Dict[str, Any]:
        """Handle completed checkout session"""
        try:
            invoice_id = session.get("metadata", {}).get("invoice_id") or session.get("metadata", {}).get("billing_period_id")
            
            if not invoice_id:
                logger.warning("Checkout completed but missing invoice_id in metadata")
                return {"success": True, "message": "Checkout completed but metadata missing"}
            
            with get_db_context() as db:
                billing_period = db.query(BillingPeriod).filter(BillingPeriod.id == invoice_id).first()
                if billing_period:
                    billing_period.status = "paid"
                    billing_period.paid_at = datetime.utcnow()
                    db.commit()
                    logger.info(f"Marked invoice {invoice_id} as paid via checkout")
            
            return {
                "success": True,
                "message": "Checkout completed successfully",
                "invoice_id": invoice_id
            }
            
        except Exception as e:
            logger.error(f"Error handling checkout completed: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def _handle_payment_failed(self, payment_intent: Dict[str, Any]) -> Dict[str, Any]:
        """Handle failed payment"""
        try:
            invoice_id = payment_intent.get("metadata", {}).get("invoice_id")
            logger.warning(f"Payment failed for invoice {invoice_id}")
            
            # Optionally update invoice status to "overdue" or keep as "pending"
            # For MVP, we'll just log it
            
            return {
                "success": True,
                "message": "Payment failure logged",
                "invoice_id": invoice_id
            }
            
        except Exception as e:
            logger.error(f"Error handling payment failed: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def get_payment_methods(self, client_id: str) -> Dict[str, Any]:
        """Get saved payment methods for a client (future enhancement)"""
        try:
            if not self.is_configured:
                return {
                    "success": False,
                    "error": "Stripe is not configured"
                }
            
            # For MVP, we don't store payment methods
            # This is a placeholder for future implementation
            return {
                "success": True,
                "payment_methods": []
            }
            
        except Exception as e:
            logger.error(f"Error getting payment methods: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def refund_payment(
        self,
        payment_intent_id: str,
        amount: Optional[Decimal] = None
    ) -> Dict[str, Any]:
        """Refund a payment (admin only)"""
        try:
            if not self.is_configured:
                return {
                    "success": False,
                    "error": "Stripe is not configured"
                }
            
            refund_params = {"payment_intent": payment_intent_id}
            if amount:
                refund_params["amount"] = int(float(amount) * 100)  # Convert to cents
            
            refund = stripe.Refund.create(**refund_params)
            
            return {
                "success": True,
                "refund_id": refund.id,
                "amount": refund.amount / 100,  # Convert back to dollars
                "status": refund.status
            }
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error processing refund: {str(e)}")
            return {
                "success": False,
                "error": f"Stripe error: {str(e)}"
            }
        except Exception as e:
            logger.error(f"Error processing refund: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }

# Global instance
stripe_service = StripeService()

