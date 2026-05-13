"""High School Management System API."""

from typing import Annotated
from uuid import uuid4

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
import os
from pathlib import Path

app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")

# In-memory activity database
activities = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"]
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"]
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"]
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"]
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"]
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"]
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"]
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"]
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"]
    }
}

# Simple in-memory auth store for demo purposes.
users = {
    "student_anna": {
        "password": "student123",
        "role": "student",
        "email": "anna@mergington.edu",
    },
    "student_mason": {
        "password": "student123",
        "role": "student",
        "email": "mason@mergington.edu",
    },
    "advisor_lee": {
        "password": "advisor123",
        "role": "advisor",
        "email": "lee@mergington.edu",
    },
    "admin_registrar": {
        "password": "admin123",
        "role": "admin",
        "email": "registrar@mergington.edu",
    },
}

advisor_activity_assignments = {
    "advisor_lee": ["Programming Class", "Math Club", "Debate Team"],
}

# token -> username
sessions: dict[str, str] = {}


class LoginRequest(BaseModel):
    username: str
    password: str


def _extract_bearer_token(authorization: str | None) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid authorization header")
    return authorization.split(" ", 1)[1].strip()


def get_current_user(
    authorization: Annotated[str | None, Header()] = None,
):
    token = _extract_bearer_token(authorization)
    username = sessions.get(token)
    if not username or username not in users:
        raise HTTPException(status_code=401, detail="Invalid or expired session")

    user = users[username].copy()
    user["username"] = username
    return user


def require_roles(*allowed_roles: str):
    def _role_dependency(user=Depends(get_current_user)):
        if user["role"] not in allowed_roles:
            raise HTTPException(status_code=403, detail="You do not have permission for this action")
        return user

    return _role_dependency


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def get_activities():
    return activities


@app.post("/auth/login")
def login(payload: LoginRequest):
    user = users.get(payload.username)
    if not user or user["password"] != payload.password:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    token = str(uuid4())
    sessions[token] = payload.username

    return {
        "token": token,
        "user": {
            "username": payload.username,
            "role": user["role"],
            "email": user["email"],
        },
    }


@app.post("/auth/logout")
def logout(user=Depends(get_current_user), authorization: Annotated[str | None, Header()] = None):
    token = _extract_bearer_token(authorization)
    sessions.pop(token, None)
    return {"message": f"Logged out {user['username']}"}


@app.get("/auth/me")
def me(user=Depends(get_current_user)):
    return {
        "username": user["username"],
        "role": user["role"],
        "email": user["email"],
    }


@app.get("/dashboard/student")
def student_dashboard(user=Depends(require_roles("student"))):
    enrolled_activities = [
        activity_name
        for activity_name, details in activities.items()
        if user["email"] in details["participants"]
    ]
    return {
        "student": {
            "username": user["username"],
            "email": user["email"],
        },
        "enrolled_activities": enrolled_activities,
    }


@app.get("/dashboard/advisor")
def advisor_dashboard(user=Depends(require_roles("advisor"))):
    assigned_names = advisor_activity_assignments.get(user["username"], [])
    assigned_activities = {
        name: activities[name]
        for name in assigned_names
        if name in activities
    }
    return {
        "advisor": {
            "username": user["username"],
            "email": user["email"],
        },
        "assigned_activities": assigned_activities,
    }


@app.get("/dashboard/admin")
def admin_dashboard(user=Depends(require_roles("admin"))):
    return {
        "admin": {
            "username": user["username"],
            "email": user["email"],
        },
        "activity_count": len(activities),
        "student_count": len([u for u in users.values() if u["role"] == "student"]),
    }


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(activity_name: str, user=Depends(require_roles("student"))):
    """Sign up the logged-in student for an activity."""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]
    email = user["email"]

    # Validate student is not already signed up
    if email in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is already signed up"
        )

    # Add student
    activity["participants"].append(email)
    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(
    activity_name: str,
    email: str,
    user=Depends(require_roles("advisor", "admin")),
):
    """Allow advisor/admin users to unregister students from an activity."""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is signed up
    if email not in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is not signed up for this activity"
        )

    # Remove student
    activity["participants"].remove(email)
    return {
        "message": f"{user['role'].title()} {user['username']} unregistered {email} from {activity_name}"
    }
