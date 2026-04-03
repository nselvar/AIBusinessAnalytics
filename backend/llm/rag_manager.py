from langchain.chat_models import ChatOpenAI
from langchain.embeddings import OpenAIEmbeddings
from langchain.vectorstores import PGVector
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.memory import PostgresChatMessageHistory
from langchain.schema import Document
from langchain.callbacks import get_openai_callback
from typing import List, Dict, Any
import pandas as pd
import numpy as np

class RAGManager:
    def __init__(self, connection_string: str):
        self.llm = ChatOpenAI(
            model_name="gpt-4",
            temperature=0.2,
            request_timeout=30
        )
        self.embeddings = OpenAIEmbeddings()
        self.vector_store = PGVector(
            connection_string=connection_string,
            embedding_function=self.embeddings,
            collection_name="business_insights"
        )
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200
        )

    async def process_business_data(self, df: pd.DataFrame) -> List[str]:
        """Process and embed business data for retrieval."""
        chunks = []

        # Create category summaries
        for category in df['Category'].unique():
            cat_data = df[df['Category'] == category]
            chunk = f"""Category Analysis - {category}:
            Total Revenue: ${cat_data['Revenue'].sum():,.2f}
            Total Units: {cat_data['Units_Sold'].sum():,}
            Average Order Value: ${cat_data['Revenue'].mean():,.2f}
            Products: {', '.join(cat_data['Product'].unique())}
            Regions: {', '.join(cat_data['Region'].unique())}
            """
            chunks.append(chunk)

        # Create regional summaries
        for region in df['Region'].unique():
            reg_data = df[df['Region'] == region]
            chunk = f"""Regional Analysis - {region}:
            Total Revenue: ${reg_data['Revenue'].sum():,.2f}
            Total Units: {reg_data['Units_Sold'].sum():,}
            Categories: {', '.join(reg_data['Category'].unique())}
            Top Products: {', '.join(reg_data.nlargest(3, 'Revenue')['Product'].tolist())}
            """
            chunks.append(chunk)

        # Create time-based summaries
        df['Date'] = pd.to_datetime(df['Date'])
        for date in df['Date'].unique():
            date_data = df[df['Date'] == date]
            chunk = f"""Daily Performance - {date.strftime('%Y-%m-%d')}:
            Total Revenue: ${date_data['Revenue'].sum():,.2f}
            Total Units: {date_data['Units_Sold'].sum():,}
            Active Categories: {', '.join(date_data['Category'].unique())}
            Top Selling Products: {', '.join(date_data.nlargest(3, 'Units_Sold')['Product'].tolist())}
            """
            chunks.append(chunk)

        # Create statistical summaries
        chunk = f"""Overall Statistics:
        Total Revenue: ${df['Revenue'].sum():,.2f}
        Average Daily Revenue: ${df.groupby('Date')['Revenue'].sum().mean():,.2f}
        Total Units Sold: {df['Units_Sold'].sum():,}
        Categories: {', '.join(df['Category'].unique())}
        Regions: {', '.join(df['Region'].unique())}
        Products: {', '.join(df['Product'].unique())}
        Date Range: {df['Date'].min().strftime('%Y-%m-%d')} to {df['Date'].max().strftime('%Y-%m-% d')}
        """
        chunks.append(chunk)

        # Convert chunks to documents and add to vector store
        docs = [Document(page_content=chunk) for chunk in chunks]
        await self.vector_store.aadd_documents(docs)

        return chunks

    async def get_relevant_context(self, query: str, k: int = 3) -> List[Document]:
        """Retrieve relevant context for a query."""
        return await self.vector_store.asimilarity_search(query, k=k)

    async def generate_response(self,
                              query: str,
                              context: List[Document],
                              chat_history: List[Dict[str, str]] = None) -> Dict[str, Any]:
        """Generate a response using retrieved context."""

        # Format context and history
        context_str = "\n\n".join([doc.page_content for doc in context])
        history_str = ""
        if chat_history:
            history_str = "\n".join([
                f"User: {msg['user']}\nAssistant: {msg['assistant']}"
                for msg in chat_history
            ])

        # Create prompt
        prompt = f"""As a business intelligence assistant, analyze the following data and answer the question.

Context:
{context_str}

Chat History:
{history_str}

Question: {query}

Provide a detailed analysis that includes:
1. Direct answer to the question
2. Key insights from the data
3. Relevant metrics and trends
4. Business implications
5. Actionable recommendations

Response:"""

        # Generate response with token tracking
        with get_openai_callback() as cb:
            response = await self.llm.apredict(prompt)
            token_usage = {
                "prompt_tokens": cb.prompt_tokens,
                "completion_tokens": cb.completion_tokens,
                "total_tokens": cb.total_tokens,
                "total_cost": cb.total_cost
            }

        return {
            "response": response,
            "context": context_str,
            "token_usage": token_usage
        }

    def extract_insights(self, text: str) -> Dict[str, Any]:
        """Extract structured insights from response text."""
        # Implementation would identify and structure key insights
        return {
            "key_points": [],
            "metrics": {},
            "trends": [],
            "recommendations": []
        }