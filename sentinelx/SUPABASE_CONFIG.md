# Supabase Configuration Guide

## 🔑 Your Supabase Credentials

You have provided the service role key: `sbp_19c37a58c2b647b84fc85c0bd496a1d66f737712`

## ⚠️ Important Security Notes

1. **Service Role Key**: This is a powerful key that should ONLY be used in your backend server, never in frontend code
2. **Frontend Keys**: You need the "anon" (public) key for frontend authentication
3. **Environment Variables**: Store sensitive keys in environment files, not in code

## 🛠️ Setup Instructions

### 1. Get Your Supabase Project URL and Keys

Go to your Supabase project dashboard → Settings → API:

- **Project URL**: `https://your-project-id.supabase.co`
- **Anon Key**: `eyJ...` (public key for frontend)
- **Service Role Key**: `sbp_19c37a58c2b647b84fc85c0bd496a1d66f737712` (private key for backend)

### 2. Frontend Configuration

Create `sentinelx/frontend/.env`:

```env
# Frontend Environment Variables
VITE_SUPABASE_URL=https://your-project-id.supabase.co
VITE_SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...  # Your anon key here
VITE_API_URL=http://localhost:8000
```

### 3. Backend Configuration

Update `sentinelx/backend/.env` or your backend config:

```env
# Backend Environment Variables
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_SERVICE_ROLE_KEY=sbp_19c37a58c2b647b84fc85c0bd496a1d66f737712
SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...  # Your anon key here

# Database
DATABASE_URL=postgresql://postgres:[YOUR-PASSWORD]@db.your-project-id.supabase.co:5432/postgres

# Other configs...
```

## 🔧 Backend Integration

Update your backend's Supabase configuration in `sentinelx/backend/app/core/config.py`:

```python
from pydantic import BaseSettings

class Settings(BaseSettings):
    # Supabase Configuration
    SUPABASE_URL: str = "https://your-project-id.supabase.co"
    SUPABASE_SERVICE_ROLE_KEY: str = "sbp_19c37a58c2b647b84fc85c0bd496a1d66f737712"
    SUPABASE_ANON_KEY: str = "your-anon-key-here"
    
    # Database
    DATABASE_URL: str = "postgresql://postgres:[PASSWORD]@db.your-project-id.supabase.co:5432/postgres"
    
    class Config:
        env_file = ".env"
```

## 🗄️ Database Schema Setup

Run the schema from `sentinelx/config/supabase_schema.sql` in your Supabase SQL editor:

1. Go to Supabase Dashboard → SQL Editor
2. Copy and paste the schema from `sentinelx/config/supabase_schema.sql`
3. Execute the SQL to create tables and RLS policies

## 🧪 Testing the Configuration

### Frontend Test:
```bash
cd sentinelx/frontend
npm run dev
```

Check browser console for:
- ✅ "Supabase Configuration: { hasValidCredentials: true }"
- ❌ "Running in DEMO MODE" should NOT appear

### Backend Test:
```bash
cd sentinelx/backend
python -c "
from app.core.config import settings
from supabase import create_client
client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)
print('✅ Supabase connection successful')
print(f'Project: {settings.SUPABASE_URL}')
"
```

## 🔐 Authentication Flow

With proper Supabase configuration:

1. **Frontend**: Uses anon key for user authentication
2. **Backend**: Uses service role key for admin operations
3. **Database**: RLS policies protect user data
4. **Real-time**: WebSocket updates work automatically

## 📋 Next Steps

1. **Get your anon key** from Supabase dashboard
2. **Create .env files** with proper credentials
3. **Update backend config** with service role key
4. **Run database schema** to create tables
5. **Test authentication** with real credentials

## 🚨 Security Checklist

- [ ] Service role key is ONLY in backend environment
- [ ] Anon key is used in frontend
- [ ] .env files are in .gitignore
- [ ] RLS policies are enabled on all tables
- [ ] Database passwords are secure

## 🆘 Troubleshooting

### "Invalid API Key" Error:
- Check if you're using the correct key type (anon vs service role)
- Verify the key hasn't been regenerated in Supabase

### "CORS Error":
- Ensure your domain is added to Supabase → Authentication → URL Configuration

### "Database Connection Failed":
- Check DATABASE_URL format
- Verify database password
- Ensure database is not paused

---

**Need your anon key?** Go to Supabase Dashboard → Settings → API → Copy the "anon public" key.