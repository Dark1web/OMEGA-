# Backend Supabase Configuration

## 🔧 Environment Setup

Create a `.env` file in `sentinelx/backend/` with your Supabase credentials:

```env
# Supabase Configuration
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_SERVICE_KEY=sbp_19c37a58c2b647b84fc85c0bd496a1d66f737712
SUPABASE_ANON_KEY=your-anon-key-from-dashboard

# Required for JWT
JWT_SECRET_KEY=your-secure-jwt-secret-key

# MySQL (if using)
MYSQL_HOST=localhost
MYSQL_USER=root
MYSQL_PASSWORD=your-password
MYSQL_DATABASE=sentinelx
```

## 🚀 Quick Start

1. **Get your Supabase Project URL**:
   - Go to Supabase Dashboard → Settings → API
   - Copy the "Project URL" (e.g., `https://abcdefgh.supabase.co`)

2. **Get your Anon Key**:
   - In the same API settings page
   - Copy the "anon public" key (starts with `eyJ...`)

3. **Create .env file**:
   ```bash
   cd sentinelx/backend
   cp .env.example .env  # If example exists
   # Or create new .env file with the content above
   ```

4. **Update with your values**:
   ```env
   SUPABASE_URL=https://your-actual-project-id.supabase.co
   SUPABASE_SERVICE_KEY=sbp_19c37a58c2b647b84fc85c0bd496a1d66f737712
   SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
   ```

## 🧪 Test Backend Configuration

```bash
cd sentinelx/backend
python -c "
from app.core.config import settings
print(f'✅ Supabase URL: {settings.SUPABASE_URL}')
print(f'✅ Service Key: {settings.SUPABASE_SERVICE_KEY[:20]}...')
print('Backend configuration loaded successfully!')
"
```

## 🔄 Integration Points

Your backend is already configured to use Supabase for:

1. **Authentication**: User login/signup via Supabase Auth
2. **Database**: Real-time data storage and retrieval
3. **Real-time**: WebSocket updates through Supabase subscriptions
4. **File Storage**: Media uploads (if configured)

## 📋 What You Need

To complete the setup, get these from your Supabase dashboard:

- [ ] **Project URL** (Settings → API → Project URL)
- [ ] **Anon Key** (Settings → API → anon public key)
- [ ] **Database Password** (if using direct PostgreSQL connection)

## 🔗 Frontend Connection

Your frontend `.env` should have:

```env
VITE_SUPABASE_URL=https://your-project-id.supabase.co
VITE_SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
VITE_API_URL=http://localhost:8000
```

## ✅ Verification

Once configured, your backend will:
- Connect to Supabase on startup
- Handle authentication requests
- Sync data between MySQL and Supabase
- Provide real-time updates to frontend

Check the backend logs for successful Supabase connection when starting the server.