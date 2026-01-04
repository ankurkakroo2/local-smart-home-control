# Local Smart Home Control

A Python-based toolkit for discovering and controlling smart home devices on your local network without relying on cloud services.

## Background

This project was created to provide direct local network control of smart home devices, bypassing manufacturer cloud services when possible. It supports multiple protocols and device types.

## Supported Devices

### Fully Supported (Local Control)
- **Wiz Smart Bulbs** - ON/OFF, brightness, color control via UDP protocol
- **Xiaomi/miIO Devices** - Discovery and status queries (control requires device token)

### Discovery Only
- **Google Cast/Chromecast Devices** - Can discover, requires pychromecast for control
- **Tuya-based Devices** - Can detect, requires cloud API or local key for control

## Features

- **Network Scanner** - Comprehensive scan of local network for all devices
- **Multi-Protocol Discovery** - Detects Wiz, Xiaomi, Tuya, Cast, and other protocols
- **Wiz Bulb Controller** - Full control of Wiz smart bulbs
- **Device Fingerprinting** - Identifies device types from MAC addresses and open ports

## Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/local-smart-home-control.git
cd local-smart-home-control

# Install dependencies (optional, for advanced features)
pip install -r requirements.txt
```

## Usage

### Network Scan

Discover all devices on your local network:

```bash
python scripts/network_scanner.py
```

Output example:
```
IP: 192.168.1.56
  MAC: cc:40:85:5d:b8:64
  TYPE: WIZ SMART BULB
  TCP Ports: []
  Wiz Info: MAC=cc40855db864

IP: 192.168.1.2
  MAC: 04:cf:8c:b5:7f:01
  TYPE: XIAOMI/miIO DEVICE
  Xiaomi Device ID: 08020fd3
```

### Wiz Bulb Control

Control Wiz smart bulbs directly:

```bash
# Turn on
python scripts/wiz_controller.py 192.168.1.56 on

# Turn off
python scripts/wiz_controller.py 192.168.1.56 off

# Set brightness (0-100)
python scripts/wiz_controller.py 192.168.1.56 brightness 50

# Set color (RGB)
python scripts/wiz_controller.py 192.168.1.56 color 255 0 0  # Red

# Set color temperature (2700-6500K)
python scripts/wiz_controller.py 192.168.1.56 temp 4000
```

### Device Discovery

Discover specific device types:

```bash
python scripts/device_discovery.py
```

## How It Works

### Wiz Protocol
- Uses UDP port 38899
- JSON-based commands
- No authentication required for local network
- Commands: `setPilot` (control), `getPilot` (status)

### Xiaomi miIO Protocol
- Uses UDP port 54321
- Binary protocol with encryption
- Requires device token for control (obtainable from Mi Home app)
- Discovery works without authentication

### Google Cast Protocol
- Uses TCP port 8008 (HTTP) and 8009 (TLS + Protobuf)
- Requires TLS with proper certificates
- mDNS-based discovery
- Control requires authenticated session

### Tuya Protocol
- TCP port 6668 or UDP ports 6666-6668
- Encrypted protocol requiring local key
- Some devices are cloud-only

## Network Discovery Details

The scanner checks for:
- **TCP Ports**: 22, 80, 443, 6668, 8008, 8009, 8080, 9000
- **UDP Protocols**:
  - 54321 (Xiaomi miIO)
  - 38899 (Wiz)
  - 6666-6668 (Tuya)
- **Broadcast Discovery**: Wiz, Cast devices
- **MAC Address Resolution**: Via ARP table

## Project Journey

This toolkit was developed through:
1. Initial discovery attempts using Google Cast protocol
2. Network-level scanning to identify all connected devices
3. Protocol analysis for Wiz, Xiaomi, and Tuya devices
4. Successful implementation of Wiz local control
5. Documentation of Cast and Tuya limitations

### Challenges Encountered
- **WiFi Extenders**: Devices on different subnets aren't discoverable
- **Cast Protocol**: Requires complex TLS + Protobuf authentication
- **Tuya Devices**: Many are cloud-dependent without local keys
- **Device Sleep Modes**: Some devices need multiple packets to wake up

## Security Considerations

- This tool operates on your local network only
- No credentials or tokens are stored
- Wiz bulbs have no authentication (design limitation)
- Xiaomi devices require extracted tokens for control
- Always ensure devices are yours before attempting control

## Contributing

Contributions welcome! Areas for improvement:
- Additional device protocol support
- GUI interface
- Home automation integration
- Device grouping and scenes
- Token extraction helpers

## License

MIT License - See LICENSE file

## Disclaimer

This project is for educational and personal use. Always respect device ownership and network security. The authors are not responsible for any misuse of this software.

## Resources

- [Wiz Protocol Documentation](https://github.com/sbidy/pywizlight)
- [Xiaomi miIO Protocol](https://github.com/rytilahti/python-miio)
- [Google Cast Protocol](https://developers.google.com/cast/)
- [Tuya Local Control](https://github.com/codetheweb/tuyapi)
