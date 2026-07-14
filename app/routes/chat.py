from flask import Blueprint, render_template
from flask_login import login_required

chat_bp = Blueprint('chat', __name__)

@chat_bp.route('/')
@login_required
def index():
    """Renders the main ChatGPT-style interface."""
    return render_template('chat/index.html')
