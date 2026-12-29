
log_file="bank_server.log"

# Function: validate_log_file
# Purpose: Check if the log file exists
# ------------------------------------------
validate_log_file() {

    if [[ ! -f "$log_file" ]]; then
        echo "Error: Log file '$log_file' was not found."
        exit 1
    fi

}


display_header() {

    echo
    echo "=================================================="
    echo "$1"
    echo "=================================================="

}



# 1. Failed Login Report
# ==========================================
failed_login_report() {

    display_header "FAILED LOGIN REPORT"

# local means this variable is only used inside this function

local failed_logins

failed_logins=$(grep '\[AUTH\]' "$log_file" | grep '\[ERROR\]' | grep 'Failed login attempt')


if [[ -z "$failed_logins" ]]
 then
    echo "No failed login attempts found."
    return
fi


echo "Total number of failed login attempts:"
echo "$failed_logins" | wc -l

echo
echo "Failed Login Attempts by CLIENT_IP "
# Extract CLIENT_IP addresses from failed login records, sort them, and count repeated IPs
echo "$failed_logins" | awk -F'[][]' '{print $10}' | sort | uniq -c

echo
echo "Failed Login Attempts by USER " 
echo "$failed_logins" | awk -F'[][]' '{print $8}' | sort | uniq -c

echo
echo "Possible Brute-Force Sources ( 3 or more attempts ):"
# Extract the CLIENT_IP from each failed login record, sort the IP addresses,
# count how many failed login attempts came from each IP, and display only
# IP addresses with 3 or more failed attempts as possible brute-force sources
# awk automatically separates the output into fields using spaces,
# where $1 is the number of failed attempts and $2 is the IP address
echo "$failed_logins" | awk -F'[][]' '{print $10}' | sort | uniq -c | awk '$1 >= 3 {print "IP:", $2, "-", $1, "failed attempts"}'

}



# ==========================================
# 2. Query Activity Summary
# ==========================================


query_activity_summary() {

display_header "QUERY ACTIVITY SUMMARY"
local total_queries

total_queries=$(grep '\[QUERY\]' "$log_file" | wc -l)
    echo "Total QUERY Events: $total_queries"
    echo
    echo "Query Types:"
# -i means case-insensitive, so grep matches both uppercase and lowercase letters
 echo "SELECT: $(grep '\[QUERY\]' "$log_file" | grep -i 'SELECT' | wc -l)"
 echo "UPDATE: $(grep '\[QUERY\]' "$log_file" | grep -i 'UPDATE' | wc -l)"
 echo "INSERT: $(grep '\[QUERY\]' "$log_file" | grep -i 'INSERT' | wc -l)"
 echo "DELETE: $(grep '\[QUERY\]' "$log_file" | grep -i 'DELETE' | wc -l)"
}




# ==========================================
# 3. Slow Query Detector
# ==========================================

slow_query_detector() {

    display_header "SLOW QUERY DETECTOR"

    local slow_queries

# Find query events with WARNING level and check if they contain the word "slow"
slow_queries=$(grep '\[WARNING\]' "$log_file" | grep '\[QUERY\]' | grep -i 'slow')

  if [[ -z "$slow_queries" ]]
 then
        echo "No slow queries found."
        return
    fi

 echo "Slow queries found:"
    echo

# Read each slow query line one by one, extract the timestamp, user, and execution time,
# then display the important information for each slow query
echo "$slow_queries" | while IFS= read -r line
do
    timestamp=$(echo "$line" | awk -F'[][]' '{print $2}')
    user=$(echo "$line" | awk -F'[][]' '{print $8}')

#Find the execution time in the current log line and save it in execution_time.
# echo "$line" sends the current slow query line to grep.
# grep -oE searches for a number followed by a time unit and prints only the matching part.
# The result is saved in the execution_time variable.
execution_time=$(echo "$line" | grep -oE '[0-9.]+ (ms|seconds|sec)')

     echo "Timestamp: $timestamp"
        echo "User: $user"
        # ${variable:-default_value},  If the variable is empty or has no value, print the default value instead
        echo "Execution Time: ${execution_time:-Not available}"
        echo "Message: ${line##*- }"
        echo "----------------------------------------"
    done

}


# ==========================================
# 4. Transaction Report
# ==========================================
transaction_report() {

    display_header "TRANSACTION REPORT"

    local transactions

    transactions=$(grep '\[TRANSACTION\]' "$log_file")

    if [[ -z "$transactions" ]]
  then
        echo "No transaction events found."
        return
    fi

    deposits=$(echo "$transactions" | grep -i 'deposit' | wc -l)
    withdrawals=$(echo "$transactions" | grep -i 'withdraw' | wc -l)
    declined=$(echo "$transactions" | grep -i 'declined' | wc -l)
    rollbacks=$(echo "$transactions" | grep -i 'rollback' | wc -l)

    echo "Total Deposits: $deposits"
    echo "Total Withdrawals: $withdrawals"
    echo "Declined Transactions: $declined"
    echo "Rollbacks: $rollbacks"

    echo
    echo "Total Deposited Amount:"
    # Keep only deposit transactions, extract the message after " - ",
    #$2 is the part after " - "
    # extract the transaction amount from the message, and add all deposit amounts together.
    # Adding 0 ensures that 0 is printed if no amounts were found.
    echo "$transactions" | grep -i 'deposit' | awk -F' - ' '{print $2}' | grep -oE '[0-9]+(\.[0-9]+)?' | awk '{sum += $1} END {print sum + 0}'

    echo
    echo "Total Withdrawn Amount:"

    echo "$transactions" | grep -i 'withdraw' | awk -F' - ' '{print $2}' | grep -oE '[0-9]+(\.[0-9]+)?' | awk '{sum += $1} END {print sum + 0}'
}

# ==========================================
# 5. Critical Events Report
# ==========================================
critical_events_report() {

    display_header "CRITICAL EVENTS REPORT"

    local critical_events
    #search for  critical in log level
    critical_events=$(grep '\[CRITICAL\]' "$log_file")

    if [[ -z "$critical_events" ]]
    then
        echo "No critical events found."
        return
    fi

    echo "$critical_events" | while IFS= read -r line
    do
        critical_timestamp=$(echo "$line" | awk -F'[][]' '{print $2}')
       # ##*- removes everything from the beginning of the line up to the "- " separator,
       # leaving only the message after the separator and saving it in the message variable.
       message="${line##*- }"

        echo "Timestamp: $critical_timestamp"
        echo "Event: $message"
        echo "----------------------------------------"
    done

}


#==========================================
# 6. User Activity Report
# ==========================================
user_activity_report() {

    display_header "USER ACTIVITY REPORT"

   # -n keeps the user's input on the same line as the message
    echo -n "Enter username: "
    read -r username

   # It will store all log events that belong to the entered user 
   local user_events

    # Read the log file and split each line using [ and ] as separators.
    # Because of the log format, the USER value is stored in field $8.
    # -v passes the value of the Bash variable $username into awk
    # and stores it in an awk variable called user.
    # $8 == user checks whether the USER field in each log line
    # matches the username entered by the user.
    # All matching log lines are saved in the user_events variable.
    user_events=$(awk -F'[][]' -v user="$username" '$8 == user' "$log_file")

    if [[ -z "$user_events" ]]
    then
        echo "No events found for user '$username'."
        return
    fi

    echo
    echo "Activities performed by: $username"
    echo

    # Since the timestamp is at the beginning of each log line and uses
    # the format YYYY-MM-DD HH:MM:SS, sorting the lines alphabetically
    # also sorts the events chronologically from the earliest time to the latest. 
    echo "$user_events" | sort

}



# ==========================================
# 7. Login/Logout Session Report
# ==========================================
session_report() {

    display_header "LOGIN / LOGOUT SESSION REPORT"

    echo "Session information:"
    echo
 # Create two associative arrays that use the SESSION_ID as a key:
 # login_time stores the login timestamp for each session,
 # and logout_time stores the logout timestamp for each session.
    declare -A login_time
    declare -A logout_time

    while IFS= read -r line
    do

        module=$(echo "$line" | awk -F'[][]' '{print $12}')

        if [[ "$module" == "AUTH" ]]
       then

            session_id=$(echo "$line" | awk -F'[][]' '{print $6}')
            timestamp=$(echo "$line" | awk -F'[][]' '{print $2}')
            message="${line##*- }"

        # Check whether the message contains a successful login event
        if echo "$message" | grep -qi 'login' && echo "$message" | grep -qi 'successful\|success'
      then
        login_time["$session_id"]="$timestamp"
        fi

        # Check whether the message contains a logout event
        if echo "$message" | grep -qi 'logout'
      then
        logout_time["$session_id"]="$timestamp"
        fi

        fi

    done < "$log_file"

 # Loop through all SESSION_ID keys stored in the login_time associative array.
 # ${!login_time[@]} gets all the keys of the array, and each key is saved
 # one at a time in the session variable during each loop iteration.
    for session in "${!login_time[@]}"
    do

        echo "Session ID: $session"
        echo "Login Time: ${login_time[$session]}"
# Check whether a logout time exists for the current SESSION_ID.
        if [[ -n "${logout_time[$session]}" ]]
         then

            echo "Logout Time: ${logout_time[$session]}"
       # Convert the login timestamp into seconds and save the result in login_seconds.
       # 2>/dev/null hides an error message if the date cannot be converted.
            login_seconds=$(date -d "${login_time[$session]}" +%s 2>/dev/null)
       # Convert the logout timestamp into seconds and save the result in logout_seconds.
       # 2>/dev/null hides an error message if the date cannot be converted.
            logout_seconds=$(date -d "${logout_time[$session]}" +%s 2>/dev/null)
           # Check that both the login and logout timestamps were successfully converted
           # and that neither login_seconds nor logout_seconds is empty before calculating
           # the duration between them.
            if [[ -n "$login_seconds" && -n "$logout_seconds" ]]
        then
                # Calculate the total session duration in seconds by subtracting
                # the login time (in seconds) from the logout time (in seconds).
                duration=$((logout_seconds - login_seconds))
                # display the output as hours:min:sec
                hours=$((duration / 3600))
                minutes=$(((duration % 3600) / 60))
                seconds=$((duration % 60))

                printf "Duration: %02d:%02d:%02d\n" \
                       "$hours" "$minutes" "$seconds"
            else
                echo "Duration: Could not calculate"
            fi

        else
            echo "Logout Time: Not available"
            echo "Duration: Session still active or logout not recorded"
        fi

        echo "----------------------------------------"

    done

}

# ==========================================
# 8. Events-per-Hour Report
# ==========================================
events_per_hour_report() {

    display_header "EVENTS-PER-HOUR REPORT"

    echo "Events by hour:"
    echo
    #awk automatically processes every line of the input file
    awk -F'[][]' '
    {
        #Split the timestamp (date+time) using a space and save the pieces in the array parts.
        timestamp = $2
        split(timestamp, parts, " ")

        time = parts[2]
        split(time, clock, ":")

        hour = clock[1]

        #stores how many events happened during hour
        count[hour]++
    }

    END {
    # 0:00 means 12:00 AM   
    for (hour = 0; hour < 24; hour++) {
         #hour:00  
         #sprintf: 9 → 09 ,used for the lop, it is count[hour] in the for loop we want it count["%02"]
         printf "%02d:00 - %d events\n", hour, count[sprintf("%02d", hour)] + 0
        } 
    }
    ' "$log_file"

}

# ==========================================
# 9. General Log Summary
# ==========================================
general_log_summary() {

    display_header "GENERAL LOG SUMMARY"
    #gives the contents of the log file to wc.
    total_lines=$(grep -v '^$' "$log_file" | wc -l)

    echo "Total Number of Events: $total_lines"

    echo
    echo "Events per Log Level:"

    echo "INFO: $(grep '\[INFO\]' "$log_file" | wc -l)"
    echo "WARNING: $(grep '\[WARNING\]' "$log_file" | wc -l)"
    echo "ERROR: $(grep '\[ERROR\]' "$log_file" | wc -l)"
    echo "CRITICAL: $(grep '\[CRITICAL\]' "$log_file" | wc -l)"

    echo
    echo "Busiest Module:"

    busiest_module=$(awk -F'[][]' '
        {
            module_count[$12]++ #ex: module_count["AUTH"] = 3
        }

        END {
            max = 0

           #Go through every key in the module_count array, one at a time, and save the current key in the variable module. 
           for (module in module_count) { #module=key
                if (module_count[module] > max) {
                    max = module_count[module]
                    busiest = module #busiest =key 
                }
            }

            print busiest
        }
    ' "$log_file")

    if [[ -z "$busiest_module" ]]
        then
        echo "No module events found."
        else
        echo "$busiest_module"
         fi

}

#runs all functions when the user selects option 10
# ==========================================
# Run All Reports
# ==========================================
run_all_reports() {

    failed_login_report
    query_activity_summary
    slow_query_detector
    transaction_report
    critical_events_report

    echo
    echo "Enter a username for the User Activity Report:"
    read username

    user_activity_report "$username"

    session_report
    events_per_hour_report
    general_log_summary

}


# ==========================================
# Display Menu
# ==========================================
display_menu() {

    echo
    echo "=================================================="
    echo "       BANK DATABASE SERVER LOG ANALYZER"
    echo "=================================================="
    echo "1. Failed Login Report"
    echo "2. Query Activity Summary"
    echo "3. Slow Query Detector"
    echo "4. Transaction Report"
    echo "5. Critical Events Report"
    echo "6. User Activity Report"
    echo "7. Login/Logout Session Report"
    echo "8. Events-per-Hour Report"
    echo "9. General Log Summary"
    echo "10. Run All Reports"
    echo "0. Exit"
    echo "=================================================="

}


# ==========================================
# Main Program
# ==========================================

validate_log_file


while true
do

    display_menu

    echo
    echo -n "Enter your choice: "
    read -r choice

    case "$choice" in

        1)
            failed_login_report
            ;;

        2)
            query_activity_summary
            ;;

        3)
            slow_query_detector
            ;;

        4)
            transaction_report
            ;;

        5)
            critical_events_report
            ;;

        6)
            user_activity_report
            ;;

        7)
            session_report
            ;;

        8)
            events_per_hour_report
            ;;

        9)
            general_log_summary
            ;;

        10)
            run_all_reports
            ;;

        0)
            echo "Exiting program..."
            exit 0
            ;;

        *)
            echo "Invalid choice. Please try again."
            ;;

    esac

    echo
    echo "Press Enter to continue..."
    read -r

done








