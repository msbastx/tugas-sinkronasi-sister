# src/consensus/raft.py
import asyncio
import random
from enum import Enum

# Impor kode gRPC yang baru di-generate
import src.communication.raft_pb2 as raft_pb2
import src.communication.raft_pb2_grpc as raft_pb2_grpc

# Impor config
from src.utils.config import config

class RaftState(Enum):
    FOLLOWER = 1
    CANDIDATE = 2
    LEADER = 3

# Tambahkan 'raft_pb2_grpc.RaftServiceServicer'
# Ini memberitahu gRPC bahwa class ini mengimplementasikan RaftService
class RaftNode(raft_pb2_grpc.RaftServiceServicer):
    
    def __init__(self):
        self.node_id = config.NODE_ID
        # Hapus diri sendiri dari daftar peers
        self.peers = [p for p in config.PEERS if p != f"{config.NODE_HOST}:{config.NODE_PORT}"] 
        self.state = RaftState.FOLLOWER
        
        # Raft persistent state
        self.current_term = 0
        self.voted_for = None
        self.log = [] # Entry log
        
        # Raft volatile state
        self.commit_index = 0
        self.last_applied = 0
        
        # Volatile state (Leader)
        self.next_index = {peer: 1 for peer in self.peers}
        self.match_index = {peer: 0 for peer in self.peers}
        
        # Timer
        self.election_timeout_seconds = self._reset_election_timeout()
        self.heartbeat_interval = 1.0 # Detik
        self.last_heartbeat = 0 # Waktu terakhir terima heartbeat

        print(f"[{self.node_id}] Node initialized. Peers: {self.peers}")

    def _reset_election_timeout(self):
        """Reset timer ke nilai acak antara 1.5 - 3.0 detik."""
        return random.uniform(1.5, 3.0)

    async def run(self):
        """Loop utama state machine Raft."""
        print(f"[{self.node_id}] Starting Raft loop...")
        while True:
            try:
                if self.state == RaftState.FOLLOWER:
                    await self.run_follower()
                elif self.state == RaftState.CANDIDATE:
                    await self.run_candidate()
                elif self.state == RaftState.LEADER:
                    await self.run_leader()
            except Exception as e:
                print(f"[{self.node_id}] Error in Raft loop: {e}")
                self.state = RaftState.FOLLOWER # Fallback ke follower
                await asyncio.sleep(1)


    async def run_follower(self):
        print(f"[{self.node_id}] State: Follower, Term: {self.current_term}")
        self.last_heartbeat = asyncio.get_event_loop().time()
        
        while self.state == RaftState.FOLLOWER:
            await asyncio.sleep(0.1) # Cek timeout secara berkala
            time_since_heartbeat = asyncio.get_event_loop().time() - self.last_heartbeat
            
            if time_since_heartbeat > self.election_timeout_seconds:
                print(f"[{self.node_id}] Election timeout! ({time_since_heartbeat:.2f}s > {self.election_timeout_seconds:.2f}s). Becoming Candidate...")
                self.state = RaftState.CANDIDATE
                self.election_timeout_seconds = self._reset_election_timeout()
                return # Keluar dari loop follower

    async def run_candidate(self):
        print(f"[{self.node_id}] State: Candidate, Term: {self.current_term + 1}")
        self.current_term += 1
        self.voted_for = self.node_id
        votes_received = 1 # Vote untuk diri sendiri
        
        # TODO: Kirim RPC RequestVote ke semua peers
        print(f"[{self.node_id}] Sending RequestVote RPCs to peers...")
        # (Kita akan implementasi klien gRPC di langkah selanjutnya)
        
        # Tunggu timeout pemilihan
        await asyncio.sleep(self.election_timeout_seconds)
        
        # Cek hasil (saat ini kita asumsikan gagal)
        if self.state == RaftState.CANDIDATE: # Jika state belum berubah
            print(f"[{self.node_id}] Election timeout, starting new election.")
            self.election_timeout_seconds = self._reset_election_timeout()
            # Tetap jadi candidate dan mulai lagi (loop 'run' akan memanggil run_candidate() lagi)
        

    async def run_leader(self):
        print(f"[{self.node_id}] State: Leader, Term: {self.current_term}")
        while self.state == RaftState.LEADER:
            print(f"[{self.node_id}] Sending heartbeats...")
            # TODO: Kirim AppendEntries (heartbeat) ke semua peers
            # (Kita akan implementasi klien gRPC di langkah selanjutnya)
            await asyncio.sleep(self.heartbeat_interval)

    # --- Implementasi RPC Handlers (Wajib untuk gRPC) ---
    
    # Perhatikan perubahan nama fungsi dan argumennya!
    # Ini HARUS sesuai dengan 'RaftServiceServicer'
    
    async def RequestVote(self, request, context):
        """Handler untuk RPC RequestVote."""
        print(f"[{self.node_id}] Received RequestVote from {request.candidate_id} for term {request.term}")
        
        vote_granted = False
        if request.term < self.current_term:
            # Tolak vote jika term kandidat lebih kecil
            pass
        elif request.term > self.current_term:
            # Jika term kandidat lebih besar, kita jadi follower
            print(f"[{self.node_id}] Stepping down, new term {request.term}")
            self.state = RaftState.FOLLOWER
            self.current_term = request.term
            self.voted_for = None
            
        if (self.voted_for is None or self.voted_for == request.candidate_id) and \
           self._is_log_up_to_date(request.last_log_index, request.last_log_term):
            
            self.voted_for = request.candidate_id
            self.last_heartbeat = asyncio.get_event_loop().time() # Reset timer
            vote_granted = True
            
        return raft_pb2.RequestVoteReply(
            term=self.current_term, 
            vote_granted=vote_granted
        )

    async def AppendEntries(self, request, context):
        """Handler untuk RPC AppendEntries (termasuk heartbeat)."""
        
        if not request.entries:
             print(f"[{self.node_id}] Received Heartbeat from {request.leader_id} (Term: {request.term})")
        else:
             print(f"[{self.node_id}] Received AppendEntries from {request.leader_id} (Entries: {len(request.entries)})")

        if request.term < self.current_term:
            # Tolak jika term leader lebih kecil
            return raft_pb2.AppendEntriesReply(term=self.current_term, success=False)
        
        # Ini adalah heartbeat atau data yang valid dari Leader
        if self.state != RaftState.FOLLOWER:
            print(f"[{self.node_id}] Stepping down to Follower (saw valid Leader)")
            self.state = RaftState.FOLLOWER
        
        self.current_term = request.term
        self.last_heartbeat = asyncio.get_event_loop().time() # Reset timer
        
        # TODO: Implementasi Log Matching Logic
        # 1. Reply false jika log tidak match di prev_log_index
        
        # 2. Jika match, hapus entry yang konflik (jika ada) dan tambahkan entry baru
        
        # 3. Update commit_index
        # if request.leader_commit > self.commit_index:
        #     self.commit_index = min(request.leader_commit, len(self.log))
        
        return raft_pb2.AppendEntriesReply(term=self.current_term, success=True)

    def _is_log_up_to_date(self, last_log_index, last_log_term):
        """Cek apakah log kandidat "up-to-date"."""
        # TODO: Implementasi logika perbandingan log (placeholder)
        return True