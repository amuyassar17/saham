"""
Scheduler for automated tasks
"""
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime
import pytz
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Jakarta timezone
WIB = pytz.timezone('Asia/Jakarta')


class TaskScheduler:
    """Schedule automated trading tasks"""
    
    def __init__(self):
        self.scheduler = BackgroundScheduler(timezone=WIB)
        self.jobs = {}
    
    def start(self):
        """Start the scheduler"""
        if not self.scheduler.running:
            self.scheduler.start()
            logger.info("Scheduler started")
    
    def stop(self):
        """Stop the scheduler"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("Scheduler stopped")
    
    def add_morning_scan(self, func, hour: int = 8, minute: int = 30):
        """Add morning market scan job (before market open)"""
        trigger = CronTrigger(
            hour=hour,
            minute=minute,
            day_of_week='mon-fri',
            timezone=WIB
        )
        job = self.scheduler.add_job(func, trigger, id='morning_scan')
        self.jobs['morning_scan'] = job
        logger.info(f"Morning scan scheduled at {hour}:{minute} WIB")
        return job
    
    def add_market_open_alert(self, func, hour: int = 9, minute: int = 0):
        """Add market open alert"""
        trigger = CronTrigger(
            hour=hour,
            minute=minute,
            day_of_week='mon-fri',
            timezone=WIB
        )
        job = self.scheduler.add_job(func, trigger, id='market_open')
        self.jobs['market_open'] = job
        logger.info(f"Market open alert scheduled at {hour}:{minute} WIB")
        return job
    
    def add_intraday_scan(self, func, interval_minutes: int = 30):
        """Add intraday scanning during market hours"""
        # Run every N minutes during market hours (9:00 - 15:30)
        trigger = CronTrigger(
            minute=f'*/{interval_minutes}',
            hour='9-15',
            day_of_week='mon-fri',
            timezone=WIB
        )
        job = self.scheduler.add_job(func, trigger, id='intraday_scan')
        self.jobs['intraday_scan'] = job
        logger.info(f"Intraday scan scheduled every {interval_minutes} min")
        return job
    
    def add_afternoon_scan(self, func, hour: int = 15, minute: int = 0):
        """Add afternoon scan for overnight positions"""
        trigger = CronTrigger(
            hour=hour,
            minute=minute,
            day_of_week='mon-fri',
            timezone=WIB
        )
        job = self.scheduler.add_job(func, trigger, id='afternoon_scan')
        self.jobs['afternoon_scan'] = job
        logger.info(f"Afternoon scan scheduled at {hour}:{minute} WIB")
        return job
    
    def add_daily_summary(self, func, hour: int = 17, minute: int = 0):
        """Add daily summary job"""
        trigger = CronTrigger(
            hour=hour,
            minute=minute,
            day_of_week='mon-fri',
            timezone=WIB
        )
        job = self.scheduler.add_job(func, trigger, id='daily_summary')
        self.jobs['daily_summary'] = job
        logger.info(f"Daily summary scheduled at {hour}:{minute} WIB")
        return job
    
    def add_data_update(self, func, hour: int = 18, minute: int = 0):
        """Add end of day data update"""
        trigger = CronTrigger(
            hour=hour,
            minute=minute,
            day_of_week='mon-fri',
            timezone=WIB
        )
        job = self.scheduler.add_job(func, trigger, id='data_update')
        self.jobs['data_update'] = job
        logger.info(f"Data update scheduled at {hour}:{minute} WIB")
        return job
    
    def remove_job(self, job_id: str):
        """Remove a scheduled job"""
        if job_id in self.jobs:
            self.scheduler.remove_job(job_id)
            del self.jobs[job_id]
            logger.info(f"Job {job_id} removed")
    
    def get_jobs(self):
        """Get all scheduled jobs"""
        return self.scheduler.get_jobs()
    
    def is_market_hours(self) -> bool:
        """Check if current time is within market hours"""
        now = datetime.now(WIB)
        
        # Monday to Friday only
        if now.weekday() >= 5:
            return False
        
        hour = now.hour
        minute = now.minute
        
        # Session 1: 09:00 - 11:30
        # Session 2: 13:30 - 15:00
        if 9 <= hour < 11:
            return True
        elif hour == 11 and minute <= 30:
            return True
        elif 13 <= hour < 15 and (hour > 13 or minute >= 30):
            return True
        
        return False


# Create global scheduler instance
task_scheduler = TaskScheduler()


def setup_default_schedule(
    morning_scan_func=None,
    intraday_scan_func=None,
    afternoon_scan_func=None,
    daily_summary_func=None,
    data_update_func=None
):
    """Setup default scheduled tasks"""
    
    if morning_scan_func:
        task_scheduler.add_morning_scan(morning_scan_func)
    
    if intraday_scan_func:
        task_scheduler.add_intraday_scan(intraday_scan_func, interval_minutes=30)
    
    if afternoon_scan_func:
        task_scheduler.add_afternoon_scan(afternoon_scan_func)
    
    if daily_summary_func:
        task_scheduler.add_daily_summary(daily_summary_func)
    
    if data_update_func:
        task_scheduler.add_data_update(data_update_func)
    
    task_scheduler.start()
    
    return task_scheduler
