#!/usr/bin/env python3
"""
Network Scanner for Smart Home Devices

Scans the local network for smart home devices using multiple protocols:
- TCP port scanning
- UDP protocol detection (Wiz, Xiaomi, Tuya)
- Broadcast discovery
- MAC address resolution
"""

import subprocess
import socket
import struct
import json
import threading
import time
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor, as_completed


def get_network_info():
    """Get current IP address and subnet"""
    result = subprocess.run(['ifconfig'], capture_output=True, text=True)

    for line in result.stdout.split('\n'):
        if 'inet ' in line and '127.0.0.1' not in line:
            parts = line.split()
            if len(parts) >= 2:
                your_ip = parts[1]
                octets = your_ip.split('.')
                your_subnet = '.'.join(octets[:3]) + '.'
                return your_ip, your_subnet

    return None, None


def check_tcp_port(ip, port, timeout=0.2):
    """Check if TCP port is open"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((ip, port))
        sock.close()
        return result == 0
    except:
        return False


def probe_wiz(ip):
    """Probe for Wiz bulbs on UDP 38899"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(0.5)
        payload = json.dumps({"method": "getPilot", "params": {}}).encode()
        sock.sendto(payload, (ip, 38899))
        data, _ = sock.recvfrom(1024)
        sock.close()
        return json.loads(data.decode())
    except:
        return None


def probe_xiaomi(ip):
    """Probe for Xiaomi/miIO devices on UDP 54321"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(0.5)
        # miIO hello packet
        hello = bytes.fromhex('21310020ffffffffffffffffffffffffffffffffffffffffffffffffffffffff')
        sock.sendto(hello, (ip, 54321))
        data, _ = sock.recvfrom(1024)
        sock.close()

        if len(data) >= 32:
            return {
                'protocol': 'miIO',
                'device_id': data[8:12].hex(),
                'stamp': struct.unpack('>I', data[12:16])[0]
            }
        return None
    except:
        return None


def probe_tuya(ip):
    """Probe for Tuya devices on UDP 6666-6668"""
    for port in [6666, 6667, 6668]:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(0.3)
            payload = b'\x00\x00\x55\xaa'
            sock.sendto(payload, (ip, port))
            data, _ = sock.recvfrom(1024)
            sock.close()
            return {'protocol': 'Tuya', 'port': port, 'raw': data[:20].hex()}
        except:
            pass
    return None


def get_cast_info(ip):
    """Get Google Cast device information"""
    try:
        response = urlopen(f'http://{ip}:8008/setup/eureka_info', timeout=1)
        return json.loads(response.read().decode())
    except:
        return None


def scan_host(ip, tcp_ports):
    """Comprehensive scan of a single host"""
    result = {'tcp': [], 'udp': {}, 'info': {}}

    # TCP scan
    for port in tcp_ports:
        if check_tcp_port(ip, port):
            result['tcp'].append(port)

    if not result['tcp']:
        # Quick UDP check even if no TCP ports
        wiz = probe_wiz(ip)
        xiaomi = probe_xiaomi(ip)

        if wiz:
            result['udp']['wiz'] = wiz
        if xiaomi:
            result['udp']['xiaomi'] = xiaomi

    if result['tcp'] or result['udp']:
        # Get additional info
        if 8008 in result['tcp']:
            cast_info = get_cast_info(ip)
            if cast_info:
                result['info']['cast'] = cast_info

        # Probe for smart home protocols
        if not result['udp']:
            wiz = probe_wiz(ip)
            xiaomi = probe_xiaomi(ip)
            tuya = probe_tuya(ip)

            if wiz:
                result['udp']['wiz'] = wiz
            if xiaomi:
                result['udp']['xiaomi'] = xiaomi
            if tuya:
                result['udp']['tuya'] = tuya

        return result

    return None


def broadcast_wiz_discovery():
    """Broadcast discovery for Wiz bulbs"""
    found = {}

    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.settimeout(3)

        payload = json.dumps({
            "method": "registration",
            "params": {
                "phoneMac": "AABBCCDDEEFF",
                "register": False,
                "phoneIp": "1.2.3.4"
            }
        }).encode()

        sock.sendto(payload, ('255.255.255.255', 38899))

        start = time.time()
        while time.time() - start < 3:
            try:
                data, addr = sock.recvfrom(1024)
                ip = addr[0]
                info = json.loads(data.decode())
                found[ip] = info
            except socket.timeout:
                break
            except:
                pass

        sock.close()
    except:
        pass

    return found


def get_mac_addresses(ips):
    """Get MAC addresses via ARP"""
    mac_map = {}

    try:
        arp = subprocess.run(['arp', '-a'], capture_output=True, text=True)
        for line in arp.stdout.split('\n'):
            for ip in ips:
                if f"({ip})" in line:
                    parts = line.split()
                    for p in parts:
                        if ':' in p and len(p) >= 11:
                            mac_map[ip] = p
                            break
    except:
        pass

    return mac_map


def identify_device_type(device_data):
    """Identify device type from scan data"""
    tcp = device_data.get('tcp', [])
    udp = device_data.get('udp', {})
    info = device_data.get('info', {})

    if udp.get('wiz'):
        return "WIZ SMART BULB"
    elif udp.get('xiaomi'):
        return "XIAOMI/miIO DEVICE"
    elif udp.get('tuya'):
        return "TUYA DEVICE"
    elif info.get('cast'):
        return f"GOOGLE CAST: {info['cast'].get('name', 'Unknown')}"
    elif 8008 in tcp or 8009 in tcp:
        return "CHROMECAST PROTOCOL"
    elif 80 in tcp and 443 in tcp:
        return "ROUTER/WEB SERVER"
    elif 22 in tcp:
        return "SSH SERVER"
    elif 6668 in tcp:
        return "TUYA (TCP)"
    else:
        return "UNKNOWN"


def main():
    print("=" * 80)
    print("SMART HOME NETWORK SCANNER")
    print("=" * 80)
    print()

    # Get network info
    your_ip, subnet = get_network_info()

    if not subnet:
        print("Error: Could not determine network subnet")
        return

    print(f"Your IP: {your_ip}")
    print(f"Scanning: {subnet}0/24")
    print()

    # Define ports to scan
    tcp_ports = [22, 80, 443, 6668, 8008, 8009, 8080, 9000, 3000, 5000]

    print("Phase 1: TCP + UDP Scan...")
    devices = {}

    with ThreadPoolExecutor(max_workers=100) as executor:
        futures = {
            executor.submit(scan_host, f"{subnet}{i}", tcp_ports): i
            for i in range(1, 255)
        }

        for future in as_completed(futures):
            i = futures[future]
            result = future.result()
            if result:
                ip = f"{subnet}{i}"
                devices[ip] = result

    print("Phase 2: Broadcast Discovery (Wiz)...")
    broadcast_wiz = broadcast_wiz_discovery()

    # Merge broadcast results
    for ip, info in broadcast_wiz.items():
        if ip not in devices:
            devices[ip] = {'tcp': [], 'udp': {}, 'info': {}}
        devices[ip]['udp']['wiz_broadcast'] = info

    print("Phase 3: MAC Address Resolution...")
    mac_addresses = get_mac_addresses(devices.keys())

    # Print results
    print()
    print("=" * 80)
    print("SCAN RESULTS")
    print("=" * 80)
    print()

    sorted_ips = sorted(devices.keys(), key=lambda x: [int(i) for i in x.split('.')])

    for ip in sorted_ips:
        device = devices[ip]
        device_type = identify_device_type(device)

        print(f"IP: {ip}")

        if ip in mac_addresses:
            print(f"  MAC: {mac_addresses[ip]}")

        print(f"  TYPE: {device_type}")

        if device['tcp']:
            print(f"  TCP Ports: {device['tcp']}")

        if device['udp']:
            print(f"  UDP Protocols: {list(device['udp'].keys())}")

            # Show protocol details
            if device['udp'].get('wiz'):
                wiz = device['udp']['wiz']
                state = wiz.get('result', {})
                if state.get('state') is not None:
                    print(f"    Wiz State: {'ON' if state.get('state') else 'OFF'}")
                if state.get('dimming'):
                    print(f"    Brightness: {state.get('dimming')}%")

            if device['udp'].get('wiz_broadcast'):
                wb = device['udp']['wiz_broadcast'].get('result', {})
                if wb.get('mac'):
                    print(f"    Wiz MAC: {wb.get('mac')}")

            if device['udp'].get('xiaomi'):
                print(f"    Xiaomi Device ID: {device['udp']['xiaomi'].get('device_id')}")

        print()

    print("=" * 80)
    print(f"TOTAL: {len(devices)} device(s) found")
    print("=" * 80)


if __name__ == "__main__":
    main()
