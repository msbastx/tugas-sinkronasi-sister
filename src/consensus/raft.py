# src/consensus/raft.py
import asyncio
import random
from enum import Enum

class RaftState(Enum):
    FOLLOWER = 1
    CANDIDATE = 2
    LEADER = 3

class RaftNode:
    def __init__(self, node_id, peers):
        self.node_id = node_id
        self.peers = peers # Daftar ID node lain
        self.state = RaftState.FOLLOWER
        
        # Raft persistent state
        self.current_term = 0
        self.voted_for = None
        self.log = [] # Entry log
        
        # Raft volatile state
        self.commit_index = 0
        self.last_applied = 0
        
        # Volatile state (Leader)
        self.next_index = {peer: 1 for peer in peers}
        self.match_index = {peer: 0 for peer in peers}
        
        # Timer
        self.election_timeout = self._reset_election_timeout()
        self.heartbeat_interval = 1.0 # Detik

    def _reset_election_timeout(self):
        """Reset timer ke nilai acak antara 1.5 - 3.0 detik."""
        return random.uniform(1.5, 3.0)

    async def run(self):
        """Loop utama node Raft."""
        while True:
            if self.state == RaftState.FOLLOWER:
                await self.run_follower()
            elif self.state == RaftState.CANDIDATE:
                await self.run_candidate()
            elif self.state == RaftState.LEADER:
                await self.run_leader()

    async def run_follower(self):
        print(f"[{self.node_id}] State: Follower, Term: {self.current_term}")
        try:
            # Tunggu pesan (AppendEntries atau RequestVote)
            # Jika timeout, jadi Candidate
            await asyncio.sleep(self.election_timeout)
            print(f"[{self.node_id}] Election timeout, becoming Candidate...")
            self.state = RaftState.CANDIDATE
        except asyncio.CancelledError:
            pass # Pindah state

    async def run_candidate(self):
        print(f"[{self.node_id}] State: Candidate, Term: {self.current_term + 1}")
        self.current_term += 1
        self.voted_for = self.node_id
        votes_received = 1 # Vote untuk diri sendiri
        
        # TODO: Kirim RPC RequestVote ke semua peers
        # Gunakan gRPC atau message_passing.py
        
        # Simulasi menunggu hasil vote
        await asyncio.sleep(self._reset_election_timeout())
        
        # TODO: Cek hasil vote
        # if votes_received > (len(self.peers) + 1) / 2:
        #     print(f"[{self.node_id}] Won election, becoming Leader.")
        #     self.state = RaftState.LEADER
        # else:
        #     print(f"[{self.node_id}] Lost election, becoming Follower.")
        #     self.state = RaftState.FOLLOWER

    async def run_leader(self):
        print(f"[{self.node_id}] State: Leader, Term: {self.current_term}")
        while self.state == RaftState.LEADER:
            # TODO: Kirim AppendEntries (heartbeat) ke semua peers
            # Gunakan gRPC atau message_passing.py
            
            # TODO: Cek apakah ada entry log baru untuk dikirim
            
            await asyncio.sleep(self.heartbeat_interval)

    # --- RPC Handlers ---
    # Ini akan dipanggil oleh server gRPC/HTTP
    
    def handle_request_vote(self, term, candidate_id, last_log_index, last_log_term):
        """Handler untuk RPC RequestVote."""
        print(f"[{self.node_id}] Received RequestVote from {candidate_id} for term {term}")
        vote_granted = False
        if term < self.current_term:
            return {"term": self.current_term, "vote_granted": False}
        
        if (self.voted_for is None or self.voted_for == candidate_id) and \
           self._is_log_up_to_date(last_log_index, last_log_term):
            
            self.voted_for = candidate_id
            self.current_term = term
            self.state = RaftState.FOLLOWER # Step down jika kita Candidate/Leader
            self.election_timeout = self._reset_election_timeout()
            vote_granted = True
            
        return {"term": self.current_term, "vote_granted": vote_granted}

    def handle_append_entries(self, term, leader_id, prev_log_index, prev_log_term, entries, leader_commit):
        """Handler untuk RPC AppendEntries (termasuk heartbeat)."""
        print(f"[{self.node_id}] Received AppendEntries from {leader_id}")
        
        if term < self.current_term:
            return {"term": self.current_term, "success": False}
        
        # Ini adalah heartbeat atau data yang valid dari Leader
        self.state = RaftState.FOLLOWER
        self.election_timeout = self._reset_election_timeout()
        
        # TODO: Implementasi Log Matching Logic
        # 1. Reply false jika log tidak match di prev_log_index
        
        # 2. Jika match, hapus entry yang konflik (jika ada) dan tambahkan entry baru
        
        # 3. Update commit_index
        # if leader_commit > self.commit_index:
        #     self.commit_index = min(leader_commit, len(self.log))
        
        return {"term": self.current_term, "success": True}

    def _is_log_up_to_date(self, last_log_index, last_log_term):
        """Cek apakah log kandidat "up-to-date"."""
        # TODO: Implementasi logika perbandingan log
        return True # Placeholder