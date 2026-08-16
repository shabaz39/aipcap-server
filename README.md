# AIPCAP Backend - AI Document Processing API

A powerful, production-ready backend for document processing and analysis using [Docling](https://github.com/DS4SD/docling), FastAPI, PostgreSQL, Redis, and LanceDB.

## 🚀 Features

### Document Processing
- **Universal Format Support**: PDF, DOCX, XLSX, PPTX, images, and more
- **AI-Powered Analysis**: Layout analysis, table extraction, form detection
- **Intelligent Chunking**: Semantic document segmentation
- **OCR Capabilities**: Text extraction from images
- **Background Processing**: Async job processing with Celery

### Database Architecture
- **PostgreSQL**: Structured data, relationships, ACID transactions
- **LanceDB**: Vector embeddings for semantic search
- **Redis**: Caching, session management, job queues

### API Features
- **RESTful API**: Comprehensive endpoints for all operations
- **Real-time Status**: WebSocket support for processing updates
- **Authentication**: JWT-based security (optional)
- **Rate Limiting**: API throttling and abuse prevention
- **Comprehensive Docs**: Auto-generated OpenAPI documentation

### Advanced Capabilities
- **Semantic Search**: Find similar document elements
- **Smart Labeling**: AI-powered annotation suggestions
- **Batch Processing**: Handle multiple documents efficiently
- **Monitoring**: Health checks, metrics, logging

## 📋 Prerequisites

- Python 3.9+
- PostgreSQL 13+
- Redis 6+
- Docker & Docker Compose (optional)

## 🛠️ Installation

### Option 1: Docker Compose (Recommended)

```bash
# Clone repository
git clone <your-repo-url>
cd docling-backend

# Copy environment file
cp .env.example .env

# Edit .env with your settings
nano .env

# Start all services
docker-compose up -d

# Check status
docker-compose ps
```

### Option 2: Manual Installation

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install in development mode
pip install -e .

# Set up environment
cp .env.example .env
nano .env

# Initialize database
python run.py init-db

# Start the server
python run.py serve
```

## 🔧 Configuration

### Environment Variables

```bash
# Application
ENV=development
API_HOST=0.0.0.0
API_PORT=8000

# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/docling_db
REDIS_URL=redis://localhost:6379/0

# Vector Database
LANCEDB_PATH=./data/vector_db

# OpenAI (for embeddings)
OPENAI_API_KEY=your_key_here

# File Upload
MAX_FILE_SIZE=52428800  # 50MB
UPLOAD_DIR=./data/uploads

# Security
SECRET_KEY=your-secret-key
CORS_ORIGINS=http://localhost:3000,http://localhost:5173
```

### Database Setup

```bash
# Initialize database
python run.py init-db

# Create migration (if needed)
python run.py create-migration

# Apply migrations
python run.py migrate
```

## 🚀 Usage

### Starting the Server

```bash
# Development server with auto-reload
python run.py serve --reload

# Production server with multiple workers
python run.py serve --workers 4 --host 0.0.0.0 --port 8000

# Using Gunicorn directly
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker
```

### API Endpoints

#### Document Upload
```bash
curl -X POST "http://localhost:8000/api/v1/upload/" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@document.pdf"
```

#### Get Document
```bash
curl "http://localhost:8000/api/v1/documents/{document_id}"
```

#### Search Elements
```bash
curl -X POST "http://localhost:8000/api/v1/elements/search" \
     -H "Content-Type: application/json" \
     -d '{"query": "financial projections", "limit": 10}'
```

#### Create Label
```bash
curl -X POST "http://localhost:8000/api/v1/labels/" \
     -H "Content-Type: application/json" \
     -d '{
       "document_id": "uuid",
       "element_id": "uuid", 
       "label": "Revenue Table",
       "category": "extract"
     }'
```

### Python Client Example

```python
import httpx
import asyncio

async def process_document():
    async with httpx.AsyncClient() as client:
        # Upload document
        with open("document.pdf", "rb") as f:
            response = await client.post(
                "http://localhost:8000/api/v1/upload/",
                files={"file": f}
            )
        
        data = response.json()
        document_id = data["document_id"]
        
        # Wait for processing (in real app, use webhooks or polling)
        await asyncio.sleep(10)
        
        # Get processed document
        response = await client.get(
            f"http://localhost:8000/api/v1/documents/{document_id}"
        )
        
        document = response.json()
        print(f"Processed {len(document['elements'])} elements")

# Run
asyncio.run(process_document())
```

## 🧪 Testing

```bash
# Run all tests
python run.py test

# Run with coverage
python run.py test --coverage

# Run specific test file
pytest tests/test_document_processor.py -v

# Run API tests
pytest tests/test_api/ -v
```

## 📊 Monitoring

### Health Checks
- Basic: `GET /api/v1/health/`
- Detailed: `GET /api/v1/health/detailed`

### Logging
Structured logging with configurable levels:
```python
# In your application
import structlog
logger = structlog.get_logger()

logger.info("Processing document", document_id="123", user_id="456")
```

### Metrics (Optional)
- Prometheus metrics at `/metrics`
- Custom application metrics
- Database performance tracking

## 🔍 Advanced Features

### Semantic Search
```python
# Search for similar elements
search_request = {
    "query": "quarterly revenue growth",
    "element_types": ["table", "text"],
    "similarity_threshold": 0.8,
    "limit": 5
}

response = await client.post("/api/v1/elements/search", json=search_request)
```

### Batch Processing
```python
# Process multiple documents
files = ["doc1.pdf", "doc2.docx", "doc3.xlsx"]

async def process_batch(files):
    tasks = []
    async with httpx.AsyncClient() as client:
        for file_path in files:
            with open(file_path, "rb") as f:
                task = client.post(
                    "http://localhost:8000/api/v1/upload/",
                    files={"file": f}
                )
                tasks.append(task)
        
        responses = await asyncio.gather(*tasks)
        return [r.json() for r in responses]
```

### Custom Processing Pipeline
```python
# Extend the document processor
from app.services.document_processor import DocumentProcessorService

class CustomDocumentProcessor(DocumentProcessorService):
    async def process_document(self, file_path, document_data, job_id=None):
        # Add custom preprocessing
        result = await super().process_document(file_path, document_data, job_id)
        
        # Add custom postprocessing
        result["custom_analysis"] = await self.custom_analysis(result)
        
        return result
    
    async def custom_analysis(self, result):
        # Your custom logic here
        return {"custom_metric": 42}
```

## 🛠️ Development

### Project Structure
```
backend/
├── app/
│   ├── api/endpoints/     # API route handlers
│   ├── core/             # Core configuration
│   ├── db/               # Database setup
│   ├── models/           # SQLAlchemy models
│   ├── schemas/          # Pydantic schemas
│   ├── services/         # Business logic
│   └── utils/            # Utility functions
├── tests/                # Test files
├── data/                 # Data storage
└── scripts/              # Utility scripts
```

### Adding New Features

1. **Add Model**: Create SQLAlchemy model in `app/models/`
2. **Add Schema**: Create Pydantic schema in `app/schemas/`
3. **Add Service**: Implement business logic in `app/services/`
4. **Add Endpoint**: Create API endpoint in `app/api/endpoints/`
5. **Add Tests**: Write tests in `tests/`

### Code Quality

```bash
# Format code
black app/ tests/
isort app/ tests/

# Lint code
flake8 app/ tests/
mypy app/

# Pre-commit hooks
pre-commit install
pre-commit run --all-files
```

## 🚀 Deployment

### Docker Production
```bash
# Build production image
docker build -t docling-backend:latest .

# Run with production settings
docker run -d \
  --name docling-backend \
  -p 8000:8000 \
  -e ENV=production \
  -e DATABASE_URL=postgresql://... \
  -e REDIS_URL=redis://... \
  docling-backend:latest
```

### Kubernetes
```yaml
# kubernetes/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: docling-backend
spec:
  replicas: 3
  selector:
    matchLabels:
      app: docling-backend
  template:
    metadata:
      labels:
        app: docling-backend
    spec:
      containers:
      - name: docling-backend
        image: docling-backend:latest
        ports:
        - containerPort: 8000
        env:
        - name: ENV
          value: "production"
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: docling-secrets
              key: database-url
```

### Performance Tuning

1. **Database Optimization**:
   - Connection pooling
   - Query optimization
   - Proper indexing

2. **Caching Strategy**:
   - Redis for frequently accessed data
   - Application-level caching
   - CDN for static assets

3. **Scaling**:
   - Horizontal scaling with load balancer
   - Background job workers
   - Database read replicas

## 📚 API Documentation

Once running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

- 📖 [Documentation](https://docs.your-domain.com)
- 🐛 [Issue Tracker](https://github.com/yourusername/docling-backend/issues)
- 💬 [Discussions](https://github.com/yourusername/docling-backend/discussions)
- 📧 [Email Support](mailto:support@your-domain.com)

## 🙏 Acknowledgments

- [Docling](https://github.com/DS4SD/docling) - Document processing engine
- [FastAPI](https://fastapi.tiangolo.com/) - Modern web framework
- [SQLAlchemy](https://sqlalchemy.org/) - Database toolkit
- [LanceDB](https://lancedb.github.io/lancedb/) - Vector database
- [Redis](https://redis.io/) - In-memory data store
