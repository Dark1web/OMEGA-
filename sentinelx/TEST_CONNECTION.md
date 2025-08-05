# 🧪 Test SentinelX Backend Connection

## Quick Connection Test

Follow these steps to test your backend integration:

### 1. Start Your Backend

```bash
cd sentinelx/backend
python -m app.main
```

You should see:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete
```

### 2. Test Backend Health

Open a new terminal and run:

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "timestamp": "2024-01-20T10:30:00Z",
  "version": "1.0.0",
  "components": {
    "database": "healthy",
    "cache": "healthy"
  }
}
```

### 3. Test API Documentation

Visit: http://localhost:8000/docs

You should see the FastAPI interactive documentation with all your endpoints.

### 4. Start Frontend

```bash
cd sentinelx/frontend
npm run dev
```

### 5. Check Browser Console

Open your browser console (F12) and look for:

✅ **Success Messages:**
- "Backend connection successful"
- "Supabase Configuration: { hasValidCredentials: true }"
- "WebSocket connected"

❌ **Error Messages to Fix:**
- "Backend connection failed" → Check if backend is running
- "Running in DEMO MODE" → Set up Supabase credentials
- "WebSocket error" → Check backend WebSocket endpoint

### 6. Test Authentication

#### Option A: Use Demo Credentials
- Email: `demo@sentinelx.com`
- Password: `demo123`

#### Option B: Create Real Account
1. Go to Register page
2. Fill in your details
3. Submit form
4. Check backend logs for user creation

### 7. Test Dashboard Data

With backend connected, your dashboard should show:

- **Real metrics** from `/api/v1/dashboard/metrics`
- **Live WebSocket status** (green dot = connected)
- **Auto-refresh** every 30 seconds
- **Loading states** when fetching data

## 🔧 Configuration Files Needed

### Frontend `.env`:
```env
VITE_SUPABASE_URL=https://your-project-id.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-key
VITE_API_URL=http://localhost:8000
```

### Backend `.env`:
```env
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_SERVICE_KEY=sbp_19c37a58c2b647b84fc85c0bd496a1d66f737712
SUPABASE_ANON_KEY=your-anon-key
JWT_SECRET_KEY=your-secure-secret-key
```

## 🚨 Troubleshooting

### Backend Won't Start
```bash
# Check Python version
python --version  # Should be 3.8+

# Install dependencies
pip install -r requirements.txt

# Check port availability
lsof -i :8000
```

### Frontend Can't Connect
1. Verify backend is running on port 8000
2. Check CORS settings in backend
3. Ensure `VITE_API_URL=http://localhost:8000` in frontend .env

### Authentication Fails
1. Check backend logs for errors
2. Verify Supabase credentials
3. Ensure JWT_SECRET_KEY is set in backend

### WebSocket Issues
1. Check browser console for connection errors
2. Verify WebSocket endpoint in backend
3. Test with: `ws://localhost:8000/ws/test-client`

## 📊 Expected Results

### Working Setup:
- ✅ Backend health check returns 200
- ✅ Frontend connects to backend API
- ✅ Dashboard shows real data
- ✅ Authentication works
- ✅ WebSocket connection established

### Demo Mode (Fallback):
- ⚠️ Backend not connected
- ⚠️ Using mock data
- ⚠️ Demo credentials only
- ⚠️ Limited functionality

## 🎯 Next Steps

Once everything is working:

1. **Set up real Supabase credentials**
2. **Configure production environment**
3. **Test all features thoroughly**
4. **Deploy to production**

---

**Need help?** Check the detailed setup guides:
- `BACKEND_SETUP.md` - Backend integration guide
- `SUPABASE_CONFIG.md` - Supabase configuration
- Browser console for detailed error messages