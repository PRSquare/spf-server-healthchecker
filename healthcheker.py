import subprocess
import os

JCTL_NO_ENTRIES = '-- No entries --'
JCTL_STATUS_NO_MATCH = 1

# BOT_TOKEN = os.environ["BOT_TOKEN"]
# NOTIFIER_BOT_TOKEN = os.environ["NOTIFIER_BOT_TOKEN"]

LOG_MAX_LINES=10

# Numbers and not strings to filter log_lvl >= PASS_LOGS
LOG_LVL_ERR=2
LOG_LVL_WARN=1
LOG_LVL_INFO=0

LOG_LVL_STR = {
    LOG_LVL_INFO: "INFO",
    LOG_LVL_WARN: "WARN",
    LOG_LVL_ERR: "ERROR"
}

PASS_LOGS = LOG_LVL_INFO

class LogMessage:
    def __init__(self, lvl, msg, log=''):
        self.lvl = lvl
        self.msg = msg
        self.log = log

def run(*args):
    return subprocess.run(
        args, capture_output=True, text=True, timeout=15, check=False
    )

def nginx_is_running():
    return run("systemctl", "is-active", "-q", "nginx").returncode == 0
def danted_is_running():
    return run("systemctl", "is-active", "-q", "danted").returncode == 0

def logs(service, num_lines=10):
    result = run("journalctl", "-n", str(num_lines), "-u", service)
    if result.returncode != 0:
        raise RuntimeError(result.stderr)
    return result.stdout.strip()
    
def certbot_ceck_errors(num_lines=10):
    result = run("journalctl", "-S", "1 hour ago", "-g", "Failed", "-n", str(num_lines), "-u", "certbot")
    if result.returncode > JCTL_STATUS_NO_MATCH:
        raise RuntimeError(result.stderr)
    output = result.stdout.strip()
    if output == JCTL_NO_ENTRIES:
        return ''
    return output

def nginx_ceck_errors(num_lines=10):
    result = run("journalctl", "-S", "1 hour ago", "-g", "error", "-g", "warning", "-n", str(num_lines), "-u", "nginx")
    if result.returncode > JCTL_STATUS_NO_MATCH:
        raise RuntimeError(result.stderr)
    output = result.stdout.strip()
    if output == JCTL_NO_ENTRIES:
        return ''
    return output

def danted_ceck_errors(num_lines=10):
    result = run("journalctl", "-S", "1 hour ago", "-g", "error", "-g", "warning", "-n", str(num_lines), "-u", "danted")
    if result.returncode > JCTL_STATUS_NO_MATCH:
        raise RuntimeError(result.stderr)
    output = result.stdout.strip()
    if output == JCTL_NO_ENTRIES:
        return ''
    return output

def process_messages(messages):
    filtered_messages = list(filter(lambda msg: msg.lvl >= PASS_LOGS, messages))
    for message in filtered_messages:
        print(f"{LOG_LVL_STR[message.lvl]}: {message.msg}\n{message.log}")
    

def check_all():
    messages = []
    try:
        if not nginx_is_running():
            errLog = logs("nginx", LOG_MAX_LINES)
            messages.append(LogMessage(LOG_LVL_ERR, "Nginx is not running!", errLog))
        else:
            messages.append(LogMessage(LOG_LVL_INFO, "Nginx is healthy"))
    except Exception as err:
        messages.append(LogMessage(LOG_LVL_ERR, "Nginx check failed!", f"reason: {str(err)}"))
        
    try:
        if not danted_is_running():
            errLog = logs("danted", LOG_MAX_LINES)
            messages.append(LogMessage(LOG_LVL_ERR, "Danted is not running!", errLog))
        else:
            messages.append(LogMessage(LOG_LVL_INFO, "Dnated is healthy"))
    except Exception as err:
        messages.append(LogMessage(LOG_LVL_ERR, "Danted check failed!", f"reason: {str(err)}"))
        
    
    try:
        certbot_errors = certbot_ceck_errors(LOG_MAX_LINES)
        if certbot_errors != '':
            messages.append(LogMessage(LOG_LVL_ERR, "Certbot failed!", certbot_errors))
        else:
            messages.append(LogMessage(LOG_LVL_INFO, "Certbot is healthy"))
    except Exception as err:
        messages.append(LogMessage(LOG_LVL_ERR, "Certbot check failed!", f"reason: {str(err)}"))

    try:
        nginx_errors = nginx_ceck_errors(LOG_MAX_LINES)
        if nginx_errors != '':
            messages.append(LogMessage(LOG_LVL_WARN, "Nginx log contain errors", nginx_errors))
        else:
            messages.append(LogMessage(LOG_LVL_INFO, "Nginx log is clean"))
    except Exception as err:
        messages.append(LogMessage(LOG_LVL_ERR, "Nginx log check failed!", f"reason: {str(err)}"))

    try:
        danted_errors = danted_ceck_errors(LOG_MAX_LINES)
        if danted_errors != '':
            messages.append(LogMessage(LOG_LVL_WARN, "Dated log contain errors", danted_errors))
        else:
            messages.append(LogMessage(LOG_LVL_INFO, "Danted log is clean"))
    except Exception as err:
        messages.append(LogMessage(LOG_LVL_ERR, "Danted log check failed!", f"reason: {str(err)}"))

    return messages

def main():
    messages = check_all()
    process_messages(messages)

if __name__ == "__main__":
    main()
