import os
import cv2
import numpy as np
import pandas as pd

# Configuration
IMG_HEIGHT = 128
IMG_WIDTH = 256
NUM_WRITERS = 10
SAMPLES_PER_WRITER = 20 # 10 genuine, 10 forged
OUTPUT_DIR = os.path.join("data", "raw", "synthetic_dataset")
MANIFEST_DIR = os.path.join("data", "manifests")
MANIFEST_FILE = os.path.join(MANIFEST_DIR, "synthetic_manifest.csv")

def generate_signature_image(writer_id, is_genuine, sample_num):
    """
    Generates a simple synthetic signature image.
    - Genuine signatures are based on a sine wave unique to the writer.
    - Forged signatures are based on a different writer's sine wave.
    """
    img = np.ones((IMG_HEIGHT, IMG_WIDTH), dtype=np.uint8) * 255
    
    # Base frequency and amplitude
    x = np.linspace(0, 5 * np.pi, IMG_WIDTH)
    
    # Determine the generating writer_id for the sine wave
    if is_genuine:
        gen_writer_id = writer_id
    else:
        # For a forgery, use a different writer's pattern
        gen_writer_id = (writer_id + (sample_num % (NUM_WRITERS - 1)) + 1) % NUM_WRITERS

    # Create a unique wave for the generating writer
    amplitude = IMG_HEIGHT / 4 + (gen_writer_id % 5) * 5
    frequency_offset = (gen_writer_id / NUM_WRITERS) * np.pi
    y = amplitude * np.sin(x + frequency_offset) + IMG_HEIGHT / 2

    # Add some noise/variation
    y += np.random.normal(0, 2.0, IMG_WIDTH) # General noise
    if not is_genuine:
        y += np.random.normal(0, 4.0, IMG_WIDTH) # More noise for forgeries

    # Draw the wave
    pts = np.array(list(zip(range(IMG_WIDTH), y)), dtype=np.int32)
    cv2.polylines(img, [pts], isClosed=False, color=(0, 0, 0), thickness=2)

    return img

def main():
    """Main function to generate the dataset and manifest."""
    print("Generating synthetic signature dataset...")
    
    # Ensure output directory exists
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(MANIFEST_DIR, exist_ok=True)

    records = []
    sample_id_counter = 0

    for writer_id in range(NUM_WRITERS):
        # Generate genuine signatures
        for i in range(SAMPLES_PER_WRITER // 2):
            img = generate_signature_image(writer_id, is_genuine=True, sample_num=i)
            filename = f"writer_{writer_id:03d}_genuine_{i:03d}.png"
            filepath = os.path.join(OUTPUT_DIR, filename)
            cv2.imwrite(filepath, img)
            
            records.append({
                "image_id": f"writer_{writer_id:03d}_genuine_{i:03d}",
                "writer_id": writer_id,
                "genuineness": 1
            })
            sample_id_counter += 1

        # Generate forged signatures
        for i in range(SAMPLES_PER_WRITER // 2):
            img = generate_signature_image(writer_id, is_genuine=False, sample_num=i)
            filename = f"writer_{writer_id:03d}_forged_{i:03d}.png"
            filepath = os.path.join(OUTPUT_DIR, filename)
            cv2.imwrite(filepath, img)

            records.append({
                "image_id": f"writer_{writer_id:03d}_forged_{i:03d}",
                "writer_id": writer_id,
                "genuineness": 0
            })
            sample_id_counter += 1
    
    # Create and save the manifest dataframe
    df = pd.DataFrame(records)
    df.to_csv(MANIFEST_FILE, index=False)

    print(f"Dataset generation complete.")
    print(f"Generated {len(df)} samples for {NUM_WRITERS} writers.")
    print(f"Manifest file created at: {MANIFEST_FILE}")

if __name__ == "__main__":
    main()
