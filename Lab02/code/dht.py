"""Lab 02: mini Chord DHT qua TCP sockets (Python standard library).

Day la mo phong co tap nut co dinh. Finger table de tim nut so huu key,
con ban sao luu dia chi dich vu cho truong hop mot nut luu tru bi hong.
"""

from dataclasses import dataclass
import hashlib
import json
import socket
import socketserver
import threading
import time

BITS = 8
MOD = 2 ** BITS
NODE_IDS = (8, 32, 65, 108, 150, 211)
REPLICA_COUNT = 3


def key_of(name):
    """Bam ten thanh ID 0..255; minh hoa khong gian key Chord 8 bit."""
    return int.from_bytes(hashlib.sha256(name.encode('utf-8')).digest(), 'big') % MOD


def clockwise(start, target):
    return (target - start) % MOD


def successor_for(key, peers):
    """Nut dau tien theo chieu kim dong ho co ID >= key."""
    for peer in peers:
        if peer.id >= key:
            return peer
    return peers[0]


def belongs(key, predecessor, current):
    """Kiem tra key nam trong khoang (predecessor, current] tren vong."""
    return 0 < clockwise(predecessor, key) <= clockwise(predecessor, current)


@dataclass(frozen=True)
class Peer:
    id: int
    host: str
    port: int

    def as_dict(self):
        return {'id': self.id, 'host': self.host, 'port': self.port}


def call(host, port, request, timeout=1.0):
    """Mot yeu cau/phan hoi JSON tren ket noi TCP; cac dong la thong diep."""
    payload = (json.dumps(request, ensure_ascii=False) + '\n').encode('utf-8')
    with socket.create_connection((host, port), timeout=timeout) as sock:
        sock.settimeout(timeout)
        sock.sendall(payload)
        output = bytearray()
        while b'\n' not in output:
            part = sock.recv(4096)
            if not part:
                raise ConnectionError('Ket noi dong truoc khi nhan du phan hoi')
            output.extend(part)
            if len(output) > 65536:
                raise ValueError('Phan hoi qua lon')
        response = json.loads(output.split(b'\n', 1)[0].decode('utf-8'))
        if response.get('error'):
            raise RuntimeError(str(response['error']))
        return response


def send_message_rpc(host, port, text):
    """Client stub for MESSAGE(text: str) -> {status, message}."""
    if not isinstance(text, str):
        raise TypeError('MESSAGE expects a string')
    request = {'action': 'MESSAGE', 'text': text}
    print(f'  [RPC client -> {host}:{port}] {json.dumps(request, ensure_ascii=False)}')
    reply = call(host, port, request)
    if reply.get('status') != 'OK' or not isinstance(reply.get('message'), str):
        raise ValueError('Invalid MESSAGE reply')
    print('  [RPC client <- server]', json.dumps(reply, ensure_ascii=False))
    return reply


class _Handler(socketserver.BaseRequestHandler):
    def handle(self):
        try:
            buf = bytearray()
            self.request.settimeout(2)
            while b'\n' not in buf:
                chunk = self.request.recv(4096)
                if not chunk:
                    return
                buf.extend(chunk)
                if len(buf) > 65536:
                    raise ValueError('Yeu cau qua lon')
            req = json.loads(buf.split(b'\n', 1)[0].decode('utf-8'))
            reply = self.server.node.handle_request(req)
        except Exception as exc:
            reply = {'error': str(exc)}
        self.request.sendall((json.dumps(reply, ensure_ascii=False) + '\n').encode('utf-8'))


class _TcpServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


class DHTNode:
    """Moi nut co server, bang finger va kho du lieu rieng; khong dung kho chung."""

    def __init__(self, node_id):
        self.id = node_id
        self.server = _TcpServer(('127.0.0.1', 0), _Handler)
        self.server.node = self
        self.address = Peer(self.id, *self.server.server_address)
        self.peers = []
        self.fingers = []
        self.predecessor = None
        self.successor = None
        self.data = {}
        self.lock = threading.Lock()
        self.thread = None

    def configure(self, peers):
        self.peers = sorted(peers, key=lambda p: p.id)
        index = next(i for i, peer in enumerate(self.peers) if peer.id == self.id)
        self.predecessor = self.peers[(index - 1) % len(self.peers)]
        self.successor = self.peers[(index + 1) % len(self.peers)]
        self.fingers = [successor_for((self.id + 2 ** i) % MOD, self.peers)
                        for i in range(BITS)]

    def start(self):
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def stop(self):
        if self.thread is not None and self.thread.is_alive():
            self.server.shutdown()
        self.server.server_close()
        if self.thread is not None:
            self.thread.join(timeout=2)

    def handle_request(self, req):
        action = req.get('action')
        if action == 'ROUTE':
            key = int(req['key']) % MOD
            if belongs(key, self.predecessor.id, self.id):
                return {'status': 'OWNER', 'peer': self.address.as_dict()}
            distance = clockwise(self.id, key)
            next_peer = self.successor
            # Chon finger xa nhat ma chua vuot key, giup giam so buoc di.
            for finger in reversed(self.fingers):
                step = clockwise(self.id, finger.id)
                if 0 < step < distance:
                    next_peer = finger
                    break
            return {'status': 'NEXT', 'peer': next_peer.as_dict()}
        if action == 'PUT':
            name = str(req['name'])
            record = req['record']
            with self.lock:
                old = self.data.get(name)
                if old is None or record['revision'] >= old['revision']:
                    self.data[name] = record.copy()
            return {'status': 'OK', 'node': self.id}
        if action == 'GET':
            with self.lock:
                record = self.data.get(str(req['name']))
            return {'status': 'OK', 'record': record, 'node': self.id}
        if action == 'PING':
            return {'status': 'OK', 'node': self.id}
        return {'error': 'Lenh khong duoc ho tro'}


class DHTRegistry:
    """Client thuc hien tim kiem bang finger qua TCP, va truy cap ban sao."""

    def __init__(self, peers):
        self.peers = sorted(peers, key=lambda p: p.id)
        self.last_route = []

    def route(self, key):
        # Thu tung diem vao khi nut dau tien khong phan hoi.
        last_error = None
        offline = set()
        for seed in self.peers:
            here = seed
            visited = set()
            route = []
            for _ in range(BITS + len(self.peers) + 2):
                if here.id in visited or here.id in offline:
                    break
                visited.add(here.id)
                try:
                    reply = call(here.host, here.port, {'action': 'ROUTE', 'key': key})
                except (OSError, RuntimeError, ValueError) as exc:
                    last_error = exc
                    offline.add(here.id)
                    break
                route.append(here.id)
                if reply['status'] == 'OWNER':
                    self.last_route = route
                    resolved_id = reply['peer']['id']
                    return next(p for p in self.peers if p.id == resolved_id)
                next_id = reply['peer']['id']
                here = next((p for p in self.peers if p.id == next_id), None)
                if here is None:
                    break
        # Khi mot nut DHT hong, cac dia chi bootstrap du phong van duoc biet.
        # Day la co che du phong cua bai demo, khong phai Chord tu on dinh day du.
        self.last_route = ['fallback']
        if not any(self._alive(p) for p in self.peers):
            raise ConnectionError(f'Khong con nut DHT nao hoat dong: {last_error}')
        return successor_for(key, self.peers)

    @staticmethod
    def _alive(peer):
        try:
            call(peer.host, peer.port, {'action': 'PING'}, timeout=0.3)
            return True
        except (OSError, RuntimeError, ValueError):
            return False

    def _replicas(self, primary):
        index = next(i for i, peer in enumerate(self.peers) if peer.id == primary.id)
        return [self.peers[(index + i) % len(self.peers)]
                for i in range(min(REPLICA_COUNT, len(self.peers)))]

    def register(self, name, host, port):
        key = key_of(name)
        owner = self.route(key)
        record = {
            'name': name,
            'host': host,
            'port': int(port),
            'revision': time.time_ns(),
        }
        saved = []
        for peer in self._replicas(owner):
            try:
                call(peer.host, peer.port, {'action': 'PUT', 'name': name, 'record': record})
                saved.append(peer.id)
            except (OSError, RuntimeError, ValueError):
                continue
        if not saved:
            raise ConnectionError('Khong luu duoc ban ghi vao nut nao')
        return {'key': key, 'owner': owner.id, 'saved': saved, 'route': self.last_route}

    def resolve(self, name):
        key = key_of(name)
        owner = self.route(key)
        path = self.last_route.copy()
        newest = None
        for peer in self._replicas(owner):
            try:
                reply = call(peer.host, peer.port, {'action': 'GET', 'name': name})
                record = reply['record']
                if record and (newest is None or record['revision'] > newest['revision']):
                    newest = record
                    read_from = peer.id
            except (OSError, RuntimeError, ValueError):
                continue
        if newest is None:
            raise LookupError(f'Khong tim thay dia chi cho: {name}')
        return newest, {'key': key, 'owner': owner.id, 'read_from': read_from, 'route': path}

    def send_to_name(self, name, message):
        record, info = self.resolve(name)
        reply = send_message_rpc(record['host'], record['port'], message)
        return record, info, reply
