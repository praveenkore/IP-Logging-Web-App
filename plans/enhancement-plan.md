# IP Logging Web App Enhancement Plan

## Overview
Enhance the existing Flask-based IP logging web application with JSON API, filtering capabilities, export functionality, and a statistics dashboard.

## Current Implementation Analysis

The existing [`app.py`](app.py) provides:
- Basic Flask server on port 5000
- Incoming request logging via `@app.before_request`
- Outgoing response logging via `@app.after_request`
- Plain text log storage in `access.log`
- Simple log viewer at `/logs` endpoint

## Proposed Enhancements

### 1. JSON API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/logs` | GET | Get all logs as JSON with optional filtering |
| `/api/logs/<id>` | GET | Get single log entry |
| `/api/stats` | GET | Get statistics summary |
| `/api/export/csv` | GET | Export logs as CSV |
| `/api/export/json` | GET | Export logs as JSON file |

### 2. Query Parameters for Filtering

```
/api/logs?ip=192.168.1.1&type=INCOMING&start=2024-01-01&end=2024-12-31&limit=100&offset=0
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `ip` | string | Filter by IP address |
| `type` | string | Filter by event type: INCOMING or OUTGOING |
| `start` | datetime | Start of date range |
| `end` | datetime | End of date range |
| `path` | string | Filter by request path |
| `limit` | int | Max number of results |
| `offset` | int | Pagination offset |

### 3. Statistics Dashboard

The `/api/stats` endpoint will provide:
- Total request count
- Unique visitor count
- Requests per day/hour
- Top IPs by request count
- Top paths accessed
- Response status code distribution

### 4. Data Structure

Enhanced log entry structure:
```json
{
  "id": 1,
  "timestamp": "2024-01-15T10:30:45.123Z",
  "event_type": "INCOMING",
  "ip": "192.168.1.100",
  "path": "/",
  "user_agent": "Mozilla/5.0...",
  "status": null,
  "method": "GET"
}
```

### 5. Architecture Diagram

```mermaid
flowchart TB
    subgraph Client
        B[Browser]
        A[API Consumer]
    end

    subgraph Flask App
        C[Routes]
        D[Log Manager]
        E[Stats Calculator]
    end

    subgraph Storage
        F[access.log]
        G[SQLite DB - optional]
    end

    B --> C
    A --> C
    C --> D
    C --> E
    D --> F
    D --> G
    E --> F
    E --> G
```

### 6. File Structure

```
Load-testing-web-app/
├── app.py              # Main Flask application
├── requirements.txt    # Python dependencies
├── access.log         # Log storage
├── templates/
│   ├── index.html     # Enhanced home page
│   ├── logs.html      # Log viewer with filtering
│   └── stats.html     # Statistics dashboard
└── static/
    ├── css/
    │   └── style.css
    └── js/
        └── app.js
```

## Implementation Tasks

### Phase 1: Core Enhancements
1. Add JSON API endpoints for logs
2. Implement log parsing and filtering logic
3. Add pagination support

### Phase 2: Export Features
4. Implement CSV export
5. Implement JSON file export

### Phase 3: Statistics
6. Create statistics calculation module
7. Add `/api/stats` endpoint
8. Create statistics dashboard HTML

### Phase 4: Polish
9. Add requirements.txt
10. Update documentation
11. Add error handling and validation

## Dependencies

```
Flask>=2.0.0
python-dateutil>=2.8.0
```

## Design Decisions (Confirmed)

1. **Storage**: ✅ Migrate to SQLite database for better querying and filtering
2. **Authentication**: ✅ Add basic authentication for API and dashboard access
3. **UI**: ✅ HTML dashboard + JSON API endpoints

## Database Schema

```sql
CREATE TABLE access_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    event_type TEXT NOT NULL,  -- INCOMING or OUTGOING
    ip_address TEXT NOT NULL,
    path TEXT,
    method TEXT,
    user_agent TEXT,
    status_code INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_ip ON access_logs(ip_address);
CREATE INDEX idx_timestamp ON access_logs(timestamp);
CREATE INDEX idx_event_type ON access_logs(event_type);
```

## Authentication Implementation

- HTTP Basic Authentication using Flask-HTTPAuth
- Configurable username/password via environment variables
- Default credentials: `admin` / `changeme`
- Protected routes: `/api/*`, `/logs`, `/stats`

## Updated Architecture Diagram

```mermaid
flowchart TB
    subgraph Client
        B[Browser]
        A[API Consumer]
    end

    subgraph Flask App
        C[Routes]
        H[Auth Middleware]
        D[Log Manager]
        E[Stats Calculator]
    end

    subgraph Storage
        G[(SQLite DB)]
    end

    B --> H
    A --> H
    H --> C
    C --> D
    C --> E
    D --> G
    E --> G
```

## Implementation Tasks (Detailed)

### Phase 1: Database Setup
- [ ] Create SQLite database module
- [ ] Define schema and initialize tables
- [ ] Create database helper functions

### Phase 2: Authentication
- [ ] Add Flask-HTTPAuth dependency
- [ ] Implement basic authentication
- [ ] Protect API and dashboard routes

### Phase 3: Core API
- [ ] Create `/api/logs` endpoint with filtering
- [ ] Add pagination support
- [ ] Create `/api/stats` endpoint

### Phase 4: Export Features
- [ ] Implement CSV export endpoint
- [ ] Implement JSON export endpoint

### Phase 5: HTML Dashboard
- [ ] Create statistics dashboard template
- [ ] Create enhanced logs viewer template
- [ ] Add static CSS styling

### Phase 6: Polish
- [ ] Add requirements.txt
- [ ] Update documentation
- [ ] Add error handling

## Next Steps

Once approved, switch to Code mode to implement these enhancements.
