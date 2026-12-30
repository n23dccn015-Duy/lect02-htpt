"""Lab 02: Mini-DHT Chord / TCP Socket.

Chay mot lenh de xem cac buoc: lap finger table, tim dich vu theo ten,
gui thong diep, cap nhat dia chi dich vu va du phong khi nut DHT dung.
"""
import json
import socketserver
import threading
from dht import BITS, MOD, NODE_IDS, DHTNode, DHTRegistry, call

SERVICE_NAME = 'chat-node-A'


def deliver_message(text):
    print('  [RPC server] deliver_message:', text)
    return 'Da nhan tin nhan'


class MessageHandler(socketserver.BaseRequestHandler):
    """Server stub: decode the request, dispatch MESSAGE and encode the reply."""
    def handle(self):
        received = bytearray()
        self.request.settimeout(3)
        while b'\n' not in received:
            chunk = self.request.recv(4096)
            if not chunk:
                return
            received.extend(chunk)
            if len(received) > 65536:
                return
        try:
            request = json.loads(received.split(b'\n', 1)[0].decode('utf-8'))
        except ValueError:
            request = None
        if not isinstance(request, dict):
            answer = {'error': 'Invalid RPC request'}
        elif request.get('action') == 'PING':
            answer = {'status': 'OK', 'message': 'PONG'}
        elif request.get('action') == 'MESSAGE' and isinstance(request.get('text'), str):
            answer = {'status': 'OK', 'message': deliver_message(request['text'])}
        else:
            answer = {'error': 'Expected MESSAGE(text: str) or PING'}
        self.request.sendall((json.dumps(answer) + '\n').encode('utf-8'))


class MessageServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


class ChatService:
    def __init__(self, ip):
        self.server = MessageServer((ip, 0), MessageHandler)
        self.host, self.port = self.server.server_address
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def stop(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)


def print_route(info):
    path = ' -> '.join(map(str, info['route']))
    print(f"  Key={info['key']}, nut quan ly={info['owner']}, duong tim={path}")


def send_message(registry, message):
    """Client chi biet ten dich vu; DHT tra ve dia chi moi nhat."""
    record, info, _ = registry.send_to_name(SERVICE_NAME, message)
    print_route(info)
    print(f"  Tim thay dia chi: {record['host']}:{record['port']}")
    return info


def move_service(service):
    """Thay IP loopback neu he dieu hanh ho tro; neu khong thi doi port."""
    old_addr = (service.host, service.port)
    service.stop()
    next_service = None
    try:
        next_service = ChatService('127.0.0.2')
        call(next_service.host, next_service.port, {'action': 'PING'})
    except (OSError, ConnectionError, TimeoutError):
        if next_service is not None:
            next_service.stop()
        next_service = ChatService('127.0.0.1')
        print('  He dieu hanh khong ho tro 127.0.0.2; chi doi cong TCP.')
    print(f'  Cu:  {old_addr[0]}:{old_addr[1]}')
    print(f'  Moi: {next_service.host}:{next_service.port}')
    return next_service


def main():
    nodes = [DHTNode(node_id) for node_id in NODE_IDS]
    peers = [node.address for node in nodes]
    service = None

    try:
        for node in nodes:
            node.configure(peers)
            node.start()
        registry = DHTRegistry(peers)

        print('=== LAB 02: MINI-DHT VA SOCKET ===')
        print('\n1. Tao cac nut DHT giao tiep qua TCP:')
        for node in nodes:
            print(f'  Nut {node.id}: {node.address.host}:{node.address.port}')

        print(f'\n2. Finger Table cua nut {nodes[0].id} (Chord, {BITS} bit):')
        for i, finger in enumerate(nodes[0].fingers):
            start = (nodes[0].id + (1 << i)) % MOD
            print(f'  start={start:3} -> nut {finger.id}')

        print('\n3. Dang ky ten dich vu, tim kiem va gui tin:')
        service = ChatService('127.0.0.1')
        result = registry.register(SERVICE_NAME, service.host, service.port)
        print('  Ban ghi luu tai cac nut:', result['saved'])
        send_message(registry, 'Xin chao tu client!')

        print('\n4. Chuyen dia chi dich vu, dang ky lai va gui tin:')
        service = move_service(service)
        registry.register(SERVICE_NAME, service.host, service.port)
        send_message(registry, 'Tim lai duoc sau khi chuyen dia chi!')

        print('\n5. Dung nut DHT quan ly, thu doc qua ban sao du phong:')
        owner_id = registry.resolve(SERVICE_NAME)[1]['owner']
        next(node for node in nodes if node.id == owner_id).stop()
        print('  Da dung nut', owner_id)
        info = send_message(registry, 'Gui tin khi nut DHT chinh bi dung!')
        print('  Ban ghi duoc doc tu nut:', info['read_from'])

        print('\nHOAN THANH LAB 02.')
        print('Ghi chu: Day la mo phong Chord voi cac nut duoc cau hinh san.')
    finally:
        if service is not None:
            service.stop()
        for node in nodes:
            node.stop()


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('CHAY THAT BAI:', type(exc).__name__, exc)
        raise SystemExit(1)
