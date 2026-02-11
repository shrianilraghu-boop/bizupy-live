# 🔧 Email Configuration Fix Required

## Issue
Gmail SMTP authentication is failing with error:
```
(535, '5.7.8 Username and Password not accepted. BadCredentials')
```

## Root Cause
Gmail no longer accepts regular passwords for SMTP authentication due to security policies. You need to use an **App Password** instead.

## Solution 1: Generate Gmail App Password (RECOMMENDED)

### Steps to Create App Password:

1. **Go to Google Account Settings**
   - Visit: https://myaccount.google.com/security
   - Or Gmail → Settings → See all settings → Accounts and Import → Other Google Account settings

2. **Enable 2-Step Verification** (if not already enabled)
   - Go to Security → 2-Step Verification
   - Follow the setup process
   - This is REQUIRED before you can create app passwords

3. **Generate App Password**
   - Go to: https://myaccount.google.com/apppasswords
   - Or: Security → 2-Step Verification → App passwords (at bottom)
   - Select app: "Mail"
   - Select device: "Other (Custom name)" → Enter "Bizupy"
   - Click "Generate"
   - **Copy the 16-character password** (e.g., "abcd efgh ijkl mnop")

4. **Update Backend .env File**
   - Open `/app/backend/.env`
   - Replace the SMTP_PASSWORD with the app password:
   ```env
   SMTP_PASSWORD="abcd efgh ijkl mnop"  # Your app password (remove spaces)
   ```

5. **Restart Backend**
   ```bash
   sudo supervisorctl restart backend
   ```

## Solution 2: Enable "Less Secure App Access" (NOT RECOMMENDED)

**Warning**: Google is phasing out this option and it's less secure.

1. Go to: https://myaccount.google.com/lesssecureapps
2. Turn ON "Allow less secure apps"
3. Restart backend

## Current Configuration

**File**: `/app/backend/.env`

```env
# Email Configuration
SMTP_HOST="smtp.gmail.com"
SMTP_PORT="587"
SMTP_USER="byzupyops@gmail.com"
SMTP_PASSWORD="Vikesh@786"  # ← CHANGE THIS TO APP PASSWORD
SMTP_FROM="byzupyops@gmail.com"
```

## Temporary Workaround: Manual Email Verification

Until Gmail App Password is configured, users can verify manually:

### Frontend Option:
After signup, when trying to login:
1. Error: "Email not verified"
2. Click "Click here to verify manually"
3. Account verified instantly
4. Can now login

### API Option:
```bash
curl -X POST http://localhost:8001/api/auth/manual-verify \
  -H "Content-Type: application/json" \
  -d '{"username":"yourusername"}'
```

## Testing Email After Fix

1. **Test Signup**:
```bash
curl -X POST http://localhost:8001/api/auth/signup \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "email": "real.email@gmail.com",
    "password": "TestPass123",
    "name": "Test User"
  }'
```

2. **Check Backend Logs**:
```bash
tail -f /var/log/supervisor/backend.err.log | grep -i email
```

3. **Expected Success**:
```
INFO - Email sent successfully to real.email@gmail.com
```

4. **Check Email**:
- Subject: "Verify Your Bizupy Account"
- Click verification link
- Account verified!

## Common Gmail SMTP Issues

### Issue 1: "Username and Password not accepted"
**Solution**: Use App Password (see Solution 1)

### Issue 2: "Authentication failed"
**Solution**: 
- Check email/password are correct
- No extra spaces in password
- Use App Password, not regular password

### Issue 3: "Connection timeout"
**Solution**:
- Check SMTP_PORT=587
- Check firewall allows outbound port 587

### Issue 4: "Please log in via web browser"
**Solution**:
- Login to Gmail account in browser
- Try sending email again
- May need to approve "new device"

## Alternative Email Providers

If Gmail doesn't work, you can use:

### SendGrid (Free tier: 100 emails/day)
```env
SMTP_HOST="smtp.sendgrid.net"
SMTP_PORT="587"
SMTP_USER="apikey"
SMTP_PASSWORD="YOUR_SENDGRID_API_KEY"
SMTP_FROM="noreply@yourdomain.com"
```

### Mailgun (Free tier: 5000 emails/month)
```env
SMTP_HOST="smtp.mailgun.org"
SMTP_PORT="587"
SMTP_USER="postmaster@your-domain.mailgun.org"
SMTP_PASSWORD="YOUR_MAILGUN_PASSWORD"
SMTP_FROM="noreply@yourdomain.com"
```

### AWS SES (Pay-as-you-go)
```env
SMTP_HOST="email-smtp.us-east-1.amazonaws.com"
SMTP_PORT="587"
SMTP_USER="YOUR_AWS_SMTP_USERNAME"
SMTP_PASSWORD="YOUR_AWS_SMTP_PASSWORD"
SMTP_FROM="noreply@yourdomain.com"
```

## Quick Fix Commands

### 1. Update .env with App Password
```bash
# Edit .env file
nano /app/backend/.env

# Find SMTP_PASSWORD line
# Replace with your app password
SMTP_PASSWORD="abcd efgh ijkl mnop"

# Save (Ctrl+X, Y, Enter)

# Restart backend
sudo supervisorctl restart backend
```

### 2. Test Email Sending
```bash
# Check backend logs
tail -f /var/log/supervisor/backend.err.log | grep email
```

### 3. Manual Verify User (Temporary)
```bash
curl -X POST http://localhost:8001/api/auth/manual-verify \
  -H "Content-Type: application/json" \
  -d '{"username":"USERNAME_HERE"}'
```

## Current Status

✅ Email configuration exists in .env
✅ SMTP code is correct
❌ Gmail authentication failing (needs App Password)
✅ Manual verification working as fallback

## Next Steps

1. **Generate Gmail App Password** (see steps above)
2. **Update `/app/backend/.env`** with app password
3. **Restart backend**: `sudo supervisorctl restart backend`
4. **Test signup** with real email
5. **Check email** for verification link
6. **Verify and login** successfully

---

**Once App Password is configured, all emails will work automatically!**
- ✅ Signup verification emails
- ✅ Password reset emails
- ✅ Any future notification emails
