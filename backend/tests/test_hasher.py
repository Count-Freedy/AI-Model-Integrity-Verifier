"""
Unit tests for the Cryptographic Hashing Engine.
"""

import io
import pytest
import hashlib
from pathlib import Path
from app.core.hasher import hash_file_path, hash_file_stream, hash_async_stream, HashResult


def test_hash_file_stream_correctness():
    """Verify that hash_file_stream produces mathematically identical SHA-256 hash."""
    payload = b"DeepMind AI Model Integrity Test Payload \x00\x01\x02" * 50000
    expected_hash = hashlib.sha256(payload).hexdigest()

    bio = io.BytesIO(payload)
    result = hash_file_stream(bio, chunk_size=4096)

    assert isinstance(result, HashResult)
    assert result.sha256_hash == expected_hash
    assert result.file_size_bytes == len(payload)
    assert result.chunks_processed == (len(payload) + 4095) // 4096
    assert result.duration_seconds > 0
    assert result.throughput_mb_s > 0


def test_chunk_size_invariance(tmp_path: Path):
    """Verify that different chunk sizes yield identical hash results."""
    test_file = tmp_path / "model_weights.bin"
    payload = b"Arbitrary Model Tensor Weights \xfe\xff" * 20000
    test_file.write_bytes(payload)

    expected_hash = hashlib.sha256(payload).hexdigest()

    res_1b = hash_file_path(test_file, chunk_size=1)
    res_64k = hash_file_path(test_file, chunk_size=65536)
    res_4m = hash_file_path(test_file, chunk_size=4 * 1024 * 1024)

    assert res_1b.sha256_hash == expected_hash
    assert res_64k.sha256_hash == expected_hash
    assert res_4m.sha256_hash == expected_hash


def test_hash_file_path_not_found():
    """Verify FileNotFoundError is raised for nonexistent paths."""
    with pytest.raises(FileNotFoundError):
        hash_file_path("nonexistent_model_weights_xyz.pt")


@pytest.mark.asyncio
async def test_hash_async_stream():
    """Verify async chunk stream hashing for FastAPI UploadFile compatibility."""
    chunks = [
        b"Chunk 1: Layer 1 weights \x01\x02",
        b"Chunk 2: Layer 2 weights \x03\x04",
        b"Chunk 3: Layer 3 weights \x05\x06",
    ]
    full_data = b"".join(chunks)
    expected_hash = hashlib.sha256(full_data).hexdigest()

    async def chunk_generator():
        for c in chunks:
            yield c

    result = await hash_async_stream(chunk_generator())
    assert result.sha256_hash == expected_hash
    assert result.file_size_bytes == len(full_data)
    assert result.chunks_processed == 3
