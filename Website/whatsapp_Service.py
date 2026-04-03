import subprocess
import json

def get_whatsapp_messages():
    command = [
        "./wacli",
        "--store", "./wacliSync",
        "messages", "list",
        "--chat", "100029905821838@lid",
        "--json"
    ]
    
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        messages_dict = json.loads(result.stdout)
        return messages_dict
    except subprocess.CalledProcessError as e:
        print(f"Command failed with error: {e.stderr}")
        return None
    except json.JSONDecodeError as e:
        print(f"Failed to parse JSON: {e}")
        return None

def get_serviced_msgs():
    with open("serviced_messages.txt", "r") as f:
        return f.read().splitlines()

if __name__ == "__main__":
    while True:
        msgs = get_whatsapp_messages()["data"]["messages"]
        serviced_msgs = get_serviced_msgs()
        for msg in msgs:
            if msg["MsgID"] in serviced_msgs:
                continue
            print(msg["Text"])
            # do the processing
            with open("serviced_messages.txt", "a") as f:
                f.write(msg["MsgID"] + "\n")
                