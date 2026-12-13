# Empire of Nations - Bilingual Full-Stack Game

A strategic empire-building game with FastAPI backend, React frontend, and full English/Farsi bilingual support.

## Architecture

```
empire_of_nations/
├── backend/                    # FastAPI Application
│   ├── app/
│   │   ├── api/                # API route handlers (auth, game)
│   │   ├── core/               # Config, database, security, websocket
│   │   ├── models/             # SQLAlchemy models (user, game)
│   │   ├── schemas/            # Pydantic schemas with pagination
│   │   ├── services/           # Game engine logic
│   │   └── main.py             # FastAPI entry point
│   ├── tests/                  # Automated tests
│   ├── requirements.txt
│   └── .env
├── frontend/                   # React + Vite
│   ├── src/
│   │   ├── pages/              # Page components (9 pages)
│   │   ├── api/                # API client + WebSocket
│   │   ├── i18n/               # Translations (EN + FA)
│   │   ├── styles/             # Global CSS
│   │   ├── App.jsx             # Main app with routing
│   │   └── main.jsx            # Entry point
│   └── package.json
├── Dockerfile                  # Multi-stage Docker build
├── docker-compose.yml          # Production deployment
├── nginx.conf                  # Reverse proxy config
└── start.ps1                   # Development launcher
```

## Features

### Core Game Systems
- **Nation Building** - Build factories, power plants, refineries, barracks, research centers, ports, airports
- **Military** - Recruit infantry, armor, artillery, fighters, naval forces. Deploy to provinces. Attack enemies.
- **Research** - 6 research fields: military, economy, energy, medicine, communications, industry
- **Market** - Trade oil, steel, energy on the global market. Create/buy/cancel offers.
- **Diplomacy** - Propose relations (peace/trade/alliance/war), alliance chat, leave/disband alliances
- **Unrest** - Civil unrest system (protests, strikes, riots, revolutions). Suppress unrest.
- **Global Events** - Economic crises, pandemics, earthquakes, trade booms, golden ages
- **Victory Conditions** - Military, economic, alliance, technology, or influence victory

### Backend Features
- JWT authentication with token refresh
- Rate limiting and security headers
- WebSocket real-time events
- Pagination and search on all list endpoints
- Structured logging
- Admin panel (user management)
- Automated tests

### Frontend Features
- Full bilingual support (English/Farsi) with RTL layout
- 9 pages: Dashboard, Worlds, World Detail, Countries, Country Detail, Market, Profile, Admin Panel, Landing
- Error boundary with graceful error handling
- Toast notifications
- Search and pagination on list pages
- Real-time WebSocket connection (ready)

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI, SQLAlchemy, SQLite/PostgreSQL, Python 3.12+ |
| Frontend | React 19, Vite 6, React Router 7, i18next |
| Deployment | Docker, Nginx |

## Setup

### Development
```bash
# Backend
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

### Quick Start
```powershell
.\start.ps1    # Starts both backend and frontend
```

### Docker
```bash
docker-compose up --build
# Frontend: http://localhost
# Backend API: http://localhost:8000
```

### Tests
```bash
cd backend
pip install pytest pytest-asyncio httpx
pytest tests/ -v
```

## API Endpoints

### Auth
- `POST /api/v1/auth/register/` - Register
- `POST /api/v1/auth/login/` - Login
- `POST /api/v1/auth/refresh/` - Refresh token
- `GET /api/v1/auth/me/` - Get profile
- `PUT /api/v1/auth/me/` - Update profile
- `POST /api/v1/auth/me/password/` - Change password
- `GET /api/v1/auth/me/stats/` - User stats

### Game
- `GET /api/v1/worlds/` - List worlds (paginated, searchable)
- `POST /api/v1/worlds/` - Create world (admin)
- `GET /api/v1/worlds/{id}/` - Get world
- `POST /api/v1/worlds/{id}/advance/` - Advance turn (admin)
- `GET /api/v1/countries/` - List countries (paginated, searchable)
- `POST /api/v1/countries/` - Create country
- `GET /api/v1/countries/{id}/` - Get country

### Country Actions
- `POST /api/v1/countries/{id}/build/` - Build structure
- `POST /api/v1/countries/{id}/recruit/` - Recruit units
- `POST /api/v1/countries/{id}/attack/` - Attack
- `POST /api/v1/countries/{id}/tax/` - Set tax rate
- `POST /api/v1/countries/{id}/research/start/` - Start research
- `POST /api/v1/countries/{id}/deploy/` - Deploy units
- `POST /api/v1/countries/{id}/movement/create/` - Create movement

### Market
- `GET /api/v1/offers/` - List offers (paginated)
- `POST /api/v1/countries/{id}/market/create/` - Create offer
- `POST /api/v1/countries/{id}/market/buy/{offer_id}/` - Buy offer
- `DELETE /api/v1/countries/{id}/market/cancel/{offer_id}/` - Cancel offer

### Diplomacy
- `GET /api/v1/countries/{id}/diplomacy/` - List relations
- `POST /api/v1/countries/{id}/diplomacy/propose/` - Propose relation
- `PUT /api/v1/countries/{id}/diplomacy/{relation_id}/` - Respond
- `GET /api/v1/alliances/` - List alliances (paginated)
- `POST /api/v1/countries/{id}/alliances/create/` - Create alliance
- `POST /api/v1/countries/{id}/alliances/join/` - Join alliance
- `POST /api/v1/countries/{id}/alliances/leave/` - Leave alliance
- `POST /api/v1/countries/{id}/alliances/disband/` - Disband alliance

### Admin
- `GET /api/v1/auth/users/` - List users (paginated, searchable)
- `PUT /api/v1/auth/users/{id}/superuser/` - Toggle admin
- `PUT /api/v1/auth/users/{id}/active/` - Toggle active

## Language Support

Toggle between English and Farsi using the language switcher. The app automatically:
- Switches text direction (LTR/RTL)
- Changes fonts (Inter for EN, Vazirmatn for FA)
- Persists language preference in localStorage
