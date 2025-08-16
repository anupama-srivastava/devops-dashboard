import json
import csv
import io
from datetime import datetime
from typing import List, Dict, Any
import os
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from search_history_service import SearchHistoryService

class ExportService:
    def __init__(self, search_history_service: SearchHistoryService):
        self.search_service = search_history_service
        
    def export_favorites_to_csv(self, user_id: str) -> str:
        """Export user's favorites to CSV format"""
        favorites = self.search_service.get_favorites(user_id)
        
        if not favorites:
            return "No favorites found"
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write headers
        writer.writerow(['Repository', 'Owner', 'Stars', 'Language', 'Description', 'URL', 'Added Date'])
        
        # Write data
        for fav in favorites:
            data = fav.get('data', {})
            writer.writerow([
                fav.get('repo', ''),
                fav.get('owner', ''),
                data.get('stars', 0),
                data.get('language', 'N/A'),
                data.get('description', 'No description'),
                data.get('url', ''),
                fav.get('added_at', '')
            ])
        
        return output.getvalue()
    
    def export_search_history_to_csv(self, user_id: str) -> str:
        """Export user's search history to CSV format"""
        history = self.search_service.get_search_history(user_id, limit=1000)
        
        if not history:
            return "No search history found"
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write headers
        writer.writerow(['Query', 'Type', 'Timestamp', 'Metadata'])
        
        # Write data
        for entry in history:
            writer.writerow([
                entry.get('query', ''),
                entry.get('type', ''),
                entry.get('timestamp', ''),
                json.dumps(entry.get('metadata', {}))
            ])
        
        return output.getvalue()
    
    def generate_favorites_pdf_report(self, user_id: str) -> bytes:
        """Generate PDF report of user's favorites"""
        favorites = self.search_service.get_favorites(user_id)
        
        if not favorites:
            return b"No favorites found"
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        styles = getSampleStyleSheet()
        
        # Create custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            alignment=1  # Center alignment
        )
        
        # Build document content
        story = []
        
        # Title
        story.append(Paragraph("GitHub Favorites Report", title_style))
        story.append(Spacer(1, 20))
        
        # Report info
        report_date = datetime.now().strftime("%B %d, %Y")
        story.append(Paragraph(f"Generated on: {report_date}", styles['Normal']))
        story.append(Paragraph(f"Total favorites: {len(favorites)}", styles['Normal']))
        story.append(Spacer(1, 20))
        
        # Create table data
        table_data = [['Repository', 'Owner', 'Stars', 'Language', 'Description']]
        
        for fav in favorites:
            data = fav.get('data', {})
            repo_name = fav.get('repo', '')
            owner = fav.get('owner', '')
            stars = str(data.get('stars', 0))
            language = data.get('language', 'N/A')
            description = data.get('description', 'No description')[:50] + '...' if len(data.get('description', '')) > 50 else data.get('description', 'No description')
            
            table_data.append([repo_name, owner, stars, language, description])
        
        # Create table
        table = Table(table_data, colWidths=[2*inch, 1.5*inch, 0.8*inch, 1*inch, 2.5*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        
        story.append(table)
        
        # Build PDF
        doc.build(story)
        buffer.seek(0)
        return buffer.read()
    
    def generate_search_analytics_pdf(self, user_id: str) -> bytes:
        """Generate PDF report of user's search analytics"""
        analytics = self.search_service.get_search_analytics(user_id)
        
        if not analytics:
            return b"No search analytics found"
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        styles = getSampleStyleSheet()
        
        # Create custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            alignment=1  # Center alignment
        )
        
        # Build document content
        story = []
        
        # Title
        story.append(Paragraph("Search Analytics Report", title_style))
        story.append(Spacer(1, 20))
        
        # Report info
        report_date = datetime.now().strftime("%B %d, %Y")
        story.append(Paragraph(f"Generated on: {report_date}", styles['Normal']))
        story.append(Spacer(1, 20))
        
        # Analytics summary
        story.append(Paragraph("Search Summary", styles['Heading2']))
        story.append(Paragraph(f"Total searches: {analytics.get('total_searches', 0)}", styles['Normal']))
        
        # Search types
        if analytics.get('search_types'):
            story.append(Paragraph("Search Types Distribution", styles['Heading3']))
            for search_type, count in analytics['search_types'].items():
                story.append(Paragraph(f"{search_type}: {count}", styles['Normal']))
        
        # Top queries
        if analytics.get('top_queries'):
            story.append(Paragraph("Top Search Queries", styles['Heading3']))
            for query, count in analytics['top_queries']:
                story.append(Paragraph(f"{query}: {count} times", styles['Normal']))
        
        # Build PDF
        doc.build(story)
        buffer.seek(0)
        return buffer.read()
    
    def bulk_export_all_data(self, user_id: str) -> Dict[str, str]:
        """Export all user data (favorites and search history)"""
        return {
            'favorites_csv': self.export_favorites_to_csv(user_id),
            'search_history_csv': self.export_search_history_to_csv(user_id),
            'favorites_json': self.search_service.export_favorites(user_id, 'json'),
            'search_history_json': self.search_service.export_search_history(user_id, 'json')
        }
    
    def export_favorites_to_csv(self, user_id: str) -> str:
        """Export favorites to CSV format"""
        return self.export_favorites_to_csv(user_id)
    
    def export_search_history_to_csv(self, user_id: str) -> str:
        """Export search history to CSV format"""
        return self.export_search_history_to_csv(user_id)
