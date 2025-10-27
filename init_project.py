# init_project.py
import os
import pathlib

# Daftar struktur file dan folder
project_structure = [
    "src/nodes/__init__.py",
    "src/nodes/base_node.py",
    "src/nodes/lock_manager.py",
    "src/nodes/queue_node.py",
    "src/nodes/cache_node.py",
    "src/consensus/__init__.py",
    "src/consensus/raft.py",
    "src/consensus/pbft.py", # Opsional, tapi kita buat saja filenya
    "src/communication/__init__.py",
    "src/communication/message_passing.py",
    "src/communication/failure_detector.py",
    "src/utils/__init__.py",
    "src/utils/config.py",
    "src/utils/metrics.py",
    "src/main.py", # File utama untuk menjalankan node
    "tests/unit/__init__.py",
    "tests/unit/test_raft.py",
    "tests/integration/__init__.py",
    "tests/integration/test_lock_manager.py",
    "tests/performance/__init__.py",
    "tests/performance/load_test_queue.py",
    "docker/Dockerfile.node",
    "docker/docker-compose.yml",
    "docs/architecture.md",
    "docs/api_spec.yaml",
    "docs/deployment_guide.md",
    "benchmarks/load_test_scenarios.py",
    "requirements.txt",
    ".env.example",
    "README.md",
    "report.pdf" # Placeholder, Anda akan membuatnya nanti
]

# Teks placeholder untuk beberapa file kunci
file_content = {
    "requirements.txt": """# Core
python-dotenv
redis
aiohttp
asyncio
# gRPC (Recommended Optional Tool)
grpcio
grpcio-tools
# Testing
pytest
pytest-asyncio
locust
# Monitoring (Optional)
prometheus-client
""",
    ".env.example": """# Node Configuration
NODE_ID=node1
NODE_HOST=0.0.0.0
NODE_PORT=50051
# Redis
REDIS_HOST=redis
REDIS_PORT=6379
# Cluster Peers (comma-separated)
PEERS=node1:50051,node2:50052,node3:50053
""",
    "docker/Dockerfile.node": """# Base image
FROM python:3.10-slim
# Set working directory
WORKDIR /app
# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# Copy source code
COPY src/ /app/src/
# Expose port (jika diperlukan, misal untuk gRPC/HTTP)
EXPOSE 50051
# Default command to run
CMD ["python", "src/main.py"]
""",
    "docker/docker-compose.yml": """version: '3.8'
services:
  redis:
    image: "redis:alpine"
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
  
  node1:
    build:
      context: ..
      dockerfile: docker/Dockerfile.node
    env_file: .env.node1
    ports:
      - "50051:50051"
    depends_on:
      - redis
    volumes:
      - ../src:/app/src # Mount source code for live reload
    command: python src/main.py
  
  node2:
    build:
      context: ..
      dockerfile: docker/Dockerfile.node
    env_file: .env.node2
    ports:
      - "50052:50051" # Map host 50052 to container 50051
    depends_on:
      - redis
    volumes:
      - ../src:/app/src
    command: python src/main.py
  
  node3:
    build:
      context: ..
      dockerfile: docker/Dockerfile.node
    env_file: .env.node3
    ports:
      - "50053:50051" # Map host 50053 to container 50051
    depends_on:
      - redis
    volumes:
      - ../src:/app/src
    command: python src/main.py
volumes:
  redis_data:
""",
    "src/utils/config.py": """import os
from dotenv import load_dotenv
load_dotenv() # Muat dari file .env di root
class Config:
    NODE_ID = os.getenv('NODE_ID', 'default_node')
    NODE_HOST = os.getenv('NODE_HOST', '0.0.0.0')
    NODE_PORT = int(os.getenv('NODE_PORT', 50051))
    REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
    REDIS_PORT = int(os.getenv('REDIS_PORT', 6379))
    PEERS = os.getenv('PEERS', '').split(',')
config = Config()
""",
    "README.md": """# Distributed Synchronization System
Tugas 2 - Sistem Parallel dan Terdistribusi
## Deskripsi
Implementasi sistem sinkronisasi terdistribusi yang mensimulasikan...
## Link Video Demonstrasi
[Akan diisi nanti]
## Cara Menjalankan
1. Build docker images:
   `docker-compose build`
2. Run services:
   `docker-compose up -d`
""",
    "docs/architecture.md": """# Arsitektur Sistem
[Sisipkan diagram arsitektur di sini]
## Komponen
1.  **Node**: ...
2.  **Distributed Lock Manager (Raft)**: ...
3.  **Distributed Queue (Consistent Hashing)**: ...
4.  **Cache Coherence (MESI)**: ...
"""
}

def create_project_structure():
    print("Initializing project structure...")
    for path_str in project_structure:
        path = pathlib.Path(path_str)
        # Buat folder induk jika belum ada
        path.parent.mkdir(parents=True, exist_ok=True)
        # Buat file
        path.touch(exist_ok=True)
        
        # Tulis konten placeholder jika ada
        if path_str in file_content:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(file_content[path_str])
                
    # Buat file .env spesifik untuk docker-compose
    peers = "node1:50051,node2:50051,node3:50051" # Port di dalam container
    env_files = {
        ".env.node1": f"NODE_ID=node1\nNODE_HOST=0.0.0.0\nNODE_PORT=50051\nREDIS_HOST=redis\nREDIS_PORT=6379\nPEERS={peers}",
        ".env.node2": f"NODE_ID=node2\nNODE_HOST=0.0.0.0\nNODE_PORT=50051\nREDIS_HOST=redis\nREDIS_PORT=6379\nPEERS={peers}",
        ".env.node3": f"NODE_ID=node3\nNODE_HOST=0.0.0.0\nNODE_PORT=50051\nREDIS_HOST=redis\nREDIS_PORT=6379\nPEERS={peers}"
    }
    for file_name, content in env_files.items():
        with open(file_name, 'w', encoding='utf-8') as f:
            f.write(content)

    print("Project structure created successfully!")
    print("Run `pip install -r requirements.txt` to install dependencies.")
    print("Run `docker-compose up -d` to start the services.")

if __name__ == "__main__":
    create_project_structure()