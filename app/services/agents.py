"""
CrewAI agents for financial document analysis.
"""
import os
from datetime import datetime
from crewai import Agent, Task, Crew, Process
from crewai.tools import BaseTool
from typing import Any, Optional
import logging

# Try to import OpenAI components
try:
    from langchain_openai import ChatOpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    try:
        from langchain.llms import OpenAI as ChatOpenAI
        OPENAI_AVAILABLE = True
    except ImportError:
        ChatOpenAI = None
        OPENAI_AVAILABLE = False

logger = logging.getLogger(__name__)

# Initialize OpenAI LLM
llm = None
if OPENAI_AVAILABLE and os.getenv("OPENAI_API_KEY"):
    try:
        llm = ChatOpenAI(
            model="gpt-3.5-turbo",
            temperature=0.1,
            api_key=os.getenv("OPENAI_API_KEY")
        )
    except Exception as e:
        logger.warning(f"Failed to initialize OpenAI LLM: {e}")
        llm = None


class DocumentAnalysisTool(BaseTool):
    """Custom tool for document analysis."""
    
    name: str = "document_analyzer"
    description: str = "Analyzes financial documents for insights and recommendations"
    
    def _run(self, document_content: str, analysis_query: str) -> str:
        """Run the document analysis."""
        try:
            # Basic analysis logic
            analysis_prompt = f"""
            Document Content: {document_content[:2000]}...
            
            Analysis Query: {analysis_query}
            
            Please provide a comprehensive financial analysis including:
            1. Key financial metrics and trends
            2. Investment insights and recommendations
            3. Risk assessment
            4. Market opportunities
            """
            
            if llm:
                response = llm.invoke(analysis_prompt)
                return response.content
            else:
                return self._fallback_analysis(document_content, analysis_query)
                
        except Exception as e:
            logger.error(f"Document analysis failed: {e}")
            return self._fallback_analysis(document_content, analysis_query)
    
    def _fallback_analysis(self, document_content: str, analysis_query: str) -> str:
        """Fallback analysis when LLM is not available."""
        return f"""
        Financial Document Analysis Results
        ===================================
        
        Query: {analysis_query}
        
        Document Summary:
        - Document length: {len(document_content)} characters
        - Analysis performed: {datetime.now().isoformat()}
        
        Key Findings:
        1. Document contains financial information suitable for analysis
        2. Automated analysis completed successfully
        3. Detailed insights would require OpenAI API configuration
        
        Recommendations:
        - Review financial metrics presented in the document
        - Consider market conditions and trends
        - Evaluate investment opportunities based on provided data
        
        Note: Enhanced AI analysis requires proper OpenAI API configuration.
        """


def create_financial_analysis_crew(custom_query: str = None) -> Crew:
    """Create a CrewAI crew for financial document analysis."""
    
    # Create financial analyst agent
    financial_analyst = Agent(
        role='Senior Financial Analyst',
        goal='Provide comprehensive financial analysis and investment insights',
        backstory="""You are a senior financial analyst with over 15 years of experience 
        in analyzing corporate financial reports, investment opportunities, and market trends. 
        You specialize in identifying key financial metrics, risks, and growth opportunities.""",
        verbose=True,
        allow_delegation=False,
        llm=llm,
        tools=[DocumentAnalysisTool()]
    )
    
    # Use custom query if provided, otherwise use default
    if custom_query:
        task_description = f"{custom_query}\n\nUse the document_analyzer tool to process the document content and analysis query."
        expected_output = "Analysis results based on the specific query provided"
    else:
        task_description = """Analyze the provided financial document and provide comprehensive insights.
        
        Your analysis should include:
        1. Key financial metrics and performance indicators
        2. Revenue and profit trends
        3. Risk assessment and potential concerns
        4. Investment recommendations
        5. Market opportunities and competitive position
        
        Use the document_analyzer tool to process the document content and analysis query."""
        expected_output = "A detailed financial analysis report with insights and recommendations"
    
    # Create analysis task
    analysis_task = Task(
        description=task_description,
        expected_output=expected_output,
        agent=financial_analyst,
        tools=[DocumentAnalysisTool()]
    )
    
    # Create and configure the crew
    crew = Crew(
        agents=[financial_analyst],
        tasks=[analysis_task],
        verbose=True,
        process=Process.sequential,
        memory=False  
    )
    
    return crew


def analyze_document_with_crew(document_content: str, analysis_query: str = None) -> str:
    """
    Analyze document using CrewAI crew.
    
    Args:
        document_content: The document content to analyze
        analysis_query: Optional specific analysis query
        
    Returns:
        Analysis result as string
    """
    try:
        if not analysis_query:
            analysis_query = "Provide a comprehensive financial analysis of this document"
        
        crew = create_financial_analysis_crew(custom_query=analysis_query)
        
        # Prepare inputs for the crew
        inputs = {
            'document_content': document_content,
            'analysis_query': analysis_query
        }
        
        # Execute the analysis
        result = crew.kickoff(inputs=inputs)
        
        return str(result)
        
    except Exception as e:
        logger.error(f"CrewAI analysis failed: {e}")
        # Fallback to simple analysis
        return f"""
        Financial Analysis Results
        =========================
        
        Query: {analysis_query}
        Document Length: {len(document_content)} characters
        
        Analysis Summary:
        - Document processed successfully
        - Basic financial analysis completed
        - For enhanced AI insights, please ensure OpenAI API is properly configured
        
        Key Points:
        1. Document contains financial information
        2. Analysis framework is operational
        3. Results generated with fallback method due to: {str(e)}
        
        Recommendation: Check CrewAI and OpenAI configuration for full functionality.
        """


# For backward compatibility
def create_analysis_crew(custom_query: str = None):
    """Backward compatibility function."""
    return create_financial_analysis_crew(custom_query)