# Order PDF Generator - PWA Deployment Guide

## ✅ What's Implemented

### **Two PDF Generation Modes:**
1. **Detailed Order PDF** (`/process-detailed`) - Full order cards with items, customer info, billing
2. **Address Label PDF** (`/process`) - TO/FROM shipping labels (3 per A4 page)

### **PWA Features:**
- ✅ Installable on Android (Add to Home Screen)
- ✅ Offline capable with Service Worker
- ✅ Tamil font support (Nirmala, Latha, Mangal, etc.)
- ✅ Modern mobile-first UI
- ✅ No XLSX generation (PDF only)

---

## 📱 How to Install on Android

### **Option 1: Deploy to Web Server (Recommended)**

1. **Deploy to Render/Heroku/Railway:**
   ```bash
   # Push to Git repository
   git init
   git add .
   git commit -m "PWA Order PDF Generator"
   
   # Deploy to Render (free tier)
   # - Connect your GitHub repo
   # - Set build command: pip install -r requirements.txt
   # - Set start command: gunicorn app:app
   ```

2. **Open on Android Phone:**
   - Visit your deployed URL in Chrome
   - Tap the "Install App" prompt
   - OR: Chrome menu → "Add to Home Screen"
   - App icon appears on home screen!

### **Option 2: Local Network Testing**

1. **Find your PC's IP address:**
   ```bash
   ipconfig
   # Look for IPv4 Address (e.g., 192.168.1.100)
   ```

2. **Run the app:**
   ```bash
   python app.py
   ```

3. **On Android phone (same WiFi):**
   - Open Chrome
   - Visit: `http://YOUR_PC_IP:5000`
   - Install the PWA

---

## 🌐 Deployment Options

### **Render (Free - Recommended)**
```yaml
# render.yaml already exists in project
services:
  - type: web
    name: order-pdf-generator
    env: python
    buildCommand: pip install -r requirements.txt
    startCommand: gunicorn app:app
```

### **Heroku**
```bash
# Create Procfile
echo "web: gunicorn app:app" > Procfile

# Deploy
heroku create order-pdf-generator
git push heroku main
```

### **Railway**
```bash
# Install Railway CLI
npm install -g @railway/cli

# Deploy
railway login
railway init
railway up
```

---

## 📦 Convert PWA to APK (Optional)

### **Method 1: PWABuilder (Easiest)**
1. Deploy your app with HTTPS
2. Visit: https://www.pwabuilder.com/
3. Enter your deployed URL
4. Click "Build" → "Android"
5. Download APK file
6. Install on Android phone

### **Method 2: Bubblewrap CLI**
```bash
# Install Bubblewrap
npm install -g @bubblewrap/cli

# Initialize
bubblewrap init --manifest https://your-domain.com/static/manifest.json

# Build APK
bubblewrap build

# Output: app-release-signed.apk
```

---

## 🔧 Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run development server
python app.py

# Access at: http://localhost:5000
```

---

## 📝 Files Structure

```
csv to pdf (order _post _printout)/
├── app.py                    # Main Flask application
├── requirements.txt          # Python dependencies
├── templates/
│   └── index.html           # PWA UI with install prompt
├── static/
│   ├── manifest.json        # PWA manifest
│   ├── sw.js               # Service Worker
│   ├── icon-192.png        # App icon (192x192)
│   └── icon-512.png        # App icon (512x512)
└── render.yaml             # Render deployment config
```

---

## 🎯 Features

### **Detailed Order PDF:**
- Order ID, Status, Date
- Customer name (Tamil supported)
- Phone number
- Billing address (Tamil supported)
- Items ordered (numbered list, Tamil supported)
- Total amount
- Payment method

### **Address Label PDF:**
- TO: Customer name, Order ID, Address, Phone
- FROM: Mannai Foods address
- 3 labels per A4 page
- Tamil font support

---

## 🔤 Tamil Font Support

The app automatically detects and uses Windows Tamil fonts:
1. Nirmala (preferred)
2. Latha
3. Mangal
4. Arial Unicode
5. Segoe UI

All customer names, addresses, and items in Tamil will render correctly.

---

## 🚀 Quick Start

1. **Test locally:**
   ```bash
   python app.py
   ```

2. **Upload CSV file** with columns:
   - Order ID
   - Status
   - Created
   - Customer
   - Phone
   - Billing Address
   - Items Ordered
   - Total
   - Payment Method

3. **Generate PDF:**
   - Choose "Detailed Order PDF" or "Address Label PDF"
   - PDF downloads automatically

---

## 📱 PWA Installation on Android

**Requirements:**
- HTTPS connection (required for PWA)
- Chrome browser on Android
- Service Worker support (automatic)

**Installation Steps:**
1. Open app URL in Chrome
2. See "Install App" banner
3. Tap "Install Now"
4. App added to home screen
5. Works offline after first visit

---

## 🛠️ Troubleshooting

### **Tamil text not showing:**
- Ensure Windows Tamil fonts are installed
- Check font paths in `app.py` (lines 40-44)

### **PWA not installing:**
- Must use HTTPS (not HTTP)
- Service Worker must register successfully
- Check browser console for errors

### **PDF generation fails:**
- Check CSV format matches expected columns
- Ensure reportlab is installed
- Check file size limits (5MB default)

---

## 📞 Support

For issues or questions:
- Check browser console (F12)
- Review Flask logs
- Verify CSV format matches sample

---

**Built for Mannai Foods - Order Management System**
