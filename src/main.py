# src/main.py
import asyncio
import grpc
from concurrent import futures

# Impor kode gRPC yang di-generate
import src.communication.raft_pb2_grpc as raft_pb2_grpc

# Impor node Raft kita
from src.consensus.raft import RaftNode

# Impor config
from src.utils.config import config

async def serve():
    """Memulai server gRPC dan loop Raft."""
    
    # 1. Buat server gRPC (menggunakan grpc.aio untuk asyncio)
    server = grpc.aio.server()
    
    # 2. Buat instance dari RaftNode
    # RaftNode sekarang adalah 'Servicer'
    raft_node = RaftNode()
    
    # 3. Daftarkan implementasi RaftNode ke server gRPC
    raft_pb2_grpc.add_RaftServiceServicer_to_server(raft_node, server)
    
    # 4. Tentukan port dari config
    listen_addr = f"{config.NODE_HOST}:{config.NODE_PORT}"
    server.add_insecure_port(listen_addr)
    
    print(f"[{config.NODE_ID}] Starting gRPC server on {listen_addr}...")
    
    # 5. Mulai server gRPC
    await server.start()
    
    # 6. Buat task asyncio terpisah untuk loop state machine Raft
    # Ini penting! Server gRPC berjalan di satu task, Raft loop di task lain.
    raft_loop_task = asyncio.create_task(raft_node.run())
    
    print(f"[{config.NODE_ID}] Server started. Running Raft loop...")
    
    # 7. Tunggu server berhenti (tidak akan pernah, kecuali diinterupsi)
    try:
        await server.wait_for_termination()
    except KeyboardInterrupt:
        print(f"[{config.NODE_ID}] Stopping server...")
        await server.stop(0)
    
    raft_loop_task.cancel() # Hentikan juga loop Raft
    await raft_loop_task

if __name__ == '__main__':
    asyncio.run(serve())