# Arsitektur Sistem
[Sisipkan diagram arsitektur di sini]
## Komponen
1.  **Node**: ...
2.  **Distributed Lock Manager (Raft)**: ...
3.  **Distributed Queue (Consistent Hashing)**: ...
4.  **Cache Coherence (MESI)**: ...

# Arsitektur Sistem

## Diagram Komunikasi Node

Berikut adalah diagram tingkat tinggi yang menunjukkan bagaimana komponen berinteraksi.

```mermaid
graph TD
    subgraph "Node 1"
        R1(Raft Node 1)
        Q1(Queue Node 1)
        C1(Cache Node 1)
    end

    subgraph "Node 2"
        R2(Raft Node 2)
        Q2(Queue Node 2)
        C2(Cache Node 2)
    end

    subgraph "Node 3"
        R3(Raft Node 3)
        Q3(Queue Node 3)
        C3(Cache Node 3)
    end

    subgraph "Shared Services"
        RD(Redis)
        BUS(Simulated Bus)
    end

    R1 <-->|gRPC (Raft)| R2
    R1 <-->|gRPC (Raft)| R3
    R2 <-->|gRPC (Raft)| R3

    Q1 -->|gRPC (Forward)| Q2
    Q2 -->|gRPC (Forward)| Q3
    Q3 -->|gRPC (Forward)| Q1
    
    Q1 <-->|Persistence| RD
    Q2 <-->|Persistence| RD
    Q3 <-->|Persistence| RD

    C1 <-->|Snooping| BUS
    C2 <-->|Snooping| BUS
    C3 <-->|Snooping| BUS