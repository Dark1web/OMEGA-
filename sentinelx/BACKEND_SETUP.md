# SentinelX Backend Integration Guide

## 🚀 Quick Setup

Your SentinelX frontend is now configured to connect with the FastAPI backend. Follow these steps to get everything working:

### 1. Start the Backend Server

```bash
cd sentinelx/backend
pip install -r requirements.txt
python -m app.main
```

The backend should start at `http://localhost:8000`

### 2. Verify Backend Connection

Open your browser console when the frontend loads. You should see:
- ✅ "Backend connection successful" 
- ✅ WebSocket connection status
- ✅ Dashboard data loading

### 3. Environment Variables

Make sure your `.env` file in `sentinelx/frontend/` includes:

```env
VITE_API_URL=http://localhost:8000
VITE_SUPABASE_URL=https://your-project-id.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-key
```

## 🔧 What's Connected

### ✅ Dashboard Metrics
- **Frontend**: Uses `useDashboardStore` for real-time metrics
- **Backend**: `/api/v1/dashboard/metrics` endpoint
- **Features**: Auto-refresh, WebSocket updates, error handling

### ✅ Alerts System
- **Frontend**: Updated `useAppStore` with backend integration
- **Backend**: `/api/v1/alerts/*` endpoints
- **Features**: CRUD operations, real-time updates, geolocation

### ✅ Reports System
- **Frontend**: Community reports integration
- **Backend**: `/api/v1/reports/*` endpoints
- **Features**: Verification, media uploads, location tracking

### ✅ Real-time Updates
- **WebSocket**: `/ws/{client_id}` endpoint
- **Features**: Live alerts, metrics updates, system notifications

## 🛠️ API Endpoints Available

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Backend health check |
| `/api/v1/dashboard/metrics` | GET | Dashboard statistics |
| `/api/v1/alerts` | GET/POST | Alert management |
| `/api/v1/reports` | GET/POST | Community reports |
| `/api/v1/weather/current` | GET | Weather data |
| `/api/v1/ml/predict-disaster` | POST | ML predictions |
| `/api/v1/notifications/send` | POST | Send notifications |

## 🔍 Testing Backend Connection

The frontend includes automatic backend testing:

1. **Health Check**: Tests basic connectivity
2. **API Test**: Verifies endpoint responses
3. **WebSocket Test**: Checks real-time connection

Check browser console for test results.

## 🚨 Troubleshooting

### Backend Not Starting?
```bash
# Check if port 8000 is in use
lsof -i :8000

# Kill existing process
kill -9 $(lsof -t -i:8000)

# Restart backend
cd sentinelx/backend
python -m app.main
```

### CORS Issues?
The backend is configured for frontend at `http://localhost:3000`. If using different port:

```python
# In backend/app/main.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # Add your port
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### Database Connection Issues?
Check your database configuration in `backend/app/core/config.py`:

```python
DATABASE_URL = "your-database-url"
SUPABASE_URL = "your-supabase-url"
SUPABASE_KEY = "your-supabase-key"
```

## 📊 Expected Dashboard Data

With backend connected, you should see:

- **Real metrics** instead of demo data
- **Live updates** via WebSocket
- **Error handling** with retry mechanisms
- **Loading states** during data fetching

## 🔄 Development Workflow

1. **Start Backend**: `python -m app.main`
2. **Start Frontend**: `npm run dev`
3. **Check Console**: Verify connection status
4. **Test Features**: Create alerts, reports, etc.
5. **Monitor Logs**: Check both frontend console and backend logs

## 🌐 Production Deployment

For production, update the API URL:

```env
VITE_API_URL=https://your-backend-domain.com
```

And ensure CORS is configured for your production domain in the backend.

---

**Need Help?** Check the browser console for detailed error messages and connection status.