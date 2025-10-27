import os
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
