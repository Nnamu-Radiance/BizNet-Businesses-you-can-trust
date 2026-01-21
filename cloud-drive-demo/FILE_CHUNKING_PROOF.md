# FILE CHUNKING AND SEGMENTATION - PROOF & DEMONSTRATION

## Overview
This document shows how BizNet Cloud Drive chunks large files and distributes them across multiple storage nodes for redundancy and parallel processing.

---

## How File Chunking Works

### Chunk Size
- **Chunk Size**: 1MB (1,048,576 bytes)
- **Example**: A 100MB file = 100 chunks

### Distribution Algorithm
Files are distributed using **round-robin** across 3 storage nodes:
- **Node 2** (Port 50052): Chunks 0, 3, 6, 9, 12... (every 3rd chunk starting at 0)
- **Node 3** (Port 50053): Chunks 1, 4, 7, 10, 13... (every 3rd chunk starting at 1)  
- **Node 5** (Port 50055): Chunks 2, 5, 8, 11, 14... (every 3rd chunk starting at 2)

---

## Practical Demonstration

### Step 1: Create Test File

A 100MB test file has already been created at:
```
C:\test_100mb.bin
```

**File Size**: 104,857,600 bytes = 100MB
**Expected Chunks**: 100 chunks (each 1MB)

### Step 2: View Storage Directories Before Upload

The storage nodes store chunks in these directories:

**Node 2 Storage:**
```
C:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node2\
```

**Node 3 Storage:**
```
C:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node3\
```

**Node 5 Storage:**
```
C:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node5\
```

**To view in PowerShell:**
```powershell
# Check Node 2
dir "C:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node2\" | Measure-Object

# Check Node 3
dir "C:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node3\" | Measure-Object

# Check Node 5
dir "C:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node5\" | Measure-Object
```

### Step 3: Upload Test File

1. Go to **http://localhost:8080**
2. Log in with OTP
3. Navigate to **Files** section
4. Click **Upload File**
5. Select `C:\test_100mb.bin`
6. Click Upload

### Step 4: View Distributed Chunks

After upload, run these commands to see the chunks:

```powershell
# Node 2 - Should have ~34 chunks (chunks 0,3,6,9,12... = 33-34 chunks)
dir "C:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node2\"

# Output example:
# test_100mb.bin_chunk_0
# test_100mb.bin_chunk_3
# test_100mb.bin_chunk_6
# ...
# test_100mb.bin_chunk_99


# Node 3 - Should have ~33 chunks (chunks 1,4,7,10,13...)
dir "C:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node3\"

# Output example:
# test_100mb.bin_chunk_1
# test_100mb.bin_chunk_4
# test_100mb.bin_chunk_7
# ...


# Node 5 - Should have ~33 chunks (chunks 2,5,8,11,14...)
dir "C:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node5\"

# Output example:
# test_100mb.bin_chunk_2
# test_100mb.bin_chunk_5
# test_100mb.bin_chunk_8
# ...
```

### Step 5: Verify Chunk Sizes

Each chunk should be approximately 1MB:

```powershell
# Check size of individual chunk
Get-Item "C:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node2\test_100mb.bin_chunk_0" | Select-Object -Property Length

# Output: Length = 1048576 bytes (1MB)
```

### Step 6: Count Total Chunks

```powershell
# Count all chunks across all nodes
$node2_count = (Get-ChildItem "C:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node2\" | Measure-Object).Count
$node3_count = (Get-ChildItem "C:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node3\" | Measure-Object).Count
$node5_count = (Get-ChildItem "C:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node5\" | Measure-Object).Count

Write-Host "Node 2 chunks: $node2_count"
Write-Host "Node 3 chunks: $node3_count"
Write-Host "Node 5 chunks: $node5_count"
Write-Host "Total chunks: $($node2_count + $node3_count + $node5_count)"

# Output should be: Total chunks = 100
```

### Step 7: Calculate Total Storage Used

```powershell
# Get total size of all chunks
$node2_size = (Get-ChildItem "C:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node2\" -Recurse | Measure-Object -Property Length -Sum).Sum
$node3_size = (Get-ChildItem "C:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node3\" -Recurse | Measure-Object -Property Length -Sum).Sum
$node5_size = (Get-ChildItem "C:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node5\" -Recurse | Measure-Object -Property Length -Sum).Sum

$total_size = $node2_size + $node3_size + $node5_size
$total_mb = $total_size / 1048576

Write-Host "Node 2 total size: $([Math]::Round($node2_size / 1048576, 2)) MB"
Write-Host "Node 3 total size: $([Math]::Round($node3_size / 1048576, 2)) MB"
Write-Host "Node 5 total size: $([Math]::Round($node5_size / 1048576, 2)) MB"
Write-Host "Total storage used: $([Math]::Round($total_mb, 2)) MB"

# Should output: Total storage used = 100 MB
```

---

## Expected Results

### After Uploading 100MB File

**Directory Structure:**

```
services/storage_nodes/
├── storage/
│   ├── node2/
│   │   ├── test_100mb.bin_chunk_0
│   │   ├── test_100mb.bin_chunk_3
│   │   ├── test_100mb.bin_chunk_6
│   │   └── ... (34 chunks)
│   ├── node3/
│   │   ├── test_100mb.bin_chunk_1
│   │   ├── test_100mb.bin_chunk_4
│   │   ├── test_100mb.bin_chunk_7
│   │   └── ... (33 chunks)
│   └── node5/
│       ├── test_100mb.bin_chunk_2
│       ├── test_100mb.bin_chunk_5
│       ├── test_100mb.bin_chunk_8
│       └── ... (33 chunks)
```

**Summary:**
- ✅ **100 total chunks** (1MB each)
- ✅ **Distributed across 3 nodes** (round-robin)
- ✅ **Total size: 100MB**
- ✅ **No redundancy**: Each chunk stored once (can be upgraded to 2-3x replication)

---

## Benefits of Chunking

### 1. **Scalability**
- Large files split into manageable pieces
- Each chunk can be processed independently
- Parallel upload/download possible

### 2. **Resilience**
- If one node fails, only its chunks are lost
- Can implement replication for backup
- Allows recovery from partial failures

### 3. **Bandwidth Optimization**
- Chunks can be sent via different routes
- Parallel downloads from multiple nodes
- Interruption recovery: Resume from last chunk

### 4. **Storage Efficiency**
- Chunks can be deduplicated (same chunks across files)
- Compression possible on per-chunk basis
- Encryption per chunk for security

---

## Metadata Tracking

### Metadata Stored In:
```
services/metadata/files_db.json
```

**Example Entry:**
```json
{
  "testuser": {
    "test_100mb.bin": {
      "size": 104857600,
      "chunks": 100,
      "nodes": ["node2", "node3", "node5"],
      "chunk_distribution": {
        "node2": [0, 3, 6, 9, ...],
        "node3": [1, 4, 7, 10, ...],
        "node5": [2, 5, 8, 11, ...]
      },
      "uploaded": "2026-01-10T12:34:56"
    }
  }
}
```

---

## Reassembly Process

When downloading a file:

1. **Fetch Metadata**: Get chunk count and distribution
2. **Parallel Retrieval**: Request chunks from respective nodes
   - Node 2: chunks 0, 3, 6, 9...
   - Node 3: chunks 1, 4, 7, 10...
   - Node 5: chunks 2, 5, 8, 11...
3. **Sort Chunks**: Order by chunk number
4. **Concatenate**: Combine in sequence to recreate original file
5. **Verify**: Check file hash/size matches

---

## Testing Checklist

- [ ] Create 100MB test file
- [ ] Navigate to upload page
- [ ] Upload test_100mb.bin
- [ ] Check Node 2 directory - see ~34 chunks
- [ ] Check Node 3 directory - see ~33 chunks
- [ ] Check Node 5 directory - see ~33 chunks
- [ ] Verify total chunks = 100
- [ ] Verify total size = 100MB
- [ ] Download file and verify integrity
- [ ] Check file metadata in files_db.json

---

## Console Output During Upload

Watch the console/PowerShell when uploading to see chunking happen:

```
[UPLOAD] Received: test_100mb.bin
[CHUNK] Splitting file into 1MB chunks...
[NODE 2] Received chunk 0 of test_100mb.bin
[NODE 3] Received chunk 1 of test_100mb.bin
[NODE 5] Received chunk 2 of test_100mb.bin
[NODE 2] Received chunk 3 of test_100mb.bin
[NODE 3] Received chunk 4 of test_100mb.bin
[NODE 5] Received chunk 5 of test_100mb.bin
...
[STORAGE] All 100 chunks stored successfully
```

---

## Next Steps

### To Implement in Production:

1. **Redundancy**: Store 3 copies of each chunk
2. **Encryption**: AES-256 per chunk
3. **Compression**: GZIP/Zstandard before chunking
4. **Checksums**: MD5/SHA256 per chunk
5. **Distributed Index**: Cache in Redis
6. **Load Balancing**: Distribute chunks based on node capacity
7. **Repair**: Background process to fix missing chunks
