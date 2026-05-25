# SigVerify - Signature Verification System

A production-ready signature verification system with a modern **React/Next.js frontend** and **FastAPI backend** powered by deep learning.

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Node.js 16+
- npm or yarn

### Setup & Run

**Option 1: Windows Startup Script (Recommended)**
```bash
cd signature_verification
.\start.ps1
```

**Option 2: Manual Setup**

Terminal 1 - Backend:
```bash
cd signature_verification/backend
pip install -r requirements.txt
python main.py
```

Terminal 2 - Frontend:
```bash
cd signature_verification/frontend
npm install
npm run dev
```

Then open your browser:
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

## 📋 Project Structure

```
signature_verification/
├── backend/                    # FastAPI REST API
│   ├── main.py               # Main application
│   ├── models.py             # Model loading
│   ├── inference.py          # Inference logic
│   ├── config.py             # Configuration
│   ├── requirements.txt       # Python dependencies
│   └── __init__.py
│
├── frontend/                   # Next.js React App
│   ├── src/app/
│   │   ├── page.tsx          # Home page
│   │   ├── layout.tsx        # Main layout with sidebar
│   │   ├── verification/     # Verification feature
│   │   ├── enrollment/       # Enrollment feature
│   │   ├── models/           # Model information
│   │   └── globals.css       # Global styles
│   ├── package.json
│   ├── tsconfig.json
│   ├── .env.local            # API configuration
│   └── next.config.ts
│
├── configs/                    # Model configurations (YAML)
├── src/                        # Source code for ML models
├── data/                       # Dataset files
├── experiments/                # Model checkpoints
│   └── checkpoints/
│       ├── baseline/
│       ├── hybrid_rnn/
│       ├── hybrid_transformer/
│       └── siamese/
│
├── LICENSE                     # Project license
├── start.ps1                  # Windows startup script
├── start.bat                  # Windows batch startup
├── GETTING_STARTED.md         # Quick start guide
├── QUICKSTART.md             # Reference guide
├── SETUP_INSTRUCTIONS.md     # Detailed setup
└── PROJECT_SUMMARY.md        # Complete overview
```

## 🎨 Features

### Frontend (http://localhost:3000)
- **Home Page**: Overview of features and available models
- **Verification Page**: Upload signatures and verify authenticity
- **Enrollment Page**: Manage user enrollments
- **Model Info Page**: Compare models and view specifications

**Design:**
- Minimalist SaaS-style interface
- Blue primary color with white background
- Left sidebar navigation
- Top navigation bar
- Fully responsive design

### Backend (http://localhost:8000)
- **REST API** with CORS enabled
- **Swagger UI** at `/docs`
- **ReDoc** at `/redoc`
- Multiple model support
- User enrollment management
- Real-time inference

## 🔌 API Endpoints

### Verification
```
POST /verify
  - file: Image file
  - model_type: "Baseline CNN" | "Hybrid RNN" | "Hybrid Transformer" | "Siamese Network"
  - threshold: 0.0-1.0
  - Returns: {is_genuine, confidence, status, threshold}
```

### Enrollment
```
POST /enroll
  - user_id: string
  - file: Image file
  - model_type: string
  - Returns: {success, message, embedding}

GET /enroll/{user_id}
  - Returns: {user_id, is_enrolled, enrollment_date}

POST /verify-against-enrollment
  - user_id: string
  - file: Image file
  - threshold: 0.0-1.0
  - Returns: {is_genuine, confidence, similarity, status}

DELETE /enroll/{user_id}
  - Returns: {success, message}
```

### Models
```
GET /models/list
  - Returns: {models: [...], count: number}

GET /models/{model_type}
  - Returns: {name, description, input_size, architecture, default_threshold, supported_formats}
```

## 🤖 Available Models

1. **Baseline CNN** ⚡
   - Fast inference
   - Simple architecture
   - Good for real-time applications

2. **Hybrid RNN** 🔄
   - Balanced accuracy/speed
   - Captures temporal patterns
   - Recommended for general use

3. **Hybrid Transformer** 🤖
   - Highest accuracy
   - State-of-the-art performance
   - Complex architecture

4. **Siamese Network** 🔗
   - Optimized for user enrollment
   - Embedding-based comparison
   - Good for 1:1 signature comparison

## ⚙️ Configuration

### Frontend
Edit `frontend/.env.local`:
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

For production, change to your backend URL.

### Backend
Models are loaded from `experiments/checkpoints/`. Ensure checkpoint files exist:
```
experiments/checkpoints/
├── baseline/best_model.pt
├── hybrid_rnn/best_model.pt
├── hybrid_transformer/best_model.pt
└── siamese/best_model.pt
```

## 🐛 Troubleshooting

### ModuleNotFoundError
```bash
# Ensure you're in the correct directory
cd signature_verification/backend
python main.py
```

### CORS Error
- Check `frontend/.env.local` has correct API URL
- Ensure backend is running on `http://localhost:8000`
- Refresh browser

### Port Already in Use
```bash
# Kill process on port 8000
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

### Models Won't Load
- Verify `experiments/checkpoints/` contains model files
- Check file permissions
- Ensure model names are correct (case-sensitive)

## 📚 Documentation

- **GETTING_STARTED.md** - Visual quick start guide
- **QUICKSTART.md** - Quick reference and tips
- **SETUP_INSTRUCTIONS.md** - Detailed setup instructions
- **PROJECT_SUMMARY.md** - Complete project overview

## 🎓 Next Steps

1. Start the system using `start.ps1` or manually
2. Open http://localhost:3000 in your browser
3. Test verification with a signature image
4. Try user enrollment and verification
5. Explore model information pages

## 📧 Support

For detailed information, refer to the documentation files in the project directory.

---

**Created**: 2026
**Framework**: Next.js 16 + FastAPI
**Language**: TypeScript, Python
