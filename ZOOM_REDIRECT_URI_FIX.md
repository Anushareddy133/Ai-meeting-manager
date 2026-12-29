# Zoom Redirect URI Issue - Quick Fix

## Understanding URL Encoding

When you see a URL like this:
```
https://zoom.us/oauth/authorize?redirect_uri=http%3A%2F%2Flocalhost%3A8000%2Fapi%2Fcalendar%2Fzoom%2Fcallback
```

The `http%3A%2F%2F...` is **correct URL encoding**. This is how URLs work:
- `%3A` = `:`
- `%2F` = `/`

**This encoding is REQUIRED and CORRECT** for query parameters in URLs.

## The Real Issue

The redirect URI in your **Zoom app settings** must match the **plain format** (not encoded) in your environment variable:

### In your `.env` file:
```bash
ZOOM_REDIRECT_URI=http://localhost:8000/api/calendar/zoom/callback
```

### In Zoom Marketplace App Settings:
The redirect URI field should contain:
```
http://localhost:8000/api/calendar/zoom/callback
```

**NOT** the encoded version. Zoom will handle the encoding automatically.

## Verification Steps

1. **Check your `.env` file**:
   ```bash
   # Should be plain format
   ZOOM_REDIRECT_URI=http://localhost:8000/api/calendar/zoom/callback
   ```

2. **Check Zoom App Settings**:
   - Go to https://marketplace.zoom.us/
   - Navigate to your app
   - Go to **App Credentials** or **OAuth Settings**
   - Find **Redirect URI** field
   - It should be: `http://localhost:8000/api/calendar/zoom/callback`
   - **NOT**: `http%3A%2F%2Flocalhost%3A8000%2Fapi%2Fcalendar%2Fzoom%2Fcallback`

3. **Common Mistakes**:
   - ❌ Trailing slash: `http://localhost:8000/api/calendar/zoom/callback/`
   - ❌ Using 127.0.0.1 instead of localhost
   - ❌ Using https instead of http for local development
   - ❌ Extra spaces or characters
   - ✅ Correct: `http://localhost:8000/api/calendar/zoom/callback`

## How It Works

1. Your `.env` has: `ZOOM_REDIRECT_URI=http://localhost:8000/api/calendar/zoom/callback`
2. The code reads this value
3. When building the OAuth URL, it gets URL-encoded automatically: `http%3A%2F%2F...`
4. This encoded version is sent to Zoom
5. Zoom compares it to the redirect URI in your app settings (which should be the plain format)
6. If they match (after Zoom's internal encoding), authorization proceeds

## If Still Not Working

1. **Double-check exact match**:
   - Copy the redirect URI from your `.env` file
   - Paste it exactly into Zoom app settings
   - No extra spaces, no trailing slashes

2. **Restart your server** after changing `.env`:
   ```bash
   # Stop server (Ctrl+C)
   # Start again
   python run.py
   ```

3. **Clear browser cache** and try again

4. **Check server logs** for the actual redirect URI being used:
   ```
   DEBUG - Generated Zoom OAuth URL with redirect_uri: http://localhost:8000/api/calendar/zoom/callback
   ```

## Summary

- ✅ URL encoding in the OAuth URL is **correct and required**
- ✅ Your `.env` file should have the **plain format**
- ✅ Zoom app settings should have the **plain format**
- ✅ The code automatically encodes it when building the URL
- ❌ Don't manually encode it in your `.env` or Zoom settings

