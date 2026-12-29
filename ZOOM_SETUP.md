# Zoom Integration Setup Guide

This guide will walk you through setting up Zoom OAuth integration for the AI Meeting Manager platform. Once configured, organizers and admins can connect their Zoom accounts to automatically sync meetings and recordings.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Step 1: Create Zoom OAuth App](#step-1-create-zoom-oauth-app)
- [Step 2: Configure Environment Variables](#step-2-configure-environment-variables)
- [Step 3: Verify Database Schema](#step-3-verify-database-schema)
- [Step 4: Test the Integration](#step-4-test-the-integration)
- [Step 5: Using Zoom Integration](#step-5-using-zoom-integration)
- [API Endpoints](#api-endpoints)
- [Troubleshooting](#troubleshooting)
- [Future Enhancements](#future-enhancements)

## Prerequisites

- A Zoom account (free or paid)
- Access to Zoom Marketplace (https://marketplace.zoom.us/)
- Backend server running
- Database initialized with `zoom_tokens` table

## Step 1: Create Zoom OAuth App

### 1.1 Access Zoom Marketplace

1. Go to [Zoom Marketplace](https://marketplace.zoom.us/)
2. Sign in with your Zoom account
3. Navigate to **Develop** → **Build App**

### 1.2 Create OAuth App

1. Click **"Create"** or **"Build App"**
2. Select **"OAuth"** as the app type
3. Fill in the required information:
   - **App Name**: `AI Meeting Manager` (or your preferred name)
   - **Company Name**: Your company name
   - **Developer Contact Information**: Your email address
   - **App Description**: Brief description of your app

### 1.3 Configure OAuth Settings

1. **App Type**: Choose **"OAuth"** (or **"Server-to-Server OAuth"** if available)
2. **Redirect URL for OAuth**: 
   - **Development**: `http://localhost:8000/api/calendar/zoom/callback`
   - **Production**: `https://your-domain.com/api/calendar/zoom/callback`
   
   ⚠️ **Important**: The redirect URI must match exactly, including:
   - Protocol (http/https)
   - Domain
   - Port number (if applicable)
   - Path (`/api/calendar/zoom/callback`)

### 1.4 Add Required Scopes

Navigate to the **Scopes** section and add the following permissions:

- ✅ `meeting:read` - Read user's meetings
- ✅ `recording:read` - Read meeting recordings  
- ✅ `user:read` - Read user information

**Optional scopes** (for future features):
- `meeting:write` - Create meetings
- `recording:write` - Manage recordings

### 1.5 Get Credentials

After creating the app, you'll be provided with:

- **Client ID** - Public identifier for your app
- **Client Secret** - Keep this secure and never expose it publicly

📝 **Save these credentials** - you'll need them in the next step.

## Step 2: Configure Environment Variables

Add the following environment variables to your backend `.env` file:

```bash
# Zoom OAuth Configuration
ZOOM_CLIENT_ID=your_zoom_client_id_here
ZOOM_CLIENT_SECRET=your_zoom_client_secret_here
ZOOM_REDIRECT_URI=http://localhost:8000/api/calendar/zoom/callback
```

### Environment Variables Explained

| Variable | Description | Example |
|----------|-------------|---------|
| `ZOOM_CLIENT_ID` | Your Zoom OAuth app's Client ID | `abc123xyz789` |
| `ZOOM_CLIENT_SECRET` | Your Zoom OAuth app's Client Secret | `secret_key_here` |
| `ZOOM_REDIRECT_URI` | OAuth callback URL (must match Zoom app settings) | `http://localhost:8000/api/calendar/zoom/callback` |

### Production Configuration

For production, update the redirect URI:

```bash
ZOOM_REDIRECT_URI=https://your-domain.com/api/calendar/zoom/callback
```

⚠️ **Security Note**: 
- Never commit `.env` files to version control
- Use environment variables or secrets management in production
- Rotate credentials if they're ever exposed

## Step 3: Verify Database Schema

The Zoom integration requires a `zoom_tokens` table to store OAuth tokens. This should be automatically created when you initialize the database.

### Verify Table Exists

You can verify the table exists by checking your database:

```bash
# Using SQLite
sqlite3 backend/ai_meeting_manager.db ".tables" | grep zoom
```

The `zoom_tokens` table should contain:
- `id` - Primary key
- `user_id` - Foreign key to users table
- `access_token` - Encrypted access token
- `refresh_token` - Encrypted refresh token
- `scope` - OAuth scopes granted
- `expires_at` - Token expiration timestamp
- `created_at` - Creation timestamp
- `updated_at` - Last update timestamp

## Step 4: Test the Integration

### 4.1 Start the Backend Server

```bash
cd backend
python run.py
```

Or using uvicorn directly:

```bash
cd backend
uvicorn app.main:app --reload
```

### 4.2 Test Connection Flow

1. **Log in** to the application as an **organizer** or **admin** user
   - Regular customers cannot connect Zoom accounts

2. **Navigate to Dashboard**
   - You should see a "Zoom Integration" card

3. **Click "Connect Zoom Account"**
   - This will redirect you to Zoom's authorization page
   - You'll see the scopes being requested

4. **Authorize the Application**
   - Click "Authorize" on Zoom's page
   - You'll be redirected back to your application

5. **Verify Connection Status**
   - The dashboard should now show "Connected" status
   - The expiration date should be displayed

### 4.3 Test API Endpoints

You can also test the integration using the API directly:

```bash
# Check connection status
curl -X GET "http://localhost:8000/api/calendar/zoom/status" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"

# Expected response:
# {
#   "success": true,
#   "status": {
#     "connected": true,
#     "expires_at": "2024-12-29T12:00:00"
#   }
# }
```

## Step 5: Using Zoom Integration

Once connected, the Zoom integration enables:

### Current Features

- ✅ **OAuth Connection** - Secure token-based authentication
- ✅ **Connection Status** - View connection status and expiration
- ✅ **Token Management** - Automatic token storage and refresh
- ✅ **Role-Based Access** - Only organizers and admins can connect

### How It Works

1. **Initial Connection**: User clicks "Connect Zoom Account" and authorizes the app
2. **Token Storage**: Access and refresh tokens are securely stored in the database
3. **Status Checking**: The system can check if a user's Zoom account is connected
4. **Token Refresh**: Tokens are automatically refreshed when they expire (future enhancement)

### Frontend Integration

The Zoom connection widget is available on the dashboard for organizers and admins:

- **Location**: Dashboard page (`/dashboard`)
- **Visibility**: Only shown to users with `organizer` or `admin` roles
- **Features**:
  - Connection status indicator
  - Connect/Reconnect button
  - Expiration date display

## API Endpoints

### GET `/api/calendar/zoom/connect`

Initiates the OAuth flow by returning the authorization URL.

**Authentication**: Required (JWT token)  
**Roles**: `organizer`, `admin`

**Response**:
```json
{
  "success": true,
  "auth_url": "https://zoom.us/oauth/authorize?response_type=code&client_id=..."
}
```

### GET `/api/calendar/zoom/callback`

Handles the OAuth callback from Zoom, exchanges the authorization code for tokens, and stores them.

**Query Parameters**:
- `code` (required) - Authorization code from Zoom
- `state` (optional) - State parameter for security

**Authentication**: Required (JWT token)  
**Roles**: `organizer`, `admin`

**Response**:
```json
{
  "success": true,
  "message": "Zoom account connected successfully.",
  "expires_at": "2024-12-29T12:00:00"
}
```

### GET `/api/calendar/zoom/status`

Returns the connection status for the current user.

**Authentication**: Required (JWT token)  
**Roles**: `organizer`, `admin`, `customer` (customers can view but not connect)

**Response**:
```json
{
  "success": true,
  "status": {
    "connected": true,
    "expires_at": "2024-12-29T12:00:00"
  }
}
```

## Troubleshooting

### Issue: "Zoom OAuth is not configured"

**Symptoms**: Error message when trying to connect

**Solutions**:
1. Verify all three environment variables are set:
   ```bash
   echo $ZOOM_CLIENT_ID
   echo $ZOOM_CLIENT_SECRET
   echo $ZOOM_REDIRECT_URI
   ```
2. Restart the server after adding environment variables
3. Check that `.env` file is in the correct location (backend directory)

### Issue: "Redirect URI mismatch" or "Invalid redirect"

**Symptoms**: Zoom shows an error about redirect URI not matching (error code 4,700)

**Solutions**:
1. **Verify exact match**: The redirect URI in your Zoom app settings must **exactly match** the `ZOOM_REDIRECT_URI` environment variable
2. **Check common issues**:
   - Protocol (http vs https) - must match exactly
   - Port numbers - must match exactly (e.g., `:8000`)
   - Trailing slashes - must match exactly
   - Case sensitivity - URLs are case-sensitive
   - No extra spaces or characters

3. **Common mistakes**:
   - ❌ `http://localhost:8000/api/calendar/zoom/callback/` (trailing slash)
   - ✅ `http://localhost:8000/api/calendar/zoom/callback` (no trailing slash)
   - ❌ `http://127.0.0.1:8000/api/calendar/zoom/callback` (different hostname)
   - ✅ `http://localhost:8000/api/calendar/zoom/callback` (use localhost)
   - ❌ `https://localhost:8000/api/calendar/zoom/callback` (wrong protocol)
   - ✅ `http://localhost:8000/api/calendar/zoom/callback` (use http for local)

4. **Steps to fix**:
   - Go to your Zoom app in the Marketplace
   - Navigate to **App Credentials** or **OAuth Settings**
   - Check the **Redirect URI** field
   - Ensure it matches your `.env` file exactly:
     ```
     ZOOM_REDIRECT_URI=http://localhost:8000/api/calendar/zoom/callback
     ```
   - Save changes in Zoom Marketplace
   - Restart your backend server
   - Try connecting again

5. **For production**:
   - Use HTTPS: `https://your-domain.com/api/calendar/zoom/callback`
   - Ensure your domain is verified in Zoom
   - Update both the Zoom app settings and your `.env` file

### Issue: Connection Status Not Updating

**Symptoms**: Dashboard shows "Not Connected" even after authorization

**Solutions**:
1. Check server logs for errors during token exchange
2. Verify the `zoom_tokens` table exists in your database
3. Check database permissions
4. Ensure the user has `organizer` or `admin` role
5. Try disconnecting and reconnecting

### Issue: "Only organizers and admins can connect Zoom accounts"

**Symptoms**: 403 Forbidden error when trying to connect

**Solutions**:
- This is expected behavior - only users with `organizer` or `admin` roles can connect Zoom accounts
- Customers can view connection status but cannot connect accounts
- If you need to connect an account, log in as an organizer or admin

### Issue: Tokens Expiring Too Quickly

**Symptoms**: Connection status shows expired shortly after connecting

**Solutions**:
1. Token refresh functionality is planned for future releases
2. For now, users will need to reconnect when tokens expire
3. Check Zoom app settings for token expiration configuration

## Future Enhancements

The following features are planned for future releases:

### Automatic Meeting Sync
- Fetch upcoming meetings from Zoom
- Sync meeting metadata automatically
- Update meeting status based on Zoom data

### Recording Integration
- Automatic recording download when meetings end
- Link recordings to meeting records
- Trigger AI pipeline automatically on recording availability

### Webhook Support
- Real-time updates when meetings start/end
- Automatic recording notifications
- Participant join/leave events

### Meeting Creation
- Create Zoom meetings directly from the app
- Schedule meetings with Zoom integration
- Send calendar invites automatically

### Token Refresh
- Automatic token refresh before expiration
- Seamless re-authentication
- Background token management

## Security Considerations

1. **Token Storage**: Access and refresh tokens are stored encrypted in the database
2. **HTTPS**: Always use HTTPS in production for OAuth callbacks
3. **Scope Limitation**: Only request the minimum scopes needed
4. **Token Rotation**: Implement token refresh to minimize exposure
5. **Access Control**: Only authorized roles can connect accounts

## Support

For issues or questions:

1. Check server logs for detailed error messages
2. Verify all configuration steps were completed
3. Test with Zoom's OAuth documentation: https://marketplace.zoom.us/docs/guides/auth/oauth
4. Review Zoom API documentation: https://marketplace.zoom.us/docs/api-reference/zoom-api

## Related Documentation

- [Stripe Setup Guide](./STRIPE_SETUP.md) - Payment integration setup
- [Backend README](./backend/README.md) - General backend documentation
- [Database Migration Notes](./DATABASE_MIGRATION_NOTES.md) - Database schema updates

---

**Last Updated**: November 2024  
**Version**: 1.0.0

