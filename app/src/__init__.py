from flask import Flask
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

from src.config import Config

db = SQLAlchemy()
migrate = Migrate()


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)

    from src import models as _models
    from src.routes import orders_bp, products_bp

    app.register_blueprint(orders_bp)
    app.register_blueprint(products_bp)

    @app.get("/api/health")
    def health():
        return {
            "status": "healthy",
            "service": "smart-inventory-api",
        }, 200

    return app
