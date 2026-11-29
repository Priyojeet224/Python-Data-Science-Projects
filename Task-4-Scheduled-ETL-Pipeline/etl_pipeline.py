import os
import time
import logging
import smtplib
import subprocess
from datetime import datetime
from email.mime.text import MIMEText
import schedule
from sqlalchemy import create_engine, text

# 1. Configure persistent trace logging (writes to both file and console)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler("etl_pipeline.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

STEPS = [
    ("EXTRACT", os.path.join(BASE_DIR, "Task-1-Web-Scraper"), "scraper.py"),
    ("TRANSFORM", os.path.join(BASE_DIR, "Task-2-Data-Cleaning"), "clean_data.py"),
    ("LOAD", os.path.join(BASE_DIR, "Task-3-Database-Ingestion"), "db_loader.py"),
]

def dispatch_alert(subject: str, body: str):
    """Dispatches summary/error alerts via SMTP if configured, and persists alert payload locally."""
    alert_record = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] SUBJECT: {subject}\n{body}\n{'-'*60}\n"
    with open("alerts_history.log", "a", encoding="utf-8") as f:
        f.write(alert_record)

    smtp_user = os.getenv("ETL_EMAIL_USER")
    smtp_pass = os.getenv("ETL_EMAIL_PASS")
    recipient = os.getenv("ETL_ALERT_TO", smtp_user)

    if smtp_user and smtp_pass and recipient:
        try:
            msg = MIMEText(body)
            msg["Subject"] = subject
            msg["From"] = smtp_user
            msg["To"] = recipient

            with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
            logging.info(f"Email alert dispatched via SMTP to {recipient}.")
        except Exception as mail_err:
            logging.error(f"SMTP dispatch failed: {mail_err}")
    else:
        logging.info("SMTP credentials not set in env vars; alert logged to alerts_history.log.")

def run_etl_job():
    start_time = datetime.now()
    logging.info("=== STARTING END-TO-END ETL PIPELINE RUN ===")

    try:
        # Execute Extract -> Transform -> Load sequentially
        for stage_name, work_dir, script_name in STEPS:
            logging.info(f"[{stage_name}] Running {script_name} in {work_dir}...")
            subprocess.run(
                ["python", script_name],
                cwd=work_dir,
                capture_output=True,
                text=True,
                check=True
            )
            logging.info(f"[{stage_name}] Completed successfully.")

        # Query final database state for the completion report
        db_path = os.path.join(BASE_DIR, "Task-3-Database-Ingestion", "books_catalog.db")
        engine = create_engine(f"sqlite:///{db_path}")
        with engine.connect() as conn:
            total_rows = conn.execute(text("SELECT COUNT(*) FROM books;")).scalar()
            avg_price = conn.execute(text("SELECT ROUND(AVG(price_gbp), 2) FROM books;")).scalar()

        duration = (datetime.now() - start_time).total_seconds()
        summary = (
            f"ETL Pipeline Status : SUCCESS\n"
            f"Completed At        : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"Duration            : {duration:.2f} seconds\n"
            f"Total DB Records    : {total_rows}\n"
            f"Average Book Price  : £{avg_price}"
        )
        logging.info("Pipeline finished:\n" + summary)
        dispatch_alert("ETL Pipeline Summary: SUCCESS", summary)

    except subprocess.CalledProcessError as e:
        err_msg = f"ETL Pipeline FAILED at stage command '{e.cmd}':\n{e.stderr}"
        logging.error(err_msg)
        dispatch_alert("ETL Pipeline Alert: FAILURE", err_msg)
    except Exception as ex:
        err_msg = f"Unexpected ETL Pipeline error: {ex}"
        logging.error(err_msg)
        dispatch_alert("ETL Pipeline Alert: FAILURE", err_msg)

if __name__ == "__main__":
    # 1. Execute an immediate verification run on startup
    run_etl_job()

    # 2. Schedule recurring autonomous runs every 1 minute
    schedule.every(1).minutes.do(run_etl_job)
    logging.info("Scheduler active (running every 1 minute). Press Ctrl+C to stop.")

    try:
        while True:
            schedule.run_pending()
            time.sleep(1)
    except KeyboardInterrupt:
        logging.info("Scheduler stopped cleanly by user.")