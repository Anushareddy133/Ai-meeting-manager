"""
Unit tests for billing service
"""

import pytest
from decimal import Decimal
from datetime import datetime, timedelta
from app.services.billing import BillingService
from app.models.usage_tracking import UsageType, BillingStatus
from tests.factories import TestDataFactory

class TestBillingService:
    """Test billing service functionality"""
    
    @pytest.fixture
    def billing_service(self):
        """Create billing service instance"""
        return BillingService()
    
    @pytest.mark.asyncio
    async def test_record_usage(self, billing_service, db_session):
        """Test recording usage"""
        # Create test user and client
        user = TestDataFactory.create_user(db_session)
        client = TestDataFactory.create_client(db_session)
        
        # Create billing rule
        from app.models.usage_tracking import BillingRule
        rule = BillingRule(
            usage_type=UsageType.MEETING_ATTENDED,
            cost_per_unit=Decimal('5.00'),
            description="Meeting attendance cost",
            is_active=True
        )
        db_session.add(rule)
        db_session.commit()
        
        # Record usage
        result = await billing_service.record_usage(
            user_id=user.id,
            client_id=client.id,
            usage_type=UsageType.MEETING_ATTENDED,
            quantity=2,
            meeting_id="test-meeting-id",
            metadata={"duration": 60, "participants": 5}
        )
        
        assert result["success"] == True
        assert "usage_record" in result
        assert result["usage_record"].quantity == 2
        assert result["usage_record"].total_cost == Decimal('10.00')
    
    @pytest.mark.asyncio
    async def test_calculate_client_billing(self, billing_service, db_session):
        """Test calculating client billing"""
        # Create test user and client
        user = TestDataFactory.create_user(db_session)
        client = TestDataFactory.create_client(db_session)
        
        # Create billing rules
        from app.models.usage_tracking import BillingRule
        rule1 = BillingRule(
            usage_type=UsageType.MEETING_ATTENDED,
            cost_per_unit=Decimal('5.00'),
            description="Meeting attendance cost",
            is_active=True
        )
        rule2 = BillingRule(
            usage_type=UsageType.TRANSCRIPTION,
            cost_per_unit=Decimal('2.50'),
            description="Transcription cost",
            is_active=True
        )
        db_session.add_all([rule1, rule2])
        db_session.commit()
        
        # Record multiple usage entries
        await billing_service.record_usage(
            user_id=user.id,
            client_id=client.id,
            usage_type=UsageType.MEETING_ATTENDED,
            quantity=3
        )
        await billing_service.record_usage(
            user_id=user.id,
            client_id=client.id,
            usage_type=UsageType.TRANSCRIPTION,
            quantity=2
        )
        
        # Calculate billing
        period_start = datetime.utcnow() - timedelta(days=1)
        period_end = datetime.utcnow() + timedelta(days=1)
        
        result = await billing_service.calculate_client_billing(
            client_id=client.id,
            period_start=period_start,
            period_end=period_end
        )
        
        assert result["success"] == True
        assert "total_amount" in result
        assert "usage_breakdown" in result
        assert "usage_records" in result
        assert result["total_amount"] == 20.0  # (3 * 5.00) + (2 * 2.50)
        assert len(result["usage_records"]) == 2
    
    @pytest.mark.asyncio
    async def test_generate_invoice(self, billing_service, db_session):
        """Test generating invoice"""
        # Create test client
        client = TestDataFactory.create_client(db_session)
        
        # Create billing rule
        from app.models.usage_tracking import BillingRule
        rule = BillingRule(
            usage_type=UsageType.MEETING_ATTENDED,
            cost_per_unit=Decimal('5.00'),
            description="Meeting attendance cost",
            is_active=True
        )
        db_session.add(rule)
        db_session.commit()
        
        # Record usage
        user = TestDataFactory.create_user(db_session, client_id=client.id)
        await billing_service.record_usage(
            user_id=user.id,
            client_id=client.id,
            usage_type=UsageType.MEETING_ATTENDED,
            quantity=2
        )
        
        # Generate invoice
        period_start = datetime.utcnow() - timedelta(days=1)
        period_end = datetime.utcnow() + timedelta(days=1)
        
        result = await billing_service.generate_invoice(
            client_id=client.id,
            period_start=period_start,
            period_end=period_end
        )
        
        assert result["success"] == True
        assert "invoice_id" in result
        assert "total_amount" in result
        assert "status" in result
        assert result["total_amount"] == 10.0
        assert result["status"] == BillingStatus.GENERATED
    
    @pytest.mark.asyncio
    async def test_get_client_billing_history(self, billing_service, db_session):
        """Test getting client billing history"""
        # Create test client
        client = TestDataFactory.create_client(db_session)
        
        # Create billing period
        from app.models.usage_tracking import BillingPeriod
        period = BillingPeriod(
            client_id=client.id,
            period_start=datetime.utcnow() - timedelta(days=30),
            period_end=datetime.utcnow(),
            total_amount=Decimal('100.00'),
            status=BillingStatus.GENERATED
        )
        db_session.add(period)
        db_session.commit()
        
        # Get billing history
        result = await billing_service.get_client_billing_history(client.id)
        
        assert result["success"] == True
        assert "billing_periods" in result
        assert len(result["billing_periods"]) == 1
        assert result["billing_periods"][0]["total_amount"] == 100.0
        assert result["billing_periods"][0]["status"] == BillingStatus.GENERATED
    
    @pytest.mark.asyncio
    async def test_get_usage_stats(self, billing_service, db_session):
        """Test getting usage statistics"""
        # Create test user and client
        user = TestDataFactory.create_user(db_session)
        client = TestDataFactory.create_client(db_session)
        
        # Create billing rule
        from app.models.usage_tracking import BillingRule
        rule = BillingRule(
            usage_type=UsageType.MEETING_ATTENDED,
            cost_per_unit=Decimal('5.00'),
            description="Meeting attendance cost",
            is_active=True
        )
        db_session.add(rule)
        db_session.commit()
        
        # Record usage
        await billing_service.record_usage(
            user_id=user.id,
            client_id=client.id,
            usage_type=UsageType.MEETING_ATTENDED,
            quantity=3
        )
        
        # Get usage stats
        result = await billing_service.get_usage_stats(
            user_id=user.id,
            client_id=client.id,
            period_days=30
        )
        
        assert result["success"] == True
        assert "total_cost" in result
        assert "usage_by_type" in result
        assert "period_start" in result
        assert "period_end" in result
        assert result["total_cost"] == 15.0
        assert UsageType.MEETING_ATTENDED in result["usage_by_type"]
    
    @pytest.mark.asyncio
    async def test_update_billing_rule(self, billing_service, db_session):
        """Test updating billing rule"""
        # Update billing rule
        result = await billing_service.update_billing_rule(
            usage_type=UsageType.MEETING_ATTENDED,
            cost_per_unit=Decimal('7.50'),
            description="Updated meeting cost",
            is_active=True
        )
        
        assert result["success"] == True
        assert "rule" in result
        assert result["rule"]["usage_type"] == UsageType.MEETING_ATTENDED
        assert result["rule"]["cost_per_unit"] == 7.50
        assert result["rule"]["description"] == "Updated meeting cost"
        assert result["rule"]["is_active"] == True
    
    @pytest.mark.asyncio
    async def test_record_usage_without_rule(self, billing_service, db_session):
        """Test recording usage without active billing rule"""
        # Create test user and client
        user = TestDataFactory.create_user(db_session)
        client = TestDataFactory.create_client(db_session)
        
        # Try to record usage without billing rule
        result = await billing_service.record_usage(
            user_id=user.id,
            client_id=client.id,
            usage_type=UsageType.MEETING_ATTENDED,
            quantity=1
        )
        
        assert result["success"] == False
        assert "error" in result
        assert "No active billing rule found" in result["error"]
    
    @pytest.mark.asyncio
    async def test_generate_invoice_duplicate(self, billing_service, db_session):
        """Test generating duplicate invoice"""
        # Create test client
        client = TestDataFactory.create_client(db_session)
        
        # Create existing billing period
        from app.models.usage_tracking import BillingPeriod
        period = BillingPeriod(
            client_id=client.id,
            period_start=datetime.utcnow() - timedelta(days=1),
            period_end=datetime.utcnow() + timedelta(days=1),
            total_amount=Decimal('50.00'),
            status=BillingStatus.GENERATED
        )
        db_session.add(period)
        db_session.commit()
        
        # Try to generate duplicate invoice
        result = await billing_service.generate_invoice(
            client_id=client.id,
            period_start=period.period_start,
            period_end=period.period_end
        )
        
        assert result["success"] == False
        assert "error" in result
        assert "Invoice already exists" in result["error"]
    
    @pytest.mark.asyncio
    async def test_get_usage_stats_no_data(self, billing_service, db_session):
        """Test getting usage stats with no data"""
        # Create test user and client
        user = TestDataFactory.create_user(db_session)
        client = TestDataFactory.create_client(db_session)
        
        # Get usage stats with no usage data
        result = await billing_service.get_usage_stats(
            user_id=user.id,
            client_id=client.id,
            period_days=30
        )
        
        assert result["success"] == True
        assert result["total_cost"] == 0.0
        assert result["usage_by_type"] == {}
    
    @pytest.mark.asyncio
    async def test_calculate_billing_no_usage(self, billing_service, db_session):
        """Test calculating billing with no usage data"""
        # Create test client
        client = TestDataFactory.create_client(db_session)
        
        # Calculate billing with no usage
        period_start = datetime.utcnow() - timedelta(days=1)
        period_end = datetime.utcnow() + timedelta(days=1)
        
        result = await billing_service.calculate_client_billing(
            client_id=client.id,
            period_start=period_start,
            period_end=period_end
        )
        
        assert result["success"] == True
        assert result["total_amount"] == 0.0
        assert result["usage_breakdown"] == {}
        assert result["usage_records"] == []
