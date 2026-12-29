import os
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from decimal import Decimal
from ..database.connection import get_db_context
from ..models.usage_tracking import UsageTracking, BillingRule, BillingPeriod
from ..models.meeting import Meeting
from ..models.user import User
from ..models.client import Client
import logging

logger = logging.getLogger(__name__)

class BillingService:
    def __init__(self):
        self.default_rates = {
            "meeting_attended": Decimal("10.00"),
            "transcription": Decimal("5.00"),
            "summary": Decimal("3.00"),
            "report": Decimal("2.00"),
            "tag_generation": Decimal("1.00")
        }
    
    async def track_usage(
        self,
        user_id: str,
        client_id: str,
        usage_type: str,
        quantity: int = 1,
        meeting_id: str = None,
        metadata: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Track usage for billing"""
        try:
            # Get billing rate
            rate = await self.get_billing_rate(usage_type)
            total_cost = rate * quantity
            
            with get_db_context() as db:
                # Create usage tracking record
                usage = UsageTracking(
                    user_id=user_id,
                    client_id=client_id,
                    meeting_id=meeting_id,
                    usage_type=usage_type,
                    quantity=quantity,
                    cost_per_unit=rate,
                    total_cost=total_cost,
                    metadata_json=str(metadata) if metadata else None
                )
                
                db.add(usage)
                db.commit()
                db.refresh(usage)
                
                logger.info(f"Usage tracked: {usage_type} for user {user_id}, cost: {total_cost}")
                
                return {
                    "success": True,
                    "usage_id": usage.id,
                    "total_cost": float(total_cost),
                    "rate": float(rate)
                }
                
        except Exception as e:
            logger.error(f"Error tracking usage: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_billing_rate(self, usage_type: str) -> Decimal:
        """Get billing rate for usage type"""
        try:
            with get_db_context() as db:
                rule = db.query(BillingRule).filter(
                    BillingRule.usage_type == usage_type,
                    BillingRule.is_active == "true"
                ).first()
                
                if rule:
                    return rule.cost_per_unit
                else:
                    # Return default rate
                    return self.default_rates.get(usage_type, Decimal("1.00"))
                    
        except Exception as e:
            logger.error(f"Error getting billing rate: {str(e)}")
            return Decimal("1.00")
    
    async def calculate_client_billing(
        self,
        client_id: str,
        period_start: datetime,
        period_end: datetime
    ) -> Dict[str, Any]:
        """Calculate billing for a client for a specific period"""
        try:
            with get_db_context() as db:
                # Get all usage for the client in the period
                usage_records = db.query(UsageTracking).filter(
                    UsageTracking.client_id == client_id,
                    UsageTracking.created_at >= period_start,
                    UsageTracking.created_at <= period_end
                ).all()
                
                if not usage_records:
                    return {
                        "success": True,
                        "client_id": client_id,
                        "period_start": period_start.isoformat(),
                        "period_end": period_end.isoformat(),
                        "total_amount": 0.0,
                        "usage_breakdown": {},
                        "usage_records": []
                    }
                
                # Calculate totals
                total_amount = sum(record.total_cost for record in usage_records)
                
                # Group by usage type
                usage_breakdown = {}
                for record in usage_records:
                    if record.usage_type not in usage_breakdown:
                        usage_breakdown[record.usage_type] = {
                            "quantity": 0,
                            "total_cost": 0.0,
                            "rate": float(record.cost_per_unit)
                        }
                    usage_breakdown[record.usage_type]["quantity"] += record.quantity
                    usage_breakdown[record.usage_type]["total_cost"] += float(record.total_cost)
                
                return {
                    "success": True,
                    "client_id": client_id,
                    "period_start": period_start.isoformat(),
                    "period_end": period_end.isoformat(),
                    "total_amount": float(total_amount),
                    "usage_breakdown": usage_breakdown,
                    "usage_records": [
                        {
                            "id": record.id,
                            "usage_type": record.usage_type,
                            "quantity": record.quantity,
                            "cost_per_unit": float(record.cost_per_unit),
                            "total_cost": float(record.total_cost),
                            "created_at": record.created_at.isoformat(),
                            "meeting_id": record.meeting_id
                        }
                        for record in usage_records
                    ]
                }
                
        except Exception as e:
            logger.error(f"Error calculating client billing: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def generate_invoice(
        self,
        client_id: str,
        period_start: datetime,
        period_end: datetime
    ) -> Dict[str, Any]:
        """Generate invoice for a client"""
        try:
            # Calculate billing
            billing_data = await self.calculate_client_billing(client_id, period_start, period_end)
            
            if not billing_data["success"]:
                return billing_data
            
            # Create billing period record
            with get_db_context() as db:
                billing_period = BillingPeriod(
                    client_id=client_id,
                    period_start=period_start,
                    period_end=period_end,
                    total_amount=Decimal(str(billing_data["total_amount"])),
                    status="pending"
                )
                
                db.add(billing_period)
                db.commit()
                db.refresh(billing_period)
                
                # Update usage records with billing period
                for record in billing_data["usage_records"]:
                    usage_record = db.query(UsageTracking).filter(
                        UsageTracking.id == record["id"]
                    ).first()
                    if usage_record:
                        usage_record.billing_period_id = billing_period.id
                
                db.commit()
                
                return {
                    "success": True,
                    "invoice_id": billing_period.id,
                    "client_id": client_id,
                    "period_start": period_start.isoformat(),
                    "period_end": period_end.isoformat(),
                    "total_amount": billing_data["total_amount"],
                    "status": "pending",
                    "created_at": billing_period.created_at.isoformat()
                }
                
        except Exception as e:
            logger.error(f"Error generating invoice: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_client_billing_history(
        self,
        client_id: str,
        limit: int = 50
    ) -> Dict[str, Any]:
        """Get billing history for a client"""
        try:
            with get_db_context() as db:
                billing_periods = db.query(BillingPeriod).filter(
                    BillingPeriod.client_id == client_id
                ).order_by(BillingPeriod.created_at.desc()).limit(limit).all()
                
                return {
                    "success": True,
                    "client_id": client_id,
                    "billing_periods": [
                        {
                            "id": period.id,
                            "period_start": period.period_start.isoformat(),
                            "period_end": period.period_end.isoformat(),
                            "total_amount": float(period.total_amount),
                            "status": period.status,
                            "created_at": period.created_at.isoformat(),
                            "paid_at": period.paid_at.isoformat() if period.paid_at else None
                        }
                        for period in billing_periods
                    ]
                }
                
        except Exception as e:
            logger.error(f"Error getting billing history: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_usage_stats(
        self,
        user_id: str = None,
        client_id: str = None,
        period_days: int = 30
    ) -> Dict[str, Any]:
        """Get usage statistics"""
        try:
            with get_db_context() as db:
                query = db.query(UsageTracking)
                
                # Apply filters
                if user_id:
                    query = query.filter(UsageTracking.user_id == user_id)
                if client_id:
                    query = query.filter(UsageTracking.client_id == client_id)
                
                # Filter by period
                period_start = datetime.utcnow() - timedelta(days=period_days)
                query = query.filter(UsageTracking.created_at >= period_start)
                
                usage_records = query.all()
                
                # Calculate stats
                total_cost = sum(record.total_cost for record in usage_records)
                total_meetings = len(set(record.meeting_id for record in usage_records if record.meeting_id))
                
                # Group by usage type
                usage_by_type = {}
                for record in usage_records:
                    if record.usage_type not in usage_by_type:
                        usage_by_type[record.usage_type] = {
                            "count": 0,
                            "total_cost": 0.0
                        }
                    usage_by_type[record.usage_type]["count"] += 1
                    usage_by_type[record.usage_type]["total_cost"] += float(record.total_cost)
                
                return {
                    "success": True,
                    "period_days": period_days,
                    "total_cost": float(total_cost),
                    "total_meetings": total_meetings,
                    "usage_by_type": usage_by_type,
                    "total_records": len(usage_records)
                }
                
        except Exception as e:
            logger.error(f"Error getting usage stats: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def update_billing_rule(
        self,
        usage_type: str,
        cost_per_unit: Decimal,
        description: str = None
    ) -> Dict[str, Any]:
        """Update or create billing rule"""
        try:
            with get_db_context() as db:
                rule = db.query(BillingRule).filter(
                    BillingRule.usage_type == usage_type
                ).first()
                
                if rule:
                    rule.cost_per_unit = cost_per_unit
                    rule.description = description or rule.description
                    rule.updated_at = datetime.utcnow()
                else:
                    rule = BillingRule(
                        usage_type=usage_type,
                        cost_per_unit=cost_per_unit,
                        description=description
                    )
                    db.add(rule)
                
                db.commit()
                db.refresh(rule)
                
                return {
                    "success": True,
                    "rule": {
                        "id": rule.id,
                        "usage_type": rule.usage_type,
                        "cost_per_unit": float(rule.cost_per_unit),
                        "description": rule.description,
                        "is_active": rule.is_active
                    }
                }
                
        except Exception as e:
            logger.error(f"Error updating billing rule: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_client_billing_info(self, client_id: str) -> Dict[str, Any]:
        """Get billing information for a client"""
        try:
            with get_db_context() as db:
                # Get client info
                client = db.query(Client).filter(Client.id == client_id).first()
                if not client:
                    return {
                        "success": False,
                        "error": "Client not found"
                    }
                
                # Get current month usage
                now = datetime.utcnow()
                month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
                
                # Get usage for current month
                usage_records = db.query(UsageTracking).filter(
                    UsageTracking.client_id == client_id,
                    UsageTracking.created_at >= month_start
                ).all()
                
                # Calculate current month usage
                meetings_count = len(set(record.meeting_id for record in usage_records if record.meeting_id))
                transcription_minutes = sum(
                    record.quantity for record in usage_records 
                    if record.usage_type == "transcription"
                )
                storage_gb = sum(
                    record.quantity for record in usage_records 
                    if record.usage_type == "storage"
                )
                
                # Calculate amount due for current month
                amount_due = sum(float(record.total_cost) for record in usage_records)
                
                # Next billing date (first of next month)
                if now.month == 12:
                    next_billing_date = now.replace(year=now.year + 1, month=1, day=1)
                else:
                    next_billing_date = now.replace(month=now.month + 1, day=1)
                
                return {
                    "success": True,
                    "billing_info": {
                        "current_plan": "Professional",
                        "next_billing_date": next_billing_date.isoformat(),
                        "amount_due": amount_due,
                        "limits": {
                            "meetings": 100,
                            "transcription_minutes": 1000,
                            "storage_gb": 50
                        },
                        "monthly_usage": {
                            "meetings": meetings_count,
                            "transcription_minutes": transcription_minutes,
                            "storage_gb": storage_gb
                        }
                    }
                }
                
        except Exception as e:
            logger.error(f"Error getting client billing info: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }

# Global instance
billing_service = BillingService()
