# AI Web Scraping Agent

A full-stack web application that intelligently scrapes and analyzes web content based on user-defined topics. The application uses AI to summarize content, perform sentiment analysis, and generate comprehensive PDF reports.

## Features

### Authentication
- User registration and login with JWT token-based authentication
- Secure password hashing with bcrypt
- Session persistence

### Core Functionality
- **Smart Topic Classification**: Automatically detects topic type (medical, finance, general)
- **Intelligent Web Scraping**: Scrapes multiple relevant websites based on topic type
- **AI-Powered Analysis**: Uses Groq API (llama-3.3-70b-versatile) for content summarization
- **Sentiment Analysis**: Analyzes content sentiment with polarity and subjectivity scores
- **Session Memory**: Maintains search history within user sessions

### Smart Output Based on Topic
- **Medical/Health Topics**: Scrapes text info + shows relevant images with download buttons
- **Stock/Finance Topics**: Scrapes stock data + shows charts and visualizations
- **General Topics**: Scrapes text + related media files
- **All Topics**: Shows source URLs for verification

### Export Features
- **PDF Export**: Download full report as PDF with cover page (user name, topic, date/time)
- **Email Reports**: Automatically send reports to logged-in user's email
- **Image Downloads**: Individual PNG download button on each image card

## Tech Stack

### Backend
- **Python FastAPI**: Modern async web framework
- **SQLite**: Lightweight database for user accounts
- **SQLAlchemy**: ORM with async support
- **JWT + bcrypt**: Secure authentication
- **BeautifulSoup + requests**: Web scraping
- **Groq API**: AI summarization (llama-3.3-70b-versatile)
- **ReportLab**: PDF generation
- **TextBlob**: Sentiment analysis
- **aiosmtplib**: Async email sending

### Frontend
- **React 18**: UI library with hooks
- **TypeScript**: Type-safe JavaScript
- **Vite**: Fast build tool and dev server
- **Tailwind CSS**: Utility-first CSS framework
- **React Router**: Client-side routing
- **Zustand**: State management
- **Recharts**: Chart library for data visualization
- **Lucide React**: Beautiful icons

## Project Structure

```
Agentic_AI/
├── backend/
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration settings
│   ├── database.py          # Database setup
│   ├── models.py            # SQLAlchemy models
│   ├── schemas.py           # Pydantic schemas
│   ├── auth.py              # Authentication utilities
│   ├── scraper.py           # Web scraping engine
│   ├── ai_service.py        # AI services (Groq, sentiment)
│   ├── pdf_service.py       # PDF generation
│   ├── email_service.py     # Email sending
│   ├── requirements.txt     # Python dependencies
│   └── .env                 # Environment variables
│
├── frontend/
│   ├── src/
│   │   ├── components/      # React components
│   │   │   ├── Login.tsx
│   │   │   ├── Register.tsx
│   │   │   ├── Dashboard.tsx
│   │   │   ├── History.tsx
│   │   │   └── Navbar.tsx
│   │   ├── store/           # Zustand store
│   │   │   └── authStore.ts
│   │   ├── services/        # API services
│   │   │   └── api.ts
│   │   ├── types.ts         # TypeScript types
│   │   ├── App.tsx          # Main app component
│   │   ├── main.tsx         # Entry point
│   │   └── index.css        # Global styles
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   ├── tsconfig.json
│   └── index.html
│
└── README.md
```

## Setup Instructions

### Prerequisites
- Python 3.9+
- Node.js 18+
- npm or yarn

### Backend Setup

1. Navigate to the backend directory:
```bash
cd backend
```

2. Create a virtual environment:
```bash
python -m venv venv
```

3. Activate the virtual environment:
```bash
# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

4. Install dependencies:
```bash
pip install -r requirements.txt
```

5. Configure environment variables:
   - Copy `.env` to `.env.local` or edit `.env` directly
   - Update the following values:
     - `GROQ_API_KEY`: Your Groq API key (get from https://console.groq.com)
     - `SECRET_KEY`: A strong random secret key
     - `SMTP_EMAIL`: Your Gmail address for sending emails
     - `SMTP_PASSWORD`: Your Gmail app password (not regular password)

6. Run the backend server:
```bash
uvicorn main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`

### Frontend Setup

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Start the development server:
```bash
npm run dev
```

The frontend will be available at `http://localhost:3000`

### Getting a Groq API Key

1. Go to https://console.groq.com
2. Sign up or log in
3. Create a new API key
4. Copy the key and add it to your `.env` file

### Setting Up Gmail for Email Sending

1. Enable 2-factor authentication on your Gmail account
2. Generate an App Password:
   - Go to Google Account → Security → 2-Step Verification → App passwords
   - Select "Mail" and your device
   - Copy the generated password
3. Add the app password to `SMTP_PASSWORD` in your `.env` file

## Usage

1. **Register**: Create a new account with your name, email, and password
2. **Login**: Sign in with your credentials
3. **Search**: Enter any topic in the search bar (e.g., "hand pain", "Tesla stock", "climate change")
4. **View Results**: See AI-generated summary, sentiment analysis, images, and charts
5. **Export**: Download as PDF or send to your email

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login user
- `GET /api/auth/me` - Get current user

### Search
- `POST /api/search` - Perform search on a topic
- `GET /api/search/history` - Get user's search history
- `GET /api/search/{search_id}` - Get specific search result

### Export
- `GET /api/export/pdf/{search_id}` - Download PDF report
- `POST /api/export/email` - Send report via email

## Development

### Running Tests
```bash
# Backend (add pytest and tests)
pytest

# Frontend
npm run test
```

### Building for Production

```bash
# Backend
# Use a production ASGI server like gunicorn
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker

# Frontend
npm run build
```

## Troubleshooting

### Common Issues

1. **"Module not found" errors**: Make sure all dependencies are installed
2. **CORS errors**: The backend is configured to allow all origins in development
3. **Database errors**: Delete `app.db` and restart the server to reset
4. **Email not sending**: Verify SMTP credentials and use an app password

### Debug Mode

Add debug logging to the backend by modifying `config.py`:
```python
class Settings(BaseSettings):
    DEBUG: bool = True
    # ... other settings
```

## License

This project is for educational purposes.

## Contributing

Feel free to submit issues and enhancement requests!