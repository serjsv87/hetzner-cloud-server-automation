#!/usr/bin/env python3
"""
Script for managing Hetzner Cloud servers via snapshots
Allows quick deployment and deletion of servers while preserving IP addresses and snapshots
"""

import requests
import json
import time
import sys
import os
import argparse
from pathlib import Path


# File to save the ID of the last created server
SERVER_ID_FILE = Path(__file__).parent / '.last_server_id'


class HetznerServerManager:
    def __init__(self, api_token):
        """
        Initializes the Hetzner server manager
        
        Args:
            api_token: API token from Hetzner Cloud Console
        """
        self.api_token = api_token
        self.base_url = "https://api.hetzner.cloud/v1"
        self.headers = {
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json"
        }
    
    def get_snapshots(self):
        """Get a list of available snapshots"""
        url = f"{self.base_url}/images"
        params = {"type": "snapshot"}
        
        response = requests.get(url, headers=self.headers, params=params)
        response.raise_for_status()
        
        return response.json()["images"]
    
    def get_locations(self):
        """Get a list of available locations"""
        url = f"{self.base_url}/locations"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json()["locations"]
    
    def get_primary_ips(self):
        """Get a list of Primary IP addresses"""
        url = f"{self.base_url}/primary_ips"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json()["primary_ips"]
    
    def get_snapshot_by_name(self, name):
        """
        Find a snapshot by name
        
        Args:
            name: Snapshot name or ID
        """
        snapshots = self.get_snapshots()
        
        # Try to find by name
        for snapshot in snapshots:
            if snapshot["description"] == name or str(snapshot["id"]) == str(name):
                return snapshot
        
        return None
    
    def create_server_from_snapshot(
        self,
        snapshot_id,
        server_name,
        server_type="cpx11",
        location="ash",
        ssh_keys=None,
        labels=None,
        primary_ipv4_id=None,
        primary_ipv6_id=None,
        public_ipv4=True,
        public_ipv6=True
    ):
        """
        Create a server from a snapshot
        
        Args:
            snapshot_id: ID of the snapshot
            server_name: Name of the new server
            server_type: Server type (default cpx11)
            location: Location (default ash - Ashburn)
            ssh_keys: List of SSH keys (IDs or names)
            labels: Dictionary of labels for the server
            primary_ipv4_id: ID of an existing Primary IPv4
            primary_ipv6_id: ID of an existing Primary IPv6
            public_ipv4: Whether to create a public IPv4
            public_ipv6: Whether to create a public IPv6
        
        Returns:
            dict: Information about the created server
        """
        url = f"{self.base_url}/servers"
        
        data = {
            "name": server_name,
            "server_type": server_type,
            "location": location,
            "image": int(snapshot_id),
            "start_after_create": True
        }
        
        # Network configuration
        public_net = {}
        
        # If a Primary IP is passed, then enable should be True
        if primary_ipv4_id:
            public_net["ipv4"] = int(primary_ipv4_id)
            public_net["enable_ipv4"] = True
        elif not public_ipv4:
            public_net["enable_ipv4"] = False
        
        if primary_ipv6_id:
            public_net["ipv6"] = int(primary_ipv6_id)
            public_net["enable_ipv6"] = True
        elif not public_ipv6:
            public_net["enable_ipv6"] = False
        
        if public_net:
            data["public_net"] = public_net
        
        if ssh_keys:
            data["ssh_keys"] = ssh_keys
        
        if labels:
            data["labels"] = labels
        
        print(f"Creating server '{server_name}' from snapshot ID {snapshot_id}...")
        print(f"Server type: {server_type}, Location: {location}")
        
        response = requests.post(url, headers=self.headers, json=data)
        response.raise_for_status()
        
        result = response.json()
        return result
    
    def wait_for_server(self, server_id, timeout=300):
        """
        Wait until the server is ready
        
        Args:
            server_id: Server ID
            timeout: Maximum wait time in seconds
        """
        url = f"{self.base_url}/servers/{server_id}"
        start_time = time.time()
        
        print("Waiting for server to start...")
        
        while time.time() - start_time < timeout:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            
            server = response.json()["server"]
            status = server["status"]
            
            print(f"Status: {status}")
            
            if status == "running":
                print(f"✓ Server ready!")
                return server
            
            time.sleep(5)
        
        raise TimeoutError("Server did not start within the expected time")
    
    def get_server_info(self, server_id):
        """Get server information"""
        url = f"{self.base_url}/servers/{server_id}"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json()["server"]
    
    def list_servers(self):
        """List all servers"""
        url = f"{self.base_url}/servers"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json()["servers"]
    
    def delete_server(self, server_id):
        """
        Delete a server
        
        Args:
            server_id: ID of the server to delete
            
        Note:
            When deleting a server:
            - Primary IPs are automatically released (become available for a new server)
            - Snapshots are NOT deleted and remain in your account
            - Volumes are detached but not deleted
        """
        url = f"{self.base_url}/servers/{server_id}"
        print(f"Deleting server ID {server_id}...")
        response = requests.delete(url, headers=self.headers)
        response.raise_for_status()
        print(f"✓ Server deleted")
        print(f"ℹ️ Primary IPs released and available for reuse")
        print(f"ℹ️ Snapshots saved")
        return response.json()
    
    def create_snapshot(self, server_id, description=None):
        """
        Create a snapshot from a server
        
        Args:
            server_id: Server ID
            description: Snapshot description
        """
        url = f"{self.base_url}/servers/{server_id}/actions/create_image"
        
        data = {
            "type": "snapshot"
        }
        
        if description:
            data["description"] = description
        
        print(f"Creating snapshot of server ID {server_id}...")
        response = requests.post(url, headers=self.headers, json=data)
        response.raise_for_status()
        
        result = response.json()
        snapshot_id = result["image"]["id"]
        print(f"✓ Snapshot created! ID: {snapshot_id}")
        return result
    
    def power_off_server(self, server_id):
        """Power off a server"""
        url = f"{self.base_url}/servers/{server_id}/actions/poweroff"
        print(f"Powering off server ID {server_id}...")
        response = requests.post(url, headers=self.headers)
        response.raise_for_status()
        print(f"✓ Power off command sent")
        return response.json()


def load_env():
    """Load variables from .env file"""
    env_path = Path(__file__).parent / '.env'
    if env_path.exists():
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    if '=' in line:
                        key, value = line.split('=', 1)
                        os.environ[key] = value


def save_server_id(server_id):
    """Save server ID to file"""
    try:
        with open(SERVER_ID_FILE, 'w') as f:
            f.write(str(server_id))
        print(f"💾 Server ID saved to {SERVER_ID_FILE.name}")
    except Exception as e:
        print(f"⚠️ Failed to save ID: {e}")


def load_server_id():
    """Load server ID from file"""
    if SERVER_ID_FILE.exists():
        try:
            with open(SERVER_ID_FILE, 'r') as f:
                server_id = f.read().strip()
                if server_id:
                    return server_id
        except Exception as e:
            print(f"⚠️ Error reading file: {e}")
    return None


def delete_server_id_file():
    """Delete server ID file"""
    if SERVER_ID_FILE.exists():
        try:
            SERVER_ID_FILE.unlink()
            print(f"🗑️ File {SERVER_ID_FILE.name} deleted")
        except Exception as e:
            print(f"⚠️ Failed to delete file: {e}")


def parse_args():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description='Manage Hetzner Cloud servers via snapshots',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Usage examples:

  # Interactive creation (with prompts)
  python create_server_from_snapshot.py
  
  # Creation with parameters
  python create_server_from_snapshot.py --snapshot 336629902 --name my-server --location ash --type cx11
  
  # Using Primary IP
  python create_server_from_snapshot.py --snapshot 336629902 --name my-server --ipv4 107882190 --ipv6 107882191
  
  # List servers
  python create_server_from_snapshot.py --list-servers
  
  # Delete server
  python create_server_from_snapshot.py --delete 12345678
  
  # Create snapshot
  python create_server_from_snapshot.py --create-snapshot 12345678 --snapshot-name "my-snapshot"
        """
    )
    
    parser.add_argument('--snapshot', '-s', type=str, help='Snapshot ID or name')
    parser.add_argument('--name', '-n', type=str, help='Name of the new server')
    parser.add_argument('--type', '-t', type=str, default='cpx11', help='Server type (default: cpx11)')
    parser.add_argument('--location', '-l', type=str, default='ash', help='Location (default: ash)')
    parser.add_argument('--ipv4', type=str, help='Primary IPv4 ID')
    parser.add_argument('--ipv6', type=str, help='Primary IPv6 ID')
    
    parser.add_argument('--template', type=str, help='Template: name for searching snapshot and using saved IPs')
    
    parser.add_argument('--list-servers', action='store_true', help='Show list of servers')
    parser.add_argument('--list-snapshots', action='store_true', help='Show list of snapshots')
    parser.add_argument('--list-ips', action='store_true', help='Show Primary IP addresses')
    parser.add_argument('--list-locations', action='store_true', help='Show available locations')
    
    parser.add_argument('--delete', type=str, nargs='?', const='AUTO', metavar='SERVER_ID', 
                        help='Delete server (without ID will use saved one)')
    parser.add_argument('--create-snapshot', type=str, metavar='SERVER_ID', help='Create snapshot from server')
    parser.add_argument('--snapshot-name', type=str, help='Snapshot name/description')
    parser.add_argument('--poweroff', type=str, metavar='SERVER_ID', help='Power off server')
    
    parser.add_argument('--yes', '-y', action='store_true', help='Automatically confirm actions')
    
    return parser.parse_args()


def main():
    """Main function"""
    
    # Load .env file
    load_env()
    
    # Parse arguments
    args = parse_args()
    
    # Get API token from environment variable
    api_token = os.getenv("HETZNER_API_TOKEN")
    
    if not api_token:
        print("❌ API token not found!")
        print("Create a .env file with HETZNER_API_TOKEN or set the environment variable")
        sys.exit(1)
    
    # Create manager
    manager = HetznerServerManager(api_token)
    
    try:
        # Information viewing commands
        if args.list_servers:
            print("\n=== SERVERS ===")
            servers = manager.list_servers()
            if servers:
                for server in servers:
                    status_emoji = "🟢" if server['status'] == 'running' else "🟡"
                    print(f"{status_emoji} {server['name']} (ID: {server['id']})")
                    print(f"   Status: {server['status']}")
                    print(f"   Type: {server['server_type']['name']}")
                    print(f"   Location: {server['datacenter']['location']['city']}")
                    if server.get('public_net', {}).get('ipv4'):
                        print(f"   IPv4: {server['public_net']['ipv4']['ip']}")
                    if server.get('public_net', {}).get('ipv6'):
                        print(f"   IPv6: {server['public_net']['ipv6']['ip']}")
                    print()
            else:
                print("No servers")
            return
        
        if args.list_snapshots:
            print("\n=== SNAPSHOTS ===")
            snapshots = manager.get_snapshots()
            if snapshots:
                for snap in snapshots:
                    print(f"📸 {snap['description']}")
                    print(f"   ID: {snap['id']}")
                    print(f"   Created: {snap.get('created', 'N/A')}")
                    print(f"   Size: {snap.get('image_size', 0):.2f} GB")
                    print()
            else:
                print("No snapshots")
            return
        
        if args.list_ips:
            print("\n=== PRIMARY IPv4 ===")
            all_ips = manager.get_primary_ips()
            ipv4_list = [ip for ip in all_ips if ip['type'] == 'ipv4']
            for ip in ipv4_list:
                status = "🟢 Free" if not ip.get("assignee_id") else "🔴 Occupied"
                location = ip.get('datacenter', {}).get('location', {}).get('city', 'N/A')
                print(f"{ip['ip']} - {location} {status} (ID: {ip['id']})")
            
            print("\n=== PRIMARY IPv6 ===")
            ipv6_list = [ip for ip in all_ips if ip['type'] == 'ipv6']
            for ip in ipv6_list:
                status = "🟢 Free" if not ip.get("assignee_id") else "🔴 Occupied"
                location = ip.get('datacenter', {}).get('location', {}).get('city', 'N/A')
                print(f"{ip['ip']} - {location} {status} (ID: {ip['id']})")
            return
        
        if args.list_locations:
            print("\n=== LOCATIONS ===")
            locations = manager.get_locations()
            for loc in locations:
                print(f"🌍 {loc['name']}: {loc['city']}, {loc['country']}")
                print(f"   Network Zone: {loc['network_zone']}")
                print(f"   {loc['description']}")
                print()
            return
        
        # Server management commands
        if args.delete is not None:
            # If no ID specified or 'AUTO' specified, try to load from file
            if args.delete == 'AUTO' or not args.delete:
                server_id = load_server_id()
                if not server_id:
                    print("❌ Server ID not found!")
                    print(f"   File {SERVER_ID_FILE.name} does not exist or is empty")
                    print("   Specify ID manually: --delete SERVER_ID")
                    sys.exit(1)
                print(f"📂 Using saved ID: {server_id}")
            else:
                server_id = args.delete
            
            if not args.yes:
                confirm = input(f"⚠️ Delete server ID {server_id}? (yes/no): ").strip().lower()
                if confirm != 'yes':
                    print("❌ Canceled")
                    return
            
            manager.delete_server(server_id)
            delete_server_id_file()
            return
        
        if args.create_snapshot:
            server_id = args.create_snapshot
            description = args.snapshot_name or f"snapshot-{int(time.time())}"
            
            if not args.yes:
                confirm = input(f"⚠️ Create snapshot of server ID {server_id}? (yes/no): ").strip().lower()
                if confirm != 'yes':
                    print("❌ Canceled")
                    return
            
            manager.create_snapshot(server_id, description)
            return
        
        if args.poweroff:
            server_id = args.poweroff
            if not args.yes:
                confirm = input(f"⚠️ Power off server ID {server_id}? (yes/no): ").strip().lower()
                if confirm != 'yes':
                    print("❌ Canceled")
                    return
            
            manager.power_off_server(server_id)
            return
        
        # Server creation
        # Template mode - simplified creation
        if args.template:
            template_name = args.template
            print(f"\n🎯 Using template: {template_name}")
            
            # Find snapshot by template name
            selected_snapshot = manager.get_snapshot_by_name(template_name)
            if not selected_snapshot:
                print(f"❌ Snapshot '{template_name}' not found!")
                sys.exit(1)
            
            snapshot_id = selected_snapshot["id"]
            server_name = args.name or f"{template_name}-{int(time.time())}"
            
            # Find free Primary IPs
            all_ips = manager.get_primary_ips()
            available_ipv4 = [ip for ip in all_ips if ip['type'] == 'ipv4' and not ip.get("assignee_id")]
            available_ipv6 = [ip for ip in all_ips if ip['type'] == 'ipv6' and not ip.get("assignee_id")]
            
            primary_ipv4_id = int(args.ipv4) if args.ipv4 else (available_ipv4[0]['id'] if available_ipv4 else None)
            primary_ipv6_id = int(args.ipv6) if args.ipv6 else (available_ipv6[0]['id'] if available_ipv6 else None)
            
            print(f"   Snapshot: {selected_snapshot['description']} (ID: {snapshot_id})")
            print(f"   Name: {server_name}")
            print(f"   Type: {args.type}")
            print(f"   Location: {args.location}")
            if primary_ipv4_id:
                ipv4_info = next((ip for ip in all_ips if ip['id'] == primary_ipv4_id), {})
                print(f"   IPv4: {ipv4_info.get('ip', 'N/A')} (ID: {primary_ipv4_id})")
            if primary_ipv6_id:
                ipv6_info = next((ip for ip in all_ips if ip['id'] == primary_ipv6_id), {})
                print(f"   IPv6: {ipv6_info.get('ip', 'N/A')} (ID: {primary_ipv6_id})")
            
            if not args.yes:
                confirm = input("\n❓ Create server? (yes/no): ").strip().lower()
                if confirm != 'yes':
                    print("❌ Canceled")
                    return
            
            print("\n" + "="*50)
            result = manager.create_server_from_snapshot(
                snapshot_id=snapshot_id,
                server_name=server_name,
                server_type=args.type,
                location=args.location,
                primary_ipv4_id=primary_ipv4_id,
                primary_ipv6_id=primary_ipv6_id
            )
            
            server_id = result["server"]["id"]
            root_password = result.get("root_password")
            
            print(f"✓ Server created! ID: {server_id}")
            save_server_id(server_id)
            
            if root_password:
                print(f"✓ Root password: {root_password}")
                print("  ⚠️ SAVE THIS PASSWORD!")
            
            # Wait for launch
            server = manager.wait_for_server(server_id)
            
            # Show information
            print("\n" + "="*50)
            print("=== SERVER READY ===")
            print(f"Name: {server['name']}")
            print(f"ID: {server['id']}")
            print(f"Status: {server['status']}")
            
            if server.get('public_net'):
                if server['public_net'].get('ipv4'):
                    ipv4 = server['public_net']['ipv4']['ip']
                    print(f"IPv4: {ipv4}")
                    print(f"\n💡 Connection: ssh root@{ipv4}")
                if server['public_net'].get('ipv6'):
                    print(f"IPv6: {server['public_net']['ipv6']['ip']}")
            
            print("\n✓ Done!")
            print(f"\n🗑️ To delete: python create_server_from_snapshot.py --delete")
            return
        
        # If parameters are specified - use them, otherwise interactive mode
        if args.snapshot and args.name:
            # Non-interactive mode
            snapshot_input = args.snapshot
            
            # Find snapshot
            if snapshot_input.isdigit():
                selected_snapshot = {"id": int(snapshot_input)}
            else:
                selected_snapshot = manager.get_snapshot_by_name(snapshot_input)
                if not selected_snapshot:
                    print(f"❌ Snapshot '{snapshot_input}' not found!")
                    sys.exit(1)
            
            snapshot_id = selected_snapshot["id"]
            server_name = args.name
            server_type = args.type
            location = args.location
            primary_ipv4_id = int(args.ipv4) if args.ipv4 else None
            primary_ipv6_id = int(args.ipv6) if args.ipv6 else None
            
            print(f"\n🚀 Creating server:")
            print(f"   Snapshot ID: {snapshot_id}")
            print(f"   Name: {server_name}")
            print(f"   Type: {server_type}")
            print(f"   Location: {location}")
            if primary_ipv4_id:
                print(f"   IPv4 ID: {primary_ipv4_id}")
            if primary_ipv6_id:
                print(f"   IPv6 ID: {primary_ipv6_id}")
            
            if not args.yes:
                confirm = input("\n❓ Continue? (yes/no): ").strip().lower()
                if confirm != 'yes':
                    print("❌ Canceled")
                    return
            
            print("\n" + "="*50)
            result = manager.create_server_from_snapshot(
                snapshot_id=snapshot_id,
                server_name=server_name,
                server_type=server_type,
                location=location,
                primary_ipv4_id=primary_ipv4_id,
                primary_ipv6_id=primary_ipv6_id
            )
            
            server_id = result["server"]["id"]
            root_password = result.get("root_password")
            
            print(f"✓ Server created! ID: {server_id}")
            save_server_id(server_id)
            
            if root_password:
                print(f"✓ Root password: {root_password}")
                print("  ⚠️ SAVE THIS PASSWORD!")
            
            # Wait for launch
            server = manager.wait_for_server(server_id)
            
            # Show information
            print("\n" + "="*50)
            print("=== SERVER READY ===")
            print(f"Name: {server['name']}")
            print(f"ID: {server['id']}")
            print(f"Status: {server['status']}")
            
            if server.get('public_net'):
                if server['public_net'].get('ipv4'):
                    ipv4 = server['public_net']['ipv4']['ip']
                    print(f"IPv4: {ipv4}")
                    print(f"\n💡 Connection: ssh root@{ipv4}")
                if server['public_net'].get('ipv6'):
                    print(f"IPv6: {server['public_net']['ipv6']['ip']}")
            
            print("\n✓ Done!")
            print(f"\n🗑️ To delete: python create_server_from_snapshot.py --delete")
            return
        
        # Interactive mode (if required parameters are not specified)
        # Show available snapshots
        print("\n=== Available snapshots ===")
        snapshots = manager.get_snapshots()
        
        if not snapshots:
            print("No snapshots found!")
            sys.exit(1)
        
        for idx, snapshot in enumerate(snapshots, 1):
            created = snapshot.get("created", "N/A")
            size = snapshot.get("image_size", 0)
            print(f"{idx}. ID: {snapshot['id']}, Name: {snapshot['description']}, "
                  f"Created: {created}, Size: {size:.2f} GB")
        
        # Select snapshot
        print("\nEnter snapshot number or its ID:")
        snapshot_input = input("Snapshot: ").strip()
        
        if snapshot_input.isdigit() and int(snapshot_input) <= len(snapshots):
            selected_snapshot = snapshots[int(snapshot_input) - 1]
        else:
            selected_snapshot = manager.get_snapshot_by_name(snapshot_input)
            
            if not selected_snapshot:
                print(f"Snapshot '{snapshot_input}' not found!")
                sys.exit(1)
        
        snapshot_id = selected_snapshot["id"]
        print(f"\nSelected snapshot: {selected_snapshot['description']} (ID: {snapshot_id})")
        
        # Server parameters
        server_name = input("\nName of the new server: ").strip() or f"server-from-snapshot-{int(time.time())}"
        
        print("\nServer types (examples):")
        print("  cx11  - 1 vCPU, 2 GB RAM, 20 GB SSD")
        print("  cx21  - 2 vCPU, 4 GB RAM, 40 GB SSD")
        print("  cx31  - 2 vCPU, 8 GB RAM, 80 GB SSD")
        print("  cpx11 - 2 vCPU, 2 GB RAM, 40 GB SSD (AMD)")
        server_type = input("Server type [cx11]: ").strip() or "cx11"
        
        # Location selection
        print("\n=== Available locations ===")
        locations = manager.get_locations()
        for idx, loc in enumerate(locations, 1):
            print(f"{idx}. {loc['name']} - {loc['city']}, {loc['country']} (Network Zone: {loc['network_zone']})")
        
        location_input = input("\nEnter location number or name [ash for Ashburn]: ").strip() or "ash"
        
        if location_input.isdigit() and int(location_input) <= len(locations):
            location = locations[int(location_input) - 1]["name"]
        else:
            location = location_input
        
        print(f"Selected location: {location}")
        
        # Network configuration
        print("\n=== Network configuration ===")
        use_existing_ips = input("Use existing Primary IPs? (y/n) [n]: ").strip().lower() == 'y'
        
        primary_ipv4_id = None
        primary_ipv6_id = None
        
        if use_existing_ips:
            all_ips = manager.get_primary_ips()
            
            # IPv4
            print("\n=== Available Primary IPv4 ===")
            ipv4_list = [ip for ip in all_ips if ip['type'] == 'ipv4']
            available_ipv4 = [ip for ip in ipv4_list if not ip.get("assignee_id")]
            
            if available_ipv4:
                for idx, ip in enumerate(available_ipv4, 1):
                    location_name = ip.get('datacenter', {}).get('location', {}).get('city', 'Unknown')
                    print(f"{idx}. {ip['ip']} - {location_name} (ID: {ip['id']})")
                
                ipv4_input = input("\nEnter IPv4 number or ID (Enter to skip): ").strip()
                if ipv4_input:
                    if ipv4_input.isdigit() and int(ipv4_input) <= len(available_ipv4):
                        primary_ipv4_id = available_ipv4[int(ipv4_input) - 1]["id"]
                    else:
                        primary_ipv4_id = ipv4_input
                    print(f"Selected IPv4 ID: {primary_ipv4_id}")
            else:
                print("No available Primary IPv4")
            
            # IPv6
            print("\n=== Available Primary IPv6 ===")
            ipv6_list = [ip for ip in all_ips if ip['type'] == 'ipv6']
            available_ipv6 = [ip for ip in ipv6_list if not ip.get("assignee_id")]
            
            if available_ipv6:
                for idx, ip in enumerate(available_ipv6, 1):
                    location_name = ip.get('datacenter', {}).get('location', {}).get('city', 'Unknown')
                    print(f"{idx}. {ip['ip']} - {location_name} (ID: {ip['id']})")
                
                ipv6_input = input("\nEnter IPv6 number or ID (Enter to skip): ").strip()
                if ipv6_input:
                    if ipv6_input.isdigit() and int(ipv6_input) <= len(available_ipv6):
                        primary_ipv6_id = available_ipv6[int(ipv6_input) - 1]["id"]
                    else:
                        primary_ipv6_id = ipv6_input
                    print(f"Selected IPv6 ID: {primary_ipv6_id}")
            else:
                print("No available Primary IPv6")
        
        # Create server
        print("\n" + "="*50)
        result = manager.create_server_from_snapshot(
            snapshot_id=snapshot_id,
            server_name=server_name,
            server_type=server_type,
            location=location,
            primary_ipv4_id=primary_ipv4_id,
            primary_ipv6_id=primary_ipv6_id
        )
        
        server_id = result["server"]["id"]
        root_password = result.get("root_password")
        
        print(f"✓ Server created! ID: {server_id}")
        save_server_id(server_id)
        
        if root_password:
            print(f"✓ Root password: {root_password}")
            print("  (SAVE THIS PASSWORD! It will no longer be available)")
        
        # Wait for launch
        server = manager.wait_for_server(server_id)
        
        # Show server information
        print("\n" + "="*50)
        print("=== Server information ===")
        print(f"Name: {server['name']}")
        print(f"ID: {server['id']}")
        print(f"Status: {server['status']}")
        print(f"Type: {server['server_type']['name']}")
        print(f"Location: {server['datacenter']['location']['name']}")
        
        # IP addresses
        print(f"\nIP addresses:")
        if server.get('public_net'):
            if server['public_net'].get('ipv4'):
                print(f"  IPv4: {server['public_net']['ipv4']['ip']}")
            if server['public_net'].get('ipv6'):
                print(f"  IPv6: {server['public_net']['ipv6']['ip']}")
        
        print("\n✓ Done! Server successfully created and started.")
        
    except requests.exceptions.HTTPError as e:
        print(f"\n✗ API Error: {e}")
        if hasattr(e.response, 'text'):
            print(f"Details: {e.response.text}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()