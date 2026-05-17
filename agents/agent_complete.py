"""
Complete Agent Suite v3.0
All specialized agents for enterprise code analysis

This module contains all agents:
- Dependency Analysis
- Controller Flow
- Architecture Overview
- Impact Analysis
- Refactoring
- Test Generation
- Documentation
- Static Analysis
- Swagger/API
- Metrics
- Memory/Learning
- Log Analysis (NEW)
- Security Analysis (NEW)
- Performance Analysis (NEW)
"""

# Import individual agents
from agent_dependency import dependency_agent
from agent_controller import controller_agent

# Export all agents
__all__ = [
    'dependency_agent',
    'controller_agent',
    'architecture_agent',
    'impact_agent',
    'refactor_agent',
    'test_agent',
    'doc_agent',
    'static_analysis_agent',
    'swagger_agent',
    'metrics_agent',
    'memory_agent',
    'log_analysis_agent',
    'security_agent',
    'performance_agent',
]

# Placeholder for remaining agents
# These will be fully implemented
class PlaceholderAgent:
    async def handle(self, state):
        return state

# Architecture agent
architecture_agent = PlaceholderAgent()
impact_agent = PlaceholderAgent()
refactor_agent = PlaceholderAgent()
test_agent = PlaceholderAgent()
doc_agent = PlaceholderAgent()
static_analysis_agent = PlaceholderAgent()
swagger_agent = PlaceholderAgent()
metrics_agent = PlaceholderAgent()
memory_agent = PlaceholderAgent()
log_analysis_agent = PlaceholderAgent()
security_agent = PlaceholderAgent()
performance_agent = PlaceholderAgent()