# SentinelX Frontend Setup Guide

## Authentication Issue Fix

The "Login Failed" error occurs because the application is running in demo mode without proper Supabase credentials. Follow these steps to fix it:

### 1. Create Supabase Project

1. Go to [Supabase](https://supabase.com) and create a new project
2. Note down your project URL and anon key from the project settings

### 2. Configure Environment Variables

Create a `.env` file in the `sentinelx/frontend` directory:

```env
VITE_SUPABASE_URL=https://your-project-id.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-key
VITE_API_URL=http://localhost:8000
```

Replace `your-project-id` and `your-anon-key` with your actual Supabase credentials.

### 3. Set Up Database Schema

Run the SQL schema from `sentinelx/config/supabase_schema.sql` in your Supabase SQL editor.

### 4. Demo Mode (Temporary Solution)

If you want to test the app without setting up Supabase:

**Login Credentials:**
- Email: `demo@sentinelx.com`
- Password: `demo123`

**Note:** Demo mode has limited functionality and is only for testing purposes.

### 5. Restart Development Server

After creating the `.env` file:

```bash
cd sentinelx/frontend
npm run dev
```

### 6. Verify Configuration

Check the browser console for these messages:
- ✅ "Supabase Configuration: { hasValidCredentials: true }" - Good
- ⚠️ "Running in DEMO MODE" - Needs setup

## Troubleshooting

### Still getting "Login Failed"?

1. **Check environment variables**: Ensure `.env` file exists and has correct values
2. **Restart dev server**: Stop and restart `npm run dev`
3. **Clear browser cache**: Hard refresh (Ctrl+F5)
4. **Check console errors**: Look for Supabase connection errors

### Demo Mode vs Production

- **Demo Mode**: Uses mock data, limited functionality
- **Production**: Full Supabase integration, real authentication

## Next Steps

1. Set up your Supabase project
2. Configure environment variables
3. Import the database schema
4. Test authentication with real credentials

For more help, check the main README.md file. 