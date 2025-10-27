# src/nodes/queue_node.py
import hashlib
import bisect
import redis

class ConsistentHashRing:
    def __init__(self, nodes=None, replicas=3):
        self.replicas = replicas
        self.ring = dict() # Sorted map (hash -> node_id)
        self.sorted_keys = []
        if nodes:
            for node in nodes:
                self.add_node(node)

    def _hash(self, key):
        """Hashes key ke integer."""
        return int(hashlib.md5(key.encode('utf-8')).hexdigest(), 16)

    def add_node(self, node_id):
        """Tambah node (dan replikanya) ke ring."""
        for i in range(self.replicas):
            key = f"{node_id}:{i}"
            h = self._hash(key)
            self.ring[h] = node_id
            bisect.insort(self.sorted_keys, h)

    def remove_node(self, node_id):
        """Hapus node dari ring."""
        for i in range(self.replicas):
            key = f"{node_id}:{i}"
            h = self._hash(key)
            del self.ring[h]
            # Ini lambat, di produksi pakai struktur data yg lebih baik
            self.sorted_keys.remove(h) 

    def get_node(self, key):
        """Dapatkan node yang bertanggung jawab untuk key ini."""
        if not self.ring:
            return None
        
        h = self._hash(key)
        # Cari posisi hash di sorted keys
        idx = bisect.bisect(self.sorted_keys, h)
        
        # Wrap around (jika hash > semua node hash)
        if idx == len(self.sorted_keys):
            idx = 0
            
        return self.ring[self.sorted_keys[idx]]

class DistributedQueue:
    def __init__(self, node_id, peers, redis_host, redis_port):
        self.node_id = node_id
        self.peers = peers # Daftar semua node_id
        self.ring = ConsistentHashRing(nodes=peers + [node_id])
        self.redis_client = redis.StrictRedis(host=redis_host, port=redis_port, db=0)
        print(f"Queue Node {node_id} initialized.")
        print(f"Hash Ring mapping: {self.ring.ring}")

    def produce(self, topic, message_key, message_data):
        """Produce pesan ke queue."""
        
        # 1. Tentukan node mana yang bertanggung jawab atas message_key ini
        target_node = self.ring.get_node(message_key)
        
        print(f"Message key '{message_key}' maps to node '{target_node}'")
        
        if target_node == self.node_id:
            # 2. Jika kita targetnya, simpan ke Redis (Message Persistence)
            # Kita gunakan Redis List sebagai queue
            queue_name = f"queue:{topic}"
            try:
                self.redis_client.lpush(queue_name, f"{message_key}:{message_data}")
                print(f"[{self.node_id}] Stored message locally in {queue_name}")
                return True
            except Exception as e:
                print(f"[{self.node_id}] Failed to store message: {e}")
                return False
        else:
            # 3. Jika bukan kita, forward ke node yang benar
            # TODO: Implementasi forwarding (misal via gRPC)
            print(f"[{self.node_id}] Forwarding message to {target_node}...")
            # ... panggil gRPC client ke target_node ...
            pass

    def consume(self, topic):
        """Consume pesan dari queue (hanya dari partisi lokal)."""
        # Dalam sistem nyata, consumer akan subscribe ke node yg benar
        # Di sini kita simulasikan node ini hanya consume dari queue lokalnya
        queue_name = f"queue:{topic}"
        try:
            # Ambil pesan (at-least-once delivery)
            # Kita pakai RPOP, jika gagal di-proses, harus ada mekanisme retry/DLQ
            message = self.redis_client.rpop(queue_name)
            if message:
                print(f"[{self.node_id}] Consumed message: {message.decode('utf-8')}")
                return message.decode('utf-8')
            else:
                # print(f"[{self.node_id}] No messages in {queue_name}")
                return None
        except Exception as e:
            print(f"[{self.node_id}] Failed to consume message: {e}")
            return None