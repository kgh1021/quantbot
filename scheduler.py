"""
Scheduler for QuantBot - Job Alerts

Runs periodic searches and sends email notifications for new jobs.
"""
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from typing import List, Dict
import time
import schedule

from quant_job_bot import QuantJobBot
from database import init_db, save_job, get_new_jobs_since, get_user_alerts, get_db_connection
from config.settings import (
    USERS, SMTP_SERVER, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, EMAIL_FROM
)


def send_email(to_email: str, subject: str, html_body: str) -> bool:
    """Send an email notification."""
    if not SMTP_USER or not SMTP_PASSWORD:
        print(f"[ALERT] Email not configured. Would send to {to_email}: {subject}")
        return False

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = EMAIL_FROM
        msg["To"] = to_email

        msg.attach(MIMEText(html_body, "html"))

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(EMAIL_FROM, to_email, msg.as_string())

        print(f"[ALERT] Email sent to {to_email}")
        return True
    except Exception as e:
        print(f"[ERROR] Failed to send email: {e}")
        return False


def format_jobs_html(jobs: List[Dict]) -> str:
    """Format jobs as HTML for email."""
    if not jobs:
        return "<p>No new jobs found.</p>"

    html = """
    <html>
    <head>
        <style>
            body { font-family: Arial, sans-serif; }
            .job { border: 1px solid #ddd; padding: 15px; margin: 10px 0; border-radius: 5px; }
            .job-title { font-size: 18px; font-weight: bold; color: #2c3e50; }
            .company { color: #3498db; font-size: 16px; }
            .location { color: #7f8c8d; }
            .description { margin: 10px 0; }
            .apply-btn { background: #27ae60; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; }
        </style>
    </head>
    <body>
        <h2>New Quant Jobs Found</h2>
    """

    for job in jobs:
        html += f"""
        <div class="job">
            <div class="job-title">{job.get('title', 'N/A')}</div>
            <div class="company">{job.get('company', 'N/A')}</div>
            <div class="location">{job.get('location', 'N/A')}</div>
            <div class="description">{job.get('description', '')}</div>
        """
        if job.get('url'):
            html += f'<a href="{job["url"]}" class="apply-btn">View Job</a>'
        html += "</div>"

    html += """
        <p style="color: #7f8c8d; font-size: 12px;">
            Sent by QuantBot - Your AI-Powered Quant Job Search Assistant
        </p>
    </body>
    </html>
    """
    return html


def run_alert(alert: Dict, bot: QuantJobBot) -> List[Dict]:
    """Run a single alert and return new jobs found."""
    print(f"[ALERT] Running alert for {alert['user_email']}: {alert['role']}")

    results = bot.search_jobs(
        role=alert.get("role", "Quantitative Analyst"),
        location=alert.get("location", ""),
        experience=alert.get("experience", "any"),
        keywords=alert.get("keywords", "")
    )

    jobs = results.get("jobs", [])
    new_jobs = []

    for job in jobs:
        job["source"] = "alert_search"
        job_id = save_job(job)
        if job_id > 0:
            new_jobs.append(job)

    return new_jobs


def run_all_alerts():
    """Run all active alerts for all users."""
    print(f"\n[SCHEDULER] Running alerts at {datetime.now()}")

    init_db()
    bot = QuantJobBot()

    for user in USERS:
        email = user["email"]
        alerts = get_user_alerts(email)

        if not alerts:
            print(f"[ALERT] No alerts configured for {email}")
            continue

        all_new_jobs = []
        for alert in alerts:
            new_jobs = run_alert(alert, bot)
            all_new_jobs.extend(new_jobs)

        if all_new_jobs:
            html = format_jobs_html(all_new_jobs)
            send_email(
                email,
                f"QuantBot: {len(all_new_jobs)} New Jobs Found!",
                html
            )
        else:
            print(f"[ALERT] No new jobs for {email}")

    print(f"[SCHEDULER] Alerts completed at {datetime.now()}\n")


def run_scheduler():
    """Run the scheduler continuously."""
    print("Starting QuantBot Alert Scheduler...")
    print(f"Users configured: {[u['email'] for u in USERS]}")

    # Run daily at 9 AM
    schedule.every().day.at("09:00").do(run_all_alerts)

    # Also run on startup for testing
    print("Running initial alert check...")
    run_all_alerts()

    print("Scheduler running. Press Ctrl+C to stop.")
    while True:
        schedule.run_pending()
        time.sleep(60)


if __name__ == "__main__":
    # For testing, just run once
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "--once":
        run_all_alerts()
    else:
        run_scheduler()
