#!/usr/bin/env python3
"""
Wiz Smart Bulb Controller

Direct local control of Wiz smart bulbs via UDP protocol.
No cloud connection or authentication required.

Usage:
    python wiz_controller.py <IP> on
    python wiz_controller.py <IP> off
    python wiz_controller.py <IP> brightness <0-100>
    python wiz_controller.py <IP> color <R> <G> <B>
    python wiz_controller.py <IP> temp <2700-6500>
    python wiz_controller.py <IP> status
"""

import socket
import json
import sys
import time


WIZ_PORT = 38899


def send_wiz_command(ip, command, max_attempts=5):
    """
    Send command to Wiz bulb with retry logic.

    Wiz bulbs sometimes take multiple packets to wake from sleep mode.
    """
    cmd_json = json.dumps(command).encode()

    for attempt in range(max_attempts):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.settimeout(1)

            # Send to both direct IP and subnet broadcast
            sock.sendto(cmd_json, (ip, WIZ_PORT))

            # Try to get subnet broadcast address
            octets = ip.split('.')
            broadcast = '.'.join(octets[:3]) + '.255'
            sock.sendto(cmd_json, (broadcast, WIZ_PORT))

            # Wait for response
            try:
                data, addr = sock.recvfrom(1024)
                response = json.loads(data.decode())

                if addr[0] == ip or response.get('result'):
                    sock.close()
                    return response
            except socket.timeout:
                pass

            sock.close()
            time.sleep(0.2)

        except Exception as e:
            if attempt == max_attempts - 1:
                raise e

    return {"error": "No response from bulb"}


def turn_on(ip):
    """Turn bulb ON"""
    command = {"method": "setPilot", "params": {"state": True}}
    response = send_wiz_command(ip, command)

    if response.get('result', {}).get('success'):
        print(f"✓ Bulb at {ip} turned ON")
        return True
    else:
        print(f"✗ Failed to turn on: {response}")
        return False


def turn_off(ip):
    """Turn bulb OFF"""
    command = {"method": "setPilot", "params": {"state": False}}
    response = send_wiz_command(ip, command)

    if response.get('result', {}).get('success'):
        print(f"✓ Bulb at {ip} turned OFF")
        return True
    else:
        print(f"✗ Failed to turn off: {response}")
        return False


def set_brightness(ip, brightness):
    """Set brightness (0-100)"""
    if not 0 <= brightness <= 100:
        print("Error: Brightness must be between 0 and 100")
        return False

    command = {
        "method": "setPilot",
        "params": {
            "state": True,
            "dimming": brightness
        }
    }

    response = send_wiz_command(ip, command)

    if response.get('result', {}).get('success'):
        print(f"✓ Brightness set to {brightness}%")
        return True
    else:
        print(f"✗ Failed to set brightness: {response}")
        return False


def set_color(ip, r, g, b):
    """Set RGB color (0-255 each)"""
    if not all(0 <= c <= 255 for c in [r, g, b]):
        print("Error: RGB values must be between 0 and 255")
        return False

    command = {
        "method": "setPilot",
        "params": {
            "state": True,
            "r": r,
            "g": g,
            "b": b
        }
    }

    response = send_wiz_command(ip, command)

    if response.get('result', {}).get('success'):
        print(f"✓ Color set to RGB({r}, {g}, {b})")
        return True
    else:
        print(f"✗ Failed to set color: {response}")
        return False


def set_temperature(ip, temp):
    """Set color temperature in Kelvin (2700-6500)"""
    if not 2700 <= temp <= 6500:
        print("Error: Temperature must be between 2700K and 6500K")
        return False

    command = {
        "method": "setPilot",
        "params": {
            "state": True,
            "temp": temp
        }
    }

    response = send_wiz_command(ip, command)

    if response.get('result', {}).get('success'):
        print(f"✓ Color temperature set to {temp}K")
        return True
    else:
        print(f"✗ Failed to set temperature: {response}")
        return False


def get_status(ip):
    """Get current bulb status"""
    command = {"method": "getPilot", "params": {}}
    response = send_wiz_command(ip, command)

    if response.get('result'):
        result = response['result']
        print(f"Bulb Status for {ip}:")
        print(f"  State: {'ON' if result.get('state') else 'OFF'}")

        if result.get('dimming') is not None:
            print(f"  Brightness: {result.get('dimming')}%")

        if result.get('temp'):
            print(f"  Temperature: {result.get('temp')}K")

        if result.get('r') is not None:
            print(f"  RGB: ({result.get('r')}, {result.get('g')}, {result.get('b')})")

        if result.get('sceneId'):
            print(f"  Scene ID: {result.get('sceneId')}")

        return result
    else:
        print(f"✗ Could not get status: {response}")
        return None


def print_usage():
    """Print usage information"""
    print("Wiz Smart Bulb Controller")
    print()
    print("Usage:")
    print("  python wiz_controller.py <IP> on")
    print("  python wiz_controller.py <IP> off")
    print("  python wiz_controller.py <IP> brightness <0-100>")
    print("  python wiz_controller.py <IP> color <R> <G> <B>")
    print("  python wiz_controller.py <IP> temp <2700-6500>")
    print("  python wiz_controller.py <IP> status")
    print()
    print("Examples:")
    print("  python wiz_controller.py 192.168.1.56 on")
    print("  python wiz_controller.py 192.168.1.56 brightness 50")
    print("  python wiz_controller.py 192.168.1.56 color 255 0 0  # Red")
    print("  python wiz_controller.py 192.168.1.56 temp 4000")


def main():
    if len(sys.argv) < 3:
        print_usage()
        sys.exit(1)

    ip = sys.argv[1]
    action = sys.argv[2].lower()

    try:
        if action == "on":
            turn_on(ip)

        elif action == "off":
            turn_off(ip)

        elif action == "brightness":
            if len(sys.argv) < 4:
                print("Error: Brightness value required")
                sys.exit(1)
            brightness = int(sys.argv[3])
            set_brightness(ip, brightness)

        elif action == "color":
            if len(sys.argv) < 6:
                print("Error: RGB values required (R G B)")
                sys.exit(1)
            r = int(sys.argv[3])
            g = int(sys.argv[4])
            b = int(sys.argv[5])
            set_color(ip, r, g, b)

        elif action == "temp" or action == "temperature":
            if len(sys.argv) < 4:
                print("Error: Temperature value required (2700-6500)")
                sys.exit(1)
            temp = int(sys.argv[3])
            set_temperature(ip, temp)

        elif action == "status":
            get_status(ip)

        else:
            print(f"Error: Unknown action '{action}'")
            print_usage()
            sys.exit(1)

    except ValueError as e:
        print(f"Error: Invalid numeric value - {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
