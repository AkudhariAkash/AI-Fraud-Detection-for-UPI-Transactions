# Redis Usage in UPI Fraud System

Redis is used for ultra-fast feature computation:

## 1. Velocity Features
Keys:
- vel:{vpa}:60
- vel:{vpa}:300
- vel:{vpa}:3600

Stores timestamps using sorted sets.

## 2. Amount Aggregation
Key:
- amt:{vpa}:1hr

## 3. Device Tracking
Key:
- device:{vpa}

Stores known devices (SET)

## 4. VPA First Seen
Key:
- vpa_first_seen:{vpa}

## 5. Graph Cache
Key:
- graph_data

## Why Redis?
- Sub-millisecond reads
- Sliding window support
- Perfect for real-time fraud detection (<200ms SLA)