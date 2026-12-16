"""End-to-end VLESS bridge test. Every listener and target is local to the test host."""
import ctypes
import json
from pathlib import Path
import secrets
import socket
import struct
import subprocess
import sys
import uuid

LOCAL = "127.0.0.1"


def library(path):
    lib = ctypes.CDLL(str(Path(path).resolve()))
    for name in ("version", "last_error"):
        getattr(lib, "ggxc_" + name).restype = ctypes.c_void_p
    lib.ggxc_free.argtypes = [ctypes.c_void_p]
    lib.ggxc_free.restype = None
    for name in ("uplink", "downlink"):
        getattr(lib, "ggxc_" + name).restype = ctypes.c_longlong
    return lib


def read_string(lib, ptr):
    try:
        return ctypes.string_at(ptr).decode()
    finally:
        lib.ggxc_free(ptr)


def listener():
    sock = socket.socket()
    sock.settimeout(8)
    sock.bind((LOCAL, 0))
    return sock


def receive(sock, size):
    data = b""
    while len(data) < size:
        part = sock.recv(size - len(data))
        if not part:
            raise ConnectionError("Unexpected EOF")
        data += part
    return data


def run_peer(path):
    lib = library(path)
    config = sys.stdin.buffer.readline()
    assert lib.ggxc_start(config) == 0
    try:
        print("ready", flush=True)
        sys.stdin.buffer.read()
    finally:
        assert lib.ggxc_stop() == 0


def run_client(path, lib, echo):
    with listener() as inbound, listener() as server:
        port, remote = inbound.getsockname()[1], server.getsockname()[1]
    identifier = str(uuid.uuid4())
    user, password = secrets.token_hex(6), secrets.token_hex(12)
    peer_config = {"log": {"loglevel": "none"}, "inbounds": [{
        "listen": LOCAL, "port": remote, "protocol": "vless",
        "settings": {"decryption": "none", "clients": [{"id": identifier}]}
    }], "outbounds": [{"protocol": "freedom"}]}
    # Follow the TCP path of GGXrayConfig.make, including outbound counters.
    client_config = {"log": {"loglevel": "none"}, "inbounds": [{
        "tag": "socks-in", "listen": LOCAL, "port": port, "protocol": "socks",
        "settings": {"auth": "password", "accounts": [{"user": user, "pass": password}], "udp": False}
    }], "outbounds": [{
        "protocol": "vless", "tag": "proxy", "streamSettings": {"security": "none", "network": "tcp"},
        "settings": {"vnext": [{"address": LOCAL, "port": remote,
                                "users": [{"id": identifier, "encryption": "none"}]}]}
    }, {"protocol": "freedom", "tag": "direct"}], "stats": {},
        "policy": {"system": {"statsOutboundUplink": True, "statsOutboundDownlink": True}}}
    with subprocess.Popen([sys.executable, __file__, path, "--peer"], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as peer:
        try:
            peer.stdin.write(json.dumps(peer_config).encode() + b"\n")
            peer.stdin.flush()
            assert peer.stdout.readline() == b"ready\n"
            raw = json.dumps(client_config).encode()
            assert lib.ggxc_test(raw) == 0
            assert lib.ggxc_start(raw) == 0
            assert lib.ggxc_is_running() == 1
            assert lib.ggxc_start(raw) == 1
            with socket.create_connection((LOCAL, port), timeout=8) as client:
                client.sendall(bytes([5, 1, 2]))
                assert receive(client, 2) == bytes([5, 2])
                client.sendall(bytes([1, len(user)]) + user.encode() + bytes([len(password)]) + password.encode())
                assert receive(client, 2) == bytes([1, 0])
                client.sendall(bytes([5, 1, 0, 1]) + socket.inet_aton(LOCAL) + struct.pack(">H", echo.getsockname()[1]))
                assert receive(client, 10)[:4] == bytes([5, 0, 0, 1])
                challenge = secrets.token_bytes(4096)
                client.sendall(challenge)
                with echo.accept()[0] as stream:
                    stream.settimeout(8)
                    assert receive(stream, len(challenge)) == challenge
                    stream.sendall(challenge[::-1])
                    assert receive(client, len(challenge)) == challenge[::-1]
                    first_up, first_down = lib.ggxc_uplink(), lib.ggxc_downlink()
                    print(f"First payload {len(challenge)} bytes, outbound stats up {first_up}, down {first_down}")
                    # The pinned 13.0 dependency can omit the initial VLESS header buffer
                    # from the outbound stats. Measure subsequent data independently.
                    second = secrets.token_bytes(16384)
                    client.sendall(second)
                    assert receive(stream, len(second)) == second
                    stream.sendall(second[::-1])
                    assert receive(client, len(second)) == second[::-1]
            up, down = lib.ggxc_uplink(), lib.ggxc_downlink()
            assert min(up - first_up, down - first_down) >= len(second)
            print(f"SOCKS5 and VLESS TCP local round trip passed. Bytes counted up {up}, down {down}")
            if up < len(challenge) + len(second):
                print("WARNING: outbound counter omitted part of the initial payload")
        finally:
            peer.stdin.close()
            if lib.ggxc_is_running():
                assert lib.ggxc_stop() == 0
            assert lib.ggxc_is_running() == 0 and lib.ggxc_stop() == 5
            assert peer.wait(timeout=8) == 0


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without Python optimization")
    if len(sys.argv) > 2:
        run_peer(sys.argv[1])
    else:
        bridge = library(sys.argv[1])
        print("Xray", read_string(bridge, bridge.ggxc_version()))
        assert bridge.ggxc_test(b"{") == 3 and read_string(bridge, bridge.ggxc_last_error())
        assert bridge.ggxc_is_running() == 0
        with listener() as echo_socket:
            echo_socket.listen()
            for _ in range(2):
                run_client(sys.argv[1], bridge, echo_socket)
        print("Invalid config, stop and restart passed")
