# IP Logging Web App

A Flask-based web application that captures incoming and outgoing IP hits on webpages with timestamps. Features SQLite database storage, basic authentication, JSON API, and HTML dashboard.

## Features

- **IP Logging**: Automatically captures all incoming requests and outgoing responses
- **SQLite Database**: Persistent storage with indexed queries for fast filtering
- **Basic Authentication**: Protects dashboard and API endpoints
- **JSON API**: Programmatic access to logs and statistics
- **Filtering**: Filter logs by IP, event type, path, and date range
- **Export**: Download logs as CSV or JSON files
- **HTML Dashboard**: Visual statistics and log viewer

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the Application

```bash
python app.py
```

### 3. Access the Application

- **Home Page**: http://localhost:5000 (public)
- **Dashboard**: http://localhost:5000/dashboard (requires auth)
- **Logs**: http://localhost:5000/logs (requires auth)

### Default Credentials

- Username: `admin`
- Password: `changeme`

⚠️ **Change the default credentials in production!**

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `APP_USERNAME` | Authentication username | `admin` |
| `APP_PASSWORD` | Authentication password | `changeme` |

### Example (Linux/Mac)

```bash
export APP_USERNAME=myuser
export APP_PASSWORD=mypassword
python app.py
```

### Example (Windows CMD)

```cmd
set APP_USERNAME=myuser
set APP_PASSWORD=mypassword
python app.py
```

### Example (Windows PowerShell)

```powershell
$env:APP_USERNAME="myuser"
$env:APP_PASSWORD="mypassword"
python app.py
```

## API Endpoints

### GET /api/logs

Get logs with optional filtering and pagination.

**Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `ip` | string | Filter by IP address (partial match) |
| `type` | string | Filter by event type: `INCOMING` or `OUTGOING` |
| `path` | string | Filter by request path (partial match) |
| `start` | datetime | Start of date range |
| `end` | datetime | End of date range |
| `limit` | int | Max results (default: 100) |
| `offset` | int | Pagination offset (default: 0) |

**Example:**

```bash
curl -u admin:changeme "http://localhost:5000/api/logs?ip=192.168&type=INCOMING&limit=10"
```

**Response:**

```json
{
  "total": 150,
  "limit": 10,
  "offset": 0,
  "count": 10,
  "logs": [
    {
      "id": 1,
      "timestamp": "2024-01-15 10:30:45",
      "event_type": "INCOMING",
      "ip_address": "192.168.1.100",
      "path": "/",
      "method": "GET",
      "user_agent": "Mozilla/5.0...",
      "status_code": null
    }
  ]
}
```

### GET /api/logs/<id>

Get a single log entry by ID.

**Example:**

```bash
curl -u admin:changeme "http://localhost:5000/api/logs/1"
```

### GET /api/stats

Get comprehensive statistics.

**Example:**

```bash
curl -u admin:changeme "http://localhost:5000/api/stats"
```

**Response:**

```json
{
  "total_requests": 150,
  "unique_ips": 5,
  "incoming_count": 75,
  "outgoing_count": 75,
  "top_ips": [
    {"ip": "192.168.1.100", "count": 50}
  ],
  "top_paths": [
    {"path": "/", "count": 100}
  ],
  "status_codes": [
    {"code": 200, "count": 70}
  ],
  "hourly_requests": [
    {"hour": "2024-01-15 10:00", "count": 15}
  ]
}
```

### GET /api/export/csv

Export logs as CSV file.

**Parameters:** Same filtering as `/api/logs` (without pagination)

**Example:**

```bash
curl -u admin:changeme "http://localhost:5000/api/export/csv" -o logs.csv
```

### GET /api/export/json

Export logs as JSON file.

**Parameters:** Same filtering as `/api/logs` (without pagination)

**Example:**

```bash
curl -u admin:changeme "http://localhost:5000/api/export/json" -o logs.json
```

## HTML Endpoints

| Endpoint | Auth | Description |
|----------|------|-------------|
| `/` | No | Home page with endpoint list |
| `/dashboard` | Yes | Statistics dashboard with charts |
| `/logs` | Yes | Log viewer with filtering |

## Database

The application uses SQLite for persistent storage. The database file `access_logs.db` is created automatically in the application directory.

### Schema

```sql
CREATE TABLE access_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    event_type TEXT NOT NULL,
    ip_address TEXT NOT NULL,
    path TEXT,
    method TEXT,
    user_agent TEXT,
    status_code INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

## File Structure

```
Load-testing-web-app/
├── app.py              # Main Flask application
├── database.py         # SQLite database module
├── requirements.txt    # Python dependencies
├── README.md           # This documentation
├── plans/
│   └── enhancement-plan.md  # Architecture design
├── access_logs.db      # SQLite database (auto-created)
└── access.log          # Legacy log file (no longer used)
```

## Deployment

### Internal Network Access

The server binds to `0.0.0.0:5000`, making it accessible from any device on your network.

1. Find your server's IP address:
   - Windows: `ipconfig`
   - Linux/Mac: `ifconfig` or `ip addr`

2. Access from another device:
   ```
   http://YOUR_SERVER_IP:5000
   ```

### Production Considerations

For production deployment, consider:

1. **Use a WSGI server** (e.g., Gunicorn):
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:5000 app:app
   ```

2. **Use HTTPS** with a reverse proxy (nginx, Apache)

3. **Change default credentials** via environment variables

4. **Add rate limiting** to prevent abuse

5. **Regular database backups**

## Troubleshooting

### Port Already in Use

If port 5000 is in use, change it in `app.py`:

```python
app.run(host='0.0.0.0', port=5001, debug=False)
```

### Database Locked

SQLite may lock under high concurrency. Consider PostgreSQL for production.

### Authentication Not Working

Ensure you're using correct credentials and the Authorization header is being sent.

## License

MIT License - Feel free to use and modify.
