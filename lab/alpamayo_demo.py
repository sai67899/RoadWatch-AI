"""Optional NVIDIA Alpamayo-R1 experiment in its own official environment."""
import argparse
import json
import torch


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("clip", help="Authorized Physical AI AV dataset clip ID")
    parser.add_argument("--time-us", type=int, default=5100000)
    args = parser.parse_args()
    if not torch.cuda.is_available():
        parser.error("Requires a supported NVIDIA GPU and the Alpamayo-R1 environment")
    from alpamayo_r1 import helper
    from alpamayo_r1.models.alpamayo_r1 import AlpamayoR1
    from alpamayo_r1.load_physical_aiavdataset import load_physical_aiavdataset

    sample = load_physical_aiavdataset(args.clip, t0_us=args.time_us)
    net = AlpamayoR1.from_pretrained("nvidia/Alpamayo-R1-10B",
                                    dtype=torch.bfloat16).eval().cuda()
    processor = helper.get_processor(net.tokenizer)
    frames = sample["image_frames"].flatten(0, 1)
    tokens = processor.apply_chat_template(helper.create_message(frames),
        return_dict=True, return_tensors="pt", continue_final_message=True,
        add_generation_prompt=False, tokenize=True)
    inputs = {key: sample[key] for key in ("ego_history_xyz", "ego_history_rot")}
    inputs["tokenized_data"] = tokens
    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
        xyz, _, _ = net.sample_trajectories_from_data_with_vlm_rollout(
            data=helper.to_device(inputs, "cuda"), num_traj_samples=1,
            max_generation_length=256, top_p=.98, temperature=.6, return_extra=True)
    pred = xyz[0, 0, 0, :, :2].float().cpu()
    actual = sample["ego_future_xyz"][0, 0, :, :2].float().cpu()
    error = (pred-actual).norm(dim=-1)
    print(json.dumps(dict(clip=args.clip, ade_m=error.mean().item(),
                          final_error_m=error[-1].item(), predicted_xy=pred.tolist())))


if __name__ == "__main__":
    main()
