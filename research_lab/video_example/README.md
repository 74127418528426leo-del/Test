# Galilee CPU benchmark

Run from the repository root with the dependencies in fastwan-refine.yml.

    python research_lab/video_refine.py research_lab/video_example/Galilee_FastWan.mp4 result

This retrains a clip-specific luminance correction network. The archived detail_weights.npz contains its PyTorch state dictionary as NumPy arrays. FastWan stays unchanged. For replay, replace the training loop and checkpoint selection through the load_state_dict line with

    with np.load("research_lab/video_example/detail_weights.npz", allow_pickle=False) as data:
        state = {k: torch.from_numpy(data[k]) for k in data.files}
    net.load_state_dict(state)
    strength, epoch = 1, 401

Run 50213068080 used the same source by checksum. Frames 1–32 trained the model, 33–40 selected the checkpoint and 41–49 tested recovery after synthetic downsampling. This measures reconstruction at source scale only. Midpoint tests compare optical flow and blending on omitted alternate frames. The benchmark does not measure native HD fidelity or generalization to other scenes.

## V2 subpixel reconstruction

Run from the root with fastwan-v2.yml dependencies. Omit the final argument to train from scratch.

    python research_lab/video_v2.py research_lab/video_example/Galilee_FastWan.mp4 result research_lab/video_example/v2.npz

The network packs 2×2 features and predicts 5×5 residuals. Four reflected predictions are averaged. This experiment targets the included clip. Replay re-evaluates the validation and test sets and reports zero training steps.

Run 50229467329 compared both networks on the same 285×510 crop to get an exact 5:2 scale. V1 includes its deployed ±14 luminance clamp, so its score differs from the earlier full-frame unclamped metric. In v2.json the validation and test arrays give pooled luminance PSNR in dB for bicubic, raw V1, clamped V1, V2 ±24, V2 ±48 and raw V2. Selection used validation frames 33–40. On frames 41–49, V1 scored 31.90 and selected V2 scored 32.87. This measures synthetic reconstruction before encoding. Adjacent frames are correlated.

The motion array reports mean midpoint PSNR for DIS settings (finest scale, patch size, stride) of (1,8,4), (0,8,4), (0,12,4) and (0,16,5). The first 16 midpoints selected the fourth configuration. The last eight measured 24.75 versus 24.92 dB. Output uses two interpolated frames between source frames and holds the last frame through the original duration.
