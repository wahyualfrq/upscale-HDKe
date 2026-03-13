import os
import cv2
import torch
import warnings
import argparse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

# Ignore warnings for cleaner terminal output
warnings.filterwarnings("ignore")

from realesrgan import RealESRGANer
from basicsr.archs.rrdbnet_arch import RRDBNet

def load_model():
    """
    Load the Real-ESRGAN model and detect hardware capabilities.
    """
    # 4. Auto-detect GPU (CUDA) or use CPU fallback
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"[*] Initializing model on device: {device.type.upper()}")
    
    # Initialize basic architecture (RealESRGAN_x4plus uses RRDBNet)
    model = RRDBNet(num_in_ch=3, num_out_ch=3, num_feat=64, num_block=23, num_grow_ch=32, scale=4)
    
    # 9. Memory Efficient & Performance Config
    # tile=400: Prevents Out of Memory (OOM) on high-res images by chunking processing
    # half: Use FP16 (Half Precision) on CUDA to speed up ops and halve VRAM usage
    upsampler = RealESRGANer(
        scale=4, 
        model_path='https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth',
        model=model,
        tile=400,
        tile_pad=10,
        pre_pad=0,
        half=(device.type == 'cuda'), 
        device=device
    )
    print("[*] Model Real-ESRGAN loaded successfully!\n")
    return upsampler

def upscale_image(input_path, output_path, upsampler):
    """
    Upscale a single image to 4x resolution using Real-ESRGAN.
    """
    try:
        # Load image using OpenCV
        img = cv2.imread(str(input_path), cv2.IMREAD_UNCHANGED)
        if img is None:
            print(f"[!] Failed to load: {input_path.name}")
            return False

        # Enhance image (outscale=4 pushes the image towards 4K quality)
        output, _ = upsampler.enhance(img, outscale=4)

        # 8. Print terminal progress & save
        cv2.imwrite(str(output_path), output)
        print(f"[+] Upscaled (4x): {input_path.name} -> {output_path.name}")
        return True
    
    except Exception as e:
        print(f"[-] ERROR processing {input_path.name}: {e}")
        return False

def process_folder(input_dir, output_dir, upsampler, workers=2):
    """
    Batch process images in a folder using lightweight multithreading.
    """
    input_path = Path(input_dir)
    output_path = Path(output_dir)

    # Auto-create output directory if it doesn't exist
    output_path.mkdir(parents=True, exist_ok=True)

    # Filters: skip non-images
    valid_exts = {'.jpg', '.jpeg', '.png'}
    image_files = [f for f in input_path.iterdir() if f.is_file() and f.suffix.lower() in valid_exts]

    if not image_files:
        print(f"[!] No valid images found in {input_dir}")
        return

    print(f"[*] Found {len(image_files)} valid images. Starting batch process...")

    # GPU multiprocessing logic
    # Restrict batch threads if on CUDA to prevent maxing out VRAM (OOM error)
    if torch.cuda.is_available() and workers > 2:
        workers = 2
        print("[!] Info: Max workers limited to 2 to prevent GPU Out-of-Memory (OOM)")

    # Lightweight multithreading implementation
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = []
        for img_file in image_files:
            out_file = output_path / img_file.name # Simpan hasil dengan nama file yg sama
            futures.append(executor.submit(upscale_image, img_file, out_file, upsampler))
        
        # Wait for all futures to resolve
        for idx, future in enumerate(as_completed(futures), 1):
            future.result() 

    print("\n[*] Batch processing completed successfully!")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Premium Real-ESRGAN Image Upscaler (HD -> 4K)")
    parser.add_argument('-i', '--input', type=str, required=True, help="Target specific image file OR folder path")
    parser.add_argument('-o', '--output', type=str, required=True, help="Target destination folder")
    parser.add_argument('-w', '--workers', type=int, default=2, help="Multithreaded workers count for batch (default: 2)")

    args = parser.parse_args()

    input_target = Path(args.input)
    output_target = Path(args.output)

    if not input_target.exists():
        print(f"[-] ERROR: Input path '{args.input}' not found.")
        exit(1)

    # 10. Modular code structure execution
    model_upsampler = load_model()

    # Determine processing mode based on input type
    if input_target.is_file():
        # Single image handling
        output_target.mkdir(parents=True, exist_ok=True)
        final_output_path = output_target / input_target.name
        
        print(f"[*] Mode: Processing SINGLE IMAGE ({input_target.name})")
        upscale_image(input_target, final_output_path, model_upsampler)
        
    elif input_target.is_dir():
        # Batch folder handling
        print(f"[*] Mode: BATCH PROCESSING folder ({input_target.name})")
        process_folder(input_target, output_target, model_upsampler, workers=args.workers)
        
    else:
        print("[-] ERROR: Unsupported input format.")
