from .attendance import bp as attendance_bp
from .auth import bp as auth_bp
from .members import bp as members_bp
from .memberships import bp as memberships_bp
from .payments import bp as payments_bp
from .trainers import bp as trainers_bp
from .workouts import bp as workouts_bp

API_BLUEPRINTS = (
    auth_bp,
    members_bp,
    trainers_bp,
    memberships_bp,
    payments_bp,
    attendance_bp,
    workouts_bp,
)
