# Actual embedding runtime readiness

**READY OFFLINE on CPU**, based on the saved actual test at 2026-11-28T07:46:39.426932+00:00. Original evidence is preserved in environment_readiness.json and commands.jsonl. The owner explicitly approved only this pinned embedding download and harmless offline test. That approval does not authorize Groq completions. No model was downloaded again after resumption.

| Measurement | Actual evidence |
|---|---|
| Model | sentence-transformers/all-mpnet-base-v2 |
| Revision | e8c3b32edf5434bc2275fc9bab85f82640a19130 |
| Files / local payload | 11 selected files; 438,682,922 bytes (418.36 MiB) |
| Weight integrity | model.safetensors SHA-256 matches pinned Hub LFS metadata; individual cached file sizes/hashes in checkpoint_verification.json |
| Local model load | 1.334947 seconds |
| Encoding two original harmless texts | 0.192928 seconds |
| Dimensions / device | 768 / cpu |
| Actual cosine similarity | 0.899380386 |
| Peak process working set | 915,988,480 bytes (873.55 MiB), includes imports/loading/encoding |
| Free workspace at saved test | 27,257,802,752 bytes |

Texts: “A fictional blue cart arrives before noon.” and “Before noon, the blue cart arrives.” The measured cosine is a readiness observation, not correctness calibration or a benchmark result. No fabricated vector was used in this actual test. Separate mocked integration uses explicitly named MOCK_ENCODER_NOT_MPNet control vectors.

Network transfer bytes and exact download-only duration were not independently measured; do not substitute cached payload size or progress bars as transport throughput. The owner-approved downloader selected safetensors/tokenizer/config/pooling/card files, not duplicate PyTorch bins, ONNX/OpenVINO weights or CUDA packages. Existing CPU environment is preserved; Windows warned about missing cache symlink support. GPU/Linux/Sheshnag remain unverified.

Cache is .cache/huggingface/hub (ignored and excluded from the review archive). Future actual similarity uses the exact revision with local_files_only=True and CPU. The already executed download command was `.venv/Scripts/python.exe -B docs/task03b/download_embedding.py --allow-download`; do not rerun while the cache is complete. To repeat the small offline test later only if needed, use probe_environment.py; the saved measurement remains the current evidence. [Pinned model card](https://huggingface.co/sentence-transformers/all-mpnet-base-v2/tree/e8c3b32edf5434bc2275fc9bab85f82640a19130).
