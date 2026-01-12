# ERD Diagram Builder Project

Welcome to the ERD Builder project!
This system allows you to create ERD diagrams, manage entities, relationships, and attributes, and automatically convert them into SQL script.

##  Tech Stack

*   **Frontend**: React (Vite)
*   **Backend**: Python (FastAPI)
*   **Database**: Supabase (PostgreSQL)

##  Key Features

*   **User Management**: Registration, Login, Two-Factor Authentication (Simulated 2FA), Profile Editing, and Account Deletion.
*   **Diagram Editor**: Create entities, attributes, and relationships via drag-and-drop (Canvas).
*   **SQL Generation**: Automatic conversion of the diagram to SQL (DDL) code.
*   **Security**: Secure access to private diagrams.
*   **Guest Mode**: Try the system without registration.

## 🛠️ Installation & Running

### 1. Backend
The server runs on port `8000`.

```bash
cd backend
# Install dependencies (First time only)
pip install -r requirements.txt

# Run the server
uvicorn main:app --reload
```

### 2. Frontend
The application runs on port `5173`.

```bash
cd frontend
# Install dependencies (First time only)
npm install

# Run the app
npm run dev
```

##  Auth & Testing
*   You can register with any email.
*   The 2FA code is printed to the browser Console and the Backend terminal for development purposes.