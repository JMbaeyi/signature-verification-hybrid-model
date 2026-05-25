# SigVerify - Signature Verification System

A modern, professional signature verification system built with Next.js frontend and FastAPI backend, powered by deep learning models.

## System Architecture

### Backend (FastAPI)
- REST API for signature verification
- Supports multiple deep learning models
- User enrollment and verification
- Model information and comparison

### Frontend (Next.js + React)
- Clean, minimalist SaaS-style interface
- Blue color theme with white background
- Responsive design (1440×1024 desktop optimized)
- Sidebar navigation and top navbar
- Three main sections: Verification, Enrollment, Model Info

## Quick Start

### Prerequisites
- Python 3.8+
- Node.js 16+
- npm or yarn
- PyTorch with CUDA (optional for GPU support)

### Backend Setup

1. **Install Backend Dependencies**
```bash
cd signature_verification/backend
pip install -r requirements.txt
```

2. **Set Python Path (Optional)**
If you encounter import issues, ensure the `src` directory is in your Python path:
```bash
export PYTHONPATH="${PYTHONPATH}:path/to/signature_verification"
```

3. **Run Backend Server**
```bash
cd signature_verification/backend
python main.py
```

The API will be available at `http://localhost:8000`

**API Documentation:**
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Frontend Setup

1. **Install Frontend Dependencies**
```bash
cd signature_verification/frontend
npm install
```

2. **Configure API URL**
Edit `.env.local` and set:
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

3. **Run Development Server**
```bash
npm run dev
```

The frontend will be available at `http://localhost:3000`

## API Endpoints

### Health
- `GET /health` - Health check

### Models
- `GET /models/list` - Get available models
- `GET /models/{model_type}` - Get model details

### Verification
- `POST /verify` - Verify a signature
  - Parameters: `file`, `model_type`, `threshold`
  - Returns: `{is_genuine, confidence, status, threshold}`

### Enrollment
- `POST /enroll` - Enroll a user signature
  - Parameters: `user_id`, `file`, `model_type`
  - Returns: `{success, message, embedding}`

- `GET /enroll/{user_id}` - Get enrollment status
  - Returns: `{user_id, is_enrolled, enrollment_date}`

- `POST /verify-against-enrollment` - Verify against enrolled signature
  - Parameters: `user_id`, `file`, `threshold`
  - Returns: `{is_genuine, confidence, status, similarity}`

- `GET /enrollments` - List all enrollments
  - Returns: `{enrollments, count}`

- `DELETE /enroll/{user_id}` - Delete enrollment
  - Returns: `{success, message}`

## Frontend Pages

### Home (`/`)
- Overview of features
- Quick action cards
- Available models showcase
- Key features highlight

### Verification (`/verification`)
- Model selection
- Threshold adjustment
- Image upload
- Real-time confidence gauge
- Detailed results with confidence score

### Enrollment (`/enrollment`)
- Three tabs:
  - **Enroll New User**: Register new signatures
  - **Verify Against Enrollment**: Compare signatures against enrolled users
  - **Manage Enrollments**: View and delete enrolled users

### Model Info (`/models`)
- Detailed model information
- Specifications for each model
- Pros/cons analysis
- Performance comparison table
- Selectable model details panel

## Design Features

### UI/UX
- **Color Scheme**: Blue primary (#2563EB) with white background
- **Typography**: Professional sans-serif fonts
- **Components**: Cards, progress bars, sliders, buttons
- **Navigation**: Left sidebar + top navbar
- **Responsiveness**: Mobile-friendly responsive design

### SaaS-style Design Elements
- Clean card-based layout
- Minimalist color palette
- Icon-rich interface
- Smooth transitions and hover effects
- Progress indicators
- Status badges

## Models

1. **Baseline CNN**
   - Simple CNN architecture
   - Fastest inference
   - Good for real-time applications

2. **Hybrid RNN**
   - CNN + RNN combination
   - Captures temporal patterns
   - Balanced accuracy and speed

3. **Hybrid Transformer**
   - CNN + Transformer with attention
   - Highest accuracy
   - State-of-the-art performance

4. **Siamese Network**
   - Specialized for enrollment-based verification
   - Optimal for user-to-user comparison
   - Interpretable embeddings

## File Structure

```
signature_verification/
├── backend/
│   ├── main.py              # FastAPI app
│   ├── models.py            # Model loading
│   ├── inference.py         # Inference logic
│   ├── config.py            # Configuration
│   └── requirements.txt      # Python dependencies
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx           # Main layout with sidebar
│   │   │   ├── page.tsx             # Home page
│   │   │   ├── verification/        # Verification page
│   │   │   ├── enrollment/          # Enrollment pages
│   │   │   ├── models/              # Model info page
│   │   │   └── globals.css
│   │   └── public/
│   ├── .env.local            # API configuration
│   ├── package.json
│   └── tsconfig.json
```

## Development

### Backend Development
```bash
# Run in debug mode
python main.py

# Run with hot reload (using uvicorn directly)
uvicorn backend.main:app --reload
```

### Frontend Development
```bash
# Run with hot reload
npm run dev

# Build for production
npm run build

# Start production server
npm start

# Linting
npm run lint
```

## Docker Deployment (Optional)

### Build Backend Image
```bash
cd signature_verification
docker build -t sigverify-backend -f backend/Dockerfile .
docker run -p 8000:8000 sigverify-backend
```

### Build Frontend Image
```bash
cd signature_verification/frontend
docker build -t sigverify-frontend .
docker run -p 3000:3000 sigverify-frontend
```

## Environment Variables

### Frontend (.env.local)
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### Backend
No additional configuration needed for local development.

## Troubleshooting

### CORS Issues
If you see CORS errors, ensure:
- Backend is running on `http://localhost:8000`
- Frontend has correct `NEXT_PUBLIC_API_URL` set
- Backend has CORS middleware enabled (already included)

### Model Loading Issues
If models fail to load:
- Ensure checkpoint files exist in `experiments/checkpoints/`
- Check file permissions
- Verify model names match (case-sensitive)

### Port Already in Use
- Backend: `lsof -i :8000` then `kill -9 <PID>`
- Frontend: `lsof -i :3000` then `kill -9 <PID>`

## Performance Tips

1. **GPU Acceleration**: Install CUDA-enabled PyTorch for faster inference
2. **Caching**: Frontend caches model list and details
3. **Image Optimization**: Frontend pre-processes images before upload
4. **Model Selection**: Use Baseline CNN for speed, Hybrid Transformer for accuracy

## Security Considerations

1. **Input Validation**: All file uploads validated on backend
2. **CORS**: Configured for localhost development
3. **File Size**: Implement file size limits in production
4. **Authentication**: Add user authentication for production deployment

## Future Enhancements

- [ ] User authentication system
- [ ] Database integration for persistent enrollment storage
- [ ] Batch processing capabilities
- [ ] Advanced explainability (Grad-CAM visualization)
- [ ] Performance metrics dashboard
- [ ] Model comparison and A/B testing
- [ ] Real-time signature capture (stylus input)
- [ ] Export/import enrollment data

## Support

For issues or questions, refer to the main project README.md

## License

See main project LICENSE file

---

**Created**: 2026
**Last Updated**: March 2026
