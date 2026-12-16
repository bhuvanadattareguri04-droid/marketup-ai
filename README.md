# MarketUp AI
### Smarter Marketing. Better Growth.

An AI-powered marketing assistant designed to help small businesses plan, create and organise their marketing activities.

---

## About the Project

Marketing is an important part of running a business, but managing social media content, planning promotions and creating campaigns can be difficult for small business owners.

MarketUp AI brings these activities together in one place. It uses AI to help business owners prepare social media posts, understand product images, organise content schedules and develop marketing campaigns based on their business goals.

The project was developed as a Minimum Viable Product (MVP) for the Buildathon, focusing on practical AI integration and useful workflows for local businesses, startups and entrepreneurs.

## Features

### 1. AI Content Studio
- Generate social media captions and marketing content.
- Upload product images for image-assisted content generation.
- Generate titles, hashtags and calls to action.
- Choose the platform, content type and brand tone.
- Preview, edit, regenerate, copy and save content.

### 2. Content Planner
- Organise marketing activities.
- Generate weekly content plans.
- View and manage planned content.
- Keep marketing activities organised in one place.

### 3. Campaign Studio
- Generate AI-powered marketing campaign strategies.
- Define campaign objectives and target audiences.
- Set campaign budgets and duration.
- Get promotional ideas and suggested activities.
- View suggested budget allocation.

### 4. Business Profile
- Maintain business information.
- Add products and services.
- Provide business details for personalised AI suggestions.

### 5. Dashboard
- View marketing activity and summary information.
- Monitor saved content and campaigns.
- Access the main application modules.

### 6. User Authentication
- Register and log in to individual accounts.
- Maintain separate business workspaces.
- Store user-related information securely.

---

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | HTML5, CSS3, JavaScript |
| UI Framework | Bootstrap 5 |
| Icons | Bootstrap Icons |
| Charts | Chart.js |
| Backend | Python, FastAPI |
| Database | MongoDB Community Server |
| Database Driver | PyMongo |
| Authentication | JWT, bcrypt |
| AI Integration | Groq API |
| Testing | pytest |
| Development Server | Uvicorn |

## AI/ML Model Details

MarketUp AI uses pre-trained AI models through the Groq API. No custom model training is performed in this project.

**Qwen – qwen/qwen3.8-27b**

Used in the AI Content Studio for:
- Understanding uploaded product images.
- Generating image-assisted marketing content.
- Preparing captions, hashtags and post descriptions.

**GPT-OSS 120B – openai/gpt-oss-120b**

Used in the Campaign Studio for:
- Generating campaign strategies.
- Suggesting promotional ideas.
- Preparing campaign activities.
- Providing suggested budget allocation.

The two models handle separate workflows in the application.

## System Architecture

MarketUp AI follows a browser-based client-server architecture.

1. **Frontend:** HTML, CSS, JavaScript and Bootstrap handle the user interface and interactions.
2. **Backend:** FastAPI handles requests, authentication, validation and application logic.
3. **Database:** MongoDB stores user accounts, business profiles, content, plans and campaign records.
4. **AI Integration:** The backend communicates with the Groq API for image-assisted content and campaign generation.

The frontend communicates with FastAPI through HTTP requests and JSON responses.

## Database Structure

The application uses a MongoDB database named `marketup`.

| Collection | Purpose |
|---|---|
| users | User account information |
| businesses | Business profiles |
| contents | Generated and saved content |
| content_plans | Content planning records |
| campaigns | Marketing campaign records |

The development setup uses MongoDB Community Server locally.

## Project Structure

```text
MarketUp/
│
├── backend/
│   ├── models/
│   ├── routes/
│   ├── services/
│   ├── tests/
│   ├── utils/
│   ├── main.py
│   ├── database.py
│   ├── config.py
│   └── requirements.txt
│
├── frontend/
│   ├── assets/
│   ├── css/
│   ├── js/
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   └── other application pages
│
├── .gitignore
└── README.md
```

## Installation and Setup

### Prerequisites

- Python 3.10 or later
- MongoDB Community Server
- Git
- Groq API key
- Visual Studio Code (recommended)

### 1. Clone the repository

```powershell
git clone https://github.com/bhuvanadattareguri04-droid/marketup-ai.git
```

```powershell
cd marketup-ai
```

### 2. Create a virtual environment

```powershell
python -m venv backend\.venv
```

Activate it:

```powershell
.\backend\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
pip install -r backend\requirements.txt
```

### 4. Configure environment variables

Create a private `backend/.env` file and configure your MongoDB connection, Groq API key, model identifiers and JWT secret.

Keep your actual credentials private. Never commit the `.env` file to GitHub.

### 5. Prepare sample accounts

Run the database seeding script:

```powershell
python -m backend.seed
```

This prepares the sample business accounts and their initial marketing records for testing.

### 6. Start the application

Run the FastAPI server from the project root:

```powershell
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Open the following address in your browser:

**http://127.0.0.1:8000**

## Testing

Backend API tests are implemented using pytest.

Run the tests with:

```powershell
python -m pytest backend\tests\test_marketup_api.py -v
```

The test suite covers API functionality, authentication, database-related operations, AI service handling and image upload validation.

## Screenshots of the Application


## Screenshots of the Application

### 1. Login Page
![Login Page](<screenshots/login.png>)

### 2. Dashboard
![Dashboard](<screenshots/Dashboard.png>)

### 3. AI Content Studio
![AI Content Studio](<screenshots/Ai Content Studio.png>)

### 4. Campaign Studio
![Campaign Studio](<screenshots/Campaign Studio.png>)

### 5. Content Planner
![Content Planner](<screenshots/Content Planner.png>)

### 6. My Contents and Plans
![My Contents and Plans](<screenshots/My Contents and Plan.png>)

## Challenges Faced

During development, we worked through several implementation challenges:

- Connecting the frontend pages with the FastAPI backend.
- Configuring MongoDB and maintaining separate business data.
- Integrating external AI models through the Groq API.
- Connecting uploaded product images with generated marketing content.
- Handling AI responses and displaying them in a structured format.
- Keeping API credentials and database configuration separate from public source code.

## Future Enhancements

MarketUp AI is an MVP, and several improvements can be considered for future versions:

- Direct social media publishing integration.
- Automated post scheduling.
- AI-generated promotional posters and images.
- Advanced marketing analytics.
- Audience engagement insights.
- Cloud deployment and improved scalability.

---

## Project Information

**Project Name:** MarketUp AI

**Tagline:** Smarter Marketing. Better Growth.

**Project Type:** AI-powered Business Growth & Marketing Assistant

**Development Scope:** Minimum Viable Product (MVP)

**GitHub Repository:**  
https://github.com/bhuvanadattareguri04-droid/marketup-ai

---

*Developed as a Buildathon project to explore practical applications of Artificial Intelligence in small-business marketing.*
