"""
Vector search service for semantic document search
"""

import structlog
from typing import List, Dict, Any, Optional
import asyncio
import numpy as np
from datetime import datetime

from ..db.session import get_lance_db
from ..core.config import settings
from ..core.exceptions import VectorSearchError

logger = structlog.get_logger()

class VectorSearchService:
    """Service for vector-based semantic search"""
    
    def __init__(self):
        self.embedding_client = None
        self._initialize_embedding_client()
    
    def _initialize_embedding_client(self):
        """Initialize OpenAI embedding client"""
        if settings.OPENAI_API_KEY:
            try:
                import openai
                self.embedding_client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
            except ImportError:
                logger.warning("OpenAI not installed, semantic search disabled")
    
    async def create_embedding(self, text: str) -> List[float]:
        """Create embedding for text"""
        if not self.embedding_client:
            raise VectorSearchError("Embedding client not available")
        
        try:
            # Run embedding in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.embedding_client.embeddings.create(
                    model=settings.OPENAI_MODEL,
                    input=text
                )
            )
            
            return response.data[0].embedding
            
        except Exception as e:
            logger.error("Failed to create embedding", error=str(e))
            raise VectorSearchError(f"Failed to create embedding: {str(e)}")
    
    async def add_element_embedding(
        self,
        element_id: str,
        document_id: str,
        content: str,
        element_type: str,
        page_number: int,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Add element embedding to vector database"""
        
        try:
            # Create embedding
            embedding = await self.create_embedding(content)
            
            # Get LanceDB table
            lance_db, lance_table = get_lance_db()
            
            # Prepare data
            data = {
                "id": f"{document_id}_{element_id}",
                "document_id": document_id,
                "element_id": element_id,
                "content": content,
                "element_type": element_type,
                "page_number": page_number,
                "vector": embedding,
                "metadata": str(metadata or {}),
                "created_at": datetime.utcnow()
            }
            
            # Add to table
            lance_table.add([data])
            
            logger.info(
                "Element embedding added",
                element_id=element_id,
                document_id=document_id
            )
            
            return True
            
        except Exception as e:
            logger.error(
                "Failed to add element embedding",
                element_id=element_id,
                error=str(e)
            )
            raise VectorSearchError(f"Failed to add embedding: {str(e)}")
    
    async def search_similar_elements(
        self,
        query: str,
        element_types: Optional[List[str]] = None,
        document_id: Optional[str] = None,
        limit: int = 10,
        similarity_threshold: float = 0.7
    ) -> List[Dict[str, Any]]:
        """Search for similar elements using vector similarity"""
        
        try:
            # Create query embedding
            query_embedding = await self.create_embedding(query)
            
            # Get LanceDB table
            lance_db, lance_table = get_lance_db()
            
            # Build search query
            search_query = lance_table.search(query_embedding)
            
            # Apply filters
            if element_types:
                search_query = search_query.where(f"element_type IN {tuple(element_types)}")
            
            if document_id:
                search_query = search_query.where(f"document_id = '{document_id}'")
            
            # Execute search
            results = search_query.limit(limit).to_pandas()
            
            # Filter by similarity threshold and format results
            search_results = []
            for _, row in results.iterrows():
                similarity_score = 1.0 - row.get('_distance', 0.0)  # LanceDB returns distance
                
                if similarity_score >= similarity_threshold:
                    search_results.append({
                        "element_id": row['element_id'],
                        "document_id": row['document_id'],
                        "content": row['content'],
                        "element_type": row['element_type'],
                        "page_number": row['page_number'],
                        "similarity_score": similarity_score,
                        "matching_content": self._extract_matching_content(
                            row['content'], query, similarity_score
                        )
                    })
            
            logger.info(
                "Vector search completed",
                query=query,
                results_count=len(search_results)
            )
            
            return search_results
            
        except Exception as e:
            logger.error("Vector search failed", query=query, error=str(e))
            raise VectorSearchError(f"Search failed: {str(e)}")
    
    def _extract_matching_content(
        self,
        content: str,
        query: str,
        similarity_score: float
    ) -> Optional[str]:
        """Extract relevant matching content snippet"""
        
        if not content or len(content) < 50:
            return content
        
        # Simple keyword matching for highlighting
        query_words = query.lower().split()
        content_lower = content.lower()
        
        # Find sentences containing query words
        sentences = content.split('.')
        matching_sentences = []
        
        for sentence in sentences:
            sentence_lower = sentence.lower()
            word_matches = sum(1 for word in query_words if word in sentence_lower)
            
            if word_matches > 0:
                matching_sentences.append((sentence.strip(), word_matches))
        
        if matching_sentences:
            # Return the sentence with most matches
            best_sentence = max(matching_sentences, key=lambda x: x[1])[0]
            return best_sentence
        
        # Fallback to first 100 characters
        return content[:100] + "..." if len(content) > 100 else content
    
    async def delete_document_embeddings(self, document_id: str) -> bool:
        """Delete all embeddings for a document"""
        
        try:
            lance_db, lance_table = get_lance_db()
            
            # Delete embeddings for the document
            lance_table.delete(f"document_id = '{document_id}'")
            
            logger.info("Document embeddings deleted", document_id=document_id)
            return True
            
        except Exception as e:
            logger.error(
                "Failed to delete document embeddings",
                document_id=document_id,
                error=str(e)
            )
            return False
    
    async def get_embedding_stats(self) -> Dict[str, Any]:
        """Get vector database statistics"""
        
        try:
            lance_db, lance_table = get_lance_db()
            
            # Get table stats
            stats = lance_table.to_pandas()
            
            return {
                "total_embeddings": len(stats),
                "unique_documents": stats['document_id'].nunique() if not stats.empty else 0,
                "element_type_distribution": stats['element_type'].value_counts().to_dict() if not stats.empty else {},
                "database_path": settings.LANCEDB_PATH,
                "table_name": settings.LANCEDB_TABLE_NAME
            }
            
        except Exception as e:
            logger.error("Failed to get embedding stats", error=str(e))
            return {
                "total_embeddings": 0,
                "unique_documents": 0,
                "element_type_distribution": {},
                "error": str(e)
            }
   