# Adaptive Quiz Application - Complete Setup Guide

## 🚀 Quick Start (5 minutes)

### Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Mac/Linux
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

### Frontend
```bash
cd frontend
npm install
npm start
```

Visit **http://localhost:3000** to start using the app!

---

## 📋 Prerequisites

### Backend
- Python 3.12 or higher
- pip (Python package manager)
- Virtual environment support

### Frontend
- Node.js 14+ (18+ recommended)
- npm or yarn
- Modern web browser

---

## 🔧 Backend Setup (Django REST API)

### Step 1: Navigate & Create Virtual Environment
```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate
# Mac/Linux
source venv/bin/activate
```

### Step 2: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Run Migrations
```bash
python manage.py migrate
```

The database schema includes:
- CustomUser (with role-based fields)
- Quiz (with publication status)
- Question (with difficulty levels)
- Option (answer choices)
- StudentQuizSession (quiz participation tracking)
- Response (individual answer tracking)
- Score (session results)
- DifficultyTracking (adaptive algorithm metrics)

### Step 4: Create Admin User
```bash
python manage.py createsuperuser
```
Follow the prompts to create an admin account for quiz management.

### Step 5: Run Development Server
```bash
python manage.py runserver 0.0.0.0:8000
```

**Available at:**
- **API**: http://localhost:8000/api/
- **Admin Dashboard**: http://localhost:8000/admin/
- **API Documentation**: http://localhost:8000/api/

---

## 🎨 Frontend Setup (React)

### Step 1: Navigate to Frontend
```bash
cd frontend
```

### Step 2: Install Dependencies
```bash
npm install
```

### Step 3: Configure Environment
Create `.env` file (already provided):
```
REACT_APP_API_URL=http://localhost:8000/api
REACT_APP_ENV=development
```

### Step 4: Start Development Server
```bash
npm start
```

The app will open at **http://localhost:3000** automatically.

### Step 5: Build for Production
```bash
npm run build
npm install -g serve
serve -s build
```

---

## 📡 API Endpoints Reference

### Authentication
| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/auth/register/` | Register new user |
| POST | `/api/auth/login/` | Get JWT tokens |
| POST | `/api/auth/refresh/` | Refresh access token |
| GET | `/api/users/me/` | Get current user info |

### Quiz Management (Teachers)
| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/api/quizzes/` | List all quizzes |
| POST | `/api/quizzes/` | Create new quiz |
| GET | `/api/quizzes/{id}/` | Get quiz details |
| PUT | `/api/quizzes/{id}/` | Update quiz |
| DELETE | `/api/quizzes/{id}/` | Delete quiz |
| POST | `/api/quizzes/{id}/questions/` | Add question to quiz |

### Student Quiz Participation
| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/quizzes/{id}/start/` | Start quiz session |
| POST | `/api/quizzes/{id}/next_question/` | Get next question (adapted) |
| POST | `/api/quizzes/{id}/submit_response/` | Submit answer |
| POST | `/api/quizzes/{id}/complete/` | Complete quiz |

**Example: Submit Answer**
```json
POST /api/quizzes/1/submit_response/
{
  "question_id": 5,
  "option_id": 12,
  "time_spent_seconds": 30
}
```

### Analytics & Results
| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/api/scores/` | Get all quiz scores |
| GET | `/api/difficulty-tracking/` | View difficulty progression |
| GET | `/api/sessions/` | Get quiz sessions |

---

## 🧪 Testing with Sample Data

### Via Django Shell
```bash
python manage.py shell
```

```python
from app.models import CustomUser, Quiz, Question, Option

# Create a teacher user
teacher = CustomUser.objects.create_user(
    username='teacher1',
    email='teacher@example.com',
    password='securepass123',
    role='teacher'
)

# Create a quiz
quiz = Quiz.objects.create(
    title='Science Quiz',
    description='Basic Science Questions',
    created_by=teacher,
    is_published=True
)

# Create a question
question = Question.objects.create(
    quiz=quiz,
    text='What is the chemical formula for water?',
    difficulty_level=1,
    points=5,
    order=1
)

# Create options
Option.objects.create(question=question, text='H2O', is_correct=True, order=1)
Option.objects.create(question=question, text='CO2', is_correct=False, order=2)
Option.objects.create(question=question, text='O2', is_correct=False, order=3)

# Create student user
student = CustomUser.objects.create_user(
    username='student1',
    email='student@example.com',
    password='securepass123',
    role='student'
)

print("Sample data created successfully!")
```

---

## 🎯 User Roles & Permissions

### Teacher
✅ Create quizzes  
✅ Add questions to quizzes  
✅ Publish quizzes  
✅ View student responses & analytics  
✅ Delete quizzes  
❌ Take quizzes  

### Student
✅ View published quizzes  
✅ Take quizzes  
✅ View personal analytics  
✅ See adaptive difficulty progression  
❌ Create quizzes  
❌ Modify questions  

---

## 🤖 Adaptive Difficulty Algorithm

### How It Works

The system tracks the last 5 correct/incorrect answers and adjusts difficulty:

```
if success_rate >= 80%:
    next_difficulty = min(current + 1, 3)  # Increase difficulty
elif success_rate < 50%:
    next_difficulty = max(current - 1, 1)  # Decrease difficulty
else:
    next_difficulty = current  # Stay at same level
```

### Example Flow
1. Student starts Quiz (Level 1 - Easy)
2. Gets 4/5 correct (80% success rate)
3. Next question: **Level 2 (Medium)**
4. Gets 2/5 correct (40% success rate)
5. Next question: **Level 1 (Easy)**

### Metrics Tracked
- **Success Rate**: % of correct answers (last 5)
- **Average Time**: Mean seconds per question
- **Total Responses**: Questions answered
- **Correct Responses**: Total correct answers
- **Current Level**: 1=Easy, 2=Medium, 3=Hard

---

## 🔒 Security Features

- JWT token-based authentication
- Token expiration: 5 minutes (access), 24 hours (refresh)
- Password hashing with PBKDF2
- Role-based access control (RBAC)
- CSRF protection on all POST/PUT/DELETE
- SQL injection prevention via ORM
- CORS configured for frontend

---

## 📊 Database Structure

```
CustomUser (extends Django User)
├── username, email, password
├── role (student/teacher)
├── first_name, last_name
└── is_staff, is_active

Quiz
├── title, description
├── created_by → Teacher
├── is_published (bool)
├── created_at, updated_at
└── Questions (relations)

Question
├── text, difficulty_level (1-3)
├── points, order
├── quiz → Quiz
└── Options (relations)

StudentQuizSession
├── student → User
├── quiz → Quiz
├── status (started/in_progress/completed/abandoned)
├── current_difficulty_level
├── started_at, completed_at
└── Responses (relations)

Response
├── session → StudentQuizSession
├── question → Question
├── selected_option → Option
├── is_correct (bool)
├── time_spent_seconds
├── points_earned
└── answered_at
```

---

## 🛠️ Troubleshooting

### Backend Issues

**Port Already in Use**
```bash
python manage.py runserver 8001
```

**Migration Issues**
```bash
python manage.py migrate --fake-initial
```

**Database Corrupt**
```bash
rm db.sqlite3
python manage.py migrate
python manage.py createsuperuser
```

**Dependency Conflicts**
```bash
pip install --upgrade -r requirements.txt
```

### Frontend Issues

**Port 3000 Already in Use**
```bash
PORT=3001 npm start
```

**Module Not Found**
```bash
rm -rf node_modules package-lock.json
npm install
```

**API Connection Failed**
- Ensure backend is running: `python manage.py runserver`
- Check `.env` has correct `REACT_APP_API_URL`
- Check CORS is enabled in Django settings

**CORS Error**
Edit `backend/config/settings.py`:
```python
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:3001",
]
```

---

## 📈 Performance Optimization

### Backend
- Use database indexes on frequently queried fields
- Implement pagination (10 items/page)
- Use select_related/prefetch_related for queries
- Cache analytics responses

### Frontend
- Lazy load components
- Optimize bundle size
- Enable gzip compression
- Use CDN for static assets

---

## 🚀 Production Deployment

### Checklist
- [ ] Set DEBUG=False in Django settings
- [ ] Use environment variables for secrets
- [ ] Set proper ALLOWED_HOSTS
- [ ] Use PostgreSQL (not SQLite)
- [ ] Set up Redis for caching
- [ ] Enable HTTPS/SSL
- [ ] Configure proper CORS
- [ ] Set up automated backups
- [ ] Enable logging and monitoring

### Using Docker (Coming Soon)
```bash
docker-compose up -d
```

### Manual Deployment
See `DEPLOYMENT.md` for detailed instructions.

---

## 📚 Additional Resources

### Django Resources
- [Django Documentation](https://docs.djangoproject.com/)
- [Django REST Framework](https://www.django-rest-framework.org/)
- [Django SimpleJWT](https://django-rest-framework-simplejwt.readthedocs.io/)

### React Resources
- [React Documentation](https://react.dev/)
- [React Router](https://reactrouter.com/)
- [Axios HTTPClient](https://axios-http.com/)

### AI/Adaptive Learning
- [Item Response Theory](https://en.wikipedia.org/wiki/Item_response_theory)
- [Adaptive Learning Systems](https://en.wikipedia.org/wiki/Adaptive_learning)

---

## 💡 Support

Having issues? Try these steps:
1. Check error messages in browser console (F12)
2. Check backend logs (terminal where you ran `runserver`)
3. Verify all prerequisites are installed
4. Clear browser cache (Ctrl+Shift+Delete)
5. Restart both frontend and backend

For detailed technical information, see project documentation files.

---

**Last Updated**: April 2026  
**Status**: Full Stack Operational  
**Contact**: Project Documentation