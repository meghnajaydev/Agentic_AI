import aiosmtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from email.mime.image import MIMEImage
from typing import Optional
from config import settings
import base64
import requests
from io import BytesIO


class EmailService:
    def __init__(self):
        self.smtp_host = settings.SMTP_HOST
        self.smtp_port = settings.SMTP_PORT
        self.smtp_email = settings.SMTP_EMAIL
        self.smtp_password = settings.SMTP_PASSWORD

    async def send_email(
        self, 
        recipient_email: str, 
        subject: str, 
        body: str, 
        pdf_attachment: Optional[bytes] = None,
        image_attachments: Optional[list] = None
    ) -> bool:
        """Send email with optional attachments"""
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.smtp_email
            msg['To'] = recipient_email
            msg['Subject'] = subject
            
            # Add body
            msg.attach(MIMEText(body, 'html'))
            
            # Add PDF attachment if provided
            if pdf_attachment:
                pdf_part = MIMEApplication(pdf_attachment, _subtype='pdf')
                pdf_part.add_header('Content-Disposition', 'attachment', filename='research_report.pdf')
                msg.attach(pdf_part)
            
            # Add image attachments if provided
            if image_attachments:
                for i, img_url in enumerate(image_attachments[:5]):  # Limit to 5 images
                    try:
                        img_data = await self.download_image(img_url)
                        if img_data:
                            img_part = MIMEImage(img_data.getvalue())
                            img_part.add_header('Content-Disposition', 'attachment', filename=f'image_{i+1}.png')
                            msg.attach(img_part)
                    except:
                        continue
            
            # Send email
            await aiosmtplib.send(
                message=msg,
                hostname=self.smtp_host,
                port=self.smtp_port,
                username=self.smtp_email,
                password=self.smtp_password,
                use_tls=True
            )
            
            return True
            
        except Exception as e:
            print(f"Email sending failed: {e}")
            return False

    async def download_image(self, url: str) -> Optional[BytesIO]:
        """Download image from URL"""
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                return BytesIO(response.content)
        except:
            pass
        return None

    def format_email_body(self, topic: str, summary: str, sentiment: dict, sources: list) -> str:
        """Format HTML email body"""
        sentiment_color = {
            'Positive': '#10B981',
            'Negative': '#EF4444',
            'Neutral': '#64748B'
        }.get(sentiment.get('classification', 'Unknown'), '#64748B')
        
        html_body = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .header {{ background-color: #1E3A5F; color: white; padding: 20px; text-align: center; }}
                .content {{ padding: 20px; }}
                .summary {{ background-color: #F8FAFC; padding: 15px; border-left: 4px solid #3B82F6; margin: 15px 0; }}
                .sentiment {{ display: inline-block; padding: 5px 10px; border-radius: 20px; color: white; background-color: {sentiment_color}; font-weight: bold; }}
                .sources {{ background-color: #F1F5F9; padding: 15px; margin: 15px 0; }}
                .footer {{ background-color: #F1F5F9; padding: 15px; text-align: center; font-size: 12px; color: #64748B; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>AI Research Report</h1>
                <h2>Topic: {topic}</h2>
            </div>
            
            <div class="content">
                <h3>Executive Summary</h3>
                <div class="summary">
                    {summary}
                </div>
                
                <h3>Sentiment Analysis</h3>
                <p>
                    <span class="sentiment">{sentiment.get('classification', 'Unknown')}</span>
                    <br>
                    <strong>Polarity:</strong> {sentiment.get('polarity', 0):.3f} | 
                    <strong>Subjectivity:</strong> {sentiment.get('subjectivity', 0):.3f}
                </p>
                
                <div class="sources">
                    <h3>Sources</h3>
                    <ul>
        """
        
        for source in sources:
            html_body += f"<li>{source}</li>"
        
        html_body += """
                    </ul>
                </div>
            </div>
            
            <div class="footer">
                Generated by AI Web Scraping Agent | ReportLab PDF Generation
            </div>
        </body>
        </html>
        """
        
        return html_body