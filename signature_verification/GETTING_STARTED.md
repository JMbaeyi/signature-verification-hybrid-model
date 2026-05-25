# 🎯 Getting Started with SigVerify

Welcome! You now have a complete **React/Next.js frontend** and **FastAPI backend** for signature verification! Here's your complete guide.

## 🎬 Quick Start (2 Minutes)

### Windows Users:
```bash
cd signature_verification
start.bat
```

Then open:
- **Frontend**: http://localhost:3000
- **API Docs**: http://localhost:8000/docs

### Mac/Linux Users:
```bash
cd signature_verification/backend
pip install -r requirements.txt
python main.py
```

In another terminal:
```bash
cd signature_verification/frontend
npm install
npm run dev
```

## 📦 What You Have

### Frontend (Next.js)
```
✨ Home Page - Beautiful welcome screen
✓ Verification Page - Upload & verify signatures
📝 Enrollment Page - Manage user enrollments
ℹ️ Model Info Page - Learn about different models
```

**Features:**
- Clean white background with blue accents
- Sidebar navigation + top navbar
- Drag-and-drop file upload
- Real-time confidence gauge
- Professional card-based design

### Backend (FastAPI)
```
🔧 REST API on localhost:8000
📊 Swagger UI at localhost:8000/docs
✅ Signature verification endpoint
📝 User enrollment endpoints
ℹ️ Model information endpoints
```

**Endpoints:**
- `POST /verify` - Verify a signature
- `POST /enroll` - Enroll a user
- `POST /verify-against-enrollment` - Compare signatures
- `GET /models/list` - List available models
- `GET /models/{model_type}` - Get model details

## 🎨 Frontend Tour

### Home Page (`/`)
Landing page with:
- System overview
- Quick action cards
- Key features
- Available models showcase

### Verification (`/verification`)
1. **Select Model** - Choose from 4 models
2. **Adjust Threshold** - 0-100% slider
3. **Upload Image** - Drag/drop or click
4. **Get Results** - Confidence gauge + status badge

### Enrollment (`/enrollment`)
Three powerful tabs:

**Enroll Tab**
- Enter User ID
- Select Model
- Upload Signature
- System learns this signature

**Verify Tab**
- Pick Enrolled User
- Upload Test Signature
- Get Similarity Score
- Instant Pass/Fail

**Manage Tab**
- See All Enrolled Users
- Delete Enrollments
- User List

### Model Info (`/models`)
- Interactive model selector
- Detailed specs for each
- Pros vs Cons
- Comparison table
- Performance ratings

## 🛠️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                  React/Next.js Frontend                 │
│  (localhost:3000)                                       │
│  ┌────────────────────────────────────────────────────┐ │
│  │  Layout (Sidebar + Navbar)                         │ │
│  │  ├─ Home       (/) - Welcome page                  │ │
│  │  ├─ Verify     (/verification) - Upload & verify   │ │
│  │  ├─ Enroll     (/enrollment) - User management    │ │
│  │  └─ Models     (/models) - Model information      │ │
│  └────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
                          ↓ HTTP/JSON
┌─────────────────────────────────────────────────────────┐
│                  FastAPI Backend                        │
│  (localhost:8000)                                       │
│  ┌────────────────────────────────────────────────────┐ │
│  │  REST API Endpoints                                │ │
│  │  ├─ POST /verify - Signature verification          │ │
│  │  ├─ POST /enroll - User enrollment                 │ │
│  │  ├─ POST /verify-against-enrollment - Compare     │ │
│  │  ├─ GET /models/list - List models                │ │
│  │  └─ GET /models/{type} - Model details            │ │
│  └────────────────────────────────────────────────────┘ │
│                                                         │
│  ┌────────────────────────────────────────────────────┐ │
│  │  Deep Learning Models                              │ │
│  │  ├─ Baseline CNN (fast)                            │ │
│  │  ├─ Hybrid RNN (balanced)                          │ │
│  │  ├─ Hybrid Transformer (accurate)                  │ │
│  │  └─ Siamese Network (enrollment)                   │ │
│  └────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

## 📊 Before You Start

### Required Files
Ensure these exist:
```
signature_verification/
├── experiments/checkpoints/
│   ├── baseline/best_model.pt (or checkpoint_epoch_*.pt)
│   ├── hybrid_rnn/best_model.pt
│   ├── hybrid_transformer/best_model.pt
│   └── siamese/best_model.pt
```

Without checkpoint files, models will fail to load.

### Python & Node.js
- Python 3.8+ 
- Node.js 16+
- npm or yarn

Check versions:
```bash
python --version
node --version
npm --version
```

## 🚀 Full Setup Instructions

### Step 1: Install Backend Dependencies
```bash
cd signature_verification/backend
pip install -r requirements.txt
```

### Step 2: Install Frontend Dependencies
```bash
cd signature_verification/frontend
npm install
```

### Step 3: Start Backend
```bash
cd signature_verification/backend
python main.py
```

You should see:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### Step 4: Start Frontend (New Terminal)
```bash
cd signature_verification/frontend
npm run dev
```

You should see:
```
▲ Next.js 16.2.0
- Local: http://localhost:3000
```

### Step 5: Open Browser
- http://localhost:3000 (Frontend)
- http://localhost:8000/docs (API Docs)

## 🧪 Testing the API

### Option 1: Swagger UI (Easiest)
Visit http://localhost:8000/docs
- Click on endpoint
- Click "Try it out"
- Fill in parameters
- Click "Execute"

### Option 2: cURL
```bash
# Verify signature
curl -X POST http://localhost:8000/verify \
  -H "Content-Type: multipart/form-data" \
  -F "file=@signature.png" \
  -F "model_type=Baseline CNN" \
  -F "threshold=0.5"

# List models
curl http://localhost:8000/models/list

# Health check
curl http://localhost:8000/health
```

### Option 3: Frontend UI
Simply use the web interface!

## 💡 Pro Tips

1. **Hot Reload**
   - Frontend: Auto-refreshes on file change
   - Backend: Use `uvicorn backend.main:app --reload`

2. **Faster Inference**
   - Install GPU PyTorch for CUDA support
   - Use Baseline CNN for speed
   - Use Hybrid Transformer for accuracy

3. **Debugging**
   - Check browser console (F12) for frontend errors
   - Check terminal for backend logs
   - Use Swagger UI to test endpoints

4. **File Support**
   - Accepts: PNG, JPG, JPEG, BMP
   - Recommended size: 224×224px
   - Max supported: 10MB

5. **Threshold Tuning**
   - Lower threshold (0.3) = More forged detections
   - Higher threshold (0.7) = More genuine detections
   - Start at 0.5 (default)

## 📍 File Locations Reference

```
signature_verification/
│
├── backend/
│   ├── main.py ...................... FastAPI app (START HERE)
│   ├── models.py .................... Model loading logic
│   ├── inference.py ................. Prediction functions
│   ├── config.py .................... Config loader
│   └── requirements.txt ............. Python packages
│
├── frontend/
│   ├── src/app/
│   │   ├── layout.tsx ............... Sidebar + navbar
│   │   ├── page.tsx ................. Home page
│   │   ├── verification/page.tsx .... Verify page
│   │   ├── enrollment/page.tsx ...... Enrollment page
│   │   ├── models/page.tsx .......... Model info page
│   │   └── globals.css .............. Styles
│   ├── .env.local ................... API config
│   ├── package.json ................. NPM config
│   └── next.config.ts ............... Next.js config
│
├── start.bat ........................ Quick start (Windows)
├── start.ps1 ....................... PowerShell startup
├── QUICKSTART.md ................... Quick reference
├── SETUP_INSTRUCTIONS.md ........... Full guide
└── PROJECT_SUMMARY.md .............. Complete overview
```

## 🎨 UI Layout

```
┌─────────────────────────────────────────────────────────┐
│ SigVerify  🏠 Verify 📝 Enroll ℹ️ Models  [User Icon]   │ ← Top Navbar
├─────────────────────────────────────────────────────────┤
│ │ SigVerify  │  Welcome to SigVerify                     │
│ │ Signature  │                                           │
│ │ Auth      │  Quick Verification         User Enrollment│
│ │           │  ┌────────────────────┐    ┌─────────────┐│
│ │ 🏠         │  │ Upload signature   │    │ Enroll new  ││
│ │ ✓          │  │ Select model       │    │ Verify      ││
│ │ 📝         │  │ Get results        │    │ Manage      ││
│ │ ℹ️         │  └────────────────────┘    └─────────────┘│
│ │            │                                           │
│ │            │  [More content...]                       │
│ │ ← →        │                                           │
├─────────────────────────────────────────────────────────┤
← Sidebar (toggles) →    ← Main Content Area →
```

## ⚠️ Troubleshooting

### Error: "ModuleNotFoundError: No module named 'backend'"
**Fix**: Run from both `src` directory:
```bash
export PYTHONPATH="${PYTHONPATH}:path/to/signature_verification"
python -m backend.main
```

### Error: "Cannot connect to http://localhost:8000"
**Fix**: Makes sure backend is running
```bash
# Check if backend is running
curl http://localhost:8000/health
```

### Error: "Port 8000 already in use"
**Fix**: Kill process on port 8000
```bash
# macOS/Linux
lsof -i :8000 | grep LISTEN | awk '{print $2}' | xargs kill -9

# Windows PowerShell
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

### Error: Models fail to load
**Fix**: Check checkpoint files exist
```bash
ls experiments/checkpoints/baseline/
# Should see: best_model.pt or checkpoint_epoch_*.pt
```

### Error: CORS "has been blocked by CORS policy"
**Fix**: Check frontend .env.local
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## 📚 Documentation

**Start with:**
1. This file (GETTING_STARTED.md)
2. QUICKSTART.md
3. SETUP_INSTRUCTIONS.md
4. http://localhost:8000/docs (when running)

## ✨ Features Summary

| Feature | Location | How to Use |
|---------|----------|-----------|
| Verify Signature | `/verification` | Upload image, select model, get result |
| Enroll User | `/enrollment` | Enter ID, upload signature |
| View Models | `/models` | Browse model details & compare |
| API Testing | `/docs` | Interactive Swagger UI |
| Home | `/` | Overview & getting started |

## 🎓 Model Guide

**Baseline CNN** ⚡
- Fastest speed
- Simplest architecture
- Good for demos

**Hybrid RNN** 🔄
- Balanced approach
- Captures temporal patterns
- Recommended for most use

**Hybrid Transformer** 🤖
- Best accuracy
- Most complex
- Slowest inference

**Siamese Network** 🔗
- User enrollment focused
- Embedding-based
- Good for 1:1 comparison

## 🚀 Next Steps

1. **✅ Setup** - Follow setup instructions above
2. **✅ Run** - Start both backend and frontend
3. **✅ Test** - Upload a test signature
4. **✅ Explore** - Try different models and thresholds
5. **✅ Customize** - Adjust colors/settings as needed

## 🆘 Still Stuck?

1. Check terminal output for error messages
2. Look at browser console (F12)
3. Visit http://localhost:8000/docs for API details
4. Read SETUP_INSTRUCTIONS.md for comprehensive guide

---

**You're ready to go! Enjoy SigVerify!** 🎉✍️
