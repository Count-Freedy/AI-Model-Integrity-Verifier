"""
Model Weight Generator & Poisoning Simulator.
Generates synthetic AI model weight files (.pt / .h5) and simulates weight poisoning attacks.
"""

from __future__ import annotations
import argparse
import os
import sys
import struct
import random
from pathlib import Path
import hashlib

# Ensure UTF-8 output on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")



def generate_mock_weights(
    output_path: Path,
    size_mb: float = 2.0,
    model_architecture: str = "ResNet-50",
    seed: int = 42
) -> str:
    """
    Generates a deterministic synthetic model weight file with structured headers.

    :param output_path: Destination file path
    :param size_mb: Target file size in MB
    :param model_architecture: Name of model architecture to embed in metadata
    :param seed: Seed for reproducible pseudorandom weights
    :return: Hexadecimal SHA-256 hash of the generated model
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)

    # Simulated PyTorch / SafeTensors binary header
    header_data = f"MODEL_ARCH:{model_architecture}|FORMAT:TORCH_TENSORS_V2|DTYPE:FP32|SEED:{seed}".encode("utf-8")
    header_len = len(header_data)
    magic_prefix = b"PK\x03\x04AI_MODEL_WEIGHTS\x00"

    target_bytes = int(size_mb * 1024 * 1024)
    payload_size = max(target_bytes - len(magic_prefix) - 4 - header_len, 1024)

    hasher = hashlib.sha256()

    with open(output_path, "wb") as f:
        # 1. Magic prefix
        f.write(magic_prefix)
        hasher.update(magic_prefix)

        # 2. Header length & Header data
        f.write(struct.pack(">I", header_len))
        hasher.update(struct.pack(">I", header_len))
        f.write(header_data)
        hasher.update(header_data)

        # 3. Deterministic floating point tensor payload in 64KB blocks
        written = 0
        block_floats = 16384  # 64KB per block (16384 floats * 4 bytes)
        while written < payload_size:
            chunk_floats = min(block_floats, (payload_size - written) // 4)
            if chunk_floats == 0:
                remainder = payload_size - written
                byte_chunk = bytes([rng.randint(0, 255) for _ in range(remainder)])
                f.write(byte_chunk)
                hasher.update(byte_chunk)
                break
            
            # Pack synthetic float32 weights
            floats = [rng.uniform(-1.0, 1.0) for _ in range(chunk_floats)]
            byte_chunk = struct.pack(f"{chunk_floats}f", *floats)
            f.write(byte_chunk)
            hasher.update(byte_chunk)
            written += len(byte_chunk)

    final_hash = hasher.hexdigest()
    actual_size = output_path.stat().st_size
    print(f"✅ Generated authentic model: {output_path.name}")
    print(f"   Size: {actual_size:,} bytes ({actual_size / (1024*1024):.2f} MB)")
    print(f"   SHA-256: {final_hash}")
    return final_hash


def poison_model(
    input_path: Path,
    output_path: Path,
    byte_offset: int = 500,
    tamper_value: int = 0xFF
) -> str:
    """
    Creates a poisoned replica of an existing model by altering bytes at a specific offset.

    :param input_path: Authentic model file path
    :param output_path: Destination for poisoned model file
    :param byte_offset: Byte index to tamper
    :param tamper_value: New byte value (0-255)
    :return: SHA-256 hash of the poisoned model
    """
    if not input_path.exists():
        raise FileNotFoundError(f"Source model file does not exist: {input_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(input_path, "rb") as f_in, open(output_path, "wb") as f_out:
        data = bytearray(f_in.read())
        total_len = len(data)
        if byte_offset >= total_len:
            byte_offset = total_len // 2

        original_byte = data[byte_offset]
        # Invert or alter the byte to guarantee change
        data[byte_offset] = (original_byte ^ tamper_value) if original_byte != tamper_value else (tamper_value ^ 0xAA)
        f_out.write(data)

    hasher = hashlib.sha256()
    with open(output_path, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)

    poisoned_hash = hasher.hexdigest()
    print(f"⚠️  Generated POISONED model: {output_path.name}")
    print(f"   Tampered offset: Byte {byte_offset} (0x{original_byte:02x} -> 0x{data[byte_offset]:02x})")
    print(f"   SHA-256: {poisoned_hash}")
    return poisoned_hash


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI Model Weight Generator & Adversarial Tamperer")
    parser.add_argument("--out-dir", type=str, default="./sample_models", help="Directory for generated models")
    parser.add_argument("--size-mb", type=float, default=2.0, help="Model size in MB")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    authentic_pt = out_dir / "resnet50_weights_v1.pt"
    poisoned_pt = out_dir / "resnet50_weights_v1_POISONED.pt"

    print("\n--- [Step 1: Generating Authentic Model Artifact] ---")
    auth_hash = generate_mock_weights(authentic_pt, size_mb=args.size_mb, model_architecture="ResNet-50", seed=1337)

    print("\n--- [Step 2: Simulating Weight Poisoning Attack] ---")
    pois_hash = poison_model(authentic_pt, poisoned_pt, byte_offset=1024)

    print("\n--- [Cryptographic Comparison] ---")
    print(f"Authentic SHA-256: {auth_hash}")
    print(f"Poisoned  SHA-256: {pois_hash}")
    print(f"Hashes Match?      {'YES (VULNERABLE)' if auth_hash == pois_hash else 'NO (TAMPER DETECTABLE)'}\n")
