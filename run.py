#!/usr/bin/env python3
"""
Run script for Docling Backend Application
"""
import os
import sys
import asyncio
import click
import uvicorn
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from app.core.config import settings
from app.core.logging import setup_logging

@click.group()
def cli():
    """Docling Backend CLI"""
    pass

@cli.command()
@click.option('--host', default=settings.API_HOST, help='Host to bind to')
@click.option('--port', default=settings.API_PORT, help='Port to bind to')
@click.option('--reload', is_flag=True, default=settings.DEBUG, help='Enable auto-reload')
@click.option('--workers', default=None, type=int, help='Number of worker processes')
@click.option('--log-level', default='info', help='Log level')
def serve(host, port, reload, workers, log_level):
    """Start the API server"""
    
    setup_logging()
    
    click.echo(f"Starting Docling API server...")
    click.echo(f"Environment: {settings.ENV}")
    click.echo(f"Debug mode: {settings.DEBUG}")
    click.echo(f"Host: {host}:{port}")
    
    # Set environment variables
    os.environ.setdefault('HOST', host)
    os.environ.setdefault('PORT', str(port))
    
    if workers and workers > 1:
        # Use Gunicorn for production with multiple workers
        import subprocess
        cmd = [
            'gunicorn',
            'app.main:app',
            '-w', str(workers),
            '-k', 'uvicorn.workers.UvicornWorker',
            '--bind', f'{host}:{port}',
            '--log-level', log_level,
            '--access-logfile', '-',
            '--error-logfile', '-',
        ]
        subprocess.run(cmd)
    else:
        # Use Uvicorn for development or single worker
        uvicorn.run(
            "app.main:app",
            host=host,
            port=port,
            reload=reload,
            reload_dirs=[str(project_root / "app")] if reload else None,
            log_level=log_level,
            access_log=True
        )

@cli.command()
def init_db():
    """Initialize the database"""
    import asyncio
    from app.db.database import init_db as init_database
    
    async def run_init():
        try:
            await init_database()
            click.echo("✅ Database initialized successfully")
        except Exception as e:
            click.echo(f"❌ Database initialization failed: {e}")
            sys.exit(1)
    
    asyncio.run(run_init())

@cli.command()
def create_migration():
    """Create a new database migration"""
    import subprocess
    
    try:
        subprocess.run(['alembic', 'revision', '--autogenerate'], check=True)
        click.echo("✅ Migration created successfully")
    except subprocess.CalledProcessError as e:
        click.echo(f"❌ Migration creation failed: {e}")
        sys.exit(1)

@cli.command()
def migrate():
    """Run database migrations"""
    import subprocess
    
    try:
        subprocess.run(['alembic', 'upgrade', 'head'], check=True)
        click.echo("✅ Migrations applied successfully")
    except subprocess.CalledProcessError as e:
        click.echo(f"❌ Migration failed: {e}")
        sys.exit(1)

@cli.command()
@click.option('--test-path', default='tests/', help='Path to tests')
@click.option('--coverage', is_flag=True, help='Run with coverage')
def test(test_path, coverage):
    """Run tests"""
    import subprocess
    
    cmd = ['python', '-m', 'pytest', test_path, '-v']
    
    if coverage:
        cmd.extend(['--cov=app', '--cov-report=html', '--cov-report=term'])
    
    try:
        subprocess.run(cmd, check=True)
        click.echo("✅ Tests completed successfully")
    except subprocess.CalledProcessError as e:
        click.echo(f"❌ Tests failed: {e}")
        sys.exit(1)

@cli.command()
def worker():
    """Start Celery worker for background tasks"""
    import subprocess
    
    cmd = [
        'celery', '-A', 'app.core.celery',
        'worker',
        '--loglevel=info',
        '--concurrency=2'
    ]
    
    try:
        subprocess.run(cmd, check=True)
    except KeyboardInterrupt:
        click.echo("Worker stopped")
    except subprocess.CalledProcessError as e:
        click.echo(f"❌ Worker failed: {e}")
        sys.exit(1)

@cli.command()
def beat():
    """Start Celery beat scheduler"""
    import subprocess
    
    cmd = [
        'celery', '-A', 'app.core.celery',
        'beat',
        '--loglevel=info'
    ]
    
    try:
        subprocess.run(cmd, check=True)
    except KeyboardInterrupt:
        click.echo("Scheduler stopped")
    except subprocess.CalledProcessError as e:
        click.echo(f"❌ Scheduler failed: {e}")
        sys.exit(1)

@cli.command()
def shell():
    """Start interactive shell with app context"""
    import IPython
    from app.main import app
    from app.db.database import async_session_factory
    import app.models as models

    click.echo("Starting interactive shell...")
    click.echo("Available objects: app, async_session_factory, models")
    
    IPython.embed()

if __name__ == '__main__':
    cli()
