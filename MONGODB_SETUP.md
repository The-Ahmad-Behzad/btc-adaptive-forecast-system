# MongoDB Installation Guide

## Option 1: Install MongoDB Community Server (Recommended)

### Windows Installation

1. **Download MongoDB:**
   - Go to: https://www.mongodb.com/try/download/community
   - Select:
     - Version: Latest (7.0 or 6.0)
     - Platform: Windows
     - Package: MSI
   - Click "Download"

2. **Run the Installer:**
   - Run the downloaded `.msi` file
   - Choose "Complete" installation
   - **Important:** Check "Install MongoDB as a Service"
   - Select "Run service as Network Service user"
   - Check "Install MongoDB Compass" (optional GUI tool)
   - Click "Install"

3. **Verify Installation:**
   - MongoDB should start automatically as a Windows service
   - Open Command Prompt and run:
     ```cmd
     mongod --version
     ```
   - You should see the MongoDB version

4. **Check if MongoDB is Running:**
   ```cmd
   # Check if MongoDB service is running
   sc query MongoDB
   
   # Or test the connection
   mongosh
   ```
   - If `mongosh` connects successfully, MongoDB is running!

5. **If MongoDB Service is Not Running:**
   ```cmd
   # Start MongoDB service
   net start MongoDB
   
   # Or use Services app:
   # Win + R → services.msc → Find "MongoDB" → Right-click → Start
   ```

### Default Configuration
- **Data Directory:** `C:\Program Files\MongoDB\Server\<version>\data`
- **Port:** `27017` (default)
- **Connection String:** `mongodb://localhost:27017/`

---

## Option 2: Use MongoDB via Docker (Easier, No Installation)

If you have Docker installed, this is the simplest option:

```cmd
# Start MongoDB in Docker
docker run -d -p 27017:27017 --name mongodb mongo:6.0

# Check if it's running
docker ps

# Stop MongoDB
docker stop mongodb

# Start it again later
docker start mongodb
```

---

## Option 3: Portable MongoDB (No Installation)

1. **Download MongoDB Portable:**
   - Go to: https://www.mongodb.com/try/download/community
   - Select: Windows, ZIP package
   - Extract to a folder (e.g., `C:\mongodb`)

2. **Create Data Directory:**
   ```cmd
   mkdir C:\mongodb\data
   ```

3. **Start MongoDB Manually:**
   ```cmd
   cd C:\mongodb\bin
   mongod --dbpath C:\mongodb\data
   ```
   - Keep this window open while using MongoDB

---

## Troubleshooting

### Port 27017 Already in Use
If you get an error that port 27017 is already in use:

```cmd
# Find what's using the port
netstat -ano | findstr :27017

# Kill the process (replace PID with the number from above)
taskkill /PID <PID> /F
```

### MongoDB Won't Start
1. Check Windows Event Viewer for errors
2. Verify the data directory exists and has write permissions
3. Try running MongoDB manually:
   ```cmd
   mongod --dbpath "C:\Program Files\MongoDB\Server\<version>\data"
   ```

### Connection Refused
- Make sure MongoDB service is running
- Check firewall settings
- Verify MongoDB is listening on port 27017:
  ```cmd
  netstat -an | findstr 27017
  ```

---

## Quick Test

After installation, test the connection:

```cmd
# Using mongosh (MongoDB Shell)
mongosh

# Or using Python
python -c "from pymongo import MongoClient; client = MongoClient('mongodb://localhost:27017/'); print('Connected!')"
```

---

## For This Project

Once MongoDB is installed and running, your `.env` file should have:
```
MONGO_URI=mongodb://localhost:27017/
MONGO_DB=bitcoin_forecast
```

Then you can run:
```cmd
python run.py
```

The script will automatically detect if MongoDB is running on port 27017.


