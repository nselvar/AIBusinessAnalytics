from typing import Dict, List, Any
from langgraph.graph import Graph, StateGraph
from langgraph.prebuilt import ToolExecutor
from langchain.chat_models import ChatOpenAI
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.schema import AIMessage, HumanMessage, SystemMessage
from langchain.tools import BaseTool
import operator

def create_analysis_agent(tools: List[BaseTool]):
    """Create an agent for business analysis."""
    prompt = ChatPromptTemplate.from_messages([
        SystemMessage(content="You are a business intelligence analyst. Use tools to analyze data and provide insights."),
        MessagesPlaceholder(variable_name="chat_history"),
        HumanMessage(content="{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])

    llm = ChatOpenAI(model="gpt-4", temperature=0.2)
    agent = prompt | llm | agent_output_parser

    return {
        "agent": agent,
        "tools": tools,
        "tool_executor": ToolExecutor(tools)
    }

def route_by_type(state):
    """Route analysis based on query type."""
    query = state["input"].lower()

    if any(word in query for word in ["trend", "over time", "growth"]):
        return "trend_analysis"
    elif any(word in query for word in ["compare", "difference", "versus"]):
        return "comparative_analysis"
    elif any(word in query for word in ["predict", "forecast", "future"]):
        return "predictive_analysis"
    else:
        return "general_analysis"

class BusinessAnalysisGraph:
    def __init__(self):
        self.llm = ChatOpenAI(model="gpt-4", temperature=0.2)
        self.graph = self._create_graph()

    def _create_graph(self) -> StateGraph:
        """Create the analysis workflow graph."""
        workflow = StateGraph()

        # Add nodes for different analysis types
        workflow.add_node("route", route_by_type)
        workflow.add_node("trend_analysis", self._trend_analysis)
        workflow.add_node("comparative_analysis", self._comparative_analysis)
        workflow.add_node("predictive_analysis", self._predictive_analysis)
        workflow.add_node("general_analysis", self._general_analysis)

        # Add edges
        workflow.add_edge("route", "trend_analysis")
        workflow.add_edge("route", "comparative_analysis")
        workflow.add_edge("route", "predictive_analysis")
        workflow.add_edge("route", "general_analysis")

        # Set entry point
        workflow.set_entry_point("route")

        return workflow.compile()

    async def _trend_analysis(self, state: Dict) -> Dict:
        """Perform trend analysis."""
        prompt = """Analyze trends in the following business data:

Data:
{data}

Focus on:
1. Time series patterns
2. Growth rates
3. Seasonal effects
4. Trend components
5. Notable changes

Question: {question}
"""
        response = await self.llm.apredict(
            prompt.format(data=state["data"], question=state["input"])
        )
        return {"response": response, "analysis_type": "trend"}

    async def _comparative_analysis(self, state: Dict) -> Dict:
        """Perform comparative analysis."""
        prompt = """Compare the following aspects of the business data:

Data:
{data}

Focus on:
1. Key differences
2. Performance gaps
3. Relative strengths
4. Areas for improvement
5. Best practices

Question: {question}
"""
        response = await self.llm.apredict(
            prompt.format(data=state["data"], question=state["input"])
        )
        return {"response": response, "analysis_type": "comparative"}

    async def _predictive_analysis(self, state: Dict) -> Dict:
        """Perform predictive analysis."""
        prompt = """Based on historical data, provide predictions and insights:

Data:
{data}

Consider:
1. Historical patterns
2. Growth trends
3. Market factors
4. Risk factors
5. Opportunities

Question: {question}
"""
        response = await self.llm.apredict(
            prompt.format(data=state["data"], question=state["input"])
        )
        return {"response": response, "analysis_type": "predictive"}

    async def _general_analysis(self, state: Dict) -> Dict:
        """Perform general analysis."""
        prompt = """Analyze the following business data:

Data:
{data}

Provide:
1. Key insights
2. Important metrics
3. Notable patterns
4. Business implications
5. Recommendations

Question: {question}
"""
        response = await self.llm.apredict(
            prompt.format(data=state["data"], question=state["input"])
        )
        return {"response": response, "analysis_type": "general"}

    async def analyze(self, data: Any, question: str) -> Dict:
        """Run analysis through the workflow graph."""
        initial_state = {
            "input": question,
            "data": data,
            "chat_history": []
        }

        result = await self.graph.ainvoke(initial_state)
        return {
            "response": result["response"],
            "analysis_type": result["analysis_type"],
            "workflow_path": result.get("path", [])
        }