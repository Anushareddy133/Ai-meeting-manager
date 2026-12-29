import os
import json
import csv
import io
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy import func
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from ..database.connection import get_db_context
from ..models.meeting import Meeting
from ..models.user import User
from ..models.client import Client
from ..models.department import Department
from ..models.usage_tracking import UsageTracking, BillingPeriod
from ..models.transcript import Transcript
from ..models.summary import Summary
from ..models.tag import Tag
from ..models.recording import Recording
from ..models.report import Report
import logging

logger = logging.getLogger(__name__)

class ReportingService:
    def __init__(self):
        self.report_templates = {
            "meeting_summary": "Meeting Summary Report",
            "usage_analytics": "Usage Analytics Report",
            "billing_summary": "Billing Summary Report",
            "ai_insights": "AI Insights Report",
            "department_overview": "Department Overview Report"
        }
    
    async def generate_customer_report(
        self,
        user_id: str,
        report_type: str,
        filters: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Generate report for customer (own meetings only)"""
        try:
            with get_db_context() as db:
                user = db.query(User).filter(User.id == user_id).first()
                if not user:
                    return {"success": False, "error": "User not found"}
                
                # Apply role-based filtering
                query = db.query(Meeting).filter(Meeting.client_id == user.client_id)
                
                # Apply date filters
                if filters:
                    if filters.get("date_from"):
                        query = query.filter(Meeting.start_time >= filters["date_from"])
                    if filters.get("date_to"):
                        query = query.filter(Meeting.start_time <= filters["date_to"])
                    if filters.get("status"):
                        query = query.filter(Meeting.status == filters["status"])
                
                meetings = query.all()
                
                if report_type == "meeting_summary":
                    return await self._generate_meeting_summary_report(meetings, user)
                elif report_type == "usage_analytics":
                    return await self._generate_usage_analytics_report(user_id, user.client_id, filters)
                elif report_type == "ai_insights":
                    return await self._generate_ai_insights_report(meetings, user)
                else:
                    return {"success": False, "error": "Invalid report type"}
                    
        except Exception as e:
            logger.error(f"Error generating customer report: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def generate_organizer_report(
        self,
        user_id: str,
        report_type: str,
        filters: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Generate report for organizer (scheduled meetings)"""
        try:
            with get_db_context() as db:
                user = db.query(User).filter(User.id == user_id).first()
                if not user:
                    return {"success": False, "error": "User not found"}
                
                # Get meetings organized by this user
                query = db.query(Meeting).filter(Meeting.organizer_id == user_id)
                
                # Apply filters
                if filters:
                    if filters.get("date_from"):
                        query = query.filter(Meeting.start_time >= filters["date_from"])
                    if filters.get("date_to"):
                        query = query.filter(Meeting.start_time <= filters["date_to"])
                    if filters.get("status"):
                        query = query.filter(Meeting.status == filters["status"])
                
                meetings = query.all()
                
                if report_type == "meeting_summary":
                    return await self._generate_meeting_summary_report(meetings, user)
                elif report_type == "organizer_performance":
                    return await self._generate_organizer_performance_report(meetings, user)
                elif report_type == "ai_insights":
                    return await self._generate_ai_insights_report(meetings, user)
                else:
                    return {"success": False, "error": "Invalid report type"}
                    
        except Exception as e:
            logger.error(f"Error generating organizer report: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def generate_admin_report(
        self,
        user_id: str,
        report_type: str,
        filters: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Generate report for admin (all clients/departments)"""
        try:
            with get_db_context() as db:
                user = db.query(User).filter(User.id == user_id).first()
                if not user:
                    return {"success": False, "error": "User not found"}
                
                if user.role != "admin":
                    return {"success": False, "error": "Admin access required"}
                
                # Get all meetings
                query = db.query(Meeting)
                
                # Apply filters
                if filters:
                    if filters.get("client_id"):
                        query = query.filter(Meeting.client_id == filters["client_id"])
                    if filters.get("department_id"):
                        query = query.filter(Meeting.department_id == filters["department_id"])
                    if filters.get("date_from"):
                        query = query.filter(Meeting.start_time >= filters["date_from"])
                    if filters.get("date_to"):
                        query = query.filter(Meeting.start_time <= filters["date_to"])
                
                meetings = query.all()
                
                if report_type == "system_overview":
                    return await self._generate_system_overview_report(meetings, filters)
                elif report_type == "meeting_summary":
                    return await self._generate_meeting_summary_report(meetings, user)
                elif report_type == "client_analytics":
                    return await self._generate_client_analytics_report(filters)
                elif report_type == "department_analytics":
                    return await self._generate_department_analytics_report(filters)
                elif report_type == "billing_summary":
                    return await self._generate_billing_summary_report(filters)
                else:
                    return {"success": False, "error": "Invalid report type"}
                    
        except Exception as e:
            logger.error(f"Error generating admin report: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def _generate_meeting_summary_report(
        self,
        meetings: List[Meeting],
        user: User
    ) -> Dict[str, Any]:
        """Generate meeting summary report"""
        try:
            total_meetings = len(meetings)
            completed_meetings = len([m for m in meetings if m.status == "completed"])
            cancelled_meetings = len([m for m in meetings if m.status == "cancelled"])
            
            # Calculate average meeting duration
            durations = []
            for meeting in meetings:
                if meeting.start_time and meeting.end_time:
                    duration = (meeting.end_time - meeting.start_time).total_seconds() / 3600  # hours
                    durations.append(duration)
            
            avg_duration = sum(durations) / len(durations) if durations else 0
            
            # Get meeting statistics by month
            monthly_stats = {}
            for meeting in meetings:
                month_key = meeting.start_time.strftime("%Y-%m") if meeting.start_time else "Unknown"
                if month_key not in monthly_stats:
                    monthly_stats[month_key] = {"total": 0, "completed": 0, "cancelled": 0}
                monthly_stats[month_key]["total"] += 1
                if meeting.status == "completed":
                    monthly_stats[month_key]["completed"] += 1
                elif meeting.status == "cancelled":
                    monthly_stats[month_key]["cancelled"] += 1
            
            return {
                "success": True,
                "report_type": "meeting_summary",
                "user_id": user.id,
                "user_role": user.role,
                "generated_at": datetime.utcnow().isoformat(),
                "data": {
                    "total_meetings": total_meetings,
                    "completed_meetings": completed_meetings,
                    "cancelled_meetings": cancelled_meetings,
                    "completion_rate": (completed_meetings / total_meetings * 100) if total_meetings > 0 else 0,
                    "average_duration_hours": round(avg_duration, 2),
                    "monthly_breakdown": monthly_stats,
                    "meetings": [
                        {
                            "id": meeting.id,
                            "title": meeting.title,
                            "start_time": meeting.start_time.isoformat() if meeting.start_time else None,
                            "end_time": meeting.end_time.isoformat() if meeting.end_time else None,
                            "status": meeting.status,
                            "duration_hours": round((meeting.end_time - meeting.start_time).total_seconds() / 3600, 2) if meeting.start_time and meeting.end_time else None
                        }
                        for meeting in meetings
                    ]
                }
            }
            
        except Exception as e:
            logger.error(f"Error generating meeting summary report: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def _generate_usage_analytics_report(
        self,
        user_id: str,
        client_id: str,
        filters: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Generate usage analytics report"""
        try:
            with get_db_context() as db:
                # Get usage tracking data
                query = db.query(UsageTracking).filter(UsageTracking.client_id == client_id)
                
                if filters and filters.get("date_from"):
                    query = query.filter(UsageTracking.created_at >= filters["date_from"])
                if filters and filters.get("date_to"):
                    query = query.filter(UsageTracking.created_at <= filters["date_to"])
                
                usage_records = query.all()
                
                # Calculate usage statistics
                total_cost = sum(record.total_cost for record in usage_records)
                usage_by_type = {}
                
                for record in usage_records:
                    if record.usage_type not in usage_by_type:
                        usage_by_type[record.usage_type] = {
                            "count": 0,
                            "total_cost": 0.0,
                            "quantity": 0
                        }
                    usage_by_type[record.usage_type]["count"] += 1
                    usage_by_type[record.usage_type]["total_cost"] += float(record.total_cost)
                    usage_by_type[record.usage_type]["quantity"] += record.quantity
                
                # Get monthly usage trends
                monthly_usage = {}
                for record in usage_records:
                    month_key = record.created_at.strftime("%Y-%m")
                    if month_key not in monthly_usage:
                        monthly_usage[month_key] = {"cost": 0.0, "count": 0}
                    monthly_usage[month_key]["cost"] += float(record.total_cost)
                    monthly_usage[month_key]["count"] += 1
                
                return {
                    "success": True,
                    "report_type": "usage_analytics",
                    "client_id": client_id,
                    "generated_at": datetime.utcnow().isoformat(),
                    "data": {
                        "total_cost": float(total_cost),
                        "total_records": len(usage_records),
                        "usage_by_type": usage_by_type,
                        "monthly_trends": monthly_usage,
                        "average_cost_per_record": float(total_cost / len(usage_records)) if usage_records else 0
                    }
                }
                
        except Exception as e:
            logger.error(f"Error generating usage analytics report: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def _generate_ai_insights_report(
        self,
        meetings: List[Meeting],
        user: User
    ) -> Dict[str, Any]:
        """Generate AI insights report"""
        try:
            with get_db_context() as db:
                meeting_ids = [meeting.id for meeting in meetings]
                
                # Get AI-generated data
                transcripts = db.query(Transcript).filter(Transcript.meeting_id.in_(meeting_ids)).all()
                summaries = db.query(Summary).filter(Summary.meeting_id.in_(meeting_ids)).all()
                ai_tags = db.query(Tag).filter(
                    Tag.meeting_id.in_(meeting_ids),
                    Tag.is_ai_generated == True
                ).all()
                
                # Calculate AI insights
                total_transcript_chunks = len(transcripts)
                total_summaries = len(summaries)
                total_ai_tags = len(ai_tags)
                
                # Get tag categories
                tag_categories = {}
                for tag in ai_tags:
                    category = tag.category or "general"
                    if category not in tag_categories:
                        tag_categories[category] = 0
                    tag_categories[category] += 1
                
                # Calculate average confidence for AI tags
                avg_confidence = sum(tag.confidence for tag in ai_tags) / len(ai_tags) if ai_tags else 0
                
                return {
                    "success": True,
                    "report_type": "ai_insights",
                    "user_id": user.id,
                    "generated_at": datetime.utcnow().isoformat(),
                    "data": {
                        "total_meetings_analyzed": len(meetings),
                        "total_transcript_chunks": total_transcript_chunks,
                        "total_summaries": total_summaries,
                        "total_ai_tags": total_ai_tags,
                        "average_tag_confidence": round(avg_confidence, 3),
                        "tag_categories": tag_categories,
                        "ai_utilization_rate": (len([m for m in meetings if any(t.meeting_id == m.id for t in transcripts)]) / len(meetings) * 100) if meetings else 0
                    }
                }
                
        except Exception as e:
            logger.error(f"Error generating AI insights report: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def _generate_system_overview_report(
        self,
        meetings: List[Meeting],
        filters: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Generate system overview report for admin"""
        try:
            with get_db_context() as db:
                # Get system statistics
                total_clients = db.query(Client).count()
                total_users = db.query(User).count()
                total_departments = db.query(Department).count()
                
                # Meeting statistics
                total_meetings = len(meetings)
                completed_meetings = len([m for m in meetings if m.status == "completed"])
                
                # Usage statistics
                from sqlalchemy import func
                total_usage_cost = db.query(func.sum(UsageTracking.total_cost)).scalar() or 0
                
                # Recent activity (last 30 days)
                thirty_days_ago = datetime.utcnow() - timedelta(days=30)
                recent_meetings = len([m for m in meetings if m.created_at >= thirty_days_ago])
                
                return {
                    "success": True,
                    "report_type": "system_overview",
                    "generated_at": datetime.utcnow().isoformat(),
                    "data": {
                        "total_clients": total_clients,
                        "total_users": total_users,
                        "total_departments": total_departments,
                        "total_meetings": total_meetings,
                        "completed_meetings": completed_meetings,
                        "completion_rate": (completed_meetings / total_meetings * 100) if total_meetings > 0 else 0,
                        "total_revenue": float(total_usage_cost),
                        "recent_activity": {
                            "meetings_last_30_days": recent_meetings
                        }
                    }
                }
                
        except Exception as e:
            logger.error(f"Error generating system overview report: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def export_report(
        self,
        report_data: Dict[str, Any],
        format: str = "json",
        user_id: str = None,
        client_id: str = None,
        filters: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Export report in specified format and save to database"""
        try:
            # Generate the report content
            if format == "json":
                export_result = {
                    "success": True,
                    "format": "json",
                    "data": report_data,
                    "exported_at": datetime.utcnow().isoformat()
                }
            elif format == "csv":
                export_result = await self._export_csv(report_data)
            elif format == "pdf":
                export_result = await self._export_pdf(report_data)
            else:
                return {"success": False, "error": "Unsupported export format"}
            
            # Save report to database if user_id and client_id are provided
            if user_id and client_id and export_result["success"]:
                await self._save_report_to_db(
                    report_data, 
                    format, 
                    user_id, 
                    client_id, 
                    filters,
                    export_result
                )
            
            return export_result
                
        except Exception as e:
            logger.error(f"Error exporting report: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def _save_report_to_db(
        self,
        report_data: Dict[str, Any],
        format: str,
        user_id: str,
        client_id: str,
        filters: Dict[str, Any],
        export_result: Dict[str, Any]
    ) -> None:
        """Save report metadata to database"""
        try:
            with get_db_context() as db:
                # Create report title based on type and date
                report_type = report_data.get("report_type", "unknown")
                title = f"{report_type.replace('_', ' ').title()} Report - {datetime.utcnow().strftime('%Y-%m-%d')}"
                
                # Create description based on report type
                description = f"Generated {report_type.replace('_', ' ')} report in {format.upper()} format"
                
                # Calculate file size if content exists
                file_size = None
                if format in ["csv", "pdf"] and "content" in export_result:
                    file_size = len(export_result["content"])
                
                # Create report record
                report = Report(
                    user_id=user_id,
                    client_id=client_id,
                    report_type=report_type,
                    format=format,
                    title=title,
                    description=description,
                    filters_json=json.dumps(filters) if filters else None,
                    file_size_bytes=file_size,
                    status="completed"
                )
                
                db.add(report)
                db.commit()
                
                logger.info(f"Report saved to database: {report.id}")
                
        except Exception as e:
            logger.error(f"Error saving report to database: {str(e)}")
            # Don't raise exception as this is not critical for report generation
    
    async def _export_csv(self, report_data: Dict[str, Any]) -> Dict[str, Any]:
        """Export report as CSV"""
        try:
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Write header
            writer.writerow(["Report Type", report_data.get("report_type", "Unknown")])
            writer.writerow(["Generated At", report_data.get("generated_at", "Unknown")])
            writer.writerow(["User Role", report_data.get("user_role", "Unknown")])
            writer.writerow([])  # Empty row
            
            # Write data based on report type
            data = report_data.get("data", {})
            
            if report_data.get("report_type") == "meeting_summary":
                # Write summary statistics
                writer.writerow(["Summary Statistics"])
                writer.writerow(["Total Meetings", data.get("total_meetings", 0)])
                writer.writerow(["Completed Meetings", data.get("completed_meetings", 0)])
                writer.writerow(["Cancelled Meetings", data.get("cancelled_meetings", 0)])
                writer.writerow(["Completion Rate (%)", f"{data.get('completion_rate', 0):.2f}"])
                writer.writerow(["Average Duration (hours)", f"{data.get('average_duration_hours', 0):.2f}"])
                writer.writerow([])  # Empty row
                
                # Write monthly breakdown
                writer.writerow(["Monthly Breakdown"])
                writer.writerow(["Month", "Total", "Completed", "Cancelled"])
                monthly_breakdown = data.get("monthly_breakdown", {})
                for month, stats in monthly_breakdown.items():
                    writer.writerow([month, stats.get("total", 0), stats.get("completed", 0), stats.get("cancelled", 0)])
                writer.writerow([])  # Empty row
                
                # Write individual meetings
                writer.writerow(["Individual Meetings"])
                writer.writerow(["ID", "Title", "Start Time", "End Time", "Status", "Duration (hours)"])
                meetings = data.get("meetings", [])
                for meeting in meetings:
                    writer.writerow([
                        meeting.get("id", ""),
                        meeting.get("title", ""),
                        meeting.get("start_time", ""),
                        meeting.get("end_time", ""),
                        meeting.get("status", ""),
                        meeting.get("duration_hours", "")
                    ])
            
            elif report_data.get("report_type") == "system_overview":
                # Write system overview data
                writer.writerow(["System Overview"])
                writer.writerow(["Total Clients", data.get("total_clients", 0)])
                writer.writerow(["Total Users", data.get("total_users", 0)])
                writer.writerow(["Total Departments", data.get("total_departments", 0)])
                writer.writerow(["Total Meetings", data.get("total_meetings", 0)])
                writer.writerow(["Completed Meetings", data.get("completed_meetings", 0)])
                writer.writerow(["Completion Rate (%)", f"{data.get('completion_rate', 0):.2f}"])
                writer.writerow(["Total Revenue", f"${data.get('total_revenue', 0):.2f}"])
                writer.writerow(["Meetings Last 30 Days", data.get("recent_activity", {}).get("meetings_last_30_days", 0)])
            
            elif report_data.get("report_type") == "client_analytics":
                # Write client analytics data
                writer.writerow(["Client Analytics"])
                writer.writerow(["Total Clients", data.get("total_clients", 0)])
                writer.writerow([])  # Empty row
                writer.writerow(["Client Statistics"])
                writer.writerow(["Client ID", "Client Name", "Total Meetings", "Completed Meetings", "Completion Rate (%)"])
                client_stats = data.get("client_statistics", [])
                for client in client_stats:
                    writer.writerow([
                        client.get("client_id", ""),
                        client.get("client_name", ""),
                        client.get("total_meetings", 0),
                        client.get("completed_meetings", 0),
                        f"{client.get('completion_rate', 0):.2f}"
                    ])
            
            elif report_data.get("report_type") == "department_analytics":
                # Write department analytics data
                writer.writerow(["Department Analytics"])
                writer.writerow(["Total Departments", data.get("total_departments", 0)])
                writer.writerow([])  # Empty row
                writer.writerow(["Department Statistics"])
                writer.writerow(["Department ID", "Department Name", "Total Meetings", "Completed Meetings", "Completion Rate (%)"])
                dept_stats = data.get("department_statistics", [])
                for dept in dept_stats:
                    writer.writerow([
                        dept.get("department_id", ""),
                        dept.get("department_name", ""),
                        dept.get("total_meetings", 0),
                        dept.get("completed_meetings", 0),
                        f"{dept.get('completion_rate', 0):.2f}"
                    ])
            
            elif report_data.get("report_type") == "billing_summary":
                # Write billing summary data
                writer.writerow(["Billing Summary"])
                writer.writerow(["Total Revenue", f"${data.get('total_revenue', 0):.2f}"])
                writer.writerow(["Total Records", data.get("total_records", 0)])
                writer.writerow(["Average Cost per Record", f"${data.get('average_cost_per_record', 0):.2f}"])
                writer.writerow([])  # Empty row
                
                # Write usage type breakdown
                writer.writerow(["Usage Type Breakdown"])
                writer.writerow(["Usage Type", "Total Cost", "Record Count"])
                usage_breakdown = data.get("usage_type_breakdown", {})
                for usage_type, stats in usage_breakdown.items():
                    writer.writerow([
                        usage_type,
                        f"${stats.get('total_cost', 0):.2f}",
                        stats.get("record_count", 0)
                    ])
            
            csv_content = output.getvalue()
            output.close()
            
            return {
                "success": True,
                "format": "csv",
                "content": csv_content,
                "exported_at": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error exporting CSV: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def _export_pdf(self, report_data: Dict[str, Any]) -> Dict[str, Any]:
        """Export report as PDF"""
        try:
            output = io.BytesIO()
            doc = SimpleDocTemplate(output, pagesize=A4)
            story = []
            styles = getSampleStyleSheet()
            
            # Title style
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=16,
                spaceAfter=30,
                alignment=1  # Center alignment
            )
            
            # Add title
            title = Paragraph(f"{report_data.get('report_type', 'Report').replace('_', ' ').title()} Report", title_style)
            story.append(title)
            story.append(Spacer(1, 12))
            
            # Add report metadata
            metadata_data = [
                ["Generated At", report_data.get("generated_at", "Unknown")],
                ["User Role", report_data.get("user_role", "Unknown")],
                ["Report Type", report_data.get("report_type", "Unknown")]
            ]
            metadata_table = Table(metadata_data, colWidths=[2*inch, 4*inch])
            metadata_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
                ('BACKGROUND', (0, 0), (0, -1), colors.grey),
                ('TEXTCOLOR', (0, 0), (0, -1), colors.whitesmoke),
            ]))
            story.append(metadata_table)
            story.append(Spacer(1, 20))
            
            # Add data based on report type
            data = report_data.get("data", {})
            
            if report_data.get("report_type") == "meeting_summary":
                # Summary statistics
                story.append(Paragraph("Summary Statistics", styles['Heading2']))
                summary_data = [
                    ["Metric", "Value"],
                    ["Total Meetings", str(data.get("total_meetings", 0))],
                    ["Completed Meetings", str(data.get("completed_meetings", 0))],
                    ["Cancelled Meetings", str(data.get("cancelled_meetings", 0))],
                    ["Completion Rate (%)", f"{data.get('completion_rate', 0):.2f}"],
                    ["Average Duration (hours)", f"{data.get('average_duration_hours', 0):.2f}"]
                ]
                summary_table = Table(summary_data, colWidths=[3*inch, 2*inch])
                summary_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, -1), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                story.append(summary_table)
                story.append(Spacer(1, 20))
                
                # Monthly breakdown
                story.append(Paragraph("Monthly Breakdown", styles['Heading2']))
                monthly_data = [["Month", "Total", "Completed", "Cancelled"]]
                monthly_breakdown = data.get("monthly_breakdown", {})
                for month, stats in monthly_breakdown.items():
                    monthly_data.append([
                        month,
                        str(stats.get("total", 0)),
                        str(stats.get("completed", 0)),
                        str(stats.get("cancelled", 0))
                    ])
                monthly_table = Table(monthly_data, colWidths=[1.5*inch, 1*inch, 1*inch, 1*inch])
                monthly_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, -1), 9),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                story.append(monthly_table)
                story.append(Spacer(1, 20))
                
                # Individual meetings (limit to first 10 for PDF)
                story.append(Paragraph("Recent Meetings", styles['Heading2']))
                meetings_data = [["Title", "Start Time", "Status", "Duration (hrs)"]]
                meetings = data.get("meetings", [])[:10]  # Limit to first 10
                for meeting in meetings:
                    meetings_data.append([
                        meeting.get("title", "")[:30] + "..." if len(meeting.get("title", "")) > 30 else meeting.get("title", ""),
                        meeting.get("start_time", "")[:10] if meeting.get("start_time") else "",
                        meeting.get("status", ""),
                        str(meeting.get("duration_hours", "")) if meeting.get("duration_hours") else ""
                    ])
                meetings_table = Table(meetings_data, colWidths=[2*inch, 1.5*inch, 1*inch, 1*inch])
                meetings_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, -1), 8),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                story.append(meetings_table)
            
            elif report_data.get("report_type") == "system_overview":
                # System overview data
                story.append(Paragraph("System Overview", styles['Heading2']))
                overview_data = [
                    ["Metric", "Value"],
                    ["Total Clients", str(data.get("total_clients", 0))],
                    ["Total Users", str(data.get("total_users", 0))],
                    ["Total Departments", str(data.get("total_departments", 0))],
                    ["Total Meetings", str(data.get("total_meetings", 0))],
                    ["Completed Meetings", str(data.get("completed_meetings", 0))],
                    ["Completion Rate (%)", f"{data.get('completion_rate', 0):.2f}"],
                    ["Total Revenue", f"${data.get('total_revenue', 0):.2f}"],
                    ["Meetings Last 30 Days", str(data.get("recent_activity", {}).get("meetings_last_30_days", 0))]
                ]
                overview_table = Table(overview_data, colWidths=[3*inch, 2*inch])
                overview_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, -1), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                story.append(overview_table)
            
            # Build PDF
            doc.build(story)
            pdf_content = output.getvalue()
            output.close()
            
            return {
                "success": True,
                "format": "pdf",
                "content": pdf_content,
                "exported_at": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error exporting PDF: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def _generate_client_analytics_report(
        self,
        filters: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Generate client analytics report for admin"""
        try:
            with get_db_context() as db:
                # Get all clients
                clients = db.query(Client).all()
                
                client_stats = []
                for client in clients:
                    # Get meetings for this client
                    meetings = db.query(Meeting).filter(Meeting.client_id == client.id).all()
                    
                    # Apply date filters if provided
                    if filters:
                        if filters.get("date_from"):
                            meetings = [m for m in meetings if m.start_time and m.start_time >= filters["date_from"]]
                        if filters.get("date_to"):
                            meetings = [m for m in meetings if m.start_time and m.start_time <= filters["date_to"]]
                    
                    completed_meetings = len([m for m in meetings if m.status == "completed"])
                    total_meetings = len(meetings)
                    
                    client_stats.append({
                        "client_id": client.id,
                        "client_name": client.name,
                        "total_meetings": total_meetings,
                        "completed_meetings": completed_meetings,
                        "completion_rate": (completed_meetings / total_meetings * 100) if total_meetings > 0 else 0
                    })
                
                return {
                    "success": True,
                    "report_type": "client_analytics",
                    "generated_at": datetime.utcnow().isoformat(),
                    "data": {
                        "total_clients": len(clients),
                        "client_statistics": client_stats
                    }
                }
                
        except Exception as e:
            logger.error(f"Error generating client analytics report: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def _generate_department_analytics_report(
        self,
        filters: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Generate department analytics report for admin"""
        try:
            with get_db_context() as db:
                # Get all departments
                departments = db.query(Department).all()
                
                department_stats = []
                for dept in departments:
                    # Get meetings for this department
                    meetings = db.query(Meeting).filter(Meeting.department_id == dept.id).all()
                    
                    # Apply date filters if provided
                    if filters:
                        if filters.get("date_from"):
                            meetings = [m for m in meetings if m.start_time and m.start_time >= filters["date_from"]]
                        if filters.get("date_to"):
                            meetings = [m for m in meetings if m.start_time and m.start_time <= filters["date_to"]]
                    
                    completed_meetings = len([m for m in meetings if m.status == "completed"])
                    total_meetings = len(meetings)
                    
                    department_stats.append({
                        "department_id": dept.id,
                        "department_name": dept.name,
                        "total_meetings": total_meetings,
                        "completed_meetings": completed_meetings,
                        "completion_rate": (completed_meetings / total_meetings * 100) if total_meetings > 0 else 0
                    })
                
                return {
                    "success": True,
                    "report_type": "department_analytics",
                    "generated_at": datetime.utcnow().isoformat(),
                    "data": {
                        "total_departments": len(departments),
                        "department_statistics": department_stats
                    }
                }
                
        except Exception as e:
            logger.error(f"Error generating department analytics report: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def _generate_billing_summary_report(
        self,
        filters: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Generate billing summary report for admin"""
        try:
            with get_db_context() as db:
                # Get usage tracking data
                query = db.query(UsageTracking)
                
                if filters:
                    if filters.get("date_from"):
                        query = query.filter(UsageTracking.created_at >= filters["date_from"])
                    if filters.get("date_to"):
                        query = query.filter(UsageTracking.created_at <= filters["date_to"])
                
                usage_records = query.all()
                
                # Calculate billing statistics
                total_revenue = sum(float(record.total_cost) for record in usage_records)
                
                # Group by client
                client_billing = {}
                for record in usage_records:
                    if record.client_id not in client_billing:
                        client_billing[record.client_id] = {
                            "total_cost": 0.0,
                            "record_count": 0
                        }
                    client_billing[record.client_id]["total_cost"] += float(record.total_cost)
                    client_billing[record.client_id]["record_count"] += 1
                
                # Group by usage type
                usage_type_stats = {}
                for record in usage_records:
                    if record.usage_type not in usage_type_stats:
                        usage_type_stats[record.usage_type] = {
                            "total_cost": 0.0,
                            "record_count": 0
                        }
                    usage_type_stats[record.usage_type]["total_cost"] += float(record.total_cost)
                    usage_type_stats[record.usage_type]["record_count"] += 1
                
                return {
                    "success": True,
                    "report_type": "billing_summary",
                    "generated_at": datetime.utcnow().isoformat(),
                    "data": {
                        "total_revenue": total_revenue,
                        "total_records": len(usage_records),
                        "client_billing": client_billing,
                        "usage_type_breakdown": usage_type_stats,
                        "average_cost_per_record": total_revenue / len(usage_records) if usage_records else 0
                    }
                }
                
        except Exception as e:
            logger.error(f"Error generating billing summary report: {str(e)}")
            return {"success": False, "error": str(e)}

# Global instance
reporting_service = ReportingService()
