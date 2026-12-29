from fastapi import APIRouter, Depends, HTTPException, status, Query, Response
from fastapi.responses import StreamingResponse
from typing import Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel
from ..middleware.auth import get_current_user, JWTPayload
from ..middleware.rbac import require_permission, Permission
from ..services.reporting import reporting_service
from ..models.report import Report
import logging
import io
import json

router = APIRouter()
logger = logging.getLogger(__name__)

class ReportRequest(BaseModel):
    report_type: str
    filters: Optional[Dict[str, Any]] = None
    format: str = "json"

@router.get("/")
async def get_available_reports(current_user: JWTPayload = Depends(get_current_user)):
    """Get available reports based on user role"""
    try:
        from ..database.connection import get_db_context
        
        if current_user.role == "customer":
            available_reports = [
                {"type": "meeting_summary", "name": "Meeting Summary Report", "description": "Overview of your meetings"},
                {"type": "usage_analytics", "name": "Usage Analytics Report", "description": "Your usage and billing analytics"},
                {"type": "ai_insights", "name": "AI Insights Report", "description": "AI-generated insights from your meetings"}
            ]
        elif current_user.role == "organizer":
            available_reports = [
                {"type": "meeting_summary", "name": "Meeting Summary Report", "description": "Overview of meetings you organized"},
                {"type": "organizer_performance", "name": "Organizer Performance Report", "description": "Your meeting organization performance"},
                {"type": "ai_insights", "name": "AI Insights Report", "description": "AI-generated insights from your meetings"}
            ]
        elif current_user.role == "admin":
            available_reports = [
                {"type": "meeting_summary", "name": "Meeting Summary Report", "description": "Summary of all meetings"},
                {"type": "system_overview", "name": "System Overview Report", "description": "Overall system statistics"},
                {"type": "client_analytics", "name": "Client Analytics Report", "description": "Client usage and performance analytics"},
                {"type": "department_analytics", "name": "Department Analytics Report", "description": "Department-wise analytics"},
                {"type": "billing_summary", "name": "Billing Summary Report", "description": "System-wide billing summary"}
            ]
        else:
            available_reports = []
        
        # Get generated reports from database
        with get_db_context() as db:
            reports_query = db.query(Report).filter(Report.user_id == current_user.user_id)
            
            # Apply role-based filtering
            if current_user.role in ["customer", "organizer"]:
                reports_query = reports_query.filter(Report.client_id == current_user.client_id)
            # Admin can see all reports
            
            reports = reports_query.order_by(Report.generated_at.desc()).all()
            
            reports_data = [report.to_dict() for report in reports]
        
        return {
            "success": True,
            "available_reports": available_reports,
            "reports": reports_data,
            "user_role": current_user.role
        }
        
    except Exception as e:
        logger.error(f"Error getting available reports: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get available reports: {str(e)}"
        )

@router.post("/generate")
async def generate_report(
    report_request: ReportRequest,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Generate a new report"""
    try:
        # Generate report based on user role
        if current_user.role == "customer":
            result = await reporting_service.generate_customer_report(
                current_user.user_id,
                report_request.report_type,
                report_request.filters
            )
        elif current_user.role == "organizer":
            result = await reporting_service.generate_organizer_report(
                current_user.user_id,
                report_request.report_type,
                report_request.filters
            )
        elif current_user.role == "admin":
            result = await reporting_service.generate_admin_report(
                current_user.user_id,
                report_request.report_type,
                report_request.filters
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid user role"
            )
        
        if not result["success"]:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result["error"]
            )
        
        # Export in requested format
        export_result = await reporting_service.export_report(
            result,
            report_request.format,
            current_user.user_id,
            current_user.client_id,
            report_request.filters
        )
        
        if not export_result["success"]:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=export_result["error"]
            )
        
        # Handle different response formats
        if report_request.format == "json":
            return {
                "success": True,
                "message": "Report generated successfully",
                "report": export_result
            }
        elif report_request.format == "csv":
            # Return CSV file
            csv_content = export_result["content"]
            return StreamingResponse(
                io.BytesIO(csv_content.encode('utf-8')),
                media_type="text/csv",
                headers={"Content-Disposition": f"attachment; filename=report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"}
            )
        elif report_request.format == "pdf":
            # Return PDF file
            pdf_content = export_result["content"]
            return StreamingResponse(
                io.BytesIO(pdf_content),
                media_type="application/pdf",
                headers={"Content-Disposition": f"attachment; filename=report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.pdf"}
            )
        else:
            return {
                "success": True,
                "message": "Report generated successfully",
                "report": export_result
            }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating report: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate report: {str(e)}"
        )

@router.get("/templates")
async def get_report_templates(current_user: JWTPayload = Depends(get_current_user)):
    """Get available report templates"""
    try:
        templates = [
            {
                "id": "meeting_summary",
                "name": "Meeting Summary Report",
                "description": "Comprehensive overview of meetings with statistics and trends",
                "available_for": ["customer", "organizer", "admin"]
            },
            {
                "id": "usage_analytics",
                "name": "Usage Analytics Report",
                "description": "Detailed usage and billing analytics",
                "available_for": ["customer", "admin"]
            },
            {
                "id": "ai_insights",
                "name": "AI Insights Report",
                "description": "AI-generated insights and analysis from meetings",
                "available_for": ["customer", "organizer", "admin"]
            },
            {
                "id": "system_overview",
                "name": "System Overview Report",
                "description": "High-level system statistics and performance metrics",
                "available_for": ["admin"]
            },
            {
                "id": "client_analytics",
                "name": "Client Analytics Report",
                "description": "Client-specific analytics and performance metrics",
                "available_for": ["admin"]
            }
        ]
        
        # Filter templates based on user role
        available_templates = [
            template for template in templates
            if current_user.role in template["available_for"]
        ]
        
        return {
            "templates": available_templates,
            "user_role": current_user.role
        }
        
    except Exception as e:
        logger.error(f"Error getting report templates: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get report templates: {str(e)}"
        )

@router.get("/{report_id}/download")
async def download_report(
    report_id: str,
    current_user: JWTPayload = Depends(get_current_user)
):
    """Download a previously generated report"""
    try:
        from ..database.connection import get_db_context
        
        with get_db_context() as db:
            # Get the report
            report = db.query(Report).filter(Report.id == report_id).first()
            
            if not report:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Report not found"
                )
            
            # Check permissions
            if current_user.role in ["customer", "organizer"]:
                if report.user_id != current_user.user_id or report.client_id != current_user.client_id:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Access denied"
                    )
            
            # Regenerate the report
            result = await reporting_service.generate_admin_report(
                current_user.user_id,
                report.report_type,
                json.loads(report.filters_json) if report.filters_json else None
            )
            
            if not result["success"]:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=result["error"]
                )
            
            # Export in the original format
            export_result = await reporting_service.export_report(
                result,
                report.format,
                current_user.user_id,
                current_user.client_id,
                json.loads(report.filters_json) if report.filters_json else None
            )
            
            if not export_result["success"]:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=export_result["error"]
                )
            
            # Return the file
            if report.format == "csv":
                csv_content = export_result["content"]
                return StreamingResponse(
                    io.BytesIO(csv_content.encode('utf-8')),
                    media_type="text/csv",
                    headers={"Content-Disposition": f"attachment; filename={report.title}.csv"}
                )
            elif report.format == "pdf":
                pdf_content = export_result["content"]
                return StreamingResponse(
                    io.BytesIO(pdf_content),
                    media_type="application/pdf",
                    headers={"Content-Disposition": f"attachment; filename={report.title}.pdf"}
                )
            else:
                return export_result
                
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading report: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to download report: {str(e)}"
        )
