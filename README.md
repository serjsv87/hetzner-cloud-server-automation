# **Hetzner Server Manager**

🚀 Fast management of Hetzner Cloud servers via snapshots

## **Concept**

If you don't need a server constantly, but only from time to time (e.g., for testing, development, or demos), paying for a continuously running server is not cost-effective.

**Solution:**

1. 📝 Configure the server once with all necessary applications.
2. 📸 Create a snapshot (a full disk copy).
3. 🗑️ Delete the server.
4. 💰 Pay only for snapshot storage (\~€0.0119/GB/month).
5. ⚡ When a server is needed, spin it up in 30 seconds from the same snapshot.
6. 🔒 Retain the same IP addresses (via Primary IP).
7. 🔄 Repeat the process as many times as you like.

**Savings:** Instead of €5.11/month for a continuously running cpx11, you pay:

* \~€0.02/month for a snapshot (1.5 GB)
* \~€0.01/month for a Primary IP
* \~€0.007/hour when the server is running

If you use the server 10 hours a month = **€0.10/month instead of €5.11/month** 💸

## **Features**

* ✅ Create a server from a snapshot in 30 seconds
* ✅ Use saved Primary IP addresses
* ✅ Select location (Ashburn, Nuremberg, Helsinki, etc.)
* ✅ Automatic server readiness waiting
* ✅ Create new snapshots
* ✅ Delete servers
* ✅ Interactive and CLI modes
* ✅ Management via command line parameters

## **Quick Start**

### **1. Installation**

```shellscript
git clone <repository>
cd hetzner-api
pip install -r requirements.txt
```

### **2. Configuration**

Create a `.env` file:

```shellscript
HETZNER_API_TOKEN=your_token_from_hetzner_cloud_console
```

Get a token: [Hetzner Cloud Console](https://console.hetzner.cloud/) → Security → API Tokens

### **3. Usage**

#### **Viewing Resources**

```shellscript
# List snapshots
python create_server_from_snapshot.py --list-snapshots

# List servers
python create_server_from_snapshot.py --list-servers

# Primary IP addresses
python create_server_from_snapshot.py --list-ips

# Available locations
python create_server_from_snapshot.py --list-locations
```

#### **Creating a Server**

**Interactive mode** (with prompts):

```shellscript
python create_server_from_snapshot.py
```

**CLI mode** (automated):

```shellscript
# Basic creation
python create_server_from_snapshot.py \
  --snapshot SNAPSHOT_ID \
  --name my-server \
  --location ash \
  --type cpx11 \
  --yes

# Using Primary IP (to retain the same IP address)
# First, find out the IDs of your Primary IPs:
# python create_server_from_snapshot.py --list-ips
python create_server_from_snapshot.py \
  --snapshot SNAPSHOT_ID \
  --name vpn-server \
  --location ash \
  --ipv4 PRIMARY_IPV4_ID \
  --ipv6 PRIMARY_IPV6_ID \
  --yes
```

#### **Managing Servers**

```shellscript
# Create a snapshot
python create_server_from_snapshot.py --create-snapshot SERVER_ID --snapshot-name "backup-DATE"

# Power off server
python create_server_from_snapshot.py --poweroff SERVER_ID

# Delete server
python create_server_from_snapshot.py --delete SERVER_ID --yes
```

### **Quick Launch with One Command**

**Preparation (one-time):**

```shellscript
# 1. Find out your snapshot ID
python create_server_from_snapshot.py --list-snapshots

# 2. Find out your Primary IP IDs (if you want to retain the IP address)
python create_server_from_snapshot.py --list-ips
# Record the ID from the output, for example: ID: PRIMARY_IPV4_ID for IPv4
```

**Create Server:**

```shellscript
# With Primary IP (retains the same IP address)
python create_server_from_snapshot.py \
--snapshot SNAPSHOT_ID \
--name vpn-server \
--location ash \
--ipv4 PRIMARY_IPV4_ID \
--ipv6 PRIMARY_IPV6_ID \
--type cpx11 \
--yes

# Or without Primary IP (will get a new IP address)
python create_server_from_snapshot.py \
  --snapshot SNAPSHOT_ID \
  --name vpn-server \
  --location ash \
  --yes

# After completion, the IP for connection will appear:
# ssh root@EXAMPLE_IP
```

**🚀 Fastest method (template mode):**

```shellscript
# Create by snapshot name (automatically uses available Primary IPs)
python create_server_from_snapshot.py --template TEMPLATE_NAME --yes

# Delete (automatically uses the saved ID)
python create_server_from_snapshot.py --delete --yes
```

**Delete Server:**

```shellscript
# Without ID - will use the one saved from the last creation
python create_server_from_snapshot.py --delete --yes

# Or by specific ID
python create_server_from_snapshot.py --delete SERVER_ID --yes

# View all servers
python create_server_from_snapshot.py --list-servers
```

**Full Cycle (bash script):**

```shellscript
#!/bin/bash
# Create server
SERVER_OUTPUT=$(python create_server_from_snapshot.py \
  --snapshot SNAPSHOT_ID \
  --name temp-server \
  --ipv4 PRIMARY_IPV4_ID \
  --yes 2>&1)

# Extract ID and IP
SERVER_ID=$(echo "$SERVER_OUTPUT" | grep "ID:" | grep -o '[0-9]*' | head -1)
SERVER_IP=$(echo "$SERVER_OUTPUT" | grep "IPv4:" | awk '{print $2}')

echo "Server created: ID=$SERVER_ID, IP=$SERVER_IP"

# Work with the server
ssh root@$SERVER_IP "echo 'Hello from server'"

# Delete after work
python create_server_from_snapshot.py --delete $SERVER_ID --yes
```

## **Workflow**

### **Initial Setup**

1. **Create a server via the Hetzner web interface**
   * Choose the desired OS (Ubuntu, Debian, etc.)
   * Install applications, configure settings
   * Configure Primary IP (to retain the address)
2. **Create a snapshot**
   ```shellscript
   python create_server_from_snapshot.py --create-snapshot SERVER_ID --snapshot-name "production-ready"
   ```
3. **Delete the server**
   ```shellscript
   python create_server_from_snapshot.py --delete SERVER_ID --yes
   ```

### **Daily Usage**

**Quick Start:**

```shellscript
# Spin up a server (30 seconds) - one command
python create_server_from_snapshot.py --snapshot 336629902 --name my-server --ipv4 107882190 --ipv6 107882191 --yes
python create_server_from_snapshot.py --snapshot SNAPSHOT_ID --name my-server --ipv4 PRIMARY_IPV4_ID --ipv6 PRIMARY_IPV6_ID --yes

# After work - delete (replace SERVER_ID with the actual ID from the output above)
python create_server_from_snapshot.py --delete SERVER_ID --yes
```

**Detailed Process:**

```shellscript
# 1. Spin up the server
python create_server_from_snapshot.py \
  --snapshot SNAPSHOT_ID \
  --name temp-server \
  --ipv4 PRIMARY_IPV4_ID \
  --ipv6 PRIMARY_IPV6_ID \
  --yes

# 2. Work with the server (IP will be shown in the output)
ssh root@EXAMPLE_IP

# 3. After work - delete
python create_server_from_snapshot.py --delete SERVER_ID --yes
```

## **Command Line Parameters**

```
Server creation:
  --snapshot, -s ID ID or name of the snapshot
  --name, -n NAME Name of the new server
  --type, -t TYPE Server type (default: cpx11)
  --location, -l LOC Location (default: ash)
  --ipv4 ID ID of Primary IPv4 (optional, to retain IP)
  --ipv6 ID ID of Primary IPv6 (optional, to retain IP)

Viewing:
  --list-servers List servers
  --list-snapshots List snapshots
  --list-ips Primary IP addresses (to get IDs)
  --list-locations Available locations

Management:
  --delete ID Delete server
  --create-snapshot ID Create snapshot
  --snapshot-name NAME Snapshot name
  --poweroff ID Power off server

Options:
  --yes, -y Confirm automatically
```

## **Server Types**

⚠️ **Note:** Old types cx11, cx21, cx31 are deprecated. Use the cpx-series.

| Type  | vCPU | RAM   | Disk   | Price/hr | Price/mo |
| ----- | ---- | ----- | ------ | -------- | -------- |
| cpx11 | 2    | 2 GB  | 40 GB  | €0.0069  | €5.11    |
| cpx21 | 3    | 4 GB  | 80 GB  | €0.0139  | €10.27   |
| cpx31 | 4    | 8 GB  | 160 GB | €0.0278  | €20.54   |
| cpx41 | 8    | 16 GB | 240 GB | €0.0556  | €41.08   |
| cpx51 | 16   | 32 GB | 360 GB | €0.1111  | €82.16   |

## **Locations**

| Code | City        | Country | Network Zone |
| ---- | ----------- | ------- | ------------ |
| ash  | Ashburn     | USA     | us-east      |
| hil  | Hillsboro   | USA     | us-west      |
| nbg1 | Nuremberg   | Germany | eu-central   |
| fsn1 | Falkenstein | Germany | eu-central   |
| hel1 | Helsinki    | Finland | eu-central   |

## **Usage as Python Module**

```python
from create_server_from_snapshot import HetznerServerManager
import os

# Load token
os.environ['HETZNER_API_TOKEN']='your_token'

manager = HetznerServerManager(os.getenv('HETZNER_API_TOKEN'))

# Create server
result = manager.create_server_from_snapshot(
  snapshot_id=SNAPSHOT_ID,
    server_name="my-server",
    server_type="cpx11",
    location="ash",
  primary_ipv4_id=PRIMARY_IPV4_ID,
  primary_ipv6_id=PRIMARY_IPV6_ID
)

server_id = result["server"]["id"]

# Wait for readiness
server = manager.wait_for_server(server_id)
print(f"IP: {server['public_net']['ipv4']['ip']}")

# Delete after use
manager.delete_server(server_id)
```

## **FAQ**

**Q: How to find out the Primary IP ID?**
A: Run `python create_server_from_snapshot.py --list-ips`. The output will show all Primary IPs with their IDs. For example: `178.156.154.55 - Ashburn, VA 🟢 Free (ID: 107882190)`. Use this ID in the `--ipv4 107882190` parameter.
A: Run `python create_server_from_snapshot.py --list-ips`. The output will show all Primary IPs with their IDs. For example: `EXAMPLE_IP - Ashburn, VA 🟢 Free (ID: PRIMARY_IPV4_ID)`. Use this ID in the `--ipv4 PRIMARY_IPV4_ID` parameter.

**Q: Why are Primary IPs needed?**
A: Primary IPs allow you to retain the same IP address with each server creation. Without them, each new server gets a random IP address. This is important for DNS, VPN, and other services where the IP needs to be immutable.

**Q: How much does snapshot storage cost?**
A: €0.0119/GB/month. A 1.5 GB snapshot ≈ €0.02/month.

**Q: Are data saved when a server is deleted?**
A: Yes, if a snapshot exists. The server is deleted, but the snapshot remains.

**Q: Can I use the same IP address?**
A: Yes, via Primary IP. Create a Primary IP once and use it every time you create a server.

**Q: How long does it take to spin up a server?**
A: 20-40 seconds from command execution to readiness.

**Q: Can the process be automated?**
A: Yes, use CLI parameters with `--yes` for automatic confirmation.

**Q: Error "server type X is deprecated"?**
A: Use the new CPX series server types (cpx11, cpx21, etc.). Old CX types are deprecated as of December 2025.

## **Security**

⚠️ **Important:**

* Do not commit the `.env` file to Git (it's in `.gitignore`).
* The API token grants full access to your Hetzner account.
* The root password is shown only once during server creation.
* Use SSH keys instead of passwords.

## **License**

MIT

