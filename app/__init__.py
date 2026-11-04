from pathlib import Path
from flask import Flask, render_template
from flask_login import current_user
from .extensions import db, login_manager, csrf
from .models import User
from config import Config

@login_manager.user_loader
def load_user(user_id): return db.session.get(User, int(user_id))

def create_app(test_config=None):
    app=Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    if test_config: app.config.update(test_config)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    db.init_app(app); login_manager.init_app(app); csrf.init_app(app)
    from .routes import auth_bp, main_bp, products_bp, suppliers_bp, operations_bp
    app.register_blueprint(auth_bp); app.register_blueprint(main_bp); app.register_blueprint(products_bp); app.register_blueprint(suppliers_bp); app.register_blueprint(operations_bp)
    @app.errorhandler(404)
    def not_found(_): return render_template("error.html", code=404, message="The page you're looking for doesn't exist."), 404
    @app.errorhandler(500)
    def server_error(_): db.session.rollback(); return render_template("error.html", code=500, message="Something went wrong. Please try again."), 500
    @app.context_processor
    def inject_globals(): return {"app_name":"StockPilot", "current_year":__import__("datetime").datetime.now().year}
    return app
