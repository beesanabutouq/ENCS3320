#!/usr/bin/env python3
#Bank Database Server log Analyzer

from __future__ import annotations

import argparse
import logging
import re
from dataclasses import dataclass
from datetime import datetime
# LOGGING
# ---------------------------------------------------------
#Configure logging to save warnings and more serious errors from our analyzer
logging.basicConfig(filename="analyzer.log", level=logging.WARNING)
# ---------------------------------------------------------
# LOG ENTRY
# ---------------------------------------------------------
@dataclass
class LogEntry:
    """Store the information of one line from the bank log."""

    timestamp: datetime
    level: str
    session_id: str
    user: str
    client_ip: str
    module: str
    message: str

# ---------------------------------------------------------
# PARSING FUNCTION
# ---------------------------------------------------------
def parse_line(line):
#[TIMESTAMP] [LOG_LEVEL] [SESSION_ID] [USER] [CLIENT_IP] [MODULE] - MESSAGE
    """Parse one log line and create a LogEntry object."""

    # This pattern describes the format of one line in the bank log.
    # Each (.*?) captures one field from inside the square brackets.
    # The last (.*) captures the message after the dash.
    pattern = r"\[(.*?)\] \[(.*?)\] \[(.*?)\] \[(.*?)\] \[(.*?)\] \[(.*?)\] - (.*)"
    # Pattern will beocome a log entry object like this:
    # time
    # level
    # session
    # user
    # IP
    # module
    # message
    # Try to match the whole log line with the pattern.
    # If the line follows the correct format, match will contain the fields.
    match = re.match(pattern, line)

    # Check if the line matched the required log format.
    if match:

        # Get the first captured field, which is the timestamp,
        # and convert it from a string into a datetime object.
        timestamp = datetime.strptime(
            match.group(1),
            "%Y-%m-%d %H:%M:%S"
        )

        # Create a LogEntry object using the captured fields.
        # group(1) = timestamp
        # group(2) = log level
        # group(3) = session ID
        # group(4) = username
        # group(5) = client IP address
        # group(6) = module
        # group(7) = message
        return LogEntry(
            timestamp,
            match.group(2),
            match.group(3),
            match.group(4),
            match.group(5),
            match.group(6),
            match.group(7)
        )

    # If the line does not match the required format,
    # record a warning in analyzer.log and skip the line.
    else:
        logging.warning("Bad log line was skipped")
        return None
# ---------------------------------------------------------
# LOG ANALYZER CLASS
# ---------------------------------------------------------

class LogAnalyzer:
    """Analyze the bank log file."""
#special function It runs automatically when we create the class object.
    def __init__(self, filename):
        """Set up the analyzer and read the log file."""

        # Store the name of the input log file.
        self.filename = filename #ex: analyzer = LogAnalyzer("bank_server.log"), self = bank_server.log

        # Create an empty list to store valid LogEntry objects.
        self.entries = []

        # Start the number of bad lines at zero.
        self.bad_lines = 0

        # Call load_file() to read and process the log file.
        self.load_file()

    def load_file(self):
        """Read the log file and store valid entries."""

        try:
            # Open the file in read mode.
            file = open(self.filename, "r")

            # Read the file one line at a time.
            for line in file:

                # Check if the line is empty.
                if line.strip() == "":
                    # Skip the empty line and move to the next line.
                    continue

                # Send the line to parse_line() to create a LogEntry.
                entry = parse_line(line)

                # Check if parsing was successful.
                if entry is not None:

                    # Add the valid LogEntry to the entries list.
                    self.entries.append(entry)

                else:

                    # The line was invalid, so increase bad_lines by 1.
                    self.bad_lines += 1

            # Close the file after finishing reading it.
            file.close()

        except FileNotFoundError:

            # Record an error if the input file does not exist.
            logging.error("The log file was not found")

            # Send the error back to the part of the program that called this function so main can handle it
            raise


# 1. FAILED LOGIN REPORT
    # -----------------------------------------------------
    def failed_login_report(self):
        """
        Find failed login attempts.

        Count them by IP and by username.
        An IP with 3 or more attempts is marked as suspicious.
        """

        failed = []

        for entry in self.entries:
            if entry.module == "AUTH":
                if entry.level == "ERROR":
                    if "failed login attempt" in entry.message.lower():
                        failed.append(entry)

        # Count attempts for every IP.
        ip_counts = {}
        # ex:
        # ip_counts = {
        # "192.168.1.10": 3,
        # "203.0.113.55": 2
        # }
        for entry in failed:
#Take the IP address from this entry and store it in ip 
            ip = entry.client_ip
#Create a counter for this IP. Its counter currently starts at zero. and store it in the dictionary
            if ip not in ip_counts:
                ip_counts[ip] = 0
#then immediately
            ip_counts[ip] += 1

        # Count attempts for every user.
        user_counts = {}

        for entry in failed:
            user = entry.user

            if user not in user_counts:
                user_counts[user] = 0

            user_counts[user] += 1

        print("\n========== FAILED LOGIN REPORT ==========")
        print("Total failed login attempts:", len(failed))

        print("\nBy IP:")

        if len(ip_counts) == 0:
            print("No failed login attempts found.")

        for ip in ip_counts:
            count = ip_counts[ip]

            if count >= 3:
                print(ip, "-", count,
                      "attempts -> POSSIBLE BRUTE-FORCE")
            else:
                print(ip, "-", count, "attempts")

        print("\nBy User:")

        for user in user_counts:
            print(user, "-", user_counts[user], "failed attempts")

# 2. QUERY ACTIVITY SUMMARY
    # -----------------------------------------------------
    def query_activity_summary(self):
        """Count QUERY events by operation."""

        select_count = 0
        update_count = 0
        insert_count = 0
        delete_count = 0
        other_count = 0
        total = 0

        for entry in self.entries:

            if entry.module == "QUERY":
                total += 1

                message = entry.message.upper()

                if re.search(r"\bSELECT\b", message):
                    select_count += 1

                elif re.search(r"\bUPDATE\b", message):
                    update_count += 1

                elif re.search(r"\bINSERT\b", message):
                    insert_count += 1

                elif re.search(r"\bDELETE\b", message):
                    delete_count += 1

                else:
                    other_count += 1

        print("\n========== QUERY ACTIVITY SUMMARY ==========")
        print("Total QUERY events:", total)
        print("SELECT:", select_count)
        print("UPDATE:", update_count)
        print("INSERT:", insert_count)
        print("DELETE:", delete_count)
        print("OTHER:", other_count)

# 3. SLOW QUERY DETECTOR
    # -----------------------------------------------------
    def slow_query_detector(self):
        """Find WARNING messages about slow queries."""

        slow_queries = []

        for entry in self.entries:
            if entry.module == "QUERY":
                if entry.level == "WARNING":
                    if "slow" in entry.message.lower():
                        slow_queries.append(entry)

        print("\n========== SLOW QUERY DETECTOR ==========")
        print("Slow queries found:", len(slow_queries))

        if len(slow_queries) == 0:
            print("No slow queries found.")
            return

        for entry in slow_queries:

            # Look for a number followed by ms.
            time_match = re.search(
#allows time to be int or dec
                r"(\d+(?:\.\d+)?)\s*ms",
                entry.message,
                re.IGNORECASE
            )

            # If the log uses seconds, convert them to milliseconds.
            if time_match:
                execution_time = float(time_match.group(1))
                time_text = str(execution_time) + " ms"

            else:
                seconds_match = re.search(
                    r"(\d+(?:\.\d+)?)\s*seconds?",
                    entry.message,
                    re.IGNORECASE
                )
#convert seconds to ms

                if seconds_match:
                    seconds = float(seconds_match.group(1))
                    execution_time = seconds * 1000
                    time_text = str(execution_time) + " ms"
                else:
                    time_text = "Unknown"


            print(
                entry.timestamp,
                "| User:", entry.user,
                "| Time:", time_text
            )

            print("Message:", entry.message)

# 4. TRANSACTION REPORT
    # -----------------------------------------------------
    def transaction_report(self):
        """
        Count deposits, withdrawals, declined transactions,
        and rollbacks. Also calculate amounts when available.
        """

        deposits = 0
        withdrawals = 0
        declined = 0
        rollbacks = 0

        deposited_money = 0
        withdrawn_money = 0

        for entry in self.entries:

            if entry.module != "TRANSACTION":
                continue

            message = entry.message.lower()

            # Find amount if one exists in the message.
            amount_match = re.search(
                r"(?:amount\s*[:=]\s*)?\$?(\d+(?:\.\d+)?)",
                entry.message,
                re.IGNORECASE
            )

            amount = 0
#ex: amount_match will be like -> Deposit amount: $500
            if amount_match:
                amount = float(amount_match.group(1))

            if "deposit" in message:
                deposits += 1
                deposited_money += amount

            if "withdraw" in message:
                withdrawals += 1
                withdrawn_money += amount

            if "declined" in message:
                declined += 1

            if "rollback" in message:
                rollbacks += 1

        print("\n========== TRANSACTION REPORT ==========")
        print("Deposits:", deposits)
        print("Total deposited: $", format(deposited_money, ".2f"))

        print("Withdrawals:", withdrawals)
        print("Total withdrawn: $", format(withdrawn_money, ".2f"))

        print("Declined transactions:", declined)
        print("Rollbacks:", rollbacks)

        net = deposited_money - withdrawn_money

        print("Net money flow: $", format(net, ".2f"))   

# 5. CRITICAL EVENTS REPORT
    # -----------------------------------------------------
    def critical_events_report(self):
        """Display all CRITICAL events."""

        print("\n========== CRITICAL EVENTS REPORT ==========")

        found = False
#checks all entries and find the CRITICAL
        for entry in self.entries:

            if entry.level == "CRITICAL":
                found = True

                print(
                    entry.timestamp,
                    "|", entry.module,
                    "|", entry.message
                )

        if not found:
            print("No critical events found.")

    # -----------------------------------------------------
    # 6. USER ACTIVITY REPORT
    # -----------------------------------------------------
    def user_activity_report(self, username):
        """Display all actions performed by a specific user."""

        user_entries = []

        for entry in self.entries:
            if entry.user.lower() == username.lower():
                user_entries.append(entry)

        # Sort by key: timestamp, lambda is a tiny function means: Take an entry → give me its timestamp.
        user_entries.sort(key=lambda entry: entry.timestamp)

        print("\n========== USER ACTIVITY REPORT ==========")
        print("User:", username)
        print("Number of events:", len(user_entries))

        if len(user_entries) == 0:
            print("Username was not found.")
            return

        for entry in user_entries:
            print(
                entry.timestamp,
                "|", entry.level,
                "|", entry.module,
                "|", entry.message
            )


# 7. LOGIN / LOGOUT SESSION REPORT
    # -----------------------------------------------------
    def session_report(self):
        """
        Show login and logout times for each session.

        If a session has no logout, it is shown as ACTIVE.
        """

        sessions = {}

        for entry in self.entries:

            if entry.module != "AUTH":
                continue

            session = entry.session_id

            if session not in sessions:
                sessions[session] ={ #create a dictionary for the same session based on id 
                    "login": None,
                    "logout": None
                }

            message = entry.message.lower()
#if this is a login message AND we haven't already saved a login time, save it.
            if "login" in message and sessions[session]["login"] is None:
                sessions[session]["login"] = entry.timestamp

            elif "logout" in message and sessions[session]["logout"] is None:
                sessions[session]["logout"] = entry.timestamp

        print("\n========== LOGIN / LOGOUT SESSION REPORT ==========")

        for session in sessions:

            login = sessions[session]["login"]
            logout = sessions[session]["logout"]

            print("\nSession:", session)

            if login is None:
                print("Login: No login event")

            else:
                print("Login:", login)

            if logout is None:
                print("Logout: No logout event (ACTIVE)")
            else:
                print("Logout:", logout)

            if login is not None and logout is not None:
#prints the total time for a session
                seconds = (logout - login).total_seconds()

                print("Duration:", int(seconds), "seconds")
                print("Duration:", round(seconds / 60, 2), "minutes")

# 8. EVENTS PER HOUR
    # -----------------------------------------------------
    def events_per_hour_report(self):
        """Count how many events occurred during each hour."""

        hours = {}

        # Start with all 24 hours.

        for hour in range(24):
#initial count for all hours
            hours[hour] = 0

        for entry in self.entries: #ex timestamp: 2026-09-15 08:45:30
            hour = entry.timestamp.hour #hour= 8
            hours[hour] += 1

        print("\n========== EVENTS-PER-HOUR REPORT ==========")

        for hour in range(24):
#.zfill(2): Make the text have at least 2 characters by adding zeros to the left.
            print(str(hour).zfill(2) + ":00 ->", hours[hour], "events")

        # Find the busiest hour.
        busiest_hour = 0

        for hour in hours:
            if hours[hour] > hours[busiest_hour]:
                busiest_hour = hour

        print(
            "\nBusiest hour:",
            str(busiest_hour).zfill(2) + ":00",
            "with",
            hours[busiest_hour],
            "events"
        )

# 9. GENERAL LOG SUMMARY
    # -----------------------------------------------------
    def general_log_summary(self):
        """Display a general summary of the entire log."""

        info = 0
        warning = 0
        error = 0
        critical = 0

        module_counts = {
            "AUTH": 0,
            "QUERY": 0,
            "TRANSACTION": 0,
            "BACKUP": 0
        }

        for entry in self.entries:

            if entry.level == "INFO":
                info += 1

            elif entry.level == "WARNING":
                warning += 1

            elif entry.level == "ERROR":
                error += 1

            elif entry.level == "CRITICAL":
                critical += 1

            if entry.module in module_counts:
                module_counts[entry.module] += 1

        print("\n========== GENERAL LOG SUMMARY ==========")
        print("Total valid events:", len(self.entries))
        print("Malformed lines skipped:", self.bad_lines)

        print("\nBy log level:")
        print("INFO:", info)
        print("WARNING:", warning)
        print("ERROR:", error)
        print("CRITICAL:", critical)

        print("\nBy module:")
        for module in module_counts:
            print(module + ":", module_counts[module])

        # Find busiest module.
#initially AUTH
        busiest_module = "AUTH"

        for module in module_counts:
            if module_counts[module] > module_counts[busiest_module]:
                busiest_module = module

        print(
            "\nBusiest module:",
            busiest_module,
            "with",
            module_counts[busiest_module],
            "events"
        )

    # -----------------------------------------------------
    # FULL REPORT
    # -----------------------------------------------------
    def full_report(self):
        """Run all reports and then ask for a username."""

        self.failed_login_report()
        self.query_activity_summary()
        self.slow_query_detector()
        self.transaction_report()
        self.critical_events_report()
        self.session_report()
        self.events_per_hour_report()
        self.general_log_summary()

        # Ask the user to enter the username they want to check.
        username = input("\nEnter username for user activity report: ")

        # Run the user activity report for the entered username.
        self.user_activity_report(username)
# INTERACTIVE MENU
# ---------------------------------------------------------
def show_menu():
    """Display the program menu."""

    print("""
===========================================
       BANK LOG ANALYZER
===========================================
1. Failed Login Report
2. Query Activity Summary
3. Slow Query Detector
4. Transaction Report
5. Critical Events Report
6. User Activity Report
7. Login/Logout Session Report
8. Events-per-Hour Report
9. General Log Summary
10. Full Report
0. Exit
===========================================
""")


def interactive_menu(analyzer):
    """Run the program using an interactive menu."""

    while True:

        show_menu()

        choice = input("Enter your choice: ")

        if choice == "1":
            analyzer.failed_login_report()

        elif choice == "2":
            analyzer.query_activity_summary()

        elif choice == "3":
            analyzer.slow_query_detector()

        elif choice == "4":
            analyzer.transaction_report()

        elif choice == "5":
            analyzer.critical_events_report()

        elif choice == "6":
            username = input("Enter username: ")

            if username.strip() == "":
                print("Username cannot be empty.")
            else:
                analyzer.user_activity_report(username)

        elif choice == "7":
            analyzer.session_report()

        elif choice == "8":
            analyzer.events_per_hour_report()

        elif choice == "9":
            analyzer.general_log_summary()

        elif choice == "10":
            analyzer.full_report()

        elif choice == "0":
            print("Program ended.")
            break

        else:
            print("Invalid choice. Please choose 0-10.")

        input("\nPress Enter to continue...")


#let the user run by command line
# ARGPARSE, argparse lets the user give information to the program when starting it.
# ---------------------------------------------------------
def create_parser():
    """Create the command-line argument parser."""

    parser = argparse.ArgumentParser(
 # ex: python bank_log_analyzer.py --help
        description="Bank Database Server Log Analyzer"
    )

    parser.add_argument(
#name of the log file ex:python bank_log_analyzer.py mylog.log  
      "file", #file = mylog.file
        nargs="?", #optional without giving a filename.
        default="bank_server.log", #If the user doesn't give a filename, use bank_server.log.
        help="Name of the bank log file"
    )

    parser.add_argument(
#ex: python bank_log_analyzer.py --report failed
        "--report",
        choices=[
            "failed",
            "queries",
            "slow",
            "transactions",
            "critical",
            "user",
            "sessions",
            "hours",
            "summary",
            "all"
        ],
        help="Choose a report directly"
    )

    parser.add_argument(
#ex: python bank_log_analyzer.py --report user --username john
        "--username",
        help="Username for the user activity report"
    )

    return parser

# -----------------------------------------------------
# MAIN
# -----------------------------------------------------

def main():
    """Start the program."""

    # Create the command-line parser.
    parser = create_parser()

    # Read the arguments entered by the user.
    args = parser.parse_args()

    # Try to create the analyzer and open the log file.
    try:
        analyzer = LogAnalyzer(args.file)

    # If the file does not exist, show an error.
    except FileNotFoundError:
        print("Error: The file was not found.")
        print("Please check the filename.")

        # Stop the program.
        return

    # Check if the user selected a report using --report.
    if args.report:

        # Run the failed login report.
        if args.report == "failed":
            analyzer.failed_login_report()

        # Run the query activity report.
        elif args.report == "queries":
            analyzer.query_activity_summary()

        # Run the slow query report.
        elif args.report == "slow":
            analyzer.slow_query_detector()

        # Run the transaction report.
        elif args.report == "transactions":
            analyzer.transaction_report()

        # Run the critical events report.
        elif args.report == "critical":
            analyzer.critical_events_report()

        # Run the user activity report.
        elif args.report == "user":

            # The user report needs a username.
            if args.username is None:
                print("Error: --username is required for the user report.")

            # If a username was given, run the report.
            else:
                analyzer.user_activity_report(args.username)

        # Run the session report.
        elif args.report == "sessions":
            analyzer.session_report()

        # Run the events-per-hour report.
        elif args.report == "hours":
            analyzer.events_per_hour_report()

        # Run the general summary report.
        elif args.report == "summary":
            analyzer.general_log_summary()

        # Run all reports.
        elif args.report == "all":
            analyzer.full_report()

    else:
        # No --report was given, so show the interactive menu.
        interactive_menu(analyzer)


# Run main() only when this file is executed directly.
if __name__ == "__main__":
    main()

   

