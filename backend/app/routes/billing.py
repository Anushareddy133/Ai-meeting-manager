from fastapi import APIRouter, Depends, HTTPException, status, Query, Request, Header
from typing import Optional
from datetime import datetime, timedelta
from pydantic import BaseModel
from ..middleware.auth import get_current_user, JWTPayload
from ..middleware.rbac import require_permission, Permission
from ..services.billing import billing_service
from ..services.stripe_service import stripe_service
from ..database.connection import get_db_context
from ..models.usage_tracking import BillingPeriod
from ..models.client import Client
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

class InvoiceCreate(BaseModel):
    client_id: str
    period_start: str  # ISO format
    period_end: str    # ISO format

@router.get("/")
async def get_billing_info(current_user: JWTPayload = Depends(get_current_user)):
    """Get billing information for the current user"""
    try:
        # For admin users, show system-wide billing info
        if current_user.role == "admin":
            # Get system-wide usage stats
            result = await billing_service.get_usage_stats(period_days=30)
            
            if result["success"]:
                # Calculate system-wide metrics
                total_meetings = result.get("total_meetings", 0)
                total_cost = result.get("total_cost", 0.0)
                
                # Get usage by type
                usage_by_type = result.get("usage_by_type", {})
                transcription_minutes = usage_by_type.get("transcription", {}).get("count", 0)
                storage_gb = usage_by_type.get("file_storage", {}).get("count", 0)
                
                return {
                    "current_plan": "Enterprise",
                    "next_billing_date": (datetime.utcnow().replace(day=1) + timedelta(days=32)).replace(day=1).isoformat(),
                    "amount_due": total_cost,
                    "limits": {
                        "meetings": 1000,
                        "transcription_minutes": 10000,
                        "storage_gb": 500
                    },
                    "monthly_usage": {
                        "meetings": total_meetings,
                        "transcription_minutes": transcription_minutes,
                        "storage_gb": storage_gb
                    }
                }
            else:
                # Fallback to default if no usage data
                return {
                    "current_plan": "Enterprise",
                    "next_billing_date": (datetime.utcnow().replace(day=1) + timedelta(days=32)).replace(day=1).isoformat(),
                    "amount_due": 0.0,
                    "limits": {
                        "meetings": 1000,
                        "transcription_minutes": 10000,
                        "storage_gb": 500
                    },
                    "monthly_usage": {
                        "meetings": 0,
                        "transcription_minutes": 0,
                        "storage_gb": 0
                    }
                }
        
        # Get user's billing information
        if not current_user.client_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Client ID required for billing information"
            )
        
        result = await billing_service.get_client_billing_info(current_user.client_id)
        
        if result["success"]:
            return result["billing_info"]
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to get billing info: {result['error']}"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting billing info: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get billing info: {str(e)}"
        )

@router.get("/invoices")
async def get_invoices(
    client_id: Optional[str] = Query(None, description="Filter by client ID"),
    current_user: JWTPayload = Depends(get_current_user)
):
    """Get billing invoices"""
    try:
        # Apply role-based filtering
        if current_user.role == "customer":
            client_id = current_user.client_id
        elif current_user.role == "organizer":
            # Organizers can only see invoices for their client
            client_id = current_user.client_id
        elif current_user.role == "admin" and not client_id:
            # Admin can see all invoices if no specific client_id provided
            return {
                "invoices": [],
                "total": 0
            }
        
        if not client_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Client ID required"
            )
        
        # Get billing history
        result = await billing_service.get_client_billing_history(client_id)
        
        if result["success"]:
            return {
                "invoices": result["billing_periods"],
                "total": len(result["billing_periods"])
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to get invoices: {result['error']}"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting invoices: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get invoices: {str(e)}"
        )

@router.post("/invoices")
async def create_invoice(
    invoice_data: InvoiceCreate,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Create a new invoice"""
    try:
        # Check permissions
        if current_user.role not in ["admin", "organizer"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Permission denied"
            )
        
        # Check if client exists
        with get_db_context() as db:
            client = db.query(Client).filter(Client.id == invoice_data.client_id).first()
            if not client:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Client not found"
                )
        
        # Parse dates
        try:
            period_start = datetime.fromisoformat(invoice_data.period_start.replace("Z", "+00:00"))
            period_end = datetime.fromisoformat(invoice_data.period_end.replace("Z", "+00:00"))
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid date format. Use ISO format (YYYY-MM-DDTHH:MM:SS)"
            )
        
        # Generate invoice
        result = await billing_service.generate_invoice(
            invoice_data.client_id,
            period_start,
            period_end
        )
        
        if result["success"]:
            return {
                "success": True,
                "message": "Invoice created successfully",
                "invoice": result
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to create invoice: {result['error']}"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating invoice: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create invoice: {str(e)}"
        )

@router.get("/usage")
async def get_usage_stats(
    period_days: int = Query(30, description="Number of days to look back"),
    current_user: JWTPayload = Depends(get_current_user)
):
    """Get usage statistics"""
    try:
        # Apply role-based filtering
        user_id = None
        client_id = None
        
        if current_user.role == "customer":
            client_id = current_user.client_id
        elif current_user.role == "organizer":
            user_id = current_user.user_id
            client_id = current_user.client_id
        # Admin can see all usage
        
        result = await billing_service.get_usage_stats(
            user_id=user_id,
            client_id=client_id,
            period_days=period_days
        )
        
        if result["success"]:
            return result
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to get usage stats: {result['error']}"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting usage stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get usage stats: {str(e)}"
        )

@router.get("/billing-rules")
async def get_billing_rules(current_user: JWTPayload = Depends(get_current_user)):
    """Get billing rules (admin only)"""
    try:
        if current_user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin access required"
            )
        
        with get_db_context() as db:
            from ..models.usage_tracking import BillingRule
            rules = db.query(BillingRule).all()
            
            return {
                "billing_rules": [
                    {
                        "id": rule.id,
                        "usage_type": rule.usage_type,
                        "cost_per_unit": float(rule.cost_per_unit),
                        "description": rule.description,
                        "is_active": rule.is_active,
                        "created_at": rule.created_at.isoformat()
                    }
                    for rule in rules
                ]
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting billing rules: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get billing rules: {str(e)}"
        )

@router.post("/billing-rules")
async def update_billing_rule(
    usage_type: str,
    cost_per_unit: float,
    description: str = None,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Update billing rule (admin only)"""
    try:
        if current_user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin access required"
            )
        
        from decimal import Decimal
        result = await billing_service.update_billing_rule(
            usage_type=usage_type,
            cost_per_unit=Decimal(str(cost_per_unit)),
            description=description
        )
        
        if result["success"]:
            return {
                "success": True,
                "message": "Billing rule updated successfully",
                "rule": result["rule"]
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to update billing rule: {result['error']}"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating billing rule: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update billing rule: {str(e)}"
        )

@router.get("/invoices/{invoice_id}")
async def get_invoice_details(
    invoice_id: str,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Get detailed invoice information"""
    try:
        with get_db_context() as db:
            invoice = db.query(BillingPeriod).filter(BillingPeriod.id == invoice_id).first()
            if not invoice:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Invoice not found"
                )
            
            # Check access permissions
            if current_user.role == "customer" and current_user.client_id != invoice.client_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this invoice"
                )
            elif current_user.role == "organizer" and current_user.client_id != invoice.client_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this invoice"
                )
            
            # Get detailed billing data
            result = await billing_service.calculate_client_billing(
                invoice.client_id,
                invoice.period_start,
                invoice.period_end
            )
            
            if result["success"]:
                return {
                    "invoice_id": invoice.id,
                    "client_id": invoice.client_id,
                    "period_start": invoice.period_start.isoformat(),
                    "period_end": invoice.period_end.isoformat(),
                    "total_amount": float(invoice.total_amount),
                    "status": invoice.status,
                    "created_at": invoice.created_at.isoformat(),
                    "paid_at": invoice.paid_at.isoformat() if invoice.paid_at else None,
                    "usage_breakdown": result["usage_breakdown"],
                    "usage_records": result["usage_records"]
                }
            else:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Failed to get invoice details: {result['error']}"
                )
                
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting invoice details: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get invoice details: {str(e)}"
        )

@router.post("/payment/create-intent/{invoice_id}")
async def create_payment_intent(
    invoice_id: str,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Create a Stripe PaymentIntent for an invoice"""
    try:
        with get_db_context() as db:
            invoice = db.query(BillingPeriod).filter(BillingPeriod.id == invoice_id).first()
            if not invoice:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Invoice not found"
                )
            
            # Check access permissions
            if current_user.role == "customer" and current_user.client_id != invoice.client_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this invoice"
                )
            elif current_user.role == "organizer" and current_user.client_id != invoice.client_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this invoice"
                )
            
            # Check if already paid
            if invoice.status == "paid":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invoice is already paid"
                )
            
            # Create payment intent
            result = await stripe_service.create_payment_intent(
                client_id=invoice.client_id,
                amount=invoice.total_amount,
                metadata={
                    "invoice_id": invoice_id,
                    "billing_period_id": invoice_id,
                    "period_start": invoice.period_start.isoformat(),
                    "period_end": invoice.period_end.isoformat()
                }
            )
            
            if result["success"]:
                return {
                    "success": True,
                    "client_secret": result["client_secret"],
                    "payment_intent_id": result["payment_intent_id"]
                }
            else:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=result["error"]
                )
                
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating payment intent: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create payment intent: {str(e)}"
        )

@router.post("/payment/checkout/{invoice_id}")
async def create_checkout_session(
    invoice_id: str,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Create a Stripe Checkout session for an invoice"""
    try:
        with get_db_context() as db:
            invoice = db.query(BillingPeriod).filter(BillingPeriod.id == invoice_id).first()
            if not invoice:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Invoice not found"
                )
            
            # Check access permissions
            if current_user.role == "customer" and current_user.client_id != invoice.client_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this invoice"
                )
            elif current_user.role == "organizer" and current_user.client_id != invoice.client_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied to this invoice"
                )
            
            # Check if already paid
            if invoice.status == "paid":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invoice is already paid"
                )
            
            # Create checkout session
            result = await stripe_service.create_checkout_session(
                client_id=invoice.client_id,
                invoice_id=invoice_id,
                amount=invoice.total_amount
            )
            
            if result["success"]:
                return {
                    "success": True,
                    "session_id": result["session_id"],
                    "url": result["url"]
                }
            else:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=result["error"]
                )
                
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating checkout session: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create checkout session: {str(e)}"
        )

@router.post("/payment/webhook")
async def stripe_webhook(
    request: Request,
    stripe_signature: str = Header(None, alias="stripe-signature")
):
    """Handle Stripe webhook events"""
    try:
        body = await request.body()
        
        if not stripe_signature:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing stripe-signature header"
            )
        
        result = await stripe_service.handle_webhook(body, stripe_signature)
        
        if result["success"]:
            return {"success": True, "message": result.get("message", "Webhook processed")}
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result["error"]
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error handling Stripe webhook: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process webhook: {str(e)}"
        )

@router.post("/payment/refund/{invoice_id}")
async def refund_payment(
    invoice_id: str,
    amount: Optional[float] = Query(None, description="Partial refund amount (leave empty for full refund)"),
    current_user: JWTPayload = Depends(get_current_user)
):
    """Refund a payment (admin only)"""
    try:
        if current_user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin access required"
            )
        
        with get_db_context() as db:
            invoice = db.query(BillingPeriod).filter(BillingPeriod.id == invoice_id).first()
            if not invoice:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Invoice not found"
                )
            
            # For MVP, we'll need to store payment_intent_id in invoice metadata
            # For now, this is a placeholder
            # In production, you'd store the payment_intent_id when creating the payment
            
            return {
                "success": False,
                "error": "Refund functionality requires payment_intent_id to be stored with invoice"
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing refund: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process refund: {str(e)}"
        )
