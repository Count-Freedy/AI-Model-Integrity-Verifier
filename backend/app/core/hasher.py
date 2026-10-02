"""
Cryptographic Hashing Engine for AI Model Weights.
Enterprise-grade, zero-RAM-exhaustion streaming SHA-256 hasher.
"""

from __future__ import annotations
import hashlib
import time
from pathlib import Path
from typing import BinaryIO, Union, AsyncIterator
from dataclasses import dataclass


DEFAULT_CHUNK_SIZE = 4 * 1024 * 1024  # 4 Megabytes


@dataclass(frozen=True)
class HashResult:
    """Immutable data transfer object representing the result of a hash operation."""
    sha256_hash: str
    file_size_bytes: int
    chunks_processed: int
    duration_seconds: float
    throughput_mb_s: float

    def to_dict(self) -> dict[str, Union[str, int, float]]:
        return {
            "sha256_hash": self.sha256_hash,
            "file_size_bytes": self.file_size_bytes,
            "chunks_processed": self.chunks_processed,
            "duration_seconds": round(self.duration_seconds, 6),
            "throughput_mb_s": round(self.throughput_mb_s, 2),
        }


def hash_file_stream(
    file_obj: BinaryIO,
    chunk_size: int = DEFAULT_CHUNK_SIZE
) -> HashResult:
    """
    Computes SHA-256 hash from a synchronous binary stream in constant O(1) memory.

    :param file_obj: Open binary file-like object (must support .read(chunk_size))
    :param chunk_size: Buffer size in bytes (default 4MB)
    :return: HashResult with cryptographic hash and performance telemetry
    """
    start_time = time.perf_counter()
    hasher = hashlib.sha256()
    total_bytes = 0
    chunk_count = 0

    while True:
        chunk = file_obj.read(chunk_size)
        if not chunk:
            break
        hasher.update(chunk)
        total_bytes += len(chunk)
        chunk_count += 1

    duration = max(time.perf_counter() - start_time, 1e-9)
    throughput = (total_bytes / (1024 * 1024)) / duration

    return HashResult(
        sha256_hash=hasher.hexdigest(),
        file_size_bytes=total_bytes,
        chunks_processed=chunk_count,
        duration_seconds=duration,
        throughput_mb_s=throughput,
    )


def hash_file_path(
    path: Union[str, Path],
    chunk_size: int = DEFAULT_CHUNK_SIZE
) -> HashResult:
    """
    Safely opens and hashes a local file in 4MB chunks.

    :param path: Local filesystem path to the model file
    :param chunk_size: Buffer size in bytes (default 4MB)
    :return: HashResult containing SHA-256 hash and telemetry
    """
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Model file not found at path: {file_path}")
    if not file_path.is_file():
        raise ValueError(f"Target path is not a file: {file_path}")

    with open(file_path, "rb") as f:
        return hash_file_stream(f, chunk_size=chunk_size)


async def hash_async_stream(
    async_chunks: AsyncIterator[bytes],
) -> HashResult:
    """
    Computes SHA-256 hash from an async iterator of bytes (e.g. FastAPI UploadFile.stream()).

    :param async_chunks: Asynchronous chunk iterator
    :return: HashResult containing SHA-256 hash and telemetry
    """
    start_time = time.perf_counter()
    hasher = hashlib.sha256()
    total_bytes = 0
    chunk_count = 0

    async for chunk in async_chunks:
        if chunk:
            hasher.update(chunk)
            total_bytes += len(chunk)
            chunk_count += 1

    duration = max(time.perf_counter() - start_time, 1e-9)
    throughput = (total_bytes / (1024 * 1024)) / duration

    return HashResult(
        sha256_hash=hasher.hexdigest(),
        file_size_bytes=total_bytes,
        chunks_processed=chunk_count,
        duration_seconds=duration,
        throughput_mb_s=throughput,
    )
