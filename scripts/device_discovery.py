#!/usr/bin/env python3
"""
Multi-Protocol Smart Home Device Discovery

Discovers smart home devices using various protocols:
- Wiz: UDP broadcast on port 38899
- Xiaomi miIO: UDP probe on port 54321
- Google Cast: mDNS and HTTP on port 8008
- Tuya: UDP/TCP on ports 6666-6668

This is a focused discovery tool for quick device identification.
"""

import socket
import json
import struct
import time
from urllib.request import urlopen


def discover_wiz_broadcast():
    """Discover Wiz bulbs via broadcast"""
    print("Discovering Wiz bulbs (3 seconds)...")

    found = []

    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.settimeout(3)

        # Wiz registration/discovery packet
        discovery = {
            "method": "registration",
            "params": {
                "phoneMac": "AABBCCDDEEFF",
                "register": False,
                "phoneIp": "192.168.1.100"
            }
        }

        sock.sendto(json.dumps(discovery).encode(), ('255.255.255.255', 38899))

        start = time.time()
        while time.time() - start < 3:
            try:
                data, addr = sock.recvfrom(1024)
                info = json.loads(data.decode())
                result = info.get('result', {})

                found.append({
                    'type': 'Wiz Smart Bulb',
                    'ip': addr[0],
                    'mac': result.get('mac', 'N/A'),
                    'model': result.get('moduleName', 'N/A'),
                    'firmware': result.get('fwVersion', 'N/A')
                })

            except socket.timeout:
                break
            except:
                pass

        sock.close()

    except Exception as e:
        print(f"  Error: {e}")

    return found


def discover_xiaomi(subnet):
    """Discover Xiaomi miIO devices"""
    print(f"Discovering Xiaomi devices on {subnet}0/24...")

    found = []
    hello = bytes.fromhex('21310020ffffffffffffffffffffffffffffffffffffffffffffffffffffffff')

    for i in range(1, 255):
        ip = f"{subnet}{i}"

        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(0.1)
            sock.sendto(hello, (ip, 54321))

            data, _ = sock.recvfrom(1024)
            sock.close()

            if len(data) >= 32:
                device_id = data[8:12].hex()
                stamp = struct.unpack('>I', data[12:16])[0]

                found.append({
                    'type': 'Xiaomi miIO Device',
                    'ip': ip,
                    'device_id': device_id,
                    'timestamp': stamp
                })

        except:
            pass

    return found


def discover_cast(subnet):
    """Discover Google Cast devices via HTTP endpoint"""
    print(f"Discovering Cast devices on {subnet}0/24...")

    found = []

    for i in range(1, 255):
        ip = f"{subnet}{i}"

        try:
            response = urlopen(f'http://{ip}:8008/setup/eureka_info', timeout=0.5)
            info = json.loads(response.read().decode())

            found.append({
                'type': 'Google Cast',
                'ip': ip,
                'name': info.get('name', 'Unknown'),
                'model': info.get('device_type', 'Unknown'),
                'build': info.get('build_version', 'N/A')
            })

        except:
            pass

    return found


def get_network_subnet():
    """Get current network subnet"""
    import subprocess

    result = subprocess.run(['ifconfig'], capture_output=True, text=True)

    for line in result.stdout.split('\n'):
        if 'inet ' in line and '127.0.0.1' not in line:
            parts = line.split()
            if len(parts) >= 2:
                ip = parts[1]
                octets = ip.split('.')
                return '.'.join(octets[:3]) + '.'

    return None


def main():
    print("=" * 70)
    print("SMART HOME DEVICE DISCOVERY")
    print("=" * 70)
    print()

    subnet = get_network_subnet()

    if not subnet:
        print("Error: Could not determine network subnet")
        return

    print(f"Network: {subnet}0/24")
    print()

    all_devices = []

    # Discover Wiz
    wiz_devices = discover_wiz_broadcast()
    all_devices.extend(wiz_devices)
    print(f"  Found {len(wiz_devices)} Wiz device(s)")
    print()

    # Discover Xiaomi
    xiaomi_devices = discover_xiaomi(subnet)
    all_devices.extend(xiaomi_devices)
    print(f"  Found {len(xiaomi_devices)} Xiaomi device(s)")
    print()

    # Discover Cast
    cast_devices = discover_cast(subnet)
    all_devices.extend(cast_devices)
    print(f"  Found {len(cast_devices)} Cast device(s)")
    print()

    # Print results
    print("=" * 70)
    print("DISCOVERED DEVICES")
    print("=" * 70)
    print()

    if all_devices:
        for device in all_devices:
            print(f"Type: {device['type']}")
            print(f"  IP: {device['ip']}")

            for key, value in device.items():
                if key not in ['type', 'ip']:
                    print(f"  {key.title()}: {value}")

            print()

        print(f"Total: {len(all_devices)} device(s) discovered")
    else:
        print("No devices found.")
        print()
        print("Troubleshooting:")
        print("  - Ensure devices are powered on and connected to WiFi")
        print("  - Check that you're on the same network as your devices")
        print("  - WiFi extenders may isolate devices to different subnets")


if __name__ == "__main__":
    main()
