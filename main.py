#!/usr/bin/env python3
"""
TU Wien Admission Office Appointment Bot
Monitors available appointment slots and sends Telegram notifications
"""

import requests
import json
import time
import logging
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
from typing import List, Dict, Optional
import os
from dataclasses import dataclass
import schedule
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('tu_wien_bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class AppointmentSlot:
    date: str
    day_name: str
    available_slots: int
    is_today: bool = False

class TUWienAppointmentBot:
    def __init__(self, telegram_bot_token: str, telegram_chat_id: str):
        self.telegram_bot_token = telegram_bot_token
        self.telegram_chat_id = telegram_chat_id
        self.session = requests.Session()
        self.last_known_slots = {}
        
        # Headers from your curl request
        self.headers = {
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Language': 'en-US,en;q=0.9',
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'DNT': '1',
            'Pragma': 'no-cache',
            'Referer': 'https://account.tiss.tuwien.ac.at/',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'same-origin',
            'Sec-Fetch-User': '?1',
            'Upgrade-Insecure-Requests': '1',
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36',
            'sec-ch-ua': '"Chromium";v="139", "Not;A=Brand";v="99"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"macOS"'
        }
        
        # You'll need to update these cookies periodically as they expire
        self.cookies = {
            'TISS_LANG': 'en',
            '*tiss*session': '4d5716f458e1ded79a00be9e54da9f0a',
            'gastaccount_token': '%7B%22access_token%22%3A%22eyJhbGciOiJSUzI1NiIsInR5cCIgOiAiSldUIiwia2lkIiA6ICJqczR5SlFXalJPSVVlUFNMQXBTbFVablRyOUw4Z2FCZVlJQ0pHT1RsbXc4In0.eyJqdGkiOiIzZmVjOTg5Mi01ZjgzLTQ0YTYtYTE2OC0wYzM0MDE2ZmNmYWUiLCJleHAiOjE3NTgwOTg1NjEsIm5iZiI6MCwiaWF0IjoxNzU4MDk4MjYxLCJpc3MiOiJodHRwczovL2FjY291bnQudGlzcy50dXdpZW4uYWMuYXQvYXV0aC9yZWFsbXMvZ3Vlc3RhY2NvdW50IiwiYXVkIjoiYWNjb3VudCIsInN1YiI6Ijg1ZmM5NTkwLWY5ZTktNGViNi05NWY5LTM0ZWYwMzFlMmMxMyIsInR5cCI6IkJlYXJlciIsImF6cCI6Imd1ZXN0YWNjb3VudCIsImF1dGhfdGltZSI6MTc1ODA5ODI2MSwic2Vzc2lvbl9zdGF0ZSI6IjFjODM0ZDUwLTM0OTktNDI4My05NjViLTU3OTQ5YWExNjdjMyIsImFjciI6IjEiLCJyZWFsbV9hY2Nlc3MiOnsicm9sZXMiOlsib2ZmbGluZV9hY2Nlc3MiLCJ1bWFfYXV0aG9yaXphdGlvbiJdfSwicmVzb3VyY2VfYWNjZXNzIjp7ImFjY291bnQiOnsicm9sZXMiOlsibWFuYWdlLWFjY291bnQiLCJtYW5hZ2UtYWNjb3VudC1saW5rcyIsInZpZXctcHJvZmlsZSJdfX0sInNjb3BlIjoiZW1haWwgcHJvZmlsZSIsImVtYWlsX3ZlcmlmaWVkIjp0cnVlLCJuYW1lIjoiVG9tw6HFoSBIb2J6YSIsInRpc3NfcGVyc29uX2lkIjo0NDA1NDUsInByZWZlcnJlZF91c2VybmFtZSI6ImhvYnphLnRvbWFzQGdtYWlsLmNvbSIsImdpdmVuX25hbWUiOiJUb23DocWhIiwiZmFtaWx5X25hbWUiOiJIb2J6YSIsImVtYWlsIjoiaG9iemEudG9tYXNAZ21haWwuY29tIn0.ICvTVt15QrXVMISggj3eahf_BM_Pfa47BDAlzA9CsN0bnH1-lBUypxV-xUqA6mBDeMf9YpxBE4viVL238W0Y8E7vjxMP1Ri1TJDlYQf4KA6VAsK-cDTPnQvOV7eMtVktmu4hkFEvikO3Z6Xgwe3yw7TuKbgGkkf5qt8I1IJgewplJkPkZILzyUg2KLRU_dlg2r43yMEJDTgH7kgOKEX33_Cxd5BmzHkymwByGPnypuIeh85nU3ML-dpoyJ6Q5LQnjVhamZ3voOS_cpn8ol1ukF_M7bCQaLvyqAiZI-xXhEJuS5Mbb_eiNqVNFk4zfLvmHgWDfzkoIwuQst8rzLST6g%22%2C%22expires_in%22%3A300%2C%22refresh_expires_in%22%3A5400%2C%22refresh_token%22%3A%22eyJhbGciOiJIUzI1NiIsInR5cCIgOiAiSldUIiwia2lkIiA6ICIzNjZmZWM5OS1kZTM5LTQwN2YtODRhZC0wZGJkYjgxOGRjNWQifQ.eyJqdGkiOiJmZTRhZjJiOS0yOTc3LTQxNDQtYmMzNC00OTY0N2VjNzZjYmEiLCJleHAiOjE3NTgxMDM2NjEsIm5iZiI6MCwiaWF0IjoxNzU4MDk4MjYxLCJpc3MiOiJodHRwczovL2FjY291bnQudGlzcy50dXdpZW4uYWMuYXQvYXV0aC9yZWFsbXMvZ3Vlc3RhY2NvdW50IiwiYXVkIjoiaHR0cHM6Ly9hY2NvdW50LnRpc3MudHV3aWVuLmFjLmF0L2F1dGgvcmVhbG1zL2d1ZXN0YWNjb3VudCIsInN1YiI6Ijg1ZmM5NTkwLWY5ZTktNGViNi05NWY5LTM0ZWYwMzFlMmMxMyIsInR5cCI6IlJlZnJlc2giLCJhenAiOiJndWVzdGFjY291bnQiLCJhdXRoX3RpbWUiOjAsInNlc3Npb25fc3RhdGUiOiIxYzgzNGQ1MC0zNDk5LTQyODMtOTY1Yi01Nzk0OWFhMTY3YzMiLCJyZWFsbV9hY2Nlc3MiOnsicm9sZXMiOlsib2ZmbGluZV9hY2Nlc3MiLCJ1bWFfYXV0aG9yaXphdGlvbiJdfSwicmVzb3VyY2VfYWNjZXNzIjp7ImFjY291bnQiOnsicm9sZXMiOlsibWFuYWdlLWFjY291bnQiLCJtYW5hZ2UtYWNjb3VudC1saW5rcyIsInZpZXctcHJvZmlsZSJdfX0sInNjb3BlIjoiZW1haWwgcHJvZmlsZSJ9.L2Au3JTI2unTOpkGBAhr6J29tBCA3rBLn01u3QKZ9iE%22%2C%22token_type%22%3A%22bearer%22%2C%22not-before-policy%22%3A0%2C%22session_state%22%3A%221c834d50-3499-4283-965b-57949aa167c3%22%2C%22scope%22%3A%22email+profile%22%7D',
            'TISS_AUTH': '994be399021521e8bab77320e295d298450ffe94912838831a971fb8e916d20e'
        }
        
        self.url = 'https://tiss.tuwien.ac.at/aufnahme/stab_termin/index/118657'
    
    def fetch_appointment_page(self) -> Optional[str]:
        """Fetch the appointment page HTML"""
        try:
            response = self.session.get(
                self.url,
                headers=self.headers,
                cookies=self.cookies,
                timeout=30
            )
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            logger.error(f"Error fetching appointment page: {e}")
            return None
    
    def parse_available_slots(self, html: str) -> List[AppointmentSlot]:
        """Parse the HTML to extract available appointment slots"""
        soup = BeautifulSoup(html, 'html.parser')
        slots = []
        
        try:
            # Find the calendar table
            calendar_table = soup.find('table', class_='table table-striped')
            if not calendar_table:
                logger.warning("Could not find calendar table")
                return slots
            
            # Get current month and year from title
            calendar_title = soup.find('span', class_='calendar-title')
            current_month_year = calendar_title.text.strip() if calendar_title else "Unknown"
            
            # Find all day cells with events (has-events class indicates available slots)
            day_cells = calendar_table.find_all('td', class_='day')
            
            for cell in day_cells:
                # Check if this day has events (available slots)
                if 'has-events' in cell.get('class', []):
                    # Extract date
                    date_p = cell.find('p')
                    if not date_p:
                        continue
                    
                    day_number = date_p.text.strip().replace('.', '')
                    
                    # Check if it's current month
                    if 'current-month' in cell.get('class', []):
                        # Extract available slots count
                        slots_p = cell.find('p', class_='freie-plaetze')
                        if slots_p:
                            slots_text = slots_p.text.strip()
                            # Extract number from text like "0 spare" or "5 available"
                            try:
                                available_count = int(slots_text.split()[0])
                            except (ValueError, IndexError):
                                available_count = 0
                            
                            # Determine day name based on wday class
                            day_names = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
                            wday_class = next((cls for cls in cell.get('class', []) if cls.startswith('wday-')), None)
                            if wday_class:
                                day_index = int(wday_class.split('-')[1])
                                day_name = day_names[day_index]
                            else:
                                day_name = "Unknown"
                            
                            # Check if it's today
                            is_today = 'today' in cell.get('class', [])
                            
                            slot = AppointmentSlot(
                                date=f"{day_number} {current_month_year}",
                                day_name=day_name,
                                available_slots=available_count,
                                is_today=is_today
                            )
                            slots.append(slot)
            
        except Exception as e:
            logger.error(f"Error parsing HTML: {e}")
        
        return slots
    
    def send_telegram_message(self, message: str) -> bool:
        """Send a message to Telegram"""
        try:
            url = f"https://api.telegram.org/bot{self.telegram_bot_token}/sendMessage"
            payload = {
                'chat_id': self.telegram_chat_id,
                'text': message,
                'parse_mode': 'HTML'
            }
            
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            
            logger.info("Telegram message sent successfully")
            return True
        except requests.RequestException as e:
            logger.error(f"Error sending Telegram message: {e}")
            return False
    
    def format_slots_message(self, slots: List[AppointmentSlot]) -> str:
        """Format available slots into a readable message"""
        if not slots:
            return "🔍 <b>TU Wien Admission Office</b>\n\nNo available appointment slots found."
        
        message = "🎯 <b>TU Wien Admission Office - Available Slots</b>\n\n"
        
        for slot in slots:
            emoji = "📅"
            if slot.is_today:
                emoji = "🔥"
            elif slot.available_slots > 0:
                emoji = "✅"
            else:
                emoji = "❌"
            
            message += f"{emoji} <b>{slot.day_name}, {slot.date}</b>\n"
            message += f"    Available: {slot.available_slots} slots\n\n"
        
        message += f"🕒 <i>Last checked: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</i>"
        return message
    
    def check_for_changes(self, current_slots: List[AppointmentSlot]) -> List[AppointmentSlot]:
        """Check for changes in available slots and return only new/changed ones"""
        new_or_changed_slots = []
        
        current_slots_dict = {slot.date: slot for slot in current_slots}
        
        for date, slot in current_slots_dict.items():
            if date not in self.last_known_slots:
                # New slot appeared
                new_or_changed_slots.append(slot)
            elif self.last_known_slots[date].available_slots != slot.available_slots:
                # Slot count changed
                new_or_changed_slots.append(slot)
        
        # Update known slots
        self.last_known_slots = current_slots_dict
        
        return new_or_changed_slots
    
    def check_appointments(self, send_all: bool = False):
        """Main function to check for available appointments"""
        logger.info("Checking for available appointments...")
        
        html = self.fetch_appointment_page()
        if not html:
            logger.error("Failed to fetch appointment page")
            return
        
        current_slots = self.parse_available_slots(html)
        logger.info(f"Found {len(current_slots)} total appointment slots")
        
        if send_all:
            # Send all slots (useful for initial run or debugging)
            if current_slots:
                message = self.format_slots_message(current_slots)
                self.send_telegram_message(message)
        else:
            # Only send if there are changes
            changed_slots = self.check_for_changes(current_slots)
            
            if changed_slots:
                logger.info(f"Found {len(changed_slots)} new/changed slots")
                message = "🔔 <b>Appointment Slots Update!</b>\n\n"
                message += self.format_slots_message(changed_slots)
                self.send_telegram_message(message)
            else:
                logger.info("No changes in appointment slots")
    
    def run_scheduler(self):
        """Run the bot with scheduling"""
        logger.info("Starting TU Wien Appointment Bot...")
        
        # Send initial status
        self.send_telegram_message("🤖 TU Wien Appointment Bot started!\nChecking for slots every hour...")
        
        # Check immediately on startup
        self.check_appointments(send_all=True)
        
        # Schedule hourly checks
        schedule.every().hour.do(self.check_appointments)
        
        # Keep the bot running
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute for scheduled tasks


def main():
    # Load environment variables from .env file
    load_dotenv()
    
    # Configuration - Load from environment variables
    BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
    CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')
    
    if not BOT_TOKEN or not CHAT_ID:
        print("❌ Error: Please set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in your .env file")
        print("\nCreate a .env file with:")
        print("TELEGRAM_BOT_TOKEN=your_bot_token_here")
        print("TELEGRAM_CHAT_ID=your_chat_id_here")
        return
    
    bot = TUWienAppointmentBot(BOT_TOKEN, CHAT_ID)
    
    try:
        bot.run_scheduler()
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
        bot.send_telegram_message("🛑 TU Wien Appointment Bot stopped.")
    except Exception as e:
        logger.error(f"Bot crashed: {e}")
        bot.send_telegram_message(f"❌ Bot crashed: {str(e)}")


if __name__ == "__main__":
    main()
