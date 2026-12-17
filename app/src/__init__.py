
from flask import Flask
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

from src.config import Config
from src.metrics import register_metrics

db = SQLAlchemy()
migrate = Migrate()


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    if not app.config.get("TESTING"):
        config_class.validate()

    db.init_app(app)
    migrate.init_app(app, db)

    import src.models  # noqa: F401
    from src.routes import orders_bp, products_bp

    app.register_blueprint(orders_bp)
    app.register_blueprint(products_bp)

    @app.get("/api/health")
    def health():
        return {
            "status": "healthy",
            "service": "smart-inventory-api",
        }, 200

    register_metrics(app)

    return app
