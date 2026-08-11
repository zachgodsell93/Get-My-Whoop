

<div align="center">

# 📊 Get My Whoop Data

### *Your Personal Whoop Fitness Data, Your Way*

[![Python Version](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Whoop API](https://img.shields.io/badge/Whoop%20API-v2-red.svg)](https://developer.whoop.com/)

[Features](#-features) • [Quick Start](#-quick-start) • [Installation](#-installation) • [Usage](#-usage) • [Export Formats](#-export-formats) • [Contributing](#-contributing)

</div>

---

## 🎯 Overview

**Get My Whoop Data** is a powerful Python application that empowers you to extract, store, and analyze your personal Whoop fitness data using the official Whoop API v2. Take control of your health data with comprehensive historical extraction, automated syncs, and flexible export options.

Perfect for data enthusiasts, researchers, and anyone who wants deeper insights into their Whoop metrics!

---

## ✨ Features

<table>
<tr>
<td width="50%">

### 🔐 Authentication & Security
- **OAuth 2.0** authentication flow
- Secure token storage with auto-refresh
- One-time setup, persistent sessions

### 📈 Data Collection
- Complete **historical data** extraction
- **Incremental syncs** for new data
- Automated weekly updates (cron-ready)
- Smart rate limiting & pagination

</td>
<td width="50%">

### 💾 Storage & Export
- **SQLite** database (with PostgreSQL support)
- **CSV** export (individual files)
- **JSON** export (structured data)
- **Excel** export (multi-sheet workbooks)

### 🔍 Analytics & Validation
- Data quality checks
- Gap detection
- Anomaly identification
- Summary statistics

</td>
</tr>
</table>

### 📊 Comprehensive Metrics Tracked

| Category | Metrics |
|----------|---------|
| **Sleep** | Sleep stages (Light, Deep/SWS, REM), Performance %, Efficiency %, Respiratory rate, Disturbances |
| **Recovery** | Recovery score (0-100), HRV (RMSSD), Resting heart rate, SpO2, Skin temperature |
| **Strain** | Daily strain (0-21), Kilojoules burned, Average/Max heart rate, Cycle data |
| **Workouts** | Sport type, Heart rate zones (0-5), Distance, Altitude, GPS tracking |

---

## 🚀 Quick Start

```bash
# 1. Clone and navigate
git clone https://github.com/zachgodsell93/Get-My-Whoop.git
cd Get-My-Whoop

# 2. Set up environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 3. Configure credentials
cp .env.template .env
# Edit .env with your Whoop API credentials

# 4. Run initial sync
python scripts/initial_sync.py
```

That's it! Your Whoop data is now syncing. 🎉

---

## 📋 Prerequisites

- **Python 3.10+**
- **Whoop Account** with API access
- **Whoop API Credentials** (free from developer portal)

### Getting Whoop API Credentials

1. 🌐 Visit [developer.whoop.com](https://developer.whoop.com/)
2. 🔑 Sign in with your Whoop account
3. ➕ Create a new application
4. 📝 Note your **Client ID** and **Client Secret**
5. 🔗 Set **Redirect URI**: `http://localhost:8080/callback`

> **💡 Tip:** API access is free for personal use!

---

## 🛠️ Installation

### Option 1: Standard Installation

```bash
# Clone the repository
git clone https://github.com/zachgodsell93/Get-My-Whoop.git
cd Get-My-Whoop

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up configuration
cp .env.template .env
nano .env  # or use your favorite editor
```

### Option 2: Quick Setup Script

```bash
# Coming soon!
chmod +x setup.sh
./setup.sh
```

### Configuration

Edit your `.env` file with your credentials:

```env
WHOOP_CLIENT_ID=your_client_id_here
WHOOP_CLIENT_SECRET=your_client_secret_here
WHOOP_REDIRECT_URI=http://localhost:8080/callback
DATABASE_URL=sqlite:///whoop_data.db
```

---

## 📖 Usage

### Initial Data Sync

Extract all your historical Whoop data:

```bash
python scripts/initial_sync.py
```

**Interactive Prompts:**

You'll be asked to choose your export format:

```
Where would you like to save your Whoop data?
1. Database only (SQLite) - Recommended for ongoing syncs
2. Database + CSV export (separate files)
3. Database + JSON export
4. Database + Excel/XLSX export (single file, multiple sheets)
5. Database + All formats (CSV, JSON, and Excel)

Enter your choice (1-5):
```

**What happens:**
1. 🔐 OAuth browser authentication (one-time)
2. 📦 Database initialization
3. 🔄 User profile sync
4. 📊 Historical data extraction (cycles, sleep, recovery, workouts)
5. 💾 Export to your chosen format(s)

**First run:** ~5-10 minutes depending on your data history

### Weekly Updates

Keep your data fresh with automated updates:

```bash
python scripts/weekly_sync.py
```

**Automate with Cron:**

```bash
# Edit crontab
crontab -e

# Add this line (runs every Sunday at midnight)
0 0 * * 0 cd /path/to/Get-My-Whoop && /path/to/venv/bin/python scripts/weekly_sync.py
```

> **💡 Tip:** Cron jobs run in a minimal shell environment. Replace `/path/to/...` with your actual repository and virtual environment paths.

### Manual Data Export

Export your data anytime:

```bash
# Export all data to CSV
python -m utils.export csv

# Export all data to JSON
python -m utils.export json

# Export all formats
python -m utils.export all
```

### Data Validation

Check data quality and find insights:

```bash
# Validate last 30 days
python -m utils.validation

# Custom time range (e.g., 60 days)
python -m utils.validation 60
```

**Validation Report Includes:**
- 📊 Total record counts
- ✅ Score state distribution
- 🔍 Missing data gaps
- ⚠️ Anomalies (high strain, low recovery, etc.)
- 📈 Average statistics

---

## 📤 Export Formats

### CSV Export
Individual files for each data type:
- `cycles_YYYYMMDD_HHMMSS.csv`
- `sleeps_YYYYMMDD_HHMMSS.csv`
- `recoveries_YYYYMMDD_HHMMSS.csv`
- `workouts_YYYYMMDD_HHMMSS.csv`

**Perfect for:** Excel analysis, data science (Pandas, R)

### JSON Export
Structured JSON files with nested data:
- Preserves complete data hierarchy
- Easy API integration
- Machine-readable format

**Perfect for:** Web applications, data pipelines, archival

### Excel Export
Single `.xlsx` file with multiple sheets:
- **Cycles** - Strain and daily metrics
- **Sleep** - Sleep stages and performance (hours)
- **Recovery** - HRV, RHR, recovery scores
- **Workouts** - Activities and heart rate zones

**Perfect for:** Quick analysis, sharing, visualization

---

## 🗄️ Database Schema

### Tables

| Table | Purpose | Key Fields |
|-------|---------|-----------|
| `users` | User profile & tokens | email, height, weight, max_hr |
| `cycles` | Physiological cycles | strain, kilojoule, avg/max HR |
| `sleeps` | Sleep sessions | stages, performance, efficiency |
| `recoveries` | Daily recovery | score, HRV, RHR, SpO2 |
| `workouts` | Exercise activities | sport, strain, HR zones, GPS |
| `sync_status` | Sync tracking | last_sync, status, errors |

### Migration to PostgreSQL

Ready to scale? Migrate in 3 steps:

```bash
# 1. Create PostgreSQL database
createdb whoop_db

# 2. Update .env
DATABASE_URL=postgresql://username:password@localhost:5432/whoop_db

# 3. Run initial sync
python scripts/initial_sync.py
```

SQLAlchemy handles the rest! 🎉

---

## 📊 Data Analysis Examples

### Using Python

```python
from config.database import DatabaseManager
from models.schema import Sleep, Recovery
from datetime import datetime, timedelta, timezone

db = DatabaseManager()

with db.get_session() as session:
    # Get last 30 days of recovery scores
    thirty_days_ago = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()

    recoveries = session.query(Recovery).filter(
        Recovery.created_at >= thirty_days_ago,
        Recovery.recovery_score != None
    ).all()

    avg_recovery = sum(r.recovery_score for r in recoveries) / len(recoveries)
    print(f"30-day average recovery: {avg_recovery:.1f}%")

    # Find your best sleep sessions
    best_sleeps = session.query(Sleep).filter(
        Sleep.sleep_performance_pct != None
    ).order_by(Sleep.sleep_performance_pct.desc()).limit(10).all()

    print("\nTop 10 Sleep Sessions:")
    for sleep in best_sleeps:
        print(f"  {sleep.start_time}: {sleep.sleep_performance_pct}%")
```

### Using Pandas

```python
import pandas as pd
from config.database import DatabaseManager

db = DatabaseManager()

# Load sleep data
df = pd.read_sql("SELECT * FROM sleeps WHERE is_nap = 0", db.engine)

# Calculate total sleep hours
df['total_sleep_hours'] = (
    df['total_light_sleep_milli'] +
    df['total_slow_wave_sleep_milli'] +
    df['total_rem_sleep_milli']
) / (1000 * 60 * 60)

# Analyze trends
print(df[['start_time', 'total_sleep_hours', 'sleep_performance_pct']].describe())

# Visualize (requires matplotlib)
df['total_sleep_hours'].hist(bins=20)
```

### Using Excel

Open your exported `.xlsx` file and use:
- **Pivot Tables** for aggregations
- **Conditional Formatting** for trends
- **Charts** for visualization
- **Formulas** for custom calculations

---

## 🏗️ Project Structure

```
Get-My-Whoop/
├── 📁 config/              # Database configuration
│   ├── __init__.py
│   └── database.py         # SQLAlchemy setup
├── 📁 models/              # Data models
│   ├── __init__.py
│   ├── schema.py           # ORM models
│   └── validators.py       # Data validation
├── 📁 whoop/               # API client
│   ├── __init__.py
│   ├── auth.py             # OAuth 2.0 flow
│   └── client.py           # API endpoints
├── 📁 scripts/             # Executable scripts
│   ├── initial_sync.py     # Full data extraction
│   └── weekly_sync.py      # Incremental updates
├── 📁 utils/               # Utilities
│   ├── __init__.py
│   ├── export.py           # CSV/JSON/Excel export
│   └── validation.py       # Data quality checks
├── 📁 exports/             # Generated exports (gitignored)
├── .env.template           # Environment template
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 🔧 API Rate Limits

The Whoop API has the following limits:

| Limit Type | Quota |
|------------|-------|
| Per Minute | 100 requests |
| Per Day | 10,000 requests |

**Built-in Protection:**
- ✅ Automatic rate limiting
- ✅ Exponential backoff on 429 errors
- ✅ Request tracking and throttling

**Need higher limits?** [Request here](https://whoopinc.typeform.com/to/XmzituEp)

---

## 🐛 Troubleshooting

### Authentication Issues

**Problem:** "Invalid credentials" or token errors

**Solutions:**
1. Verify credentials in `.env` match your developer portal exactly
2. Ensure Redirect URI matches: `http://localhost:8080/callback`
3. Try deleting and recreating your Whoop application
4. Clear stored tokens: `rm whoop_data.db` and re-authenticate

### Missing Data

**Problem:** Some metrics show as None or null

**Causes & Solutions:**
- **PENDING_SCORE**: Data not yet processed by Whoop - wait and re-sync
- **UNSCORABLE**: Invalid or incomplete data - normal for some sessions
- **Whoop 4.0 only**: SpO2 and skin temp require Whoop 4.0 device
- **GPS data**: Only available for outdoor activities

Check with validation: `python -m utils.validation`

### Database Errors

**Problem:** Database connection or write errors

**Solutions:**

```bash
# Verify database is writable
ls -la whoop_data.db

# Recreate tables
python -c "from config import DatabaseManager; DatabaseManager().create_all_tables()"

# For PostgreSQL, ensure database exists
psql -l | grep whoop
```

### Import Errors

**Problem:** `ModuleNotFoundError`

**Solution:**
```bash
# Ensure virtual environment is activated
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Reinstall dependencies
pip install -r requirements.txt --upgrade
```

---

## 🤝 Contributing

Contributions are welcome! Here's how:

1. 🍴 Fork the repository
2. 🌿 Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. 💾 Commit changes (`git commit -m 'Add AmazingFeature'`)
4. 📤 Push to branch (`git push origin feature/AmazingFeature`)
5. 🔀 Open a Pull Request

### Development Setup

```bash
# Install development dependencies
pip install -r requirements.txt
pip install black mypy pytest  # Optional dev tools

# Run tests (when available)
pytest tests/

# Format code
black .
```

---

## 📜 License

This project is licensed under the **MIT License** - see the [LICENSE](LICENSE) file for details.

---

## ⚠️ Disclaimer

This project is **not officially affiliated with or endorsed by Whoop**.

- Use at your own risk
- Ensure compliance with [Whoop's Terms of Service](https://www.whoop.com/terms-of-service/)
- Respect API rate limits and usage guidelines
- Your data belongs to you - handle it responsibly

---

## 🙏 Acknowledgments

- Built with the [Whoop API v2](https://developer.whoop.com/)
- Powered by [SQLAlchemy](https://www.sqlalchemy.org/)
- Data analysis with [Pandas](https://pandas.pydata.org/)
- Inspired by the quantified self movement

---

## 📞 Support & Community

- 🐛 **Found a bug?** [Open an issue](https://github.com/zachgodsell93/Get-My-Whoop/issues)
- 💡 **Have an idea?** [Start a discussion](https://github.com/zachgodsell93/Get-My-Whoop/discussions)
- ❓ **Need help?** Check [Troubleshooting](#-troubleshooting) or open an issue
- ⭐ **Like this project?** Give it a star!

---

## 🗺️ Roadmap

- [ ] Web dashboard for data visualization
- [ ] Automated backup to cloud storage
- [ ] Advanced analytics and insights
- [ ] Comparison with other users (anonymized)
- [ ] Integration with other fitness platforms
- [ ] Docker containerization
- [ ] CI/CD pipeline

---

<div align="center">

**Made with ❤️ by data enthusiasts, for data enthusiasts**

[⬆ Back to Top](#-get-my-whoop-data)

</div>
