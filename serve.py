#!/usr/bin/env python3
"""
Simple server for the Nightfall Reader.

Run this on your PC, then access from your phone via your local IP.

Usage:
    python serve.py
    
Then open http://YOUR_PC_IP:8000 on your phone
(They must be on the same WiFi network)

To find your PC's IP:
    Windows: ipconfig (look for IPv4 Address)
    Mac/Linux: ifconfig or ip addr (look for inet under your wifi interface)
"""

import http.server
import socketserver
import socket
import os
import sys

PORT = 8000

def get_local_ip():
    """Get the local IP address of this machine."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "localhost"

def main():
    # Change to the directory containing this script
    os.chdir(os.path.dirname(os.path.abspath(__file__)) or '.')
    
    handler = http.server.SimpleHTTPRequestHandler
    
    with socketserver.TCPServer(("", PORT), handler) as httpd:
        local_ip = get_local_ip()
        
        print("=" * 50)
        print("  Nightfall Reader Server")
        print("=" * 50)
        print()
        print(f"  Local:   http://localhost:{PORT}")
        print(f"  Network: http://{local_ip}:{PORT}")
        print()
        print("  Open the Network URL on your phone!")
        print("  (Make sure you're on the same WiFi)")
        print()
        print("  Press Ctrl+C to stop the server")
        print("=" * 50)
        
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")

if __name__ == '__main__':
    main()
