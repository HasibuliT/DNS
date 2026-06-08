"""
DNSAGmax — Master Launcher (LOCAL MODE)
Starts DNS server, DoT server, and Flask web API in parallel threads.
Runs entirely on localhost — no VPS required.
"""
import sys
import os
import time
import threading
import webbrowser

sys.path.insert(0, os.path.dirname(__file__))

from backend.db import init_db, get_setting, set_setting
from backend.filter_engine import get_engine
from backend.blocklists import refresh_in_background
from backend.scheduler import start_scheduler

# Production configuration — initialized from DB
init_db()

# Use environment variables if present, else fallback to DB/Defaults
SERVER_IP   = os.environ.get('SERVER_IP', get_setting('server_ip', '49.143.249.24'))
SERVER_HOST = os.environ.get('SERVER_HOST', get_setting('server_hostname', 'dns.bornali.store'))
FLASK_PORT  = int(os.environ.get('FLASK_PORT', 5000))
DNS_PORT    = int(os.environ.get('DNS_PORT', 53))
DOT_PORT    = int(os.environ.get('DOT_PORT', 853))

def start_flask():
    from backend.app import run_flask
    print(f"[Flask] Starting on 0.0.0.0:{FLASK_PORT}")
    run_flask(host='0.0.0.0', port=FLASK_PORT)

def start_dns(port=DNS_PORT):
    try:
        from backend.dns_server import start_dns_server
        print(f"[DNS] Starting on 0.0.0.0:{port}")
        udp, tcp = start_dns_server(port=port)
        udp.join(); tcp.join()
    except Exception as e:
        print(f"[DNS] Critical error: {e}")

def start_dot(port=DOT_PORT):
    try:
        from backend.dot_server import start_dot_server
        print(f"[DoT] Starting on 0.0.0.0:{port}")
        server = start_dot_server(port=port, server_ip=SERVER_IP)
        server.join()
    except Exception as e:
        print(f"[DoT] Critical error: {e}")

def main():
    print("=" * 60)
    print("      🚀 DNSAGmax — Production Engine (Master Mode)")
    print("=" * 60)

    from backend.db import start_logger
    start_logger()

    print("[1/5] Loading filtering logic...")
    get_engine()

    print("[2/5] Initializing blocklists...")
    refresh_in_background()

    print(f"[3/5] Launching DNS Service (Port {DNS_PORT})...")
    threading.Thread(target=start_dns, args=(DNS_PORT,), daemon=True).start()

    print(f"[4/5] Launching DoT Service (Port {DOT_PORT})...")
    threading.Thread(target=start_dot, args=(DOT_PORT,), daemon=True).start()

    print("[5/5] Starting background tasks...")
    start_scheduler()
    
    time.sleep(1.5)

    print("\n" + "—" * 60)
    print(" ✅ SERVICES ACTIVE")
    print(f" 🏠 Dashboard:      http://{SERVER_IP}:{FLASK_PORT}/")
    print(f" 🔐 DoT Endpoint:   {SERVER_HOST}:{DOT_PORT}")
    print(f" 🌍 DoH Endpoint:   https://{SERVER_HOST}/dns-query")
    print("—" * 60 + "\n")

    # Start Flask (blocks main thread)
    start_flask()

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n[!] Shutting down...")
        sys.exit(0)
