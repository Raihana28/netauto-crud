from datetime import datetime
from pathlib import Path
import yaml
from netmiko import (
    ConnectHandler,
    NetmikoAuthenticationException,
    NetmikoTimeoutException,
)

BASE_DIR = Path(__file__).resolve().parent
YAML_FILE = BASE_DIR / "devices.yaml"
BACKUP_DIR = BASE_DIR / "backups"


def load_devices():
    with open(YAML_FILE, "r", encoding="utf-8") as f:
        return yaml.safe_load(f).get("devices", [])


def get_targets(devices, target):
    if target.lower() == "all":
        return devices
    return [d for d in devices if d["name"].lower() == target.lower()]


def run_crud(device, action, v1="", v2="", v3=""):
    name = device["name"]
    conn_args = {k: v for k, v in device.items() if k != "name"}

    try:
        with ConnectHandler(**conn_args) as conn:
            conn.enable()

            # READ
            if action == "read_ip":
                return conn.send_command("show ip interface brief")
            if action == "read_route":
                return conn.send_command("show ip route")
            if action == "backup":
                BACKUP_DIR.mkdir(exist_ok=True)
                cfg = conn.send_command("show running-config")
                stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                path = BACKUP_DIR / f"{name}_{stamp}.txt"
                path.write_text(cfg, encoding="utf-8")
                return f"Backup saved: {path.name}"

            # CREATE / UPDATE / DELETE use send_config_set()
            cmds = []
            verify_cmd = ""

            if action == "create_loopback":
                # v1 = id, v2 = ip, v3 = mask
                cmds = [f"interface Loopback{v1}", f"ip address {v2} {v3}", "no shutdown"]
                verify_cmd = f"show ip interface Loopback{v1}"
            elif action == "create_route":
                # v1 = prefix, v2 = mask, v3 = next-hop
                cmds = [f"ip route {v1} {v2} {v3}"]
                verify_cmd = f"show ip route {v1}"
            elif action == "update_desc":
                # v1 = interface, v2 = description
                cmds = [f"interface {v1}", f"description {v2}"]
                verify_cmd = f"show interfaces {v1} description"
            elif action == "update_state":
                # v1 = interface, v2 = "shutdown" or "no shutdown"
                cmds = [f"interface {v1}", v2 or "no shutdown"]
                verify_cmd = f"show ip interface brief | include {v1}"
            elif action == "delete_loopback":
                # v1 = id
                cmds = [f"no interface Loopback{v1}"]
                verify_cmd = "show ip interface brief"
            elif action == "delete_route":
                # v1 = prefix, v2 = mask, v3 = next-hop
                cmds = [f"no ip route {v1} {v2} {v3}"]
                verify_cmd = "show ip route static"
            else:
                return "Unknown action."

            cfg_out = conn.send_config_set(cmds)
            save_out = conn.save_config()
            ver_out = conn.send_command(verify_cmd) if verify_cmd else ""
            return f"{cfg_out}\n--- SAVED ---\n{save_out}\n--- VERIFY ({verify_cmd}) ---\n{ver_out}"

    except NetmikoTimeoutException:
        return f"[ERROR] Timeout connecting to {name} ({device['host']})."
    except NetmikoAuthenticationException:
        return f"[ERROR] Authentication failed for {name} ({device['host']})."