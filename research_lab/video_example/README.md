# Galilee CPU benchmark

Run from the repository root with the dependencies in fastwan-refine.yml.

    python research_lab/video_refine.py research_lab/video_example/Galilee_FastWan.mp4 result

This retrains a clip-specific luminance correction network. The archived detail_weights.npz contains its PyTorch state dictionary as NumPy arrays. FastWan stays unchanged. For replay, replace the training loop and checkpoint selection through the load_state_dict line with

    with np.load("research_lab/video_example/detail_weights.npz", allow_pickle=False) as data:
        state = {k: torch.from_numpy(data[k]) for k in data.files}
    net.load_state_dict(state)
    strength, epoch = 1, 401

Run 50213068080 used the same source by checksum. Frames 1–32 trained the model, 33–40 selected the checkpoint and 41–49 tested recovery after synthetic downsampling. This measures reconstruction at source scale only. Midpoint tests compare optical flow and blending on omitted alternate frames. The benchmark does not measure native HD fidelity or generalization to other scenes.
