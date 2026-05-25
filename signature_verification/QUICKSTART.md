# 🚀 SigVerify - Quick Start Guide

Welcome to **SigVerify** - a professional signature verification system with a modern React/Next.js frontend and FastAPI backend!

## What You Just Got

✅ **FastAPI Backend** - Production-ready REST API with:
- Signature verification endpoints
- User enrollment and verification
- Multiple deep learning model support
- CORS enabled for frontend communication

✅ **Next.js Frontend** - Modern SaaS-style interface with:
- Clean white background with blue accent color
- Left sidebar navigation
- Top navigation bar
- Three main features: Verification, Enrollment, Model Info
- Responsive design optimized for 1440×1024 desktop

✅ **Design System**:
- Minimalist SaaS aesthetic (similar to Notion, LinkedIn Learning)
- Card-based layout with progress indicators
- Smooth animations and transitions
- Professional color palette

## 📋 Setup Steps

### Step 1: Install Backend Dependencies

```bash
cd signature_verification/backend
pip install -r requirements.txt
```

**Note**: This will install PyTorch. If you have CUDA available, consider installing the GPU version for faster inference:
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### Step 2: Install Frontend Dependencies

```bash
cd signature_verification/frontend
npm install
```

### Step 3: Start the Servers

**Option A: Using the startup script (Recommended)**

Windows CMD:
```bash
cd signature_verification
start.bat
```

Windows PowerShell:
```bash
cd signature_verification
.\start.ps1
```

Linux/Mac:
```bash
cd signature_verification
chmod +x start.sh
./start.sh
```

**Option B: Manual startup**

Terminal 1 (Backend):
```bash
cd signature_verification/backend
python main.py
```

Terminal 2 (Frontend):
```bash
cd signature_verification/frontend
npm run dev
```

### Step 4: Open in Browser

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

## 🎨 UI Components Overview

### Home Page
- Welcome message
- Quick action cards (Verification, Enrollment, Model Info)
- Key features highlight
- Available models showcase

### Verification Page
- Model selector dropdown
- Confidence threshold slider
- Drag-and-drop image upload
- Real-time confidence gauge
- Results display with status badge

### Enrollment Page
Three tabs:
1. **Enroll New User** - Register signatures for users
2. **Verify Against Enrollment** - Compare signatures against enrolled users
3. **Manage Enrollments** - View and manage enrolled users

### Model Info Page
- Interactive model selection
- Detailed specifications
- Pros/cons comparison
- Performance comparison table

## ⚙️ Configuration

### Frontend Configuration
Edit `frontend/.env.local`:
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

For production, change to your backend URL:
```
NEXT_PUBLIC_API_URL=https://your-backend-url.com
```

## 🐛 Troubleshooting

### Port Already in Use
```bash
# Find process on port 8000
lsof -i :8000
# Kill process
kill -9 <PID>

# Or for Windows PowerShell
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

### CORS Errors
- Ensure backend is running on `http://localhost:8000`
- Check frontend `.env.local` has correct API URL
- Backend already has CORS enabled

### Models Won't Load
- Verify checkpoint files exist in `experiments/checkpoints/`
- Check model names are exact (case-sensitive)
- Ensure .pt files are valid PyTorch checkpoints

### Frontend Won't Connect to Backend
```bash
# Test if backend is running
curl http://localhost:8000/health

# Check if port 8000 is listening
netstat -an | grep 8000
```

## 📊 Design Features

### Color Scheme
- **Primary Blue**: #2563EB (main actions, highlights)
- **Light Blue**: #EFF6FF, #DBEAFE (backgrounds)
- **Gray Scale**: #F3F4F6 (page background), #FFFFFF (cards)
- **Text**: #111827 (headings), #4B5563 (body)

### Typography
- **Headings**: Bold, larger sizes (2xl-4xl)
- **Body**: Medium weights (400-500)
- **Accents**: Semibold (600)

### Components
- Cards with subtle borders and shadows
- Progress bars and gauges
- Sliders for threshold adjustment
- Drag-and-drop areas
- Status badges (green/red)
- Icon buttons with hovers

## 🚀 Next Steps

1. **Customize Styling**: Edit `frontend/src/app/globals.css` for color changes
2. **Add Authentication**: Extend backend with user auth
3. **Database Integration**: Replace in-memory enrollments with a database
4. **Deployment**: Use Docker or cloud platforms (Vercel for frontend, AWS/GCP for backend)
5. **Performance Optimization**: Enable GPU inference, add caching

## 📚 Documentation

For more detailed information, see:
- [SETUP_INSTRUCTIONS.md](./SETUP_INSTRUCTIONS.md) - Complete setup guide
- [Backend API Docs](http://localhost:8000/docs) - Interactive Swagger UI (when running)
- [Next.js Documentation](https://nextjs.org/docs) - Frontend framework docs

## 💡 Tips

- **Fast Iteration**: Frontend has hot reload (npm run dev)
- **API Testing**: Use Swagger UI at http://localhost:8000/docs
- **Debug Mode**: Check browser console for frontend errors
- **Backend Logs**: Check terminal where backend is running

## ⚠️ Important Notes

- This is a development setup. For production:
  - Add proper error handling and logging
  - Implement authentication
  - Use environment-specific configurations
  - Add rate limiting and request validation
  - Use a proper database for enrollments
  - Set up CI/CD pipelines

- Models are loaded from checkpoint files. Ensure checkpoints are available.

- In-memory enrollment storage means data is lost on backend restart. Use a database for persistence.

---

**Enjoy using SigVerify!** 🎉

For questions or issues, refer to the main project documentation.
  --epochs 50 \
  --batch_size 32 \
  --lr 5e-5 \
  --weight_decay 1e-5 \
  --scheduler plateau \
  --early_stopping_patience 15 \
  --checkpoint_dir experiments/checkpoints/hybrid_rnn \
  --tensorboard_dir experiments/runs/hybrid_rnn
```

## Step 3: View Training Progress

```bash
tensorboard --logdir=experiments/runs
```

Then open http://localhost:6006 in your browser.

## Step 4: Run Demo Application

The new, professional Streamlit application is located in the `app` directory.

```bash
streamlit run signature_verification/app/Home.py
```

Open the URL shown in your terminal (typically http://localhost:8501).

The new application has the following pages:
- **Home**: Project overview and stats.
- **Verification**: Upload a signature for verification, with model selection and explainability.
- **Enrollment**: Use a Siamese network to enroll users and match signatures.
- **Model & Dataset Info**: Documentation on the models and the project.


## Configuration Files

Modify `configs/*.yaml` to adjust:
- Model parameters (hidden_dim, num_layers, etc.)
- Training hyperparameters (lr, batch_size, epochs)
- Data paths
- Checkpoint and tensorboard directories

Example structure:
```yaml
model_type: hybrid_rnn
epochs: 60
batch_size: 32
lr: 5.0e-5
weight_decay: 1.0e-5
scheduler: plateau
early_stopping_patience: 15
```

## Model Checkpoints

- Saved to: `experiments/checkpoints/[model_type]/`
- Best model: `best_model.pt`
- Epoch checkpoints: `checkpoint_epoch_*.pt`

### Resume Training
```bash
python src/train.py --model_type baseline --resume experiments/checkpoints/baseline/best_model.pt
```

## Dataset Preparation

For real data:

1. Place signature images in `data/raw/your_dataset/`
2. Create manifest CSV with columns:
   ```
   image_id,writer_id,genuineness
   sig_001,1,1
   sig_002,1,1
   sig_003,2,0
   ...
   ```
3. Update manifest path in config or command:
   ```bash
   python src/train.py --manifest_path data/manifests/your_manifest.csv
   ```

## Troubleshooting

### No CUDA GPU found
- Model will automatically use CPU
- Slower training but still works
- Add `pin_memory=False` if warning appears

### Out of memory errors
- Reduce `--batch_size` (try 8 or 16)
- Reduce `--num_workers` (try 0 on Windows)

### Dataset not found errors
- Ensure you've run `generate_synthetic_data.py`
- Check paths are correct relative to root directory
- Use absolute paths if needed

## Project Structure Reference

```
signature_verification/
├── app/                 # The new professional Streamlit application
│   ├── pages/           # Pages for the Streamlit app
│   ├── core/            # Core logic for the Streamlit app
│   └── Home.py          # The main entry point for the Streamlit app
├── src/
│   ├── models/          # Model architectures
│   ├── train.py         # Training script
│   ├── evaluate.py      # Evaluation metrics
│   ├── explainability.py # Grad-CAM & visualization
│   ├── datasets.py      # Data loading
│   └── preprocessing.py # Image preprocessing
├── configs/             # YAML configuration files
├── data/
│   ├── raw/             # Raw signature images
│   └── manifests/       # CSV metadata files
├── experiments/
│   ├── checkpoints/     # Saved models
│   └── runs/            # TensorBoard logs
└── notebooks/           # Jupyter notebooks
```

## Key Model Architectures

### Baseline CNN
- Simple CNN backbone
- Fast, good baseline
- Use for quick experiments

### Hybrid RNN (Recommended)
- CNN + LSTM/GRU
- Captures spatial and temporal patterns
- Attention mechanism
- Best for signature dynamics

### Hybrid Transformer
- CNN + Transformer
- Better long-range dependencies
- More memory intensive
- Use with sufficient compute

### Siamese Network
- Metric learning approach
- Pair-wise comparison
- Good for few-shot learning
- Different training paradigm

## Performance Metrics

The training script logs:
- **Loss**: Training and validation loss
- **Accuracy**: Binary classification accuracy
- **EER**: Equal Error Rate (computed during evaluation)
- **FAR/FRR**: False Accept/Reject rates

View in TensorBoard or console output.

## Next Steps

1. ✅ Understand the architecture (`IMPLEMENTATION_SUMMARY.md`)
2. ✅ Try training with synthetic data
3. ✅ Explore the Streamlit demo
4. 📝 Prepare real signature dataset
5. 🔬 Experiment with different models and hyperparameters
6. 📊 Evaluate on test set with `evaluate.py` functions
7. 📓 Document results in notebooks

## Support

For issues or questions:
1. Check IMPLEMENTATION_SUMMARY.md for detailed component descriptions
2. Review code comments in respective modules
3. Examine config files for parameter explanations
4. Check TensorBoard for training dynamics

## Additional Utilities & Notes

- Model Zoo:
   - A minimal model registry/downloader is available at `src/model_zoo.py`.
   - Add model entries to `configs/model_zoo_registry.json` with `url` and optional `sha256`.
   - Commands:
      ```powershell
      python src/model_zoo.py list
      python src/model_zoo.py download --name <model_name>
      python src/model_zoo.py path --name <model_name>
      ```

- Streamlit Enrollments:
   - Enrollment images are saved to `experiments/enrollments/<writer_id>/ref_*.png` when added via the demo sidebar.
   - Use the demo `Save` button to persist embeddings to `experiments/enrollments.npz` and `Load` to reconstruct enrollments from on-disk images.

- ONNX Export:
   - You can export trained models using the `src/export_onnx.py` script or enable automatic export at the end of training with `--export_onnx`.
   - Example (PowerShell):
      ```powershell
      python src/export_onnx.py --model_type baseline --checkpoint experiments/checkpoints/ci_local/checkpoint_epoch_1.pt --out experiments/onnx/my_baseline.onnx --opset 18
      # or auto-export during training
      python src/train.py --model_type baseline --epochs 1 --export_onnx --onnx_out experiments/onnx/my_baseline.onnx --onnx_opset 18
      ```

- CI:
   - The repository includes `.github/workflows/ci_smoke.yml` which regenerates synthetic data, runs tests, does a 1-epoch train, and exports/validates an ONNX model from the produced checkpoint.

