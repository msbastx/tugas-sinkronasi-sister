# src/nodes/cache_node.py
from enum import Enum

class CacheState(Enum):
    MODIFIED = 1  # Data di cache beda dgn memori, hanya ada di cache ini
    EXCLUSIVE = 2 # Data di cache sama dgn memori, hanya ada di cache ini
    SHARED = 3    # Data di cache sama dgn memori, ada di cache lain juga
    INVALID = 4   # Data di cache tidak valid

class CacheLine:
    def __init__(self):
        self.state = CacheState.INVALID
        self.data = None
        self.address = None

class CacheCoherenceNode:
    def __init__(self, node_id, bus):
        self.node_id = node_id
        self.cache = {} # address -> CacheLine
        self.bus = bus # Objek simulasi bus untuk broadcast
        print(f"Cache Node {node_id} initialized.")

    async def read(self, address):
        """CPU lokal ingin membaca data dari 'address'."""
        print(f"[{self.node_id}] CPU Read: {address}")
        
        if address not in self.cache or self.cache[address].state == CacheState.INVALID:
            # === Read Miss ===
            print(f"[{self.node_id}] Read Miss for {address}")
            # Broadcast "Read" ke bus
            # Node lain akan "snoop" (mengintip)
            shared = await self.bus.broadcast_read(self.node_id, address)
            
            # TODO: Dapatkan data dari memori (simulasi)
            data_from_memory = f"data_for_{address}"
            
            line = self.get_cache_line(address)
            line.data = data_from_memory
            
            if shared:
                # Jika node lain punya data ini, state kita jadi SHARED
                line.state = CacheState.SHARED
            else:
                # Jika tidak ada yg punya, state kita EXCLUSIVE
                line.state = CacheState.EXCLUSIVE
            
            return line.data
        else:
            # === Read Hit ===
            print(f"[{self.node_id}] Read Hit for {address}")
            return self.cache[address].data

    async def write(self, address, data):
        """CPU lokal ingin menulis data ke 'address'."""
        print(f"[{self.node_id}] CPU Write: {address}")
        
        line = self.get_cache_line(address)

        if line.state == CacheState.INVALID:
            # === Write Miss ===
            print(f"[{self.node_id}] Write Miss for {address}")
            # Broadcast "Read With Intent To Modify" (RWITM)
            # Ini akan meng-invalidate cache lain
            await self.bus.broadcast_invalidate(self.node_id, address)
            
            # Tulis data ke cache kita dan set state ke MODIFIED
            line.data = data
            line.state = CacheState.MODIFIED
            
        elif line.state == CacheState.SHARED:
            # === Write Hit (Shared) ===
            print(f"[{self.node_id}] Write Hit (Shared) for {address}")
            # Broadcast "Invalidate" ke bus
            await self.bus.broadcast_invalidate(self.node_id, address)
            
            # Update data dan set state ke MODIFIED
            line.data = data
            line.state = CacheState.MODIFIED
            
        elif line.state == CacheState.EXCLUSIVE:
            # === Write Hit (Exclusive) ===
            print(f"[{self.node_id}] Write Hit (Exclusive) for {address}")
            # Tidak perlu broadcast, kita satu-satunya yg punya
            line.data = data
            line.state = CacheState.MODIFIED
        
        elif line.state == CacheState.MODIFIED:
            # === Write Hit (Modified) ===
            print(f"[{self.node_id}] Write Hit (Modified) for {address}")
            # Data sudah modified, tinggal timpa
            line.data = data
            
        print(f"[{self.node_id}] Wrote '{data}' to {address}. New state: {line.state}")

    # --- Snoop Handlers (dipanggil oleh Bus) ---
    
    def on_snoop_read(self, other_node_id, address):
        """Node lain melakukan Read."""
        if address in self.cache:
            line = self.cache[address]
            if line.state == CacheState.MODIFIED or line.state == CacheState.EXCLUSIVE:
                # Kita punya data bersih/kotor.
                # 1. TODO: Flush data ke memori (jika MODIFIED)
                # 2. Ubah state kita jadi SHARED
                line.state = CacheState.SHARED
                # 3. Beri sinyal "shared" ke bus
                return True
        return False # Kita tidak punya datanya

    def on_snoop_invalidate(self, other_node_id, address):
        """Node lain melakukan Write (Invalidate)."""
        if address in self.cache:
            line = self.cache[address]
            if line.state == CacheState.SHARED:
                # Set state kita jadi INVALID
                line.state = CacheState.INVALID
                print(f"[{self.node_id}] Snoop: Invalidated {address}")

    def get_cache_line(self, address):
        """Helper untuk LRU/LFU (saat ini sederhana)."""
        # TODO: Implementasi LRU/LFU
        # Jika cache penuh, evict line
        if address not in self.cache:
            self.cache[address] = CacheLine()
            self.cache[address].address = address
        return self.cache[address]