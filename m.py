import requests
import random
import time
import json
import datetime
import signal
import sys

with open("config.json", "r", encoding="utf-8") as f:
    configs = json.load(f)  # ← صارت قائمة من الحسابات

running = True
start_time = time.time()
sent_total = 0

def send_message(token, channel_id, content):
    url = f"https://discord.com/api/v9/channels/{channel_id}/messages"
    headers = {
        "Authorization": token,
        "Content-Type": "application/json"
    }
    json_data = {"content": content}
    try:
        response = requests.post(url, headers=headers, json=json_data)
        if response.status_code in (200, 201):
            return True
        elif response.status_code == 429:
            retry_after = response.json().get("retry_after", 1)
            print(f"Spam limit hit, retry after {retry_after} seconds")
            time.sleep(retry_after)
            return False
        else:
            print(f"Failed to send message: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"Exception while sending: {e}")
        return False

def test_token(token, channel_id):
    return send_message(token, channel_id, ".")

def signal_handler(sig, frame):
    global running
    running = False
    elapsed = time.time() - start_time
    elapsed_str = str(datetime.timedelta(seconds=int(elapsed)))
    with open("msg.txt", "a", encoding="utf-8") as f:
        f.write(f"messages: {sent_total} | time elapsed: {elapsed_str}\n")
    print(f"\nStopped. Total messages sent: {sent_total}, Time elapsed: {elapsed_str}")
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)

def main():
    global sent_total
    active_accounts = []

    for cfg in configs:
        token = cfg.get("token")
        channel_id = cfg.get("channel_id")
        messages = cfg.get("messages", [])
        if test_token(token, channel_id):
            active_accounts.append({
                "token": token,
                "channel_id": channel_id,
                "messages": messages.copy(),
                "original_messages": messages.copy()
            })
        else:
            print(f"[X] Failed to auth: {token[:15]}...")

    if not active_accounts:
        print("No valid accounts found.")
        return

    print(f"[✓] {len(active_accounts)} account(s) authenticated. Starting spam loop...")

    while running:
        for acc in active_accounts:
            if len(acc["messages"]) == 0:
                acc["messages"] = random.sample(acc["original_messages"], len(acc["original_messages"]))

            msg = acc["messages"].pop(0)
            sent = send_message(acc["token"], acc["channel_id"], msg)
            if sent:
                print(f"[✓] Sent: {msg}")
                sent_total += 1
            else:
                print("[!] Failed to send message.")

            time.sleep(0.65)

if __name__ == "__main__":
    main()
